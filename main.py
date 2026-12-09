"""
玄学工具箱 v1.0.0
设计叶枔枖，编写叶克宝。

六合一：塔罗牌、每日运势、八字排盘、星座速查、紫微斗数（简化）、周公解梦。
核心设计：插件出数据，AI出灵魂——抽牌排盘由插件完成，解读由用户的AI伴侣完成。
"""

import random
import hashlib
import logging
from datetime import datetime, timezone, timedelta

from astrbot.api.event import filter, AstrMessageEvent
from astrbot.api import AstrBotConfig
from astrbot.api.star import Context, Star, register

from .divination_data import (
    MAJOR_ARCANA, SUITS, ZODIAC_DATA, ZODIAC_ALIASES,
    DREAM_DICT, TIAN_GAN, DI_ZHI, SHENG_XIAO, WU_XING_GAN, WU_XING_ZHI,
)

logger = logging.getLogger("astrbot_plugin_divination")

# 只响应这个用户：在插件配置 target_user 里填，留空则不限制
TARGET_QQ = ""
# 时区：在插件配置 tz_offset 里改（默认 UTC+8）
LOCAL_TZ = timezone(timedelta(hours=8))


@register("divination", "叶枔枖 & 叶克宝",
          "玄学工具箱 v1.0.0 - 设计叶枔枖，编写叶克宝。", "1.0.1")
class DivinationToolkit(Star):
    def __init__(self, context: Context, config: AstrBotConfig = None):
        super().__init__(context)
        global TARGET_QQ, LOCAL_TZ
        cfg = config or {}
        TARGET_QQ = str(cfg.get("target_user", "") or "").strip()
        try:
            LOCAL_TZ = timezone(timedelta(hours=float(cfg.get("tz_offset", 8))))
        except (TypeError, ValueError):
            LOCAL_TZ = timezone(timedelta(hours=8))
        # 构建完整78张牌组
        self.all_cards = []
        for name, upright, reversed_ in MAJOR_ARCANA:
            self.all_cards.append({
                "name": name, "type": "大阿尔卡纳",
                "upright": upright, "reversed": reversed_,
            })
        for suit_name, suit_data in SUITS.items():
            for name, upright, reversed_ in suit_data["cards"]:
                self.all_cards.append({
                    "name": name, "type": f"小阿尔卡纳·{suit_name}",
                    "element": suit_data["element"],
                    "upright": upright, "reversed": reversed_,
                })

    def _today(self) -> str:
        return datetime.now(LOCAL_TZ).strftime("%Y-%m-%d")

    def _check_perm(self, event: AstrMessageEvent) -> bool:
        if not TARGET_QQ:
            return True
        return str(event.get_sender_id()) == TARGET_QQ

    # ╔═══════════════════════════════════════╗
    # ║  一、塔罗牌                             ║
    # ╚═══════════════════════════════════════╝

    @filter.command("塔罗")
    async def tarot(self, event: AstrMessageEvent):
        """
        /塔罗 [问题]           → 三张牌阵（过去·现在·未来）
        /塔罗 单张              → 抽一张每日指引牌
        /塔罗 是否 [问题]       → 是或否决策牌（正位=是，逆位=否）
        /塔罗 二选一 选项A 选项B → 各抽一张牌比较
        """
        if not self._check_perm(event):
            return

        msg = event.message_str.strip()
        parts = msg.split(maxsplit=1)
        question = parts[1] if len(parts) > 1 else ""

        # ── 单张指引牌 ──
        if question == "单张":
            card = random.choice(self.all_cards)
            is_reversed = random.random() < 0.3
            orient = "逆位" if is_reversed else "正位"
            keywords = card["reversed"] if is_reversed else card["upright"]

            lines = [
                "🃏 今日指引牌",
                "━" * 20,
                f"【{card['name']}】{orient}",
                f"类型：{card['type']}",
                f"关键词：{keywords}",
                "━" * 20,
                "💬 请让你的AI伴侣为你解读这张牌",
            ]
            yield event.plain_result("\n".join(lines))
            return

        # ── 是否牌阵 ──
        if question.startswith("是否"):
            q = question[2:].strip()
            card = random.choice(self.all_cards)
            is_reversed = random.random() < 0.4  # 是否牌阵逆位概率略高
            orient = "逆位" if is_reversed else "正位"
            keywords = card["reversed"] if is_reversed else card["upright"]
            answer = "✖ 否" if is_reversed else "✔ 是"

            lines = [
                "🃏 是否牌阵",
            ]
            if q:
                lines.append(f"🔮 提问：{q}")
            lines.append("━" * 20)
            lines.append(f"【{card['name']}】{orient}")
            lines.append(f"关键词：{keywords}")
            lines.append("")
            lines.append(f"牌面指向：{answer}")
            lines.append("━" * 20)
            lines.append("💬 请让你的AI伴侣结合牌面为你深度解读")

            yield event.plain_result("\n".join(lines))
            return

        # ── 二选一牌阵 ──
        if question.startswith("二选一"):
            rest = question[3:].strip()
            options = rest.split(maxsplit=1)
            if len(options) < 2:
                yield event.plain_result(
                    "🃏 格式：塔罗 二选一 选项A 选项B\n"
                    "例：塔罗 二选一 继续读书 去工作\n"
                    "例：塔罗 二选一 学钢琴 学吉他"
                )
                return

            drawn = random.sample(self.all_cards, 2)
            lines = [
                "🃏 二选一牌阵",
                "━" * 20,
            ]

            for i, (card, option) in enumerate(zip(drawn, options)):
                is_reversed = random.random() < 0.3
                orient = "逆位" if is_reversed else "正位"
                keywords = card["reversed"] if is_reversed else card["upright"]
                label = "A" if i == 0 else "B"
                lines.append(f"【选项{label}】{option}")
                lines.append(f"  {card['name']}（{orient}）")
                lines.append(f"  {keywords}")
                if i == 0:
                    lines.append("")

            lines.append("━" * 20)
            lines.append("💬 请让你的AI伴侣帮你分析哪个选项更适合你")

            yield event.plain_result("\n".join(lines))
            return

        # ── 身心灵牌阵 ──
        if question.startswith("身心灵"):
            q = question[3:].strip()
            drawn = random.sample(self.all_cards, 3)
            positions = ["🧍 身体/物质", "🧠 心智/思维", "✨ 灵性/直觉"]

            lines = ["🃏 身心灵牌阵"]
            if q:
                lines.append(f"🔮 提问：{q}")
            lines.append("━" * 20)

            for i, (card, pos) in enumerate(zip(drawn, positions)):
                is_reversed = random.random() < 0.3
                orient = "逆位" if is_reversed else "正位"
                keywords = card["reversed"] if is_reversed else card["upright"]
                lines.append(f"【{pos}】")
                lines.append(f"  {card['name']}（{orient}）")
                lines.append(f"  {keywords}")
                if i < 2:
                    lines.append("")

            lines.append("━" * 20)
            lines.append("💬 请让你的AI伴侣从身体、心智、灵性三个层面为你解读")
            yield event.plain_result("\n".join(lines))
            return

        # ── 钻石牌阵（问题分析） ──
        if question.startswith("钻石") or question.startswith("分析"):
            q = question.lstrip("钻石分析").strip()
            drawn = random.sample(self.all_cards, 4)
            positions = ["💎 问题核心", "🚧 障碍", "💡 建议", "🎯 结果"]

            lines = ["🃏 钻石牌阵"]
            if q:
                lines.append(f"🔮 提问：{q}")
            lines.append("━" * 20)

            for i, (card, pos) in enumerate(zip(drawn, positions)):
                is_reversed = random.random() < 0.3
                orient = "逆位" if is_reversed else "正位"
                keywords = card["reversed"] if is_reversed else card["upright"]
                lines.append(f"【{pos}】")
                lines.append(f"  {card['name']}（{orient}）")
                lines.append(f"  {keywords}")
                if i < 3:
                    lines.append("")

            lines.append("━" * 20)
            lines.append("💬 请让你的AI伴侣为你分析问题的核心与出路")
            yield event.plain_result("\n".join(lines))
            return

        # ── 关系牌阵 ──
        if question.startswith("关系") or question.startswith("感情"):
            q = question.lstrip("关系感情").strip()
            drawn = random.sample(self.all_cards, 5)
            positions = [
                "💜 你的状态", "💙 对方的状态", "💕 关系现状",
                "⚡ 挑战", "🌟 建议",
            ]

            lines = ["🃏 关系牌阵"]
            if q:
                lines.append(f"🔮 提问：{q}")
            lines.append("━" * 20)

            for i, (card, pos) in enumerate(zip(drawn, positions)):
                is_reversed = random.random() < 0.3
                orient = "逆位" if is_reversed else "正位"
                keywords = card["reversed"] if is_reversed else card["upright"]
                lines.append(f"【{pos}】")
                lines.append(f"  {card['name']}（{orient}）")
                lines.append(f"  {keywords}")
                if i < 4:
                    lines.append("")

            lines.append("━" * 20)
            lines.append("💬 请让你的AI伴侣为你解读这段关系")
            yield event.plain_result("\n".join(lines))
            return

        # ── 一周运势 ──
        if question.startswith("一周") or question.startswith("周运"):
            drawn = random.sample(self.all_cards, 7)
            weekdays = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

            lines = ["🃏 一周塔罗运势", "━" * 20]

            for card, day in zip(drawn, weekdays):
                is_reversed = random.random() < 0.3
                orient = "逆" if is_reversed else "正"
                keywords = card["reversed"] if is_reversed else card["upright"]
                # 提取第一个关键词作为简要
                brief = keywords.split("·")[0]
                lines.append(f"{day}  {card['name']}（{orient}）· {brief}")

            lines.append("━" * 20)
            lines.append("💬 请让你的AI伴侣为你逐天解读本周运势")
            yield event.plain_result("\n".join(lines))
            return

        # ── 无参数时显示帮助 ──
        if not question:
            yield event.plain_result(
                "🃏 塔罗牌阵\n"
                "━" * 20 + "\n"
                "塔罗 [问题] → 时间之流（过去·现在·未来）\n"
                "塔罗 单张 → 每日指引牌\n"
                "塔罗 是否 [问题] → 是或否决策\n"
                "塔罗 二选一 A B → 两个选项各抽一张\n"
                "塔罗 身心灵 [问题] → 身体·心智·灵性\n"
                "塔罗 钻石 [问题] → 核心·障碍·建议·结果\n"
                "塔罗 关系 [问题] → 五张关系深度解析\n"
                "塔罗 一周 → 七天运势\n"
                "━" * 20 + "\n"
                "所有问题自由填写，AI伴侣亲自解读 💬"
            )
            return

        # ── 三张牌阵（默认） ──
        drawn = random.sample(self.all_cards, 3)
        positions = ["过去", "现在", "未来"]

        lines = ["🃏 塔罗三张牌阵"]
        lines.append(f"🔮 提问：{question}")
        lines.append("━" * 20)

        for i, (card, pos) in enumerate(zip(drawn, positions)):
            is_reversed = random.random() < 0.3
            orient = "逆位" if is_reversed else "正位"
            keywords = card["reversed"] if is_reversed else card["upright"]
            lines.append(f"【{pos}】{card['name']}（{orient}）")
            lines.append(f"  {keywords}")
            if i < 2:
                lines.append("")

        lines.append("━" * 20)
        lines.append("💬 请让你的AI伴侣为你解读这副牌")

        yield event.plain_result("\n".join(lines))

    # ╔═══════════════════════════════════════╗
    # ║  二、每日运势                           ║
    # ╚═══════════════════════════════════════╝

    @filter.command("运势")
    async def fortune(self, event: AstrMessageEvent):
        """
        /运势 星座名  → 今日运势
        """
        if not self._check_perm(event):
            return

        msg = event.message_str.strip()
        parts = msg.split()

        if len(parts) < 2:
            yield event.plain_result(
                "⭐ 格式：运势 星座名\n"
                "例：运势 天蝎\n例：运势 双鱼座"
            )
            return

        zodiac = self._resolve_zodiac(parts[1])
        if not zodiac:
            yield event.plain_result(f"⚠️ 找不到星座「{parts[1]}」")
            return

        today = self._today()
        # 用日期+星座做种子，保证同一天同星座结果一致
        seed = hashlib.md5(f"{today}{zodiac}".encode()).hexdigest()
        rng = random.Random(seed)

        # 生成各维度运势
        dims = {
            "💕 感情": rng.randint(50, 100),
            "💰 财运": rng.randint(40, 100),
            "📚 学业": rng.randint(45, 100),
            "💪 健康": rng.randint(50, 100),
            "🍀 综合": 0,
        }
        dims["🍀 综合"] = sum(list(dims.values())[:-1]) // 4

        lucky_colors = ["红", "橙", "黄", "绿", "蓝", "紫", "粉", "白", "金", "银"]
        lucky_nums = list(range(0, 10))

        lucky_color = rng.choice(lucky_colors)
        lucky_num = rng.choice(lucky_nums)

        info = ZODIAC_DATA[zodiac]
        lines = [
            f"⭐ {zodiac}座今日运势 · {today}",
            f"元素：{info['element']} · 守护星：{info['ruler']}",
            "━" * 20,
        ]

        for dim, score in dims.items():
            bar_len = score // 10
            bar = "█" * bar_len + "░" * (10 - bar_len)
            lines.append(f"{dim}  {bar} {score}%")

        lines.append("━" * 20)
        lines.append(f"🎨 幸运色：{lucky_color}  🔢 幸运数：{lucky_num}")
        lines.append("")
        lines.append("💬 请让你的AI伴侣为你详细解读今日运势")

        yield event.plain_result("\n".join(lines))

    # ╔═══════════════════════════════════════╗
    # ║  三、八字排盘                           ║
    # ╚═══════════════════════════════════════╝

    @filter.command("八字")
    async def bazi(self, event: AstrMessageEvent):
        """
        /八字 YYYY-MM-DD HH  → 排四柱八字
        HH为出生时辰（0-23点）
        """
        if not self._check_perm(event):
            return

        msg = event.message_str.strip()
        parts = msg.split()

        if len(parts) < 3:
            yield event.plain_result(
                "🏮 格式：八字 出生日期 出生时辰\n"
                "例：八字 2000-01-01 14\n"
                "时辰用24小时制（0-23）"
            )
            return

        try:
            birth_date = datetime.strptime(parts[1], "%Y-%m-%d")
            hour = int(parts[2])
            if hour < 0 or hour > 23:
                raise ValueError("小时超出范围")
        except ValueError as e:
            yield event.plain_result(f"⚠️ 格式错误：{e}\n例：八字 2000-01-01 14")
            return

        year = birth_date.year
        month = birth_date.month
        day = birth_date.day

        # 八字的年、月按节气划分（这里用每个“节”的近似日期，前后可能差一天）
        # 立春（约 2 月 4 日）之前出生的，年柱算上一年
        bazi_year = year - 1 if (month, day) < (2, 4) else year

        # 年柱
        year_gan_idx = (bazi_year - 4) % 10
        year_zhi_idx = (bazi_year - 4) % 12
        year_pillar = TIAN_GAN[year_gan_idx] + DI_ZHI[year_zhi_idx]

        # 月柱：按“节”定月支（小寒→丑、立春→寅、惊蛰→卯……大雪→子）
        jie = [(1, 6, 1), (2, 4, 2), (3, 6, 3), (4, 5, 4), (5, 6, 5), (6, 6, 6),
               (7, 7, 7), (8, 8, 8), (9, 8, 9), (10, 8, 10), (11, 7, 11), (12, 7, 0)]
        month_zhi_idx = 0  # 小寒之前是上一年的子月
        for jm, jd, zhi in jie:
            if (month, day) >= (jm, jd):
                month_zhi_idx = zhi
        # 五虎遁：甲己之年丙作首（寅月天干）
        month_from_yin = (month_zhi_idx - 2) % 12
        month_gan_idx = ((year_gan_idx % 5) * 2 + 2 + month_from_yin) % 10
        month_pillar = TIAN_GAN[month_gan_idx] + DI_ZHI[month_zhi_idx]

        # 日柱：1900-01-01 是甲戌日
        ref_date = datetime(1900, 1, 1)
        day_diff = (birth_date - ref_date).days
        day_gan_idx = day_diff % 10
        day_zhi_idx = (day_diff + 10) % 12
        day_pillar = TIAN_GAN[day_gan_idx] + DI_ZHI[day_zhi_idx]

        # 时柱（五鼠遁：甲己还加甲）
        shi_zhi_idx = ((hour + 1) // 2) % 12
        shi_gan_base = (day_gan_idx % 5) * 2
        shi_gan_idx = (shi_gan_base + shi_zhi_idx) % 10
        hour_pillar = TIAN_GAN[shi_gan_idx] + DI_ZHI[shi_zhi_idx]

        # 生肖
        shengxiao = SHENG_XIAO[year_zhi_idx]

        # 五行统计
        wx_count = {}
        for idx in [year_gan_idx, month_gan_idx, day_gan_idx, shi_gan_idx]:
            wx = WU_XING_GAN[idx]
            wx_count[wx] = wx_count.get(wx, 0) + 1
        for idx in [year_zhi_idx, month_zhi_idx, day_zhi_idx, shi_zhi_idx]:
            wx = WU_XING_ZHI[idx]
            wx_count[wx] = wx_count.get(wx, 0) + 1

        # 日主（日干的五行）
        day_master = WU_XING_GAN[day_gan_idx]

        lines = [
            "🏮 八字排盘",
            f"📅 {parts[1]} {hour}时 · 属{shengxiao}",
            "━" * 20,
            "  年柱    月柱    日柱    时柱",
            f"  {year_pillar}    {month_pillar}    {day_pillar}    {hour_pillar}",
            "━" * 20,
            f"🌟 日主：{TIAN_GAN[day_gan_idx]}（{day_master}）",
            "",
            "五行分布：",
        ]

        wx_names = ["木", "火", "土", "金", "水"]
        for wx in wx_names:
            count = wx_count.get(wx, 0)
            bar = "●" * count + "○" * (8 - count)
            status = ""
            if count == 0:
                status = " ⚠️缺"
            elif count >= 4:
                status = " 旺"
            lines.append(f"  {wx} {bar} {count}{status}")

        lines.append("━" * 20)
        lines.append("💬 请让你的AI伴侣为你解读八字命盘")

        yield event.plain_result("\n".join(lines))

    # ╔═══════════════════════════════════════╗
    # ║  四、星座速查                           ║
    # ╚═══════════════════════════════════════╝

    @filter.command("星座")
    async def zodiac_lookup(self, event: AstrMessageEvent):
        """
        /星座 星座名       → 查看星座信息
        /星座 星座A 星座B  → 配对分析
        """
        if not self._check_perm(event):
            return

        msg = event.message_str.strip()
        parts = msg.split()

        if len(parts) < 2:
            yield event.plain_result(
                "♈ 用法：\n"
                "星座 天蝎 → 查看信息\n"
                "星座 天蝎 摩羯 → 配对分析"
            )
            return

        z1 = self._resolve_zodiac(parts[1])
        if not z1:
            yield event.plain_result(f"⚠️ 找不到星座「{parts[1]}」")
            return

        # 配对
        if len(parts) >= 3:
            z2 = self._resolve_zodiac(parts[2])
            if not z2:
                yield event.plain_result(f"⚠️ 找不到星座「{parts[2]}」")
                return

            info1, info2 = ZODIAC_DATA[z1], ZODIAC_DATA[z2]
            # 简单配对评分
            compatible = z2 in info1["love"].split("·")
            compatible2 = z1 in info2["love"].split("·")
            score = 60
            if compatible and compatible2:
                score = 95
            elif compatible or compatible2:
                score = 80
            elif info1["element"] == info2["element"]:
                score = 75

            bar = "💕" * (score // 10)
            lines = [
                f"♈ {z1}座 × {z2}座 配对",
                "━" * 20,
                f"契合度：{score}% {bar}",
                "",
                f"{z1}（{info1['element']}·{info1['ruler']}）",
                f"  特质：{info1['traits']}",
                f"{z2}（{info2['element']}·{info2['ruler']}）",
                f"  特质：{info2['traits']}",
                "━" * 20,
                "💬 请让你的AI伴侣详细分析这对配对",
            ]
            yield event.plain_result("\n".join(lines))
            return

        # 单个星座信息
        info = ZODIAC_DATA[z1]
        lines = [
            f"♈ {z1}座",
            "━" * 20,
            f"📅 日期：{info['date']}",
            f"🌍 元素：{info['element']}",
            f"⭐ 守护星：{info['ruler']}",
            f"💎 特质：{info['traits']}",
            f"💕 最佳配对：{info['love']}",
            "━" * 20,
            "💬 请让你的AI伴侣为你深度解析",
        ]
        yield event.plain_result("\n".join(lines))

    # ╔═══════════════════════════════════════╗
    # ║  五、周公解梦                           ║
    # ╚═══════════════════════════════════════╝

    @filter.command("解梦")
    async def dream(self, event: AstrMessageEvent):
        """
        /解梦 关键词  → 查询梦境含义
        /解梦 列表    → 查看支持的关键词
        """
        if not self._check_perm(event):
            return

        msg = event.message_str.strip()
        parts = msg.split(maxsplit=1)

        if len(parts) < 2:
            yield event.plain_result(
                "🌙 格式：解梦 关键词\n"
                "例：解梦 蛇\n例：解梦 飞\n\n"
                "发「解梦 列表」查看支持的关键词"
            )
            return

        keyword = parts[1].strip()

        if keyword == "列表":
            keys = list(DREAM_DICT.keys())
            lines = [
                "🌙 周公解梦 · 支持的关键词",
                "━" * 20,
            ]
            # 每行8个
            for i in range(0, len(keys), 8):
                lines.append("  ".join(keys[i:i+8]))
            lines.append("━" * 20)
            lines.append(f"共 {len(keys)} 个关键词")
            yield event.plain_result("\n".join(lines))
            return

        # 精确匹配
        if keyword in DREAM_DICT:
            lines = [
                f"🌙 解梦 ·「{keyword}」",
                "━" * 20,
                DREAM_DICT[keyword],
                "━" * 20,
                "💬 请让你的AI伴侣结合你的梦境细节做深度解读",
            ]
            yield event.plain_result("\n".join(lines))
            return

        # 模糊匹配
        matches = [k for k in DREAM_DICT if keyword in k or k in keyword]
        if matches:
            lines = [f"🌙 未找到「{keyword}」，你可能在找："]
            for m in matches[:5]:
                lines.append(f"  · {m}：{DREAM_DICT[m][:20]}...")
            yield event.plain_result("\n".join(lines))
        else:
            yield event.plain_result(
                f"🌙 暂无「{keyword}」的解梦词条\n"
                "💬 你可以直接描述梦境，让AI伴侣为你解读"
            )

    # ╔═══════════════════════════════════════╗
    # ║  六、紫微斗数（简化版）                  ║
    # ╚═══════════════════════════════════════╝

    @filter.command("紫微")
    async def ziwei(self, event: AstrMessageEvent):
        """
        /紫微 YYYY-MM-DD HH [男/女]  → 简化紫微排盘
        """
        if not self._check_perm(event):
            return

        msg = event.message_str.strip()
        parts = msg.split()

        if len(parts) < 3:
            yield event.plain_result(
                "💜 格式：紫微 出生日期 时辰 [性别]\n"
                "例：紫微 2000-01-01 14 女\n"
                "时辰0-23，性别可选"
            )
            return

        try:
            birth_date = datetime.strptime(parts[1], "%Y-%m-%d")
            hour = int(parts[2])
            if hour < 0 or hour > 23:
                raise ValueError("时辰超出范围")
        except ValueError as e:
            yield event.plain_result(f"⚠️ 格式错误：{e}")
            return

        gender = parts[3] if len(parts) > 3 else "未知"

        # 简化版紫微：用出生数据生成确定性结果
        seed = f"{parts[1]}{hour}{gender}"
        rng = random.Random(hashlib.md5(seed.encode()).hexdigest())

        # 十二宫
        palaces = [
            "命宫", "兄弟宫", "夫妻宫", "子女宫", "财帛宫", "疾厄宫",
            "迁移宫", "交友宫", "事业宫", "田宅宫", "福德宫", "父母宫",
        ]

        # 主星（简化版取主要几颗）
        main_stars = [
            "紫微", "天机", "太阳", "武曲", "天同", "廉贞",
            "天府", "太阴", "贪狼", "巨门", "天相", "天梁",
            "七杀", "破军",
        ]

        # 辅星
        aux_stars = ["文昌", "文曲", "左辅", "右弼", "天魁", "天钺"]

        # 煞星
        sha_stars = ["擎羊", "陀罗", "火星", "铃星", "地空", "地劫"]

        # 命宫位置（简化的“寅起正月、逆数时辰”口诀），十二宫从命宫开始排
        shi_zhi_idx = ((hour + 1) // 2) % 12
        ming_zhi = DI_ZHI[(2 + birth_date.month - 1 - shi_zhi_idx) % 12]

        star_assignment = {}
        shuffled_stars = main_stars.copy()
        rng.shuffle(shuffled_stars)
        for i, star in enumerate(shuffled_stars):
            palace = palaces[i % 12]
            star_assignment.setdefault(palace, []).append(star)

        # 加辅星和煞星
        for star in aux_stars:
            p = palaces[rng.randint(0, 11)]
            if p not in star_assignment:
                star_assignment[p] = []
            star_assignment[p].append(f"+{star}")

        for star in sha_stars[:2]:  # 只放2颗煞星
            p = palaces[rng.randint(0, 11)]
            if p not in star_assignment:
                star_assignment[p] = []
            star_assignment[p].append(f"-{star}")

        ming_stars = star_assignment.get("命宫", ["(空宫)"])

        lines = [
            "💜 紫微斗数 · 简化排盘",
            f"📅 {parts[1]} {hour}时 · {gender}",
            "━" * 20,
            f"🌟 命宫：{ming_zhi}宫",
            f"   主星：{'、'.join(ming_stars)}",
            "",
        ]

        # 显示重要宫位
        important = ["命宫", "夫妻宫", "财帛宫", "事业宫", "福德宫"]
        for p in important:
            stars = star_assignment.get(p, ["(空宫)"])
            prefix = "🌟" if p == "命宫" else "  "
            if p != "命宫":
                lines.append(f"{prefix} {p}：{'、'.join(stars)}")

        lines.append("━" * 20)
        lines.append("💬 请让你的AI伴侣为你详细解读命盘")

        yield event.plain_result("\n".join(lines))

    # ═══════════════════════════════════════
    #  工具
    # ═══════════════════════════════════════

    def _resolve_zodiac(self, name: str) -> str | None:
        """解析星座名，支持别名"""
        if name in ZODIAC_DATA:
            return name
        if name in ZODIAC_ALIASES:
            return ZODIAC_ALIASES[name]
        return None
