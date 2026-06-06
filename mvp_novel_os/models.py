from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime
from enum import Enum


class AuditStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"


class DiffStatus(str, Enum):
    PENDING = "pending"
    MERGED = "merged"


@dataclass
class ChapterPlan:
    chapter_index: int
    chapter_goal: str
    key_events: list[str] = field(default_factory=list)
    character_actions: list[dict] = field(default_factory=list)
    tension_curve: str = ""
    foreshadowing: str = ""
    stage_theme: str = ""
    stage_conflict: str = ""


@dataclass
class AuditResult:
    status: AuditStatus
    chapter_index: int
    issues: list[str] = field(default_factory=list)
    fix_suggestions: list[str] = field(default_factory=list)
    checks_detail: dict = field(default_factory=dict)


@dataclass
class StateDiff:
    chapter_index: int
    character_changes: list[dict] = field(default_factory=list)
    timeline_events: list[str] = field(default_factory=list)
    world_changes: list[str] = field(default_factory=list)
    status: DiffStatus = DiffStatus.PENDING
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class WorldState:
    rules: list[str] = field(default_factory=list)
    locations: dict[str, str] = field(default_factory=dict)


@dataclass
class CharacterInfo:
    char_id: str
    name: str
    role: str
    personality: str
    goals: list[str] = field(default_factory=list)
    current_state: str = ""
    state_history: list[str] = field(default_factory=list)


@dataclass
class CharacterState:
    characters: list[CharacterInfo] = field(default_factory=list)

    def find(self, char_id: str) -> Optional[CharacterInfo]:
        for c in self.characters:
            if c.char_id == char_id:
                return c
        return None

    def find_by_name(self, name: str) -> Optional[CharacterInfo]:
        for c in self.characters:
            if c.name == name:
                return c
        return None


@dataclass
class TimelineEntry:
    chapter: int
    events: list[str] = field(default_factory=list)


@dataclass
class TimelineState:
    entries: list[TimelineEntry] = field(default_factory=list)

    @property
    def event_count(self) -> int:
        return sum(len(e.events) for e in self.entries)


@dataclass
class ChapterRecord:
    index: int
    title: str
    content: str
    word_count: int = 0
    chapter_plan: Optional[ChapterPlan] = None
    audit_result: Optional[AuditResult] = None
    diff: Optional[StateDiff] = None
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class ChapterState:
    records: list[ChapterRecord] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.records)


@dataclass
class NovelOutline:
    title: str
    theme: str
    main_plot: str
    ending: str
    genre: str


@dataclass
class VolumeOutline:
    volume_index: int
    title: str
    description: str
    chapter_range: tuple  # (start, end)
    theme: str
    goal: str = ""
    key_events: list[str] = field(default_factory=list)
    character_development: list[str] = field(default_factory=list)


@dataclass
class ChapterOutline:
    chapter_index: int
    volume_index: int
    title: str
    goal: str
    key_events: list[str] = field(default_factory=list)
    character_focus: str = ""
    character_actions: list[str] = field(default_factory=list)
    foreshadowing: str = ""
    tension: str = ""


# ═══════════════════════════════════════════════════════
#  Phase 4: Consistency Engine Data Models
# ═══════════════════════════════════════════════════════

@dataclass
class CharacterGrowthNode:
    """A single node in a character's growth tree."""
    chapter: int
    power_level: int = 50            # 1-100
    state: str = ""                  # current situation / status
    key_development: str = ""        # what happened this chapter
    relationships: dict[str, str] = field(default_factory=dict)  # char_name -> relation


@dataclass
class CharacterGrowthTree:
    """Tracks one character's full growth path across chapters."""
    char_id: str
    name: str
    initial_traits: dict = field(default_factory=dict)  # {trait: value} at start
    growth_path: list[CharacterGrowthNode] = field(default_factory=list)

    @property
    def last_node(self) -> CharacterGrowthNode | None:
        return self.growth_path[-1] if self.growth_path else None

    @property
    def power_trend(self) -> str:
        """rising / stable / declining / unknown"""
        if len(self.growth_path) < 3:
            return "unknown"
        recent = self.growth_path[-3:]
        vals = [n.power_level for n in recent]
        if vals[-1] > vals[0] + 5:
            return "rising"
        if vals[-1] < vals[0] - 5:
            return "declining"
        return "stable"


@dataclass
class StoryEvent:
    """A single story event with causal links."""
    event_id: str
    chapter: int
    title: str
    description: str
    causes: list[str] = field(default_factory=list)      # event_ids
    effects: list[str] = field(default_factory=list)      # event_ids
    characters_involved: list[str] = field(default_factory=list)
    location: str = ""


@dataclass
class TimelineSystem:
    """Enhanced timeline with causal tracking and story time."""
    events: list[StoryEvent] = field(default_factory=list)
    story_day: int = 1  # in-story day counter

    @property
    def event_count(self) -> int:
        return len(self.events)


@dataclass
class FactionState:
    """A faction/organization in the story world."""
    name: str
    alignment: str = "neutral"         # good / neutral / evil
    power_level: int = 50              # 1-100
    relationships: dict[str, str] = field(default_factory=dict)  # faction_name -> relation
    controlled_locations: list[str] = field(default_factory=list)
    current_goal: str = ""


@dataclass
class WorldStateMachine:
    """Tracks world changes: factions, map, active rules."""
    factions: list[FactionState] = field(default_factory=list)
    map_state: dict[str, str] = field(default_factory=dict)   # location -> controller
    active_rules: list[str] = field(default_factory=list)
    rule_history: list[dict] = field(default_factory=list)     # {chapter, rule, change}
    locations: dict[str, str] = field(default_factory=dict)    # name -> description


@dataclass
class StateSnapshot:
    project_id: str
    title: str
    seed: str
    genre: str
    total_chapters_planned: int
    current_chapter: int
    story_outline: dict
    world: WorldState
    characters: CharacterState
    timeline: TimelineState
    chapters: ChapterState
    diff_log: list[StateDiff] = field(default_factory=list)
    novel_outline: Optional[NovelOutline] = None
    volume_outlines: list[VolumeOutline] = field(default_factory=list)
    chapter_outlines: list[ChapterOutline] = field(default_factory=list)
    # Phase 4: Consistency Engine
    character_growth: list[CharacterGrowthTree] = field(default_factory=list)
    timeline_system: TimelineSystem = field(default_factory=TimelineSystem)
    world_machine: WorldStateMachine = field(default_factory=WorldStateMachine)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())