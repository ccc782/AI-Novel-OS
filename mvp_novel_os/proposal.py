from __future__ import annotations
import random
import hashlib
from dataclasses import dataclass, field
from narrative_lib import GENRE_TEMPLATES, DEFAULT_GENRE
from card_system import CardDrawer, WorldCard, CharacterCard, GoldenFingerCard, card_to_dict


@dataclass
class ProjectProposal:
    title: str
    blurb: str
    selling_points: list[str]
    world_setting: str
    protagonist: dict       # {name, personality, background, motivation}
    golden_finger: str
    target_audience: str
    core_pleasures: list[str]
    genre: str
    estimated_chapters: int = 30
    # Card data (Phase 3)
    world_card: dict | None = None     # serialized WorldCard
    character_card: dict | None = None # serialized CharacterCard
    golden_finger_card: dict | None = None  # serialized GoldenFingerCard


PROPOSAL_TEMPLATES = {
    "修仙": {
        "title_prefixes": [
            "逆天", "仙道", "苍穹", "星辰", "万古",
            "不朽", "轮回", "混沌", "九天", "无极",
        ],
        "title_suffixes": [
            "纪", "录", "传", "记", "行",
            "传说", "风云", "之路", "之巅",
        ],
        "blurb_parts": {
            "openings": [
                "在这片广阔无垠的修仙大陆上，强者为尊，弱肉强食。",
                "自古修仙之路，逆天而行。每一步，都是与命运的较量。",
                "天地不仁，以万物为刍狗。但总有人，敢于向天争命。",
            ],
            "mid": [
                "一个{protagonist_trait}的少年，从{origin}开始，踏上了一条充满荆棘与机缘的修仙之路。",
                "一个{protagonist_trait}的凡人，因{incident}而踏入修仙界，从此改变了自己的命运。",
            ],
            "endings": [
                "面对{challenge}，他将如何抉择？这不仅是一场力量的修行，更是一段{theme}的旅程。",
                "在这个光怪陆离的世界里，他将经历{experiences}，最终{ending_hint}。",
            ],
        },
        "selling_points": [
            "宏大修仙世界观，从凡人到飞升的完整修炼体系",
            "立体角色群像，每个角色都有自己的故事和动机",
            "高潮迭起的剧情节奏，每章都有爽点和悬念",
            "深入人心的修炼哲学，超越单纯的武力升级",
        ],
        "world_setting": (
            "以灵气为根基的修仙世界，分为凡间、修仙界、三重天地。"
            "修炼体系从练气、筑基、金丹、元婴到化神，每一境界都代表对天道的更深理解。"
            "各大宗门割据一方，秘境遗迹遍布大陆，上古传承等待有缘之人。"
        ),
        "protagonist_traits": [
            "身世成谜", "天赋异禀", "意志坚定", "机缘深厚",
            "来历不凡", "血脉特殊", "悟性超群", "遭遇奇遇",
        ],
        "origins": ["杂役弟子", "落魄世家子弟", "山村少年", "凡人城镇孤儿"],
        "incidents": ["奇遇", "梦回前世", "天降异象", "神秘老人指点"],
        "challenges": ["宗门争霸、正邪对决、天道浩劫", "各方觊觎、阴谋暗涌、宿命对决"],
        "experiences": ["生死考验", "爱恨情仇", "正邪抉择", "因果纠缠"],
        "themes": ["坚持与信念", "守护与牺牲", "命运与抗争"],
        "ending_hints": ["成为万古第一仙", "开创属于自己的纪元", "打破天道循环救苍生"],
        "motivations": [
            "为揭开自己的身世之谜，踏上修仙之路",
            "为守护至亲至爱之人，不惜与天地争锋",
            "为追寻大道的真谛，探索修仙世界的终极奥秘",
            "为复仇而崛起，却发现命运远比想象的复杂",
        ],
        "golden_fingers": [
            "远古大能的传承记忆，在关键时刻觉醒，提供功法和感悟",
            "一枚神秘玉佩，拥有逆转时空的力量，可回溯关键节点",
            "体内觉醒的神秘血脉，每次突破都能获得特殊能力",
            "与生俱来的混沌灵根，能吞噬一切能量化为己用",
            "获得上古神器认主，拥有毁天灭地的威能",
        ],
        "target_audience": "喜欢传统修仙、玄幻小说，追求热血成长与逆天改命的读者",
        "core_pleasures": [
            "突破爽感——每一境界的提升都带来质变",
            "逆袭爽感——不被看好到万众瞩目",
            "寻宝爽感——秘境探险、天材地宝层出不穷",
            "打脸爽感——质疑被实力粉碎",
            "感悟爽感——对天道的理解带来境界升华",
        ],
    },
    "都市": {
        "title_prefixes": [
            "都市", "商海", "巅峰", "传奇", "荣耀",
            "崛起", "风云", "帝国", "豪门", "王者",
        ],
        "title_suffixes": [
            "传奇", "风云", "之路", "帝国", "崛起",
            "逆袭", "之战", "之王", "之巅",
        ],
        "blurb_parts": {
            "openings": [
                "在这座繁华的都市里，每个人都在为自己的梦想而奋斗。",
                "商场如战场，每一步都是智慧与勇气的较量。",
                "城市霓虹闪烁，但真正的战场不在街头，而在写字楼的顶层。",
            ],
            "mid": [
                "一个{protagonist_trait}的年轻人，从{origin}开始，一步步在都市中站稳脚跟，书写自己的传奇。",
                "一个{protagonist_trait}的普通人，因{incident}而改变了人生的轨迹，踏上了充满挑战的征程。",
            ],
            "endings": [
                "面对{challenge}，他将如何抉择？这不仅是一场商业的角逐，更是一段{theme}的旅程。",
                "在这个机遇与危机并存的世界里，他将经历{experiences}，最终{ending_hint}。",
            ],
        },
        "selling_points": [
            "真实细腻的都市商业场景，商战策略环环相扣",
            "快速升级的成长节奏，事业爱情双线并进",
            "扣人心弦的商战对决，智慧与勇气的较量",
            "代入感极强的逆袭故事，满足读者对成功的向往",
        ],
        "world_setting": (
            "现代都市背景下，商业与资本的世界。"
            "从基层到顶层，每一个位置都是博弈的战场。"
            "这里没有绝对的善恶，只有利益的权衡和智慧的交锋。"
        ),
        "protagonist_traits": [
            "头脑灵活", "意志坚强", "眼光独到", "胆识过人",
            "善于交际", "懂得隐忍", "敢于冒险", "诚信为本",
        ],
        "origins": ["职场新人", "创业青年", "底层销售", "普通白领"],
        "incidents": ["一个意外的机会", "一次关键的相遇", "一个大胆的决定", "一场突如其来的危机"],
        "challenges": ["商业竞争、资本博弈、人情冷暖", "行业巨头的打压、合作伙伴的背叛"],
        "experiences": ["商海沉浮", "人情冷暖", "利益抉择", "事业起伏"],
        "themes": ["梦想与坚持", "诚信与智慧", "成长与责任"],
        "ending_hints": ["登上商业之巅", "建立自己的商业帝国", "实现人生价值"],
        "motivations": [
            "为改变自己和家人的命运，在商海中奋力搏杀",
            "为证明自己的能力，从基层一步步登上顶峰",
            "为实现商业理想，在竞争激烈的市场中闯出自己的一片天",
        ],
        "golden_fingers": [
            "超前的商业眼光，能准确判断市场趋势和风口",
            "过人的谈判天赋，能在任何场合掌控局面",
            "强大的学习能力，能快速掌握任何领域的知识",
            "敏锐的直觉，在关键时刻总能做出正确选择",
        ],
        "target_audience": "喜欢都市、商战、逆袭题材，追求事业发展与人生成功的读者",
        "core_pleasures": [
            "逆袭爽感——从底层到巅峰的蜕变",
            "商战爽感——运筹帷幄决胜千里",
            "成长爽感——能力与格局的不断提升",
            "情感爽感——真挚友情与甜蜜爱情",
        ],
    },
    "科幻": {
        "title_prefixes": [
            "星际", "银河", "深空", "宇宙", "未来",
            "星海", "星辰", "超新星", "黑洞", "量子",
        ],
        "title_suffixes": [
            "纪元", "之战", "传说", "征途", "危机",
            "崛起", "之巅", "之门", "之眼",
        ],
        "blurb_parts": {
            "openings": [
                "在浩瀚无垠的宇宙中，人类从来不是唯一的存在。",
                "当第一缕来自深空的神秘信号被捕获，人类的命运就此改变。",
                "科技的发展让人类踏上了星辰大海，但宇宙的真相远比想象中更加惊人。",
            ],
            "mid": [
                "一个{protagonist_trait}的探索者，从{origin}开始，踏上了一段{incident}的旅程。",
                "一个{protagonist_trait}的科学家，因{incident}而发现了足以改变人类文明的秘密。",
            ],
            "endings": [
                "面对{challenge}，他将如何抉择？这不仅是一场文明的考验，更是一段{theme}的旅程。",
                "在星辰大海的征途上，他将经历{experiences}，最终{ending_hint}。",
            ],
        },
        "selling_points": [
            "宏大硬核的科幻世界观，基于科学想象的宇宙设定",
            "惊心动魄的星际冒险，探索未知文明的刺激体验",
            "深思熟虑的科技伦理，对人工智能和文明进化的深度探讨",
            "跌宕起伏的剧情推进，每章都充满悬念与转折",
        ],
        "world_setting": (
            "近未来的银河系，人类文明已经踏入星际时代。"
            "曲速引擎、量子通讯、人工智能等科技深刻改变着社会。"
            "在探索深空的过程中，人类发现了外星文明的存在，"
            "也揭开了一个关乎整个宇宙命运的惊天秘密。"
        ),
        "protagonist_traits": [
            "理性冷静", "勇于探索", "智慧过人", "意志坚定",
            "好奇心强", "富有正义感", "善于创新", "敢于质疑",
        ],
        "origins": ["太空站研究员", "星际飞船船长", "AI工程师", "宇宙探险家"],
        "incidents": ["寻找外星文明", "调查神秘信号", "探索未知维度", "拯救人类危机"],
        "challenges": ["文明存亡、宇宙法则、未知威胁", "技术失控、外星入侵、维度灾难"],
        "experiences": ["星际探索", "文明碰撞", "科技危机", "宇宙冒险"],
        "themes": ["探索与发现", "文明与进化", "科技与人性"],
        "ending_hints": ["带领人类走向星辰大海", "揭开宇宙的终极奥秘", "开创文明的新纪元"],
        "motivations": [
            "为揭开宇宙的真相，带领团队深入未知星域",
            "为拯救人类文明于危难，不惜牺牲一切",
            "为探索科技与文明的边界，踏上星际之旅",
        ],
        "golden_fingers": [
            "量子纠缠的超感能力，能与宇宙中的未知文明沟通",
            "基因优化后的超强大脑，运算能力堪比量子计算机",
            "与上古AI核心融合，获得远超时代的科技知识",
            "掌握曲速引擎的核心技术，可以在星际间自由航行",
        ],
        "target_audience": "喜欢科幻、星际冒险题材，追求宏大世界观与科技想象的读者",
        "core_pleasures": [
            "探索爽感——发现未知文明与科技奇迹",
            "战斗爽感——星际战舰的对决与科技的较量",
            "解谜爽感——层层揭开宇宙奥秘",
            "进化爽感——人类文明的升级与蜕变",
        ],
    },
}


class ProposalGenerator:
    """Generates a full project proposal from a creative seed.
    
    Uses CardDrawer for randomized world / protagonist / golden finger generation.
    """

    def __init__(self):
        self._rng = random.Random()

    # ── Public API ──

    def generate(self, seed: str, genre: str = "") -> ProjectProposal:
        """Generate a complete proposal: draw cards + build from them."""
        if not genre:
            genre = self._detect_genre(seed)
        genre = genre if genre in PROPOSAL_TEMPLATES else DEFAULT_GENRE

        # Draw cards
        drawer = CardDrawer(seed)
        wc = drawer.draw_world_cards(genre, 1)[0]
        cc = drawer.draw_character_cards(genre, 1)[0]
        gc = drawer.draw_golden_finger_cards(genre, 1)[0]

        return self.generate_from_cards(seed, genre, wc, cc, gc)

    def generate_from_cards(self, seed: str, genre: str,
                            wc: WorldCard, cc: CharacterCard,
                            gc: GoldenFingerCard) -> ProjectProposal:
        """Build a proposal from specific cards."""
        tmpl = PROPOSAL_TEMPLATES.get(genre, PROPOSAL_TEMPLATES[DEFAULT_GENRE])

        self._rng.seed(hashlib.md5(
            f"proposal_{seed}_{wc.card_id}_{cc.card_id}_{gc.card_id}".encode()
        ).hexdigest()[:8])

        # 1. Title
        title = self._generate_title(seed, tmpl, genre)

        # 2. Protagonist from character card
        protagonist = {
            "name": cc.name,
            "trait": cc.personality[:6],
            "origin": cc.background[:12],
            "personality": cc.personality,
            "background": cc.background,
            "motivation": cc.goals[0] if cc.goals else "追寻自己的命运",
        }

        # 3. World setting from world card
        world_setting = (
            f"{wc.description} "
            f"世界规则：{'；'.join(wc.world_rules[:3])}。"
            f"关键地点：{'；'.join(f'{k}（{v}）' for k, v in list(wc.locations.items())[:3])}。"
        )

        # 4. Golden finger from card
        golden_finger = f"{gc.name}：{gc.description}。效果：{'；'.join(gc.effects[:3])}。"

        # 5. Blurb
        blurb_parts = tmpl["blurb_parts"]
        blurb_opening = self._rng.choice(blurb_parts["openings"])
        blurb_mid = self._rng.choice(blurb_parts["mid"]).format(
            protagonist_trait=cc.personality[:4],
            origin=cc.background[:8],
            incident=self._rng.choice(tmpl["incidents"]),
        )
        blurb_ending = self._rng.choice(blurb_parts["endings"]).format(
            challenge=self._rng.choice(tmpl["challenges"]),
            theme=self._rng.choice(tmpl["themes"]),
            experiences="、".join(self._rng.sample(tmpl["experiences"], 2)),
            ending_hint=self._rng.choice(tmpl["ending_hints"]),
        )
        blurb = f"{blurb_opening} {blurb_mid} {blurb_ending}"

        # 6. Core pleasures (pick 3)
        core_pleasures = self._rng.sample(
            tmpl["core_pleasures"],
            min(3, len(tmpl["core_pleasures"]))
        )

        # 7. Selling points (pick 3)
        selling_points = self._rng.sample(
            tmpl["selling_points"],
            min(3, len(tmpl["selling_points"]))
        )

        return ProjectProposal(
            title=title,
            blurb=blurb,
            selling_points=selling_points,
            world_setting=world_setting,
            protagonist=protagonist,
            golden_finger=golden_finger,
            target_audience=tmpl["target_audience"],
            core_pleasures=core_pleasures,
            genre=genre,
            estimated_chapters=30,
            world_card=card_to_dict(wc),
            character_card=card_to_dict(cc),
            golden_finger_card=card_to_dict(gc),
        )

    def reshuffle_section(self, seed: str, genre: str,
                           section: str) -> dict:
        """Re-draw a single proposal section and return its new data.
        
        Args:
            seed: Original creative seed
            genre: Genre string
            section: 'world', 'character', or 'golden_finger'
            
        Returns:
            dict with the new card data for that section
        """
        drawer = CardDrawer(seed + "_reshuffle_" + section)
        if section == "world":
            card = drawer.draw_world_cards(genre, 1)[0]
            cd = card_to_dict(card)
            world_setting = (
                f"{card.description} "
                f"世界规则：{'；'.join(card.world_rules[:3])}。"
                f"关键地点：{'；'.join(f'{k}（{v}）' for k, v in list(card.locations.items())[:3])}。"
            )
            return {"card": cd, "world_setting": world_setting}

        elif section == "character":
            card = drawer.draw_character_cards(genre, 1)[0]
            cd = card_to_dict(card)
            protagonist = {
                "name": card.name,
                "trait": card.personality[:6],
                "origin": card.background[:12],
                "personality": card.personality,
                "background": card.background,
                "motivation": card.goals[0] if card.goals else "追寻自己的命运",
            }
            return {"card": cd, "protagonist": protagonist}

        elif section == "golden_finger":
            card = drawer.draw_golden_finger_cards(genre, 1)[0]
            cd = card_to_dict(card)
            golden_finger = (
                f"{card.name}：{card.description}。"
                f"效果：{'；'.join(card.effects[:3])}。"
            )
            return {"card": cd, "golden_finger": golden_finger}

        return {"error": f"Unknown section: {section}"}

    def _generate_title(self, seed: str, tmpl: dict, genre: str) -> str:
        """Generate a book title from seed keywords and genre templates."""
        prefix = self._rng.choice(tmpl["title_prefixes"])
        suffix = self._rng.choice(tmpl["title_suffixes"])
        return prefix + suffix

    def _pick_name(self, genre: str) -> str:
        """Pick a protagonist name for the genre."""
        names = {
            "修仙": ["林逸", "苏晨", "叶凡", "李墨", "楚寒"],
            "都市": ["王明", "李然", "张恒", "陈锋", "周瑜"],
            "科幻": ["陈锋", "李航", "赵星辰", "林远", "苏哲"],
        }
        pool = names.get(genre, names[DEFAULT_GENRE])
        return self._rng.choice(pool)

    def _pick_personality(self, genre: str) -> str:
        """Pick a personality description for the protagonist."""
        traits = {
            "修仙": ["坚韧不拔，心怀正义", "沉着冷静，深藏不露", "天资聪颖，心向大道"],
            "都市": ["努力上进，内心柔软", "胆大心细，善于变通", "目标明确，执行力强"],
            "科幻": ["理性冷静，勇敢探索", "思维敏捷，洞察力强", "沉稳果断，富有远见"],
        }
        pool = traits.get(genre, traits[DEFAULT_GENRE])
        return self._rng.choice(pool)

    def _detect_genre(self, seed: str) -> str:
        """Auto-detect genre from seed keywords."""
        kw = {
            "修仙": ["修仙", "仙侠", "修真", "灵气", "飞升", "渡劫", "宗门",
                      "修炼", "金丹", "元婴", "道法", "仙界", "凡人"],
            "都市": ["都市", "职场", "商战", "现代", "城市", "公司",
                      "创业", "商业", "总裁", "白领", "资本"],
            "科幻": ["科幻", "外星", "宇宙", "AI", "人工智能", "未来", "星际",
                      "量子", "飞船", "机器人", "基因", "太空"],
        }
        seed_lower = seed.lower()
        for g, keys in kw.items():
            for k in keys:
                if k in seed_lower:
                    return g
        return DEFAULT_GENRE