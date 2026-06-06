from __future__ import annotations
import random
import hashlib
from models import NovelOutline, VolumeOutline, ChapterOutline
from narrative_lib import GENRE_TEMPLATES, DEFAULT_GENRE


# ── Volume Templates per Genre ──
VOLUME_TEMPLATES = {
    "修仙": [
        {"title": "宗门崛起", "description": "从底层弟子起步，在宗门中崭露头角，建立根基"},
        {"title": "秘境争锋", "description": "秘境开启，各方势力争夺机缘，主角在危机中成长"},
        {"title": "中州大战", "description": "大陆风云变幻，主角卷入中州势力角逐"},
        {"title": "飞升之路", "description": "突破瓶颈，踏上飞升之路，面对更强大的敌人"},
        {"title": "仙界终局", "description": "飞升仙界，揭开天道真相，完成最终对决"},
    ],
    "都市": [
        {"title": "白手起家", "description": "从底层开始，凭借智慧和机遇建立商业帝国"},
        {"title": "商海沉浮", "description": "商场如战场，面对竞争对手的明枪暗箭"},
        {"title": "风云际会", "description": "事业进入关键期，各方势力开始关注"},
        {"title": "巅峰对决", "description": "与最大的对手展开终极对决"},
        {"title": "王者归来", "description": "历经风雨，最终成就商业传奇"},
    ],
    "科幻": [
        {"title": "觉醒之时", "description": "主角发现隐藏的真相，踏上探索之旅"},
        {"title": "星际迷航", "description": "深入宇宙，遭遇未知文明与挑战"},
        {"title": "银河风暴", "description": "银河系格局巨变，主角被卷入漩涡中心"},
        {"title": "黑暗降临", "description": "更大的威胁出现，文明的存亡岌岌可危"},
        {"title": "新纪元", "description": "最终决战，开启文明新篇章"},
    ],
}

# ── Chapter Title Pool per Genre ──
CHAPTER_TITLE_PATTERNS = {
    "修仙": {
        "beginning": [
            "入门测试", "灵根检测", "杂役院", "初识仙法", "练气入门",
            "初次历练", "山中奇遇", "师门考核", "外门大比", "破境之日",
            "丹药之道", "剑法初成", "宗门任务", "灵石矿脉", "道友相逢",
            "秘境传闻", "修炼瓶颈", "道心考验", "意外收获", "危机降临",
            "绝境求生", "觉醒神通", "仇敌现身", "恩师指点", "功法突破",
            "内门之路", "旧日恩怨", "擂台之战", "名声鹊起", "新的征程",
        ],
        "middle": [
            "筑基成功", "金丹大道", "秘境开启", "生死搏杀", "天材地宝",
            "元婴之境", "法则感悟", "因果纠缠", "劫数降临", "真传弟子",
            "宗门大比", "妖兽之潮", "远古遗迹", "血脉觉醒", "天地异变",
            "化神之路", "炼器之术", "阵道精通", "跨界之战", "大能遗迹",
            "天道碎片", "因果之线", "生死之间", "顿悟时刻", "逆天改命",
            "合体之境", "雷劫降临", "化凡为仙", "大势之争", "星域之变",
        ],
        "climax": [
            "大乘圆满", "飞升天劫", "仙界之门", "天宫初见", "仙帝之威",
            "天道之争", "法则之争", "命运之轮", "终极对决", "万古长存",
        ],
    },
    "都市": {
        "beginning": [
            "初入职场", "第一桶金", "机遇降临", "合伙人", "竞争对手",
            "商业计划", "天使投资", "团队组建", "产品上线", "用户增长",
            "市场扩张", "融资之路", "商业谈判", "危机公关", "品牌之战",
            "技术创新", "行业峰会", "意外变数", "暗流涌动", "背水一战",
            "绝地反击", "转危为安", "合作共赢", "新的风口", "第二曲线",
            "产业布局", "海外市场", "资本博弈", "商战风云", "王者归来",
        ],
        "middle": [
            "上市之路", "帝国崛起", "跨界之战", "资本大鳄", "行业洗牌",
            "全球布局", "技术创新", "生态之战", "权力游戏", "巅峰对决",
            "战略转型", "人才争夺", "并购之战", "市值万亿", "影响力",
            "财富密码", "商业哲学", "时代浪潮", "风口之上", "行业领袖",
            "资本帝国", "创新驱动", "弯道超车", "生态闭环", "护城河",
            "平台之战", "数据为王", "人工智能", "未来已来", "终极之战",
        ],
        "climax": [
            "商业帝国", "全球首富", "时代传奇", "慈善之路", "传承之道",
            "巅峰时刻", "功成身退", "传奇不朽", "历史铭记", "王者之道",
        ],
    },
    "科幻": {
        "beginning": [
            "信号降临", "密码破译", "地下实验室", "异常现象", "第一类接触",
            "基因突变", "量子通信", "AI觉醒", "维度裂缝", "外星科技",
            "时空异常", "能量晶石", "星际之门", "殖民计划", "未知文明",
            "粒子加速", "暗物质", "意识上传", "模拟世界", "宇宙广播",
            "轨道电梯", "月球基地", "火星移民", "小行星带", "木星之谜",
            "土星环", "深空探索", "虫洞理论", "曲速引擎", "第一次跳跃",
        ],
        "middle": [
            "舰队集结", "星际战争", "文明碰撞", "黑暗森林", "二向箔",
            "银河帝国", "人工智能", "基因战争", "时空悖论", "平行宇宙",
            "星门开启", "未知威胁", "星际联盟", "文明升级", "科技奇点",
            "量子意识", "宇宙法则", "熵增之战", "归零者", "守护者",
            "星际贸易", "太空海盗", "殖民冲突", "文明遗迹", "远古种族",
            "超新星", "黑洞边缘", "白洞理论", "宇宙弦", "维度战争",
        ],
        "climax": [
            "银河之心", "终焉之战", "最后防线", "文明之光", "宇宙重启",
            "终极答案", "时间尽头", "返航", "新家园", "永恒之约",
        ],
    },
}


class StoryPlannerAgent:
    """Generates the complete hierarchical outline from a creative seed.
    
    Output: NovelOutline → VolumeOutlines → ChapterOutlines
    """

    def __init__(self):
        self._rng = random.Random()

    def plan(self, project_id: str, title: str, seed: str,
             genre: str, total_chapters: int) -> dict:
        """Generate the full outline hierarchy."""
        self._rng.seed(hashlib.md5(
            f"{project_id}_outline".encode()
        ).hexdigest()[:8])

        # 1. 总纲
        novel_outline = self._build_novel_outline(title, seed, genre)

        # 2. 卷纲
        volume_outlines = self._build_volumes(genre, total_chapters)

        # 3. 章纲
        chapter_outlines = self._build_chapters(
            genre, total_chapters, volume_outlines, novel_outline
        )

        return {
            "novel_outline": novel_outline,
            "volume_outlines": volume_outlines,
            "chapter_outlines": chapter_outlines,
        }

    def _build_novel_outline(self, title: str, seed: str,
                              genre: str) -> NovelOutline:
        template = GENRE_TEMPLATES.get(genre, GENRE_TEMPLATES[DEFAULT_GENRE])
        stages = template["plot_stages"]

        theme_keywords = {
            "修仙": ["逆天改命", "问道长生", "我命由我", "修仙之路", "强者之心"],
            "都市": ["商海争锋", "白手起家", "都市传奇", "逆袭人生", "巅峰之路"],
            "科幻": ["星辰大海", "文明之光", "宇宙之谜", "人类命运", "科技奇点"],
        }
        themes = theme_keywords.get(genre, ["逆天改命"])
        theme = self._rng.choice(themes)

        main_plot = (
            f"从{template['character_archetypes'][0]['role']}"
            f"成长为{stages[-1]['theme']}的传奇故事。"
            f"面对{stages[-1]['conflict']}，"
            f"主角将经历{stages[0]['theme']}、"
            f"{stages[len(stages)//2]['theme']}、"
            f"{stages[-1]['theme']}等阶段。"
        )

        endings = {
            "修仙": "打破天道循环，开创属于自己的纪元，成为万古第一仙。",
            "都市": "登顶商业巅峰，建立属于自己的商业帝国，回馈社会。",
            "科幻": "带领人类文明走向星辰大海，开启宇宙新纪元。",
        }
        ending = endings.get(genre, "历经重重考验，最终实现自我超越，守护了所珍视的一切。")

        return NovelOutline(
            title=title,
            theme=theme,
            main_plot=main_plot,
            ending=ending,
            genre=genre,
        )

    def _build_volumes(self, genre: str,
                        total_chapters: int) -> list[VolumeOutline]:
        templates = VOLUME_TEMPLATES.get(genre, VOLUME_TEMPLATES["修仙"])

        if total_chapters <= 30:
            num_volumes = 1
        elif total_chapters <= 60:
            num_volumes = 2
        elif total_chapters <= 100:
            num_volumes = 3
        else:
            num_volumes = min(len(templates), 5)

        chapters_per_volume = total_chapters // num_volumes
        remainder = total_chapters % num_volumes

        # Volume-level goals, key events, character development per genre
        vol_details = {
            "修仙": [
                {"goal": "建立修仙世界观，主角从底层崛起，在宗门中立足",
                 "key_events": ["入门测试", "宗门大比", "秘境开启", "突破境界", "宗门危机"],
                 "char_dev": ["主角从杂役晋升为外门弟子", "结识重要伙伴", "获得第一个机缘", "树立宗门内的敌人"]},
                {"goal": "各方势力角逐秘境机缘，主角在危机中成长突破",
                 "key_events": ["秘境探索", "天材地宝争夺", "势力冲突", "生死搏杀", "秘境崩塌"],
                 "char_dev": ["主角突破关键境界", "获得重要传承", "势力格局变化", "与主要对手正面交锋"]},
                {"goal": "大陆风云变幻，主角卷入中州势力角逐，建立自己的势力",
                 "key_events": ["中州大会", "势力结盟", "暗杀与反击", "远古遗迹", "霸主之战"],
                 "char_dev": ["主角成为一方势力之主", "与红颜知己关系深化", "幕后黑手浮现", "实力达到大陆顶尖"]},
                {"goal": "突破瓶颈踏上飞升之路，面对来自上界的威胁",
                 "key_events": ["飞升天劫", "上界来客", "跨界之战", "天道感应", "终极突破"],
                 "char_dev": ["主角渡过天劫", "揭开上界真相", "与天道建立联系", "为最终决战做准备"]},
                {"goal": "飞升仙界，揭开天道真相，完成与最终反派的终极对决",
                 "key_events": ["仙界格局", "天道之争", "终极对决", "命运抉择", "万古长存"],
                 "char_dev": ["主角登顶仙界", "打破天道循环", "开创属于自己的纪元", "成为万古第一仙"]},
            ],
            "都市": [
                {"goal": "白手起家建立商业基础，在商界崭露头角",
                 "key_events": ["第一桶金", "创业起步", "天使投资", "商业竞争", "危机公关"],
                 "char_dev": ["主角从底层崛起", "建立核心团队", "获得贵人相助", "面对第一个商业敌人"]},
                {"goal": "商场如战场，在激烈的商业竞争中扩张版图",
                 "key_events": ["市场扩张", "资本博弈", "技术突破", "行业峰会", "并购之战"],
                 "char_dev": ["主角成为行业新星", "商业版图快速扩张", "遭遇资本大鳄阻击", "个人成长与蜕变"]},
                {"goal": "事业进入巅峰期，与最强对手展开终极对决",
                 "key_events": ["上市之路", "帝国崛起", "终极之战", "战略转型", "王者归来"],
                 "char_dev": ["主角登顶商业巅峰", "实现人生价值", "回馈社会", "建立商业帝国"]},
            ],
            "科幻": [
                {"goal": "发现隐藏的真相，在未知领域中探索与觉醒",
                 "key_events": ["信号降临", "第一类接触", "科技突破", "势力浮现", "初步探索"],
                 "char_dev": ["主角从普通人觉醒", "接触外星科技", "能力开始进化", "发现隐藏势力"]},
                {"goal": "深入宇宙遭遇未知文明，在星际冲突中成长",
                 "key_events": ["星际战争", "文明碰撞", "星门开启", "基因进化", "舰队集结"],
                 "char_dev": ["主角成为关键人物", "掌握先进科技", "建立星际联盟", "面对文明级威胁"]},
                {"goal": "银河系格局巨变，面对终极威胁的决战",
                 "key_events": ["银河之心", "终焉之战", "宇宙重启", "文明抉择", "新纪元"],
                 "char_dev": ["主角成为文明领袖", "做出终极抉择", "开启文明新纪元", "完成使命"]},
            ],
        }

        details = vol_details.get(genre, vol_details["修仙"])

        volumes = []
        ch_start = 1
        for i in range(num_volumes):
            extra = 1 if i < remainder else 0
            ch_end = ch_start + chapters_per_volume + extra - 1
            tmpl = templates[i % len(templates)]
            detail = details[i % len(details)]
            volumes.append(VolumeOutline(
                volume_index=i + 1,
                title=tmpl["title"],
                description=tmpl["description"],
                chapter_range=(ch_start, ch_end),
                theme=tmpl["title"],
                goal=detail["goal"],
                key_events=detail["key_events"],
                character_development=detail["char_dev"],
            ))
            ch_start = ch_end + 1

        return volumes

    def _build_chapters(self, genre: str, total_chapters: int,
                         volumes: list[VolumeOutline],
                         novel: NovelOutline) -> list[ChapterOutline]:
        patterns = CHAPTER_TITLE_PATTERNS.get(genre, CHAPTER_TITLE_PATTERNS["修仙"])

        # Build a combined pool that's long enough
        all_titles = []
        for stage in ["beginning", "middle", "climax"]:
            all_titles.extend(patterns.get(stage, []))

        # Ensure we have enough titles
        while len(all_titles) < total_chapters:
            all_titles.extend(all_titles)

        # Cycle through titles for variety
        self._rng.shuffle(all_titles)

        chapters = []
        for vol in volumes:
            start, end = vol.chapter_range
            for ch_idx in range(start, end + 1):
                # Determine which stage this chapter falls in
                progress = ch_idx / total_chapters
                if progress < 0.3:
                    stage = "beginning"
                elif progress < 0.7:
                    stage = "middle"
                else:
                    stage = "climax"

                title = all_titles[(ch_idx - 1) % len(all_titles)]

                # Build goal
                goal = self._build_chapter_goal(
                    vol, ch_idx, start, end, stage, novel
                )

                # Build key events
                key_events = self._build_key_events(
                    vol, ch_idx, stage, novel
                )

                # Tension curve
                if progress < 0.2:
                    tension = "缓升"
                elif progress < 0.4:
                    tension = "稳步上升"
                elif progress < 0.6:
                    tension = "急升"
                elif progress < 0.8:
                    tension = "高潮"
                elif progress < 0.95:
                    tension = "巅峰"
                else:
                    tension = "收束"

                chapters.append(ChapterOutline(
                    chapter_index=ch_idx,
                    volume_index=vol.volume_index,
                    title=title,
                    goal=goal,
                    key_events=key_events,
                    character_focus="主角",
                    character_actions=self._build_chapter_char_actions(
                        vol, ch_idx, stage, novel
                    ),
                    foreshadowing=(
                        novel.ending[:20] + "..."
                        if ch_idx % 10 == 0 else ""
                    ),
                    tension=tension,
                ))

        return chapters

    def _build_chapter_goal(self, vol: VolumeOutline, ch_idx: int,
                             vol_start: int, vol_end: int,
                             stage: str, novel: NovelOutline) -> str:
        vol_progress = (ch_idx - vol_start + 1) / max(vol_end - vol_start + 1, 1)

        goals_pool = {
            "beginning": [
                f"引入{vol.title}的初始环境，展示主角的起点",
                f"主角在{vol.title}中遇到第一个挑战，激发斗志",
                f"建立{vol.title}阶段的基础关系和势力格局",
                f"主角获得第一个重要线索或帮助，为{vol.title}铺路",
                f"在{vol.title}的背景下，主角开始展露头角",
            ],
            "middle": [
                f"推进{vol.title}的关键剧情，主角面对重大抉择",
                f"在{vol.title}中遭遇强敌，实力开始突破",
                f"揭露{vol.title}背后的秘密，发现更深层的真相",
                f"主角在{vol.title}中建立自己的势力，结交盟友",
                f"矛盾升级，{vol.title}的冲突达到白热化",
            ],
            "climax": [
                f"在{vol.title}中与最终对手展开决战",
                f"主角突破极限，领悟{novel.theme}的真谛",
                f"揭开{vol.title}的最终秘密，完成关键转折",
                f"在{vol.title}中取得决定性胜利，格局发生巨变",
                f"完成{vol.title}的使命，为下一阶段做好准备",
            ],
        }

        pool = goals_pool.get(stage, goals_pool["beginning"])
        return pool[ch_idx % len(pool)]

    def _build_key_events(self, vol: VolumeOutline, ch_idx: int,
                           stage: str, novel: NovelOutline) -> list[str]:
        events_pool = {
            "beginning": [
                ["主角遭遇意外事件", "发现隐藏的线索"],
                ["遇到关键人物", "获得重要信息"],
                ["首次展现能力", "引起势力关注"],
                ["遭到小规模冲突", "初露锋芒"],
                ["获得第一件宝物/资源", "实力提升"],
            ],
            "middle": [
                ["与敌对势力正面交锋", "实力突破"],
                ["发现重大秘密", "改变对世界的认知"],
                ["盟友出现", "建立合作关系"],
                ["遭遇重大挫折", "领悟新的力量"],
                ["局势升级", "卷入更大冲突"],
            ],
            "climax": [
                ["与最终敌人的对决", "决定命运的时刻"],
                ["突破最后瓶颈", "达到全新境界"],
                ["揭露终极真相", "改变世界格局"],
                ["完成最大挑战", "获得最终胜利"],
                ["建立新秩序", "开启新篇章"],
            ],
        }

        pool = events_pool.get(stage, events_pool["beginning"])
        return pool[ch_idx % len(pool)]

    def _build_chapter_char_actions(self, vol: VolumeOutline, ch_idx: int,
                                     stage: str, novel: NovelOutline) -> list[str]:
        actions_pool = {
            "beginning": [
                ["主角初次展现能力，引起周围人注意",
                 "主角与关键NPC建立联系，获得重要信息"],
                ["主角面对第一个挑战，展现坚韧品质",
                 "主角在困境中发现隐藏的线索"],
                ["主角开始学习新的技能或知识",
                 "主角与同伴之间的关系开始发展"],
                ["主角遭遇小规模冲突，初露锋芒",
                 "主角做出了影响后续剧情的选择"],
                ["主角获得第一个重要资源或宝物",
                 "主角开始理解这个世界的规则"],
            ],
            "middle": [
                ["主角与敌对势力正面交锋，实力突破",
                 "主角发现重大秘密，改变对世界的认知"],
                ["主角建立自己的势力或团队",
                 "主角在关键战斗中展现出成长"],
                ["主角遭遇重大挫折，但从中领悟新的力量",
                 "主角与盟友之间的关系发生质变"],
                ["主角面对道德困境，做出艰难抉择",
                 "主角在绝境中找到突破口"],
                ["主角开始主动布局，推动剧情发展",
                 "主角与对手之间的较量进入白热化"],
            ],
            "climax": [
                ["主角与最终敌人展开终极对决",
                 "主角做出改变命运的关键决定"],
                ["主角突破最后瓶颈，达到全新境界",
                 "主角领悟了故事的核心主题"],
                ["主角揭露终极真相，改变世界格局",
                 "主角在决战中展现出全部实力"],
                ["主角完成最大挑战，获得最终胜利",
                 "主角在胜利后做出影响深远的选择"],
                ["主角建立新秩序，开启新篇章",
                 "主角的成长弧线完成闭环"],
            ],
        }
        pool = actions_pool.get(stage, actions_pool["beginning"])
        return pool[ch_idx % len(pool)]