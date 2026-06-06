from __future__ import annotations
import random
import hashlib
from datetime import datetime
from models.project import (
    ChapterOutline, ChapterContent, ChapterStateData, ChapterStatus,
    Patch, TimelineEvent, CharacterState, WorldState, TimelineState, ChapterState,
)
from state_engine.engine import StateEngine
from config import WORDS_PER_CHAPTER_DEFAULT


NARRATIVE_STYLES = {
    "修仙": {
        "openings": [
            "天地之间，灵气涌动。{name}站在{location}的山巅，凝视着远方翻涌的云海。",
            "{location}的清晨总是格外宁静，但{name}知道，今日注定不同。",
            "一道惊雷划破长空，{name}猛然睁开双眼，心中涌起一股不祥的预感。",
            "修仙之路，漫漫无期。{name}已经在这条路上走了许久，却从未像今天这般心潮澎湃。",
        ],
        "descriptions": [
            "四周的灵气仿佛被某种力量牵引，缓缓向他汇聚而来。",
            "空气中弥漫着一股古老而神秘的气息，令人心生敬畏。",
            "远处的山峦在云雾中若隐若现，如同仙境一般缥缈。",
            "脚下的石板路蜿蜒曲折，通向未知的深处。",
        ],
        "dialogues": [
            "\"{name}，你可知修炼一途，最重要的不是天赋，而是心性。\"",
            "\"这一战，你我之间，终要有个了断。\"",
            "\"区区筑基期，也敢在此放肆！\"",
            "\"师父说过，大道三千，唯有坚持本心，方能走到最后。\"",
        ],
        "action_sequences": [
            "{name}双手结印，周身灵气骤然爆发，化作一道道流光向四周激射而出。",
            "他深吸一口气，体内灵力如江河般奔涌，一层层突破体内的桎梏。",
            "剑光一闪，剑气纵横，将周围的石壁划出深深的裂痕。",
            "{name}身形一闪，化作一道残影，瞬间消失在原地。",
        ],
        "closings": [
            "夕阳西下，{name}望着天边的晚霞，心中充满了对未来的期待。",
            "这一战虽然艰难，但{name}知道，这只是他修仙之路的开始。",
            "夜幕降临，星辰漫天。{name}盘膝而坐，继续着永无止境的修炼。",
            "风起云涌，天地变色。{name}知道，真正的考验，才刚刚开始。",
        ],
        "transitions": [
            "就在这时，",
            "忽然间，",
            "然而，",
            "与此同时，",
            "片刻之后，",
            "正当此时，",
            "话虽如此，",
        ],
    },
    "都市": {
        "openings": [
            "清晨的阳光透过落地窗洒进{location}，{name}已经坐在办公桌前，开始了一天的忙碌。",
            "城市的霓虹灯在夜色中闪烁，{name}独自走在{location}的街道上。",
            "手机屏幕亮起，一条消息打破了{name}平静的早晨。",
            "{location}的会议室里，气氛凝重得让人喘不过气来。",
        ],
        "descriptions": [
            "窗外是繁华的都市天际线，高楼林立，车水马龙。",
            "办公室里，键盘敲击声此起彼伏，每个人都沉浸在自己的工作中。",
            "咖啡的香气在空气中弥漫，混合着纸张和油墨的味道。",
            "街道两旁的梧桐树在秋风中摇曳，落叶铺满了人行道。",
        ],
        "dialogues": [
            "\"{name}，这个项目关系到公司的未来，我们不能有任何闪失。\"",
            "\"你知道吗？有时候，成功并不代表一切。\"",
            "\"我们合作这么多年，你还不相信我吗？\"",
            "\"这个机会，我不会让给任何人。\"",
        ],
        "action_sequences": [
            "{name}快速浏览着手中的文件，眉头紧锁，在关键数据上做了标记。",
            "他站起身，走向会议室，每一步都显得沉稳有力。",
            "{name}拿起电话，拨通了那个熟悉的号码，手指微微颤抖。",
            "她深吸一口气，推开了那扇象征着新开始的门。",
        ],
        "closings": [
            "夜幕降临，{name}站在窗前，看着这座不夜城，心中百感交集。",
            "一天的忙碌终于结束，{name}收拾好桌面，准备迎接明天的挑战。",
            "回家的路上，{name}望着车窗外流动的灯火，思绪万千。",
            "这一天改变了太多，但{name}知道，明天又是新的一天。",
        ],
        "transitions": [
            "就在这时，",
            "突然，",
            "然而，",
            "与此同时，",
            "没过多久，",
            "紧接着，",
            "话虽如此，",
        ],
    },
    "科幻": {
        "openings": [
            "飞船的舷窗外，是广袤无垠的星海。{name}凝视着{location}的轮廓，思绪飘向远方。",
            "警报声在{location}的走廊中回荡，{name}快步走向控制中心。",
            "探测器传回了令人震惊的数据，{name}知道，人类的历史即将改写。",
            "在{location}的深处，{name}发现了一个足以改变一切的秘密。",
        ],
        "descriptions": [
            "全息屏幕上，数据流如同瀑布般倾泻而下，呈现出令人眼花缭乱的图案。",
            "实验室里，各种精密仪器发出微弱的嗡鸣声，指示灯闪烁着幽蓝的光芒。",
            "星舰的引擎发出低沉的轰鸣，整艘飞船都在微微震颤。",
            "远处的星云缓缓旋转，散发出瑰丽而神秘的光芒。",
        ],
        "dialogues": [
            "\"{name}，我们检测到异常的量子波动，这不可能是自然现象。\"",
            "\"人类文明已经到了最关键的时刻，我们必须做出选择。\"",
            "\"AI不会犯错，但人类会。这就是我们存在的意义。\"",
            "\"那个信号……它来自一个我们从未探索过的维度。\"",
        ],
        "action_sequences": [
            "{name}的手指在控制台上飞速舞动，一行行代码在屏幕上跳跃。",
            "他启动了紧急协议，飞船的防护罩瞬间展开，发出刺眼的光芒。",
            "{name}戴上神经接口头盔，意识瞬间接入主控系统。",
            "她按下启动按钮，反应堆的功率表猛地跳到了红线。",
        ],
        "closings": [
            "星舰缓缓驶向深空，{name}回头望了一眼地球，那是人类文明的摇篮。",
            "数据流终于稳定下来，{name}知道，他们找到了答案。",
            "在宇宙的尺度上，人类是渺小的。但{name}相信，他们绝不平凡。",
            "新的纪元已经开始，{name}站在舰桥上，望着前方未知的星域。",
        ],
        "transitions": [
            "就在这时，",
            "突然，",
            "然而，",
            "与此同时，",
            "紧接着，",
            "片刻之后，",
            "话虽如此，",
        ],
    },
}

DEFAULT_NARRATIVE = NARRATIVE_STYLES["修仙"]


class WriterAgent:
    def __init__(self, state_engine: StateEngine):
        self._state = state_engine
        self._rng = random.Random()

    def write_chapter(self, project_id: str, chapter: ChapterOutline,
                       genre: str = "修仙") -> tuple[ChapterContent, Patch]:
        working_memory = self._state.get_working_memory(project_id)
        chars = working_memory["characters"]
        world = working_memory["world"]
        timeline = working_memory["timeline"]
        narrative = NARRATIVE_STYLES.get(genre, DEFAULT_NARRATIVE)

        chapter_key = f"v{chapter.volume_index}_c{chapter.chapter_index}"
        self._rng.seed(hashlib.md5(f"{project_id}_{chapter_key}".encode()).hexdigest()[:8])

        content = self._compose_chapter(chapter, chars, world, narrative, chapter_key)
        patch = self._build_patch(chapter, chars, narrative, chapter_key, timeline)

        return content, patch

    def _compose_chapter(self, chapter: ChapterOutline, chars: CharacterState,
                          world: WorldState, narrative: dict, chapter_key: str) -> ChapterContent:
        char_names = [c.name for c in chars.characters.values()]
        default_name = char_names[0] if char_names else "主角"
        locations = list(world.locations.keys()) if world.locations else ["未知之地"]
        location = locations[self._rng.randint(0, len(locations) - 1)]

        paragraphs = []

        opening = self._rng.choice(narrative["openings"])
        opening = opening.replace("{name}", default_name).replace("{location}", location)
        paragraphs.append(opening)

        paragraphs.append(self._rng.choice(narrative["descriptions"]))

        for i in range(2):
            t = self._rng.choice(narrative["transitions"])
            d = self._rng.choice(narrative["descriptions"])
            paragraphs.append(f"{t}{d}")

        if len(char_names) >= 2:
            dialogue = self._rng.choice(narrative["dialogues"])
            dialogue = dialogue.replace("{name}", char_names[1] if len(char_names) > 1 else default_name)
            paragraphs.append(dialogue)

        if len(char_names) >= 3:
            dialogue2 = self._rng.choice(narrative["dialogues"])
            dialogue2 = dialogue2.replace("{name}", char_names[2] if len(char_names) > 2 else default_name)
            paragraphs.append(dialogue2)

        action = self._rng.choice(narrative["action_sequences"])
        action = action.replace("{name}", default_name)
        paragraphs.append(action)

        paragraphs.append(self._rng.choice(narrative["descriptions"]))

        event_desc = chapter.events[0] if chapter.events else "故事继续向前推进"
        paragraphs.append(f"就在这一天，{event_desc}的消息传遍了整个{location}。")

        closing = self._rng.choice(narrative["closings"])
        closing = closing.replace("{name}", default_name).replace("{location}", location)
        paragraphs.append(closing)

        full_text = "\n\n".join(paragraphs)
        word_count = len(full_text)

        return ChapterContent(
            chapter_key=chapter_key,
            title=f"第{chapter.volume_index + 1}卷 第{chapter.chapter_index + 1}章",
            content=full_text,
            word_count=word_count,
        )

    def _build_patch(self, chapter: ChapterOutline, chars: CharacterState,
                      narrative: dict, chapter_key: str,
                      timeline: TimelineState) -> Patch:
        character_changes = {}
        for char_id, char in chars.characters.items():
            growth = char.growth_path
            if growth:
                stage_idx = chapter.chapter_index % len(growth) if chapter.chapter_index > 0 else 0
                character_changes[char_id] = {
                    "current_state": growth[stage_idx],
                    "goals": char.goals,
                }

        seq = len(timeline.events) + 1
        timeline_events = [
            TimelineEvent(
                event_id=f"evt_{chapter.volume_index}_{chapter.chapter_index}",
                chapter_key=chapter_key,
                event_type="chapter_event",
                description=chapter.events[0] if chapter.events else "章节推进",
                sequence_index=seq,
            )
        ]

        world_rules = self._get_world_rules_for_genre(chapter_key)
        world_changes = {}
        if world_rules and chapter.chapter_index > 0:
            world_changes[f"rule_{chapter.chapter_index}"] = {
                "action": "update_world_rule",
                "target": "",
                "value": world_rules[chapter.chapter_index % len(world_rules)] if chapter.chapter_index > 0 else "",
            }

        return Patch(
            patch_id=f"patch_{chapter_key}",
            chapter_key=chapter_key,
            character_changes=character_changes,
            timeline_events=timeline_events,
            world_changes=world_changes,
        )

    def _get_world_rules_for_genre(self, chapter_key: str) -> list[str]:
        return [
            "修炼者在突破境界时需经历天劫考验",
            "灵气浓度随地域变化，影响修炼速度",
            "因果循环，天道不欺",
            "法宝品阶决定战力上限",
            "神识修炼可洞察万物本质",
        ]


writer_agent: WriterAgent = None


def get_writer(state_engine: StateEngine) -> WriterAgent:
    global writer_agent
    if writer_agent is None:
        writer_agent = WriterAgent(state_engine)
    return writer_agent