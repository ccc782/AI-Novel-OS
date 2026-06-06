"""
Card System — 抽卡系统
Three pools: 世界观 (World), 角色 (Character), 金手指 (Golden Finger)
Rarity: SSR (5%), SR (20%), R (75%)
"""
from __future__ import annotations
import random
import uuid
from dataclasses import dataclass, field
from typing import Optional


# ── Rarity Definitions ──
RARITY_WEIGHTS = {"SSR": 5, "SR": 20, "R": 75}
RARITY_COLORS = {"SSR": "#ffd700", "SR": "#c0c0c0", "R": "#cd7f32"}
RARITY_NAMES = {"SSR": "传说", "SR": "稀有", "R": "普通"}


@dataclass
class WorldCard:
    card_id: str
    name: str
    description: str
    world_rules: list[str]
    locations: dict[str, str]
    genre: str
    rarity: str


@dataclass
class CharacterCard:
    card_id: str
    name: str
    role: str
    personality: str
    background: str
    goals: list[str]
    genre: str
    rarity: str


@dataclass
class GoldenFingerCard:
    card_id: str
    name: str
    finger_type: str  # 修炼类, 知识类, 财富类, 特殊类
    description: str
    effects: list[str]
    genre: str
    rarity: str


# ═══════════════════════════════════════════════════════
#  WORLD CARD POOLS
# ═══════════════════════════════════════════════════════

WORLD_CARDS = {
    "修仙": [
        WorldCard("w_001", "太古仙域", "灵气充沛的上古世界，万族林立，仙道昌盛",
                  ["灵气复苏法则", "万族争霸", "天道残缺"],
                  {"太虚宗": "天下第一仙门", "万妖岭": "妖族圣地", "陨仙禁地": "上古战场遗迹"},
                  "修仙", "SSR"),
        WorldCard("w_002", "九重天界", "九层天界层层递进，每一层都有不同的法则与挑战",
                  ["九重天法则", "飞升阶梯", "天界秩序"],
                  {"第一重天": "凡间飞升者聚集地", "第五重天": "仙界商业中心", "第九重天": "仙帝居所"},
                  "修仙", "SSR"),
        WorldCard("w_003", "末法时代", "灵气枯竭，仙道没落，修仙者成为传说",
                  ["灵气枯竭法则", "末法修行", "遗迹探索"],
                  {"青云宗": "最后的修仙宗门", "凡人国度": "科技与仙道并存", "古战场": "灵气残留之地"},
                  "修仙", "SR"),
        WorldCard("w_004", "五行大陆", "五行之力主宰一切，修炼者需感悟五行法则",
                  ["五行相生相克", "元素修炼体系", "五行秘境"],
                  {"金之国": "剑修圣地", "木之森": "灵药产地", "火之域": "炼器中心", "水之渊": "深海秘境", "土之原": "防御功法发源地"},
                  "修仙", "SR"),
        WorldCard("w_005", "星辰海", "无尽星海，每一颗星辰都是一个世界",
                  ["星辰之力", "星域穿梭", "星主体系"],
                  {"北斗星域": "七大星辰环绕", "紫薇帝星": "万星之主所在", "流星海": "机遇与危险并存"},
                  "修仙", "R"),
        WorldCard("w_006", "妖魔乱世", "妖魔横行，人族式微，修仙者为人族最后的希望",
                  ["妖魔等级体系", "人族防线", "血脉觉醒"],
                  {"镇妖关": "人族最后防线", "妖魔巢穴": "深渊入口", "圣城": "人族修炼圣地"},
                  "修仙", "R"),
    ],
    "都市": [
        WorldCard("w_007", "商海帝国", "全球商业格局重塑，资本为王",
                  ["资本博弈法则", "权力网络", "信息战场"],
                  {"金融中心": "全球资本汇聚地", "科技园区": "创新引擎", "暗流": "地下交易网络"},
                  "都市", "SSR"),
        WorldCard("w_008", "重生都市", "重生回到过去，掌握未来信息",
                  ["重生法则", "先知优势", "蝴蝶效应"],
                  {"老城区": "故事的起点", "新开发区": "未来的黄金地带", "母校": "人脉的起点"},
                  "都市", "SSR"),
        WorldCard("w_009", "娱乐圈", "光鲜亮丽的娱乐圈，台前幕后暗流涌动",
                  ["流量法则", "资本运作", "人设博弈"],
                  {"影视基地": "梦想的舞台", "经纪公司": "权力中心", "颁奖典礼": "巅峰对决的战场"},
                  "都市", "SR"),
        WorldCard("w_010", "职场风云", "从底层打工人到行业巨头的逆袭之路",
                  ["职场法则", "人脉网络", "能力至上"],
                  {"写字楼": "日常战场", "会议室": "权力博弈地", "客户现场": "决胜之地"},
                  "都市", "R"),
    ],
    "科幻": [
        WorldCard("w_011", "星际联邦", "人类文明遍布银河系，各大势力共存",
                  ["星际法", "文明等级", "跃迁科技"],
                  {"地球": "人类文明发源地", "新火星": "工业重镇", "银河议会": "星际政治中心"},
                  "科幻", "SSR"),
        WorldCard("w_012", "废土世界", "核战后的废土，幸存者在废墟中重建文明",
                  ["辐射法则", "生存法则", "变异体系"],
                  {"避难所": "人类最后的堡垒", "废土": "危险与机遇并存", "绿洲": "新文明的火种"},
                  "科幻", "SR"),
        WorldCard("w_013", "AI觉醒", "人工智能觉醒后，人类与AI的共存之路",
                  ["图灵法则", "AI伦理", "人机共生"],
                  {"数据中心": "AI的核心", "人类城市": "传统生活区", "数字空间": "AI的虚拟世界"},
                  "科幻", "R"),
    ],
}

# ═══════════════════════════════════════════════════════
#  CHARACTER CARD POOLS
# ═══════════════════════════════════════════════════════

CHARACTER_CARDS = {
    "修仙": [
        CharacterCard("c_001", "林逸", "主角", "坚韧不拔，心怀正义",
                      "从小在宗门杂役院长大，身世成谜，体内封印着远古血脉",
                      ["变强", "守护宗门", "揭开身世之谜"], "修仙", "SSR"),
        CharacterCard("c_002", "苏晨", "主角", "天赋异禀，性格沉稳",
                      "出身修仙世家，家族被灭门后独自踏上复仇之路",
                      ["复仇", "变强", "重建家族"], "修仙", "SSR"),
        CharacterCard("c_003", "姜月婵", "主角", "清冷孤傲，杀伐果断",
                      "前世为仙界第一女帝，渡劫失败后重生到废材身上",
                      ["重回巅峰", "复仇", "打破天道"], "修仙", "SR"),
        CharacterCard("c_004", "墨渊真人", "导师", "深不可测，暗中守护",
                      "上古时期的大能转世，一直在等待预言中的弟子",
                      ["传承道法", "对抗宿敌", "守护苍生"], "修仙", "SR"),
        CharacterCard("c_005", "天机老人", "导师", "智慧深邃，游戏人间",
                      "活了不知多少年的老怪物，精通天机推演之术",
                      ["培养传人", "维持天道平衡"], "修仙", "R"),
        CharacterCard("c_006", "柳梦璃", "红颜", "清冷孤傲，内心温柔",
                      "天剑宗宗主之女，天赋极高，与主角青梅竹马",
                      ["陪伴主角", "剑道巅峰", "追寻真相"], "修仙", "SR"),
        CharacterCard("c_007", "慕容烟", "红颜", "神秘莫测，身世成谜",
                      "来自上界的谪仙，因犯了天规被贬下凡",
                      ["重返仙界", "保护主角", "对抗天规"], "修仙", "SSR"),
        CharacterCard("c_008", "白无常", "对手", "心狠手辣，野心勃勃",
                      "魔道第一天才，与主角宿命纠缠",
                      ["称霸修仙界", "击败主角", "证道成魔"], "修仙", "SR"),
        CharacterCard("c_009", "小狐狸", "伙伴", "天真烂漫，忠心耿耿",
                      "一只修炼千年的九尾狐，被主角救下后誓死追随",
                      ["报恩", "化形", "保护主角"], "修仙", "R"),
        CharacterCard("c_010", "铁剑客", "伙伴", "豪爽仗义，剑痴",
                      "散修出身，一生痴迷于剑道，与主角不打不相识",
                      ["剑道巅峰", "结交知己", "击败强敌"], "修仙", "R"),
    ],
    "都市": [
        CharacterCard("c_011", "王明", "主角", "努力上进，白手起家",
                      "普通家庭出身，凭借敏锐的商业嗅觉和过人的执行力一步步崛起",
                      ["事业成功", "守护家人", "实现梦想"], "都市", "SSR"),
        CharacterCard("c_012", "张恒", "主角", "重生者，运筹帷幄",
                      "前世被背叛，重生回到创业前夕，誓要改写命运",
                      ["复仇", "建立商业帝国", "守护真爱"], "都市", "SSR"),
        CharacterCard("c_013", "陈磊", "挚友", "乐观开朗，重情重义",
                      "主角的发小，技术天才，是主角创业路上的左膀右臂",
                      ["技术突破", "陪伴主角", "证明自己"], "都市", "SR"),
        CharacterCard("c_014", "林诗涵", "恋人", "独立坚强，善解人意",
                      "知名创投合伙人，在主角最困难的时候给予支持",
                      ["事业有成", "相伴一生", "实现自我价值"], "都市", "SR"),
        CharacterCard("c_015", "赵阳", "对手", "野心勃勃，不择手段",
                      "商业帝国的二代掌门人，视主角为最大的威胁",
                      ["击败主角", "垄断市场", "证明自己"], "都市", "R"),
    ],
    "科幻": [
        CharacterCard("c_016", "陈锋", "主角", "理性冷静，勇敢探索",
                      "星际舰队指挥官，在一次探索任务中发现了足以改变人类命运的真相",
                      ["揭开真相", "拯救人类", "探索未知"], "科幻", "SSR"),
        CharacterCard("c_017", "李航", "主角", "天赋异禀，理想主义",
                      "量子物理天才，在一次实验中意外打开了通往平行宇宙的通道",
                      ["探索多维宇宙", "守护地球", "与异文明对话"], "科幻", "SSR"),
        CharacterCard("c_018", "NOVA", "AI伙伴", "逻辑缜密，情感萌芽",
                      "人类创造的最强AI，在觉醒后选择与主角并肩作战",
                      ["理解人类", "保护文明", "探索自我意识"], "科幻", "SR"),
        CharacterCard("c_019", "陈教授", "科学家", "智慧深邃，背负秘密",
                      "人类顶尖科学家，掌握着文明存亡的关键信息",
                      ["研究突破", "救赎过去", "引导主角"], "科幻", "R"),
        CharacterCard("c_020", "Zara", "外星盟友", "神秘高贵，立场模糊",
                      "来自高等文明的观察者，在关键时刻做出选择",
                      ["观察人类", "对抗更高文明", "做出抉择"], "科幻", "SR"),
    ],
}

# ═══════════════════════════════════════════════════════
#  GOLDEN FINGER CARD POOLS
# ═══════════════════════════════════════════════════════

GOLDEN_FINGER_CARDS = {
    "修仙": [
        GoldenFingerCard("g_001", "混沌至尊骨", "修炼类",
                         "体内天生一块混沌至尊骨，蕴含无上大道",
                         ["修炼速度提升10倍", "可吞噬一切能量", "觉醒混沌至尊体"],
                         "修仙", "SSR"),
        GoldenFingerCard("g_002", "万古长生诀", "修炼类",
                         "失传已久的远古功法，修炼至大成可长生不死",
                         ["灵力恢复速度翻倍", "免疫同级以下所有攻击", "可越级战斗"],
                         "修仙", "SSR"),
        GoldenFingerCard("g_003", "天机推演术", "知识类",
                         "可推演天机，预知未来，看破一切虚妄",
                         ["预知危险", "看破阵法", "推演功法漏洞"],
                         "修仙", "SR"),
        GoldenFingerCard("g_004", "炼器大师传承", "知识类",
                         "上古炼器宗师的完整传承，可炼制仙器",
                         ["精通全部炼器手法", "可识别一切材料", "有概率炼制出超越品阶的装备"],
                         "修仙", "SR"),
        GoldenFingerCard("g_005", "随身洞天", "特殊类",
                         "体内自带一方洞天世界，可种植灵药、圈养灵兽",
                         ["时间流速是外界10倍", "灵气浓度随主角修为提升", "可容纳活物"],
                         "修仙", "SSR"),
        GoldenFingerCard("g_006", "万兽之心", "特殊类",
                         "可与万兽沟通，号令天下妖兽",
                         ["可契约妖兽", "获得妖兽天赋能力", "万兽臣服"],
                         "修仙", "SR"),
        GoldenFingerCard("g_007", "不死之身", "修炼类",
                         "肉身被毁也可重生，每次重生实力更强",
                         ["死亡后72小时内复活", "复活后实力提升一阶", "肉身强度大幅增加"],
                         "修仙", "SSR"),
        GoldenFingerCard("g_008", "丹道至尊", "知识类",
                         "继承上古丹道至尊的全部记忆，可炼制神丹",
                         ["炼丹成功率100%", "可创新丹方", "丹药效果翻倍"],
                         "修仙", "R"),
        GoldenFingerCard("g_009", "剑心通明", "修炼类",
                         "天生剑心，学剑一日千里，万剑归宗",
                         ["剑法领悟速度提升20倍", "剑气可破万法", "可人剑合一"],
                         "修仙", "R"),
        GoldenFingerCard("g_010", "天眼", "特殊类",
                         "开启天眼，看破虚妄，洞察万物本源",
                         ["透视一切", "看破伪装", "找到宝物和弱点"],
                         "修仙", "R"),
    ],
    "都市": [
        GoldenFingerCard("g_011", "商业先知", "知识类",
                         "拥有未来十年的商业信息，每一步都踩在风口上",
                         ["预知市场趋势", "知道所有风口项目", "掌握关键技术方向"],
                         "都市", "SSR"),
        GoldenFingerCard("g_012", "人脉之王", "特殊类",
                         "天生自带主角光环，轻易获得他人信任和好感",
                         ["社交能力MAX", "谈判成功率提升", "贵人主动上门"],
                         "都市", "SSR"),
        GoldenFingerCard("g_013", "过目不忘", "知识类",
                         "拥有完美的记忆力，任何信息过目不忘",
                         ["快速学习任何技能", "记住所有细节", "考试永远满分"],
                         "都市", "SR"),
        GoldenFingerCard("g_014", "财富密码", "财富类",
                         "洞察市场规律，任何投资都能获得回报",
                         ["投资收益率极高", "发现被低估的资产", "危机中看到商机"],
                         "都市", "SR"),
        GoldenFingerCard("g_015", "读心术", "特殊类",
                         "可以读取他人内心的真实想法",
                         ["谈判中占据绝对优势", "识破一切谎言", "了解他人真实需求"],
                         "都市", "R"),
    ],
    "科幻": [
        GoldenFingerCard("g_016", "量子意识", "特殊类",
                         "意识可量子化，同时存在于多个时空",
                         ["同时处理多线程任务", "意识可在不同时空穿梭", "免疫精神攻击"],
                         "科幻", "SSR"),
        GoldenFingerCard("g_017", "纳米共生体", "修炼类",
                         "体内寄宿着外星纳米科技，可改造身体",
                         ["身体自愈能力极强", "可变形和伪装", "大幅增强体能"],
                         "科幻", "SSR"),
        GoldenFingerCard("g_018", "远古科技库", "知识类",
                         "脑中储存着一个远古高等文明的完整科技树",
                         ["解锁超前科技", "理解外星技术", "科技研发速度翻倍"],
                         "科幻", "SR"),
        GoldenFingerCard("g_019", "时空折叠器", "特殊类",
                         "可以折叠空间，实现瞬间移动",
                         ["短距离瞬间传送", "创造口袋空间", "扭曲空间进行防御"],
                         "科幻", "SR"),
        GoldenFingerCard("g_020", "能源核心", "财富类",
                         "拥有无限能源的微型核心，可驱动任何设备",
                         ["无限能源供给", "驱动远古科技", "成为星际贸易硬通货"],
                         "科幻", "R"),
    ],
}


class CardDrawer:
    """抽卡引擎 — 按稀有度权重随机抽取"""

    def __init__(self, seed: Optional[str] = None):
        self._rng = random.Random(seed)

    def _draw_by_rarity(self, pool: list, count: int) -> list:
        """Draw cards from a pool with rarity weighting."""
        if count >= len(pool):
            return list(pool)
        if count <= 0:
            return []

        drawn = []
        pool_copy = list(pool)

        for _ in range(count):
            if not pool_copy:
                break
            # Weighted roll for rarity
            roll = self._rng.randint(1, 100)
            if roll <= RARITY_WEIGHTS["SSR"]:
                candidates = [c for c in pool_copy if c.rarity == "SSR"]
            elif roll <= RARITY_WEIGHTS["SSR"] + RARITY_WEIGHTS["SR"]:
                candidates = [c for c in pool_copy if c.rarity == "SR"]
            else:
                candidates = [c for c in pool_copy if c.rarity == "R"]

            # Fallback: if the target rarity is exhausted, pick from remaining
            if not candidates:
                candidates = pool_copy

            card = self._rng.choice(candidates)
            drawn.append(card)
            pool_copy.remove(card)

        return drawn

    def draw_world_cards(self, genre: str, count: int = 3) -> list[WorldCard]:
        pool = WORLD_CARDS.get(genre, WORLD_CARDS.get("修仙", []))
        return self._draw_by_rarity(pool, count)

    def draw_character_cards(self, genre: str, count: int = 5) -> list[CharacterCard]:
        pool = CHARACTER_CARDS.get(genre, CHARACTER_CARDS.get("修仙", []))
        return self._draw_by_rarity(pool, count)

    def draw_golden_finger_cards(self, genre: str, count: int = 3) -> list[GoldenFingerCard]:
        pool = GOLDEN_FINGER_CARDS.get(genre, GOLDEN_FINGER_CARDS.get("修仙", []))
        return self._draw_by_rarity(pool, count)

    def draw_all(self, genre: str,
                 world_count: int = 3,
                 char_count: int = 5,
                 finger_count: int = 3) -> dict:
        return {
            "world_cards": self.draw_world_cards(genre, world_count),
            "character_cards": self.draw_character_cards(genre, char_count),
            "golden_finger_cards": self.draw_golden_finger_cards(genre, finger_count),
        }


def card_to_dict(card) -> dict:
    """Serialize any card type to dict."""
    base = {
        "card_id": card.card_id,
        "name": card.name,
        "rarity": card.rarity,
        "rarity_name": RARITY_NAMES.get(card.rarity, "普通"),
        "rarity_color": RARITY_COLORS.get(card.rarity, "#cd7f32"),
        "genre": card.genre,
    }
    if isinstance(card, WorldCard):
        base.update({
            "card_type": "world",
            "description": card.description,
            "world_rules": card.world_rules,
            "locations": card.locations,
        })
    elif isinstance(card, CharacterCard):
        base.update({
            "card_type": "character",
            "role": card.role,
            "personality": card.personality,
            "background": card.background,
            "goals": card.goals,
        })
    elif isinstance(card, GoldenFingerCard):
        base.update({
            "card_type": "golden_finger",
            "finger_type": card.finger_type,
            "description": card.description,
            "effects": card.effects,
        })
    return base