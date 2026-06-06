from __future__ import annotations
import random
import hashlib
from models import StateSnapshot, ChapterOutline, StateDiff
from narrative_lib import NARRATIVE_LIBRARY, DEFAULT_GENRE
from model_center import ModelProvider
from agent_squad import AgentBrief


class WriterAgent:
    """Strictly outline-driven writer: State + ChapterOutline → 正文.

    Supports both template-based (local) and LLM-driven (external provider) writing.
    """

    def __init__(self):
        self._rng = random.Random()

    def write(self, snapshot: StateSnapshot,
              ch_outline: ChapterOutline,
              provider: ModelProvider | None = None,
              agent_brief: AgentBrief | None = None) -> tuple[str, StateDiff]:
        """Write a chapter following the outline.

        Args:
            snapshot: Current novel state
            ch_outline: Pre-generated chapter outline
            provider: Optional model provider (uses template-based if None/local)
            agent_brief: Optional agent suggestions to enrich LLM prompt

        Returns:
            (content, diff): Chapter content and state diff
        """
        # Use LLM generation if an external provider is active
        if provider is not None and provider.model_info.id != "local":
            content = self._llm_write(provider, snapshot, ch_outline, agent_brief)
            diff = self._compute_diff(snapshot, ch_outline)
            return content, diff

        # Fallback to template-based generation
        return self._template_write(snapshot, ch_outline)

    def _template_write(self, snapshot: StateSnapshot,
                         ch_outline: ChapterOutline) -> tuple[str, StateDiff]:
        """Original template-based chapter generation."""
        genre = snapshot.genre
        narrative = NARRATIVE_LIBRARY.get(genre, NARRATIVE_LIBRARY[DEFAULT_GENRE])
        self._rng.seed(hashlib.md5(
            f"{snapshot.project_id}_write_{ch_outline.chapter_index}".encode()
        ).hexdigest()[:8])

        chars = snapshot.characters.characters
        main_name = chars[0].name if chars else "主角"
        locations = list(snapshot.world.locations.keys())
        location = self._rng.choice(locations) if locations else "未知之地"
        prev_chapter = (
            snapshot.chapters.records[-1].content if snapshot.chapters.records else ""
        )

        goal = ch_outline.goal
        events = ch_outline.key_events
        char_actions = ch_outline.character_actions
        tension = ch_outline.tension
        outline_title = ch_outline.title

        paragraphs = []

        if outline_title:
            paragraphs.append(f"第{ch_outline.chapter_index}章，「{outline_title}」。")
        paragraphs.append(
            self._rng.choice(narrative["openings"])
            .replace("{主角}", main_name).replace("{地点}", location)
        )
        paragraphs.append(self._rng.choice(narrative["descriptions"]))
        if goal:
            paragraphs.append(f"这一章，{main_name}的目标明确——{goal}。")
        if events:
            for i, event in enumerate(events[:2]):
                event_template = self._rng.choice([
                    f"就在这时，{event}。",
                    f"关键转折出现——{event}。",
                    f"意料之外的变化发生了：{event}。",
                ])
                paragraphs.append(event_template)
        if char_actions:
            for action in char_actions:
                paragraphs.append(action)
        if len(chars) >= 2:
            dialogue = narrative["dialogues"][0].replace(
                "{name}", chars[1].name if len(chars) > 1 else "同伴"
            )
            paragraphs.append(dialogue)

        tension_texts = {
            "缓升": f"{main_name}稳步推进，每一步都扎实有力。",
            "稳步上升": f"局势逐渐明朗，{main_name}的实力正在稳步提升。",
            "急升": f"危机突然降临，{main_name}必须在最短时间内做出反应！",
            "高潮": f"决战时刻来临！{main_name}爆发出全部实力，与对手展开巅峰对决！",
            "巅峰": f"天地为之变色！{main_name}达到了前所未有的高度，命运在此刻改写！",
            "收束": f"尘埃落定，{main_name}回顾这一路走来，心中感慨万千。",
        }
        if tension in tension_texts:
            paragraphs.append(tension_texts[tension])

        if ch_outline.chapter_index > 1 and prev_chapter:
            paragraphs.append(self._build_continuity(prev_chapter, main_name))
        paragraphs.append(
            self._rng.choice(narrative["actions"]).replace("{主角}", main_name)
        )
        paragraphs.append(
            self._rng.choice(narrative["closings"])
            .replace("{主角}", main_name).replace("{地点}", location)
        )
        if goal:
            paragraphs.append(
                f"{main_name}心中明了——{goal}——这一目标，正在一步步变为现实。"
            )

        content = "\n\n".join(paragraphs)
        diff = self._compute_diff(snapshot, ch_outline)
        return content, diff

    def _llm_write(self, provider: ModelProvider,
                    snapshot: StateSnapshot,
                    ch_outline: ChapterOutline,
                    agent_brief: AgentBrief | None = None) -> str:
        """LLM-driven chapter generation using external model provider."""
        # Build a rich prompt from the outline and state
        genre = snapshot.genre
        chars = snapshot.characters.characters
        char_names = [c.name for c in chars]
        main_name = char_names[0] if char_names else "主角"
        locations = list(snapshot.world.locations.keys())
        prev_chapter = (
            snapshot.chapters.records[-1].content[:200]
            if snapshot.chapters.records else "无"
        )

        world_rules = snapshot.world.rules
        world_rules_str = "；".join(world_rules[:5]) if world_rules else "无"

        # Agent suggestions block
        agent_block = ""
        if agent_brief:
            agent_block = "\n\n## Agent协作建议\n"
            agent_block += agent_brief.to_prompt_block()

        prompt = f"""你是一位专业小说作家，正在创作一部{genre}小说。

## 本章大纲
- 章号: 第{ch_outline.chapter_index}章
- 标题: {ch_outline.title}
- 目标: {ch_outline.goal}
- 关键事件: {' → '.join(ch_outline.key_events[:4])}
- 角色行动: {'；'.join(ch_outline.character_actions[:4])}
- 节奏: {ch_outline.tension}

## 当前状态
- 已有角色: {', '.join(char_names)}
- 主角: {main_name}
- 可用地点: {', '.join(locations[:5])}
- 世界观规则: {world_rules_str}

## 上一章结尾(参考)
{prev_chapter[-150:]}
{agent_block}
请严格按照大纲创作第{ch_outline.chapter_index}章「{ch_outline.title}」。
要求：
1. 完整叙述，包含场景描写、角色互动、情节推进
2. 字数约500-800字
3. 体现{ch_outline.tension}的节奏感
4. 确保{main_name}在章中出场
5. 以适当的方式结尾，为下一章埋下伏笔"""

        system = f"你是一位专业的{genre}小说作家，擅长创作长篇连载小说。请严格按照章纲内容进行创作，不要随意偏离大纲设定。如有Agent建议，请酌情采纳以提高小说质量。"

        return provider.generate(prompt, system=system)

    def _build_continuity(self, prev: str, name: str) -> str:
        templates = [
            f"经历了之前的种种，{name}心中感慨万千。",
            f"自上一次的事件之后，{name}变得更加坚定了。",
            f"回想之前的经历，{name}对前路有了更清晰的认识。",
            f"上一次的教训让{name}成长了许多。",
        ]
        return self._rng.choice(templates)

    def _compute_diff(self, snapshot: StateSnapshot,
                       ch_outline: ChapterOutline) -> StateDiff:
        """Compute StateDiff from what the chapter outline describes will happen."""
        character_changes = []
        growth_states = ["刚刚起步", "逐渐成长", "历经磨练", "实力大增",
                          "突破自我", "达到巅峰", "登峰造极"]

        for i, c in enumerate(snapshot.characters.characters):
            state_idx = min(ch_outline.chapter_index // 3 + i, len(growth_states) - 1)
            new_state = growth_states[state_idx]
            if new_state != c.current_state:
                character_changes.append({
                    "char_id": c.char_id,
                    "new_state": new_state,
                })

        # Timeline events from outline
        main_name = snapshot.characters.characters[0].name if snapshot.characters.characters else "主角"
        timeline_events = [f"Ch.{ch_outline.chapter_index}: {ch_outline.goal}"]
        if ch_outline.key_events:
            timeline_events.extend(ch_outline.key_events)

        # World changes from accumulated rules
        world_changes = []
        accumulated_rules = snapshot.world.rules
        if ch_outline.chapter_index > 1 and len(accumulated_rules) < 6:
            extended = [
                f"随剧情推进，{ch_outline.goal[:15]}的规则逐渐展开",
            ]
            for r in extended:
                if r not in accumulated_rules:
                    world_changes.append(r)

        return StateDiff(
            chapter_index=ch_outline.chapter_index,
            character_changes=character_changes,
            timeline_events=timeline_events,
            world_changes=world_changes,
        )