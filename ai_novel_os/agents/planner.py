from __future__ import annotations
import hashlib
import re
from datetime import datetime
from models.project import (
    StoryOutline, VolumeOutline, ChapterOutline, ChapterStatus,
    CharacterInfo, Relationship, CharacterState, WorldState,
)
from state_engine.engine import StateEngine
from config import DEFAULT_VOLUMES_COUNT, DEFAULT_CHAPTERS_PER_VOLUME


GENRE_TEMPLATES = {
    "修仙": {
        "tone": "大气磅礴，仙侠史诗",
        "world_rules": ["灵气修炼体系", "境界突破法则", "因果天道循环"],
        "locations": {"宗门": "修炼圣地，传承万年", "秘境": "危机与机缘并存之地", "凡间": "世俗世界，灵气稀薄"},
        "ability_system": {"练气": "引气入体", "筑基": "铸就道基", "金丹": "凝结金丹", "元婴": "元神初成"},
        "volume_themes": [
            {"goal": "凡人踏上修仙之路", "conflict": "天赋与身份的考验"},
            {"goal": "宗门崛起与成长", "conflict": "门派争斗与资源争夺"},
            {"goal": "巅峰对决与天道的抉择", "conflict": "与天命对抗，守护所爱"},
        ],
        "character_archetypes": [
            {"role": "主角", "personality": "坚韧不拔，心怀正义", "goals": ["变强", "守护"], "growth": ["天赋觉醒", "机缘获得", "突破极限"]},
            {"role": "导师", "personality": "深不可测，暗中守护", "goals": ["传承道法", "对抗宿敌"], "growth": []},
            {"role": "红颜", "personality": "清冷孤傲，内心温柔", "goals": ["陪伴主角", "追寻真相"], "growth": ["情感觉醒", "独立成长"]},
            {"role": "宿敌", "personality": "野心勃勃，不择手段", "goals": ["击败主角", "称霸天下"], "growth": ["魔道大成", "最终对决"]},
        ],
        "chapter_event_templates": [
            ["初入修炼之门", "天赋检测", "获得机缘", "遭遇挫折", "突破境界"],
            ["宗门大比", "秘境探险", "结识盟友", "遭遇强敌", "危机中突破"],
            ["真相揭露", "最终决战", "宿命对决", "牺牲与救赎", "新的开始"],
        ],
    },
    "都市": {
        "tone": "现代写实，人情冷暖",
        "world_rules": ["现代社会规则", "权力与资本的逻辑", "人际关系的复杂性"],
        "locations": {"公司": "职场战场，名利角逐", "家": "温暖港湾", "城市夜景": "繁华背后的孤独"},
        "ability_system": {},
        "volume_themes": [
            {"goal": "在都市中站稳脚跟", "conflict": "职场竞争与生存压力"},
            {"goal": "事业上升与人际漩涡", "conflict": "利益与情感的抉择"},
            {"goal": "找到真正的自我价值", "conflict": "外部期待与内心真实的对抗"},
        ],
        "character_archetypes": [
            {"role": "主角", "personality": "努力上进，内心柔软", "goals": ["事业成功", "守护家庭"], "growth": ["能力提升", "心智成熟", "走出迷茫"]},
            {"role": "挚友", "personality": "乐观开朗，重情重义", "goals": ["陪伴主角", "追求梦想"], "growth": []},
            {"role": "恋人", "personality": "独立坚强，善解人意", "goals": ["事业有成", "相伴一生"], "growth": ["相互理解", "共同成长"]},
            {"role": "对手", "personality": "精明算计，亦有底线", "goals": ["击败主角", "证明自己"], "growth": ["逐渐认可主角", "走向和解"]},
        ],
        "chapter_event_templates": [
            ["初入职场", "接到挑战", "遭遇挫折", "获得帮助", "小有成就"],
            ["项目危机", "信任破裂", "真相浮现", "峰回路转", "合作共赢"],
            ["最终抉择", "面临牺牲", "众人相助", "逆转局势", "人生升华"],
        ],
    },
    "科幻": {
        "tone": "理性深邃，探索未知",
        "world_rules": ["科技层级体系", "宇宙物理法则", "人工智能伦理"],
        "locations": {"飞船": "探索者之家", "外星基地": "未知的前哨站", "地球总部": "人类最后的堡垒"},
        "ability_system": {"脑机接口": "意识增强", "基因改造": "突破人类极限", "量子感知": "感知时空维度"},
        "volume_themes": [
            {"goal": "发现未知威胁", "conflict": "人类对未知的恐惧"},
            {"goal": "深入探索真相", "conflict": "科技伦理的边界"},
            {"goal": "人类命运的抉择", "conflict": "文明存亡的考验"},
        ],
        "character_archetypes": [
            {"role": "主角", "personality": "理性冷静，勇敢探索", "goals": ["揭开真相", "拯救人类"], "growth": ["技术突破", "意识觉醒", "超越自我"]},
            {"role": "AI伙伴", "personality": "逻辑缜密，情感萌芽", "goals": ["辅助主角", "理解人性"], "growth": []},
            {"role": "科学家", "personality": "智慧深邃，背负秘密", "goals": ["研究突破", "救赎过去"], "growth": ["放下执念"]},
            {"role": "敌人", "personality": "冷酷无情，目的至上", "goals": ["清除人类", "宇宙扩张"], "growth": []},
        ],
        "chapter_event_templates": [
            ["发现信号", "组织团队", "初步调查", "遭遇异象", "紧急撤退"],
            ["深入敌营", "真相揭露", "盟友背叛", "生死抉择", "绝地反击"],
            ["终极计划", "文明对话", "牺牲与希望", "新纪元开启", "人类延续"],
        ],
    },
}

DEFAULT_TEMPLATE = GENRE_TEMPLATES["修仙"]


class PlannerAgent:
    def __init__(self, state_engine: StateEngine):
        self._state = state_engine

    def generate_all(self, project_id: str, seed: str,
                     num_volumes: int = DEFAULT_VOLUMES_COUNT,
                     chapters_per_volume: int = DEFAULT_CHAPTERS_PER_VOLUME) -> dict:
        genre = self._detect_genre(seed)
        template = GENRE_TEMPLATES.get(genre, DEFAULT_TEMPLATE)

        story_outline = self._generate_story_outline(project_id, seed, genre, template)
        volume_outlines = self._generate_volume_outlines(
            project_id, story_outline, template, num_volumes
        )
        chapter_outlines = self._generate_all_chapter_outlines(
            project_id, volume_outlines, template, chapters_per_volume
        )

        characters, relationships = self._generate_characters(seed, template, project_id)
        world = self._generate_world(project_id, template)

        working_memory = self._state.get_working_memory(project_id)
        working_memory["characters"] = characters
        working_memory["world"] = world

        self._state.characters[project_id] = characters
        self._state.world[project_id] = world

        self._init_timeline(project_id, chapter_outlines)

        return {
            "story_outline": story_outline,
            "volume_outlines": volume_outlines,
            "chapter_outlines": chapter_outlines,
            "characters": characters,
            "world": world,
        }

    def generate_next_chapter_outline(self, project_id: str,
                                      volume_index: int, chapter_index: int) -> ChapterOutline:
        seed = f"project_{project_id}"
        template_key = self._detect_genre(seed)
        template = GENRE_TEMPLATES.get(template_key, DEFAULT_TEMPLATE)
        vol_map = {0: 0, 1: 0, 2: 0}
        event_templates = template["chapter_event_templates"]
        et = event_templates[min(volume_index, len(event_templates) - 1)]
        event_idx = chapter_index % len(et)
        event = et[event_idx]
        return ChapterOutline(
            project_id=project_id,
            volume_index=volume_index,
            chapter_index=chapter_index,
            title=f"第{volume_index + 1}卷 第{chapter_index + 1}章",
            goal=f"推进本卷剧情：{template['volume_themes'][min(volume_index, len(template['volume_themes']) - 1)]['goal']}",
            events=[event],
            conflict=template["volume_themes"][min(volume_index, len(template["volume_themes"]) - 1)]["conflict"],
            character_actions={},
            timeline_position=f"卷{volume_index + 1}.{chapter_index + 1}",
            parent_volume_index=volume_index,
            status=ChapterStatus.PLANNED,
        )

    def _detect_genre(self, seed: str) -> str:
        seed_lower = seed.lower()
        genre_keywords = {
            "修仙": ["修仙", "仙侠", "修真", "灵气", "飞升", "渡劫", "宗门", "道", "仙"],
            "都市": ["都市", "职场", "商战", "现代", "城市", "公司", "白领"],
            "科幻": ["科幻", "外星", "宇宙", "AI", "人工智能", "未来", "星际", "文明"],
        }
        for genre, keywords in genre_keywords.items():
            for kw in keywords:
                if kw in seed_lower:
                    return genre
        return "修仙"

    def _generate_story_outline(self, project_id: str, seed: str,
                                 genre: str, template: dict) -> StoryOutline:
        all_events = []
        for vt in template["volume_themes"]:
            all_events.append(vt["goal"])
        return StoryOutline(
            project_id=project_id,
            core_premise=seed,
            genre=genre,
            tone=template["tone"],
            main_conflict=template["volume_themes"][-1]["conflict"],
            world_setting_direction=self._build_world_description(template),
            ending_direction=f"主角经历了重重考验，最终{self._pick_ending(seed)}",
            major_themes=[vt["goal"] for vt in template["volume_themes"]],
            key_events_overview=all_events,
        )

    def _generate_volume_outlines(self, project_id: str, story: StoryOutline,
                                   template: dict, num_volumes: int) -> list[VolumeOutline]:
        outlines = []
        for i in range(num_volumes):
            vt = template["volume_themes"][min(i, len(template["volume_themes"]) - 1)]
            outlines.append(VolumeOutline(
                project_id=project_id,
                volume_index=i,
                title=f"第{i + 1}卷：{vt['goal']}",
                goal=vt["goal"],
                conflict=vt["conflict"],
                key_events=template["chapter_event_templates"][min(i, len(template["chapter_event_templates"]) - 1)],
                character_changes=[f"角色在第{i + 1}卷中逐步成长和变化"],
                parent_story_outline_id=project_id,
            ))
        return outlines

    def _generate_all_chapter_outlines(self, project_id: str,
                                        volumes: list[VolumeOutline],
                                        template: dict,
                                        chapters_per_volume: int) -> list[ChapterOutline]:
        outlines = []
        for vol in volumes:
            for ci in range(chapters_per_volume):
                events = template["chapter_event_templates"][min(vol.volume_index, len(template["chapter_event_templates"]) - 1)]
                event = events[min(ci, len(events) - 1)]
                outlines.append(ChapterOutline(
                    project_id=project_id,
                    volume_index=vol.volume_index,
                    chapter_index=ci,
                    title=f"第{vol.volume_index + 1}卷 第{ci + 1}章",
                    goal=f"在本章中推进：{vol.goal}",
                    events=[event],
                    conflict=vol.conflict,
                    character_actions=self._build_character_actions(template, vol.volume_index, ci),
                    timeline_position=f"{vol.volume_index + 1}.{ci + 1}",
                    parent_volume_index=vol.volume_index,
                    status=ChapterStatus.PLANNED,
                ))
        return outlines

    def _generate_characters(self, seed: str, template: dict, project_id: str) -> tuple[CharacterState, list[Relationship]]:
        char_state = CharacterState(project_id=project_id)
        relationships = []
        archetypes = template["character_archetypes"]
        for i, arch in enumerate(archetypes):
            char_id = f"char_{i}_{hashlib.md5(arch['role'].encode()).hexdigest()[:8]}"
            char = CharacterInfo(
                id=char_id,
                name=self._generate_name(arch["role"], seed, i),
                age=str(20 + i * 5) if i < 2 else str(30 + i * 3),
                role=arch["role"],
                personality=arch["personality"],
                background=f"来自{seed}世界的{arch['role']}",
                goals=arch.get("goals", []),
                abilities=[],
                current_state="故事开始时",
                growth_path=arch.get("growth", []),
            )
            char_state.characters[char_id] = char
        char_ids = list(char_state.characters.keys())
        if len(char_ids) >= 2:
            relationships.append(Relationship(
                from_char_id=char_ids[0], to_char_id=char_ids[1],
                relation_type="导师", description="暗中引导主角的引路人", status="positive",
            ))
        if len(char_ids) >= 3:
            relationships.append(Relationship(
                from_char_id=char_ids[0], to_char_id=char_ids[2],
                relation_type="恋情", description="命运交织，相互吸引", status="developing",
            ))
        if len(char_ids) >= 4:
            relationships.append(Relationship(
                from_char_id=char_ids[0], to_char_id=char_ids[3],
                relation_type="宿敌", description="命中注定的对手", status="hostile",
            ))
        char_state.relationships = relationships
        return char_state, relationships

    def _generate_world(self, project_id: str, template: dict) -> WorldState:
        return WorldState(
            project_id=project_id,
            world_rules=template.get("world_rules", []),
            factions=template.get("locations", {}),
            locations=template.get("locations", {}),
            ability_system=template.get("ability_system", {}),
        )

    def _init_timeline(self, project_id: str, chapter_outlines: list[ChapterOutline]):
        from models.project import TimelineEvent, TimelineState
        events = []
        for i, co in enumerate(chapter_outlines):
            events.append(TimelineEvent(
                event_id=f"plan_evt_{co.volume_index}_{co.chapter_index}",
                chapter_key=f"v{co.volume_index}_c{co.chapter_index}",
                event_type="planned_event",
                description=co.events[0] if co.events else "章节事件",
                sequence_index=i,
            ))
        self._state.timeline[project_id] = TimelineState(
            project_id=project_id, events=events
        )

    def _build_world_description(self, template: dict) -> str:
        parts = []
        parts.append(f"世界规则：{'; '.join(template.get('world_rules', []))}")
        locs = template.get("locations", {})
        parts.append(f"主要地点：{'; '.join(f'{k}: {v}' for k, v in locs.items())}")
        return " | ".join(parts)

    def _build_character_actions(self, template: dict, vol_idx: int, ch_idx: int) -> dict:
        actions = {}
        archetypes = template["character_archetypes"]
        for arch in archetypes:
            actions[arch["role"]] = f"在第{vol_idx + 1}卷第{ch_idx + 1}章中推进{arch['role']}的故事线"
        return actions

    def _pick_ending(self, seed: str) -> str:
        return "实现了自我超越，守护了所珍视的一切"

    def _generate_name(self, role: str, seed: str, idx: int) -> str:
        name_map = {
            "主角": ["林逸", "苏晨", "叶凡", "萧炎", "陆尘"],
            "导师": ["云霄真人", "墨渊", "天机子", "玄清道长"],
            "红颜": ["柳梦璃", "苏晴雪", "慕容烟", "白灵"],
            "宿敌": ["血煞魔君", "幽冥帝", "灭天老祖"],
            "挚友": ["王晓明", "李浩然", "张伟"],
            "恋人": ["陈雨晴", "林诗涵", "赵雅琪"],
            "对手": ["周明远", "吴天豪", "郑建国"],
            "AI伙伴": ["零号", "天网", "NOVA", "星核"],
            "科学家": ["陈教授", "李博士", "王院士"],
            "敌人": ["异星主宰", "机械军团", "维度猎手"],
        }
        names = name_map.get(role, ["无名氏"])
        return names[min(idx, len(names) - 1)]


planner_agent: PlannerAgent = None


def get_planner(state_engine: StateEngine) -> PlannerAgent:
    global planner_agent
    if planner_agent is None:
        planner_agent = PlannerAgent(state_engine)
    return planner_agent