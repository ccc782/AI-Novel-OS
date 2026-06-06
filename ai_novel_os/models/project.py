from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime
from enum import Enum


class ProjectStatus(str, Enum):
    DRAFT = "draft"
    GENERATING = "generating"
    WRITING = "writing"
    FINISHED = "finished"


class ProjectMode(str, Enum):
    AUTO = "auto"
    SEMI = "semi"


class AuditResult(str, Enum):
    PASS = "pass"
    FAIL = "fail"


class ChapterStatus(str, Enum):
    PLANNED = "planned"
    WRITING = "writing"
    AUDITING = "auditing"
    REVISING = "revising"
    DONE = "done"


@dataclass
class Project:
    id: str
    title: str
    input_seed: str
    status: ProjectStatus = ProjectStatus.DRAFT
    mode: ProjectMode = ProjectMode.AUTO
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class StoryOutline:
    project_id: str
    core_premise: str
    genre: str
    tone: str
    main_conflict: str
    world_setting_direction: str
    ending_direction: str
    major_themes: list[str] = field(default_factory=list)
    key_events_overview: list[str] = field(default_factory=list)
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class VolumeOutline:
    project_id: str
    volume_index: int
    title: str
    goal: str
    conflict: str
    key_events: list[str] = field(default_factory=list)
    character_changes: list[str] = field(default_factory=list)
    parent_story_outline_id: str = ""
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class ChapterOutline:
    project_id: str
    volume_index: int
    chapter_index: int
    title: str
    goal: str
    events: list[str] = field(default_factory=list)
    conflict: str = ""
    character_actions: dict[str, str] = field(default_factory=dict)
    timeline_position: str = ""
    parent_volume_index: int = -1
    status: ChapterStatus = ChapterStatus.PLANNED
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class CharacterInfo:
    id: str
    name: str
    age: str
    role: str
    personality: str
    background: str
    goals: list[str] = field(default_factory=list)
    abilities: list[str] = field(default_factory=list)
    current_state: str = ""
    growth_path: list[str] = field(default_factory=list)


@dataclass
class Relationship:
    from_char_id: str
    to_char_id: str
    relation_type: str
    description: str
    status: str = "neutral"


@dataclass
class WorldState:
    project_id: str
    world_rules: list[str] = field(default_factory=list)
    factions: dict[str, str] = field(default_factory=dict)
    locations: dict[str, str] = field(default_factory=dict)
    ability_system: dict[str, str] = field(default_factory=dict)
    version: int = 0


@dataclass
class CharacterState:
    project_id: str
    characters: dict[str, CharacterInfo] = field(default_factory=dict)
    relationships: list[Relationship] = field(default_factory=list)
    version: int = 0


@dataclass
class TimelineEvent:
    event_id: str
    chapter_key: str
    event_type: str
    description: str
    sequence_index: int
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class TimelineState:
    project_id: str
    events: list[TimelineEvent] = field(default_factory=list)
    version: int = 0


@dataclass
class ChapterContent:
    chapter_key: str
    title: str
    content: str
    word_count: int = 0


@dataclass
class ChapterStateData:
    chapter_key: str
    outline: Optional[ChapterOutline] = None
    content: Optional[ChapterContent] = None
    status: ChapterStatus = ChapterStatus.PLANNED
    audit_results: list[dict] = field(default_factory=list)
    revision_count: int = 0


@dataclass
class ChapterState:
    project_id: str
    chapters: dict[str, ChapterStateData] = field(default_factory=dict)
    version: int = 0


@dataclass
class Patch:
    patch_id: str
    chapter_key: str
    character_changes: dict[str, dict] = field(default_factory=dict)
    timeline_events: list[TimelineEvent] = field(default_factory=list)
    world_changes: dict[str, dict] = field(default_factory=dict)
    applied: bool = False
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())