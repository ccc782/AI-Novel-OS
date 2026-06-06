"""Agent Legion — Specialized narrative agents for high-quality novel generation.

Each agent provides domain-specific analysis and suggestions to enrich the
Writer's input. The SquadOrchestrator coordinates all agents and produces a
unified agent_brief dict consumed by the Writer's LLM prompt.

Agents:
  - PlotAgent:      Plot twists, pacing, dramatic structure
  - CharacterAgent: Character arcs, interactions, development consistency
  - WorldAgent:     World-building opportunities, rule consistency
  - ForeshadowingAgent:  Foreshadowing setup/callback tracking
  - MarketAgent:    Genre-appropriate patterns, reader expectation management
"""
from __future__ import annotations
import copy
import random
from dataclasses import dataclass, field
from typing import Any
from models import StateSnapshot, ChapterOutline


# ── Data Models ──

@dataclass
class AgentNote:
    """A single suggestion from an agent."""
    source: str
    category: str
    content: str
    priority: str = "normal"  # high / normal / low


@dataclass
class AgentBrief:
    """Unified output from all agents, passed to the Writer."""
    plot_suggestions: list[AgentNote] = field(default_factory=list)
    character_suggestions: list[AgentNote] = field(default_factory=list)
    world_suggestions: list[AgentNote] = field(default_factory=list)
    foreshadowing_notes: list[AgentNote] = field(default_factory=list)
    market_notes: list[AgentNote] = field(default_factory=list)

    def to_prompt_block(self) -> str:
        """Format all agent notes into a prompt block for the Writer LLM."""
        sections = []
        if self.plot_suggestions:
            lines = "\n".join(f"  - [{n.priority}] {n.content}" for n in self.plot_suggestions[:3])
            sections.append(f"## 剧情Agent建议\n{lines}")
        if self.character_suggestions:
            lines = "\n".join(f"  - [{n.priority}] {n.content}" for n in self.character_suggestions[:3])
            sections.append(f"## 角色Agent建议\n{lines}")
        if self.world_suggestions:
            lines = "\n".join(f"  - [{n.priority}] {n.content}" for n in self.world_suggestions[:3])
            sections.append(f"## 世界观Agent建议\n{lines}")
        if self.foreshadowing_notes:
            lines = "\n".join(f"  - [{n.priority}] {n.content}" for n in self.foreshadowing_notes[:2])
            sections.append(f"## 伏笔Agent提示\n{lines}")
        if self.market_notes:
            lines = "\n".join(f"  - [{n.priority}] {n.content}" for n in self.market_notes[:2])
            sections.append(f"## 市场Agent提示\n{lines}")
        return "\n\n".join(sections)

    def __bool__(self) -> bool:
        return bool(self.plot_suggestions or self.character_suggestions or
                     self.world_suggestions or self.foreshadowing_notes or
                     self.market_notes)


# ── Base Agent ──

class BaseAgent:
    """Common base for all squad agents."""
    def __init__(self):
        self._rng = random.Random()

    def plan(self, snapshot: StateSnapshot,
             ch_outline: ChapterOutline) -> list[AgentNote]:
        """Analyze and return suggestions for the next chapter."""
        return []

    def update(self, snapshot: StateSnapshot,
               ch_outline: ChapterOutline, content: str) -> None:
        """Post-generation update (override in subclasses that need persistence)."""
        pass


# ── PlotAgent ──

class PlotAgent(BaseAgent):
    """Analyzes plot structure, suggests twists and pacing improvements."""

    def plan(self, snapshot: StateSnapshot,
             ch_outline: ChapterOutline) -> list[AgentNote]:
        notes = []
        total = snapshot.total_chapters_planned
        curr = ch_outline.chapter_index

        # 1. Check if we are at a natural twist point
        twist_intervals = max(1, total // 5)
        if curr % twist_intervals == 0 and curr > 0:
            notes.append(AgentNote(
                source="PlotAgent",
                category="plot_twist",
                content=f"本章处于关键转折点(第{curr}章/共{total}章)，建议加入反转或重大发现。",
                priority="high",
            ))

        # 2. Check if the tension is building toward a climax
        progress = curr / total
        if 0.6 <= progress <= 0.8:
            notes.append(AgentNote(
                source="PlotAgent",
                category="tension_build",
                content=f"故事已推进到{progress:.0%}，建议加速节奏，为最终高潮做铺垫。",
                priority="high",
            ))
        elif progress > 0.9:
            notes.append(AgentNote(
                source="PlotAgent",
                category="finale",
                content="故事接近尾声，建议将主要线索收束，准备结局。",
                priority="high",
            ))
        elif progress < 0.3:
            notes.append(AgentNote(
                source="PlotAgent",
                category="setup",
                content="故事仍在早期阶段，建议埋设世界观线索和角色关系伏笔。",
                priority="normal",
            ))

        # 3. Evaluate character action count from outline
        if ch_outline.key_events and len(ch_outline.key_events) < 2:
            notes.append(AgentNote(
                source="PlotAgent",
                category="event_density",
                content="本章关键事件较少，可考虑增加一个次要冲突或支线事件。",
                priority="normal",
            ))

        return notes


# ── CharacterAgent ──

class CharacterAgent(BaseAgent):
    """Manages character arc consistency and interaction opportunities."""

    # In-memory per-project character focus tracking
    _focus_counters: dict[str, dict[str, int]] = {}

    def plan(self, snapshot: StateSnapshot,
             ch_outline: ChapterOutline) -> list[AgentNote]:
        notes = []
        chars = snapshot.characters.characters
        pid = snapshot.project_id
        if pid not in self._focus_counters:
            self._focus_counters[pid] = {}

        counters = self._focus_counters[pid]

        # Track how many chapters since each character was featured
        for c in chars:
            counters[c.char_id] = counters.get(c.char_id, 0) + 1

        # Find characters who haven't appeared recently
        for c in chars:
            if counters.get(c.char_id, 0) >= 4 and c.name != (chars[0].name if chars else ""):
                notes.append(AgentNote(
                    source="CharacterAgent",
                    category="reappearance",
                    content=f"角色「{c.name}」已{counters[c.char_id]}章未重点描写，建议在本章安排其出场或提及。",
                    priority="normal",
                ))
                # Reset counter after suggesting
                counters[c.char_id] = 0
                break

        # Check if we have relationship data from character_tree
        if hasattr(snapshot, 'character_growth') and snapshot.character_growth:
            for tree in snapshot.character_growth:
                if hasattr(tree, 'relationships') and tree.relationships:
                    for rel_name, rel_state in tree.relationships.items():
                        if "冲突" in rel_state or "冷战" in rel_state:
                            notes.append(AgentNote(
                                source="CharacterAgent",
                                category="relationship",
                                content=f"角色「{tree.name}」与「{rel_name}」当前关系为「{rel_state}」，建议在本章延续或缓解。",
                                priority="high",
                            ))
                            break
                    break

        # Arc progression check
        if chars:
            main = chars[0]
            growth_stages = ["刚刚起步", "逐渐成长", "历经磨练", "实力大增",
                             "突破自我", "达到巅峰", "登峰造极"]
            expected_idx = min(ch_outline.chapter_index // 3, len(growth_stages) - 1)
            current_state = getattr(main, 'current_state', growth_stages[0])
            if current_state != growth_stages[expected_idx]:
                notes.append(AgentNote(
                    source="CharacterAgent",
                    category="arc_progression",
                    content=f"主角「{main.name}」当前状态为「{current_state}」，建议向「{growth_stages[expected_idx]}」过渡以推进成长弧线。",
                    priority="normal",
                ))

        return notes

    def update(self, snapshot: StateSnapshot,
               ch_outline: ChapterOutline, content: str) -> None:
        """Reset focus counter for characters that appeared in this chapter."""
        pid = snapshot.project_id
        if pid not in self._focus_counters:
            return
        # If this chapter's content mentions a character, reset their counter
        for cid in list(self._focus_counters[pid].keys()):
            char_obj = next(
                (c for c in snapshot.characters.characters if c.char_id == cid),
                None
            )
            if char_obj and char_obj.name in content:
                self._focus_counters[pid][cid] = 0


# ── WorldAgent ──

class WorldAgent(BaseAgent):
    """Suggests world-building opportunities and flags rule conflicts."""

    def plan(self, snapshot: StateSnapshot,
             ch_outline: ChapterOutline) -> list[AgentNote]:
        notes = []
        world = snapshot.world
        curr = ch_outline.chapter_index
        total = snapshot.total_chapters_planned

        # 1. Suggest introducing new locations at appropriate intervals
        loc_count = len(world.locations)
        available_locations = list(world.locations.keys())
        if available_locations and curr % 3 == 0 and loc_count < 8:
            location_hint = self._rng.choice(available_locations)
            notes.append(AgentNote(
                source="WorldAgent",
                category="location_depth",
                content=f"可以深入描写「{location_hint}」的场景细节和人文风貌。",
                priority="normal",
            ))

        # 2. World machine faction state check
        if hasattr(snapshot, 'world_machine') and snapshot.world_machine:
            wm = snapshot.world_machine
            if hasattr(wm, 'factions') and wm.factions:
                for fac in wm.factions:
                    if hasattr(fac, 'power_level') and fac.power_level < 30:
                        notes.append(AgentNote(
                            source="WorldAgent",
                            category="faction_power",
                            content=f"势力「{fac.name}」当前实力较低({fac.power_level})，可考虑在本章描写其发展或困境。",
                            priority="normal",
                        ))

        # 3. Rule density check
        rule_count = len(world.rules)
        if curr > 1 and rule_count < 3 and curr <= total // 2:
            notes.append(AgentNote(
                source="WorldAgent",
                category="rule_introduction",
                content="世界观规则较少，建议在本章通过剧情揭示一条新规则。",
                priority="high",
            ))

        return notes


# ── ForeshadowingAgent ──

@dataclass
class ForeshadowingRecord:
    chapter_index: int
    description: str
    is_resolved: bool = False
    resolve_chapter: int | None = None


class ForeshadowingAgent(BaseAgent):
    """Tracks foreshadowing setups and suggests callbacks/payoffs."""

    def __init__(self):
        super().__init__()
        self._records: dict[str, list[ForeshadowingRecord]] = {}

    def _get_records(self, pid: str) -> list[ForeshadowingRecord]:
        if pid not in self._records:
            self._records[pid] = []
        return self._records[pid]

    def plan(self, snapshot: StateSnapshot,
             ch_outline: ChapterOutline) -> list[AgentNote]:
        notes = []
        pid = snapshot.project_id
        records = self._get_records(pid)
        total = snapshot.total_chapters_planned
        curr = ch_outline.chapter_index

        # Suggest resolving old foreshadowing
        unresolved = [r for r in records if not r.is_resolved]
        for rec in unresolved:
            distance = curr - rec.chapter_index
            if distance >= total // 4 and distance > 3:
                notes.append(AgentNote(
                    source="ForeshadowingAgent",
                    category="callback_due",
                    content=f"第{rec.chapter_index}章埋下的伏笔「{rec.description[:20]}...」已过{distance}章，建议在本章或近期进行呼应/回收。",
                    priority="high",
                ))

        # Create new foreshadowing from outline events
        if ch_outline.key_events:
            event = ch_outline.key_events[-1]
            if len(event) > 8:
                records.append(ForeshadowingRecord(
                    chapter_index=curr,
                    description=event[:60],
                    is_resolved=False,
                ))

        return notes

    def update(self, snapshot: StateSnapshot,
               ch_outline: ChapterOutline, content: str) -> None:
        """Mark foreshadowing as resolved if the content addresses it."""
        pid = snapshot.project_id
        records = self._get_records(pid)
        for rec in records:
            if not rec.is_resolved:
                # Check if content mentions the foreshadowing description
                if rec.description[:20] in content:
                    rec.is_resolved = True
                    rec.resolve_chapter = ch_outline.chapter_index


# ── MarketAgent ──

MARKET_TIPS = {
    "修仙": [
        "当前章节应包含实力突破或功法领悟，满足读者成长期待。",
        "建议加入修炼场景或境界提升的描写，保持升级节奏。",
        "可以在本章安排一场战斗或对决，维持读者兴奋度。",
        "考虑引入稀有资源或秘境，增加探索感。",
        "主角的修炼速度要适中——上升趋势但不突兀。",
    ],
    "都市": [
        "建议加入日常感的生活场景，平衡紧张情节。",
        "职场或校园场景有助于拉近读者距离。",
        "角色之间的关系推进是都市文的核心爽点。",
        "本章可安排一个现实矛盾或社会议题的呈现。",
        "保持快节奏、强冲突、多反转的叙事风格。",
    ],
    "科幻": [
        "建议在前半章展示科技奇观，后半章揭示深层矛盾。",
        "科幻与人文关怀结合，避免纯技术堆砌。",
        "本章可以揭示一个新科技或设定，拓展世界观。",
        "人工智能、外星文明、时间悖论是热门题材。",
        "保持逻辑自洽，科技设定应有内在一致性。",
    ],
}

# Genre-agnostic tips
GENERIC_TIPS = [
    "建议以冲突或悬念开头，快速抓住读者注意力。",
    "章末留钩子——一个未解之谜或悬念，驱动读者继续看。",
    "每章至少有一个「爽点」或「情绪高点」。",
    "对话不要过长，控制在3-5轮为宜。",
    "避免信息 dump，通过角色互动自然展露设定。",
    "平衡描写、对话、行动的比例，保持节奏感。",
    "章节之间要有因果连贯性，避免割裂感。",
]


class MarketAgent(BaseAgent):
    """Provides genre-specific market insights and pacing guidance."""

    def plan(self, snapshot: StateSnapshot,
             ch_outline: ChapterOutline) -> list[AgentNote]:
        notes = []
        genre = snapshot.genre
        curr = ch_outline.chapter_index

        # Genre-specific tip
        genre_tips = MARKET_TIPS.get(genre, [])
        if genre_tips:
            tip = self._rng.choice(genre_tips)
            notes.append(AgentNote(
                source="MarketAgent",
                category="genre_pattern",
                content=tip,
                priority="high",
            ))

        # Generic tip for chapter structure
        if curr % 2 == 0:
            generic = self._rng.choice(GENERIC_TIPS)
            notes.append(AgentNote(
                source="MarketAgent",
                category="reader_expectation",
                content=generic,
                priority="normal",
            ))

        # Pacing advice based on progress
        progress = curr / snapshot.total_chapters_planned
        if progress < 0.2:
            notes.append(AgentNote(
                source="MarketAgent",
                category="pacing",
                content="故事初期(前20%)重点建立吸引力和代入感，让读者快速入戏。",
                priority="normal",
            ))
        elif 0.2 <= progress < 0.5:
            notes.append(AgentNote(
                source="MarketAgent",
                category="pacing",
                content="发展期(20%-50%)需要定期抛出小高潮，维持读者追更动力。",
                priority="normal",
            ))

        return notes


# ── SquadOrchestrator ──

class SquadOrchestrator:
    """Orchestrates all agents and produces an enriched brief for the Writer."""

    def __init__(self):
        self._agents: dict[str, BaseAgent] = {
            "plot": PlotAgent(),
            "character": CharacterAgent(),
            "world": WorldAgent(),
            "foreshadowing": ForeshadowingAgent(),
            "market": MarketAgent(),
        }

    @property
    def agents(self) -> dict[str, BaseAgent]:
        return self._agents

    def plan(self, snapshot: StateSnapshot,
             ch_outline: ChapterOutline) -> AgentBrief:
        """Collect suggestions from all agents for the next chapter."""
        brief = AgentBrief()
        for name, agent in self._agents.items():
            notes = agent.plan(snapshot, ch_outline)
            if name == "plot":
                brief.plot_suggestions = notes
            elif name == "character":
                brief.character_suggestions = notes
            elif name == "world":
                brief.world_suggestions = notes
            elif name == "foreshadowing":
                brief.foreshadowing_notes = notes
            elif name == "market":
                brief.market_notes = notes
        return brief

    def update(self, snapshot: StateSnapshot,
               ch_outline: ChapterOutline, content: str) -> None:
        """Post-generation update for all agents that need it."""
        for agent in self._agents.values():
            try:
                agent.update(snapshot, ch_outline, content)
            except Exception:
                pass  # Agent update failures should not crash generation

    def get_agent_stats(self, pid: str) -> dict[str, Any]:
        """Return agent state info for reporting."""
        stats = {}
        foreshadowing = self._agents.get("foreshadowing")
        if foreshadowing:
            records = foreshadowing._records.get(pid, [])
            stats["foreshadowing"] = {
                "total": len(records),
                "resolved": sum(1 for r in records if r.is_resolved),
            }
        return stats