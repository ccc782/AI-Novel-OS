from __future__ import annotations
import os
import json
from copy import deepcopy
from datetime import datetime
from typing import Optional
from models import (
    StateSnapshot, StateDiff, DiffStatus, WorldState, CharacterState,
    CharacterInfo, TimelineState, TimelineEntry, ChapterState, ChapterRecord,
    NovelOutline, VolumeOutline, ChapterOutline,
    CharacterGrowthTree, CharacterGrowthNode, StoryEvent, TimelineSystem,
    FactionState, WorldStateMachine,
)
from character_tree import CharacterTreeManager
from timeline_system import TimelineManager
from world_state_machine import WorldStateManager


STATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "projects")
os.makedirs(STATE_DIR, exist_ok=True)
TRASH_DIR = os.path.join(STATE_DIR, "trash")
os.makedirs(TRASH_DIR, exist_ok=True)


class StateEngine:
    """Diff-based state engine. All mutations go through StateDiff → merge."""

    def __init__(self):
        self._char_tree_mgr = CharacterTreeManager()
        self._timeline_mgr = TimelineManager()
        self._world_mgr = WorldStateManager()

    def _path(self, project_id: str) -> str:
        return os.path.join(STATE_DIR, f"{project_id}.json")

    def exists(self, project_id: str) -> bool:
        return os.path.exists(self._path(project_id))

    def trash_exists(self, project_id: str) -> bool:
        return os.path.exists(os.path.join(TRASH_DIR, f"{project_id}.json"))

    def trash(self, project_id: str) -> bool:
        """Move project to trash. Returns True if successful."""
        src = self._path(project_id)
        if not os.path.exists(src):
            return False
        dst = os.path.join(TRASH_DIR, f"{project_id}.json")
        os.renames(src, dst)
        return True

    def restore(self, project_id: str) -> bool:
        """Restore project from trash. Returns True if successful."""
        src = os.path.join(TRASH_DIR, f"{project_id}.json")
        if not os.path.exists(src):
            return False
        dst = self._path(project_id)
        os.renames(src, dst)
        return True

    def list_trash(self) -> list[dict]:
        """List all projects in trash."""
        import json as _json
        import glob as _glob
        items = []
        for fpath in _glob.glob(os.path.join(TRASH_DIR, "*.json")):
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    raw = _json.load(f)
                items.append({
                    "project_id": raw.get("project_id", ""),
                    "title": raw.get("title", ""),
                    "genre": raw.get("genre", ""),
                    "current_chapter": raw.get("current_chapter", 0),
                    "total_chapters_planned": raw.get("total_chapters_planned", 0),
                    "updated_at": raw.get("updated_at", ""),
                })
            except Exception:
                continue
        items.sort(key=lambda p: p.get("updated_at", ""), reverse=True)
        return items

    def empty_trash(self) -> int:
        """Permanently delete all trashed projects. Returns count deleted."""
        import glob as _glob
        count = 0
        for fpath in _glob.glob(os.path.join(TRASH_DIR, "*.json")):
            try:
                os.remove(fpath)
                count += 1
            except Exception:
                continue
        return count

    def load(self, project_id: str) -> StateSnapshot:
        path = self._path(project_id)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Project {project_id} not found")
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        return self._deserialize(raw)

    def save(self, snapshot: StateSnapshot):
        raw = self._serialize(snapshot)
        raw["updated_at"] = datetime.now().isoformat()
        with open(self._path(snapshot.project_id), "w", encoding="utf-8") as f:
            json.dump(raw, f, ensure_ascii=False, indent=2)

    def init_snapshot(self, project_id: str, title: str, seed: str,
                      genre: str, world: WorldState, characters: CharacterState,
                      story_outline: dict, total_chapters: int) -> StateSnapshot:
        now = datetime.now().isoformat()
        snapshot = StateSnapshot(
            project_id=project_id, title=title, seed=seed, genre=genre,
            total_chapters_planned=total_chapters, current_chapter=0,
            story_outline=story_outline, world=deepcopy(world),
            characters=deepcopy(characters), timeline=TimelineState(),
            chapters=ChapterState(), diff_log=[], created_at=now, updated_at=now,
        )
        # Initialize Phase 4 consistency engine fields
        snapshot.character_growth = self._char_tree_mgr.init_from_snapshot(snapshot)
        snapshot.timeline_system = self._timeline_mgr.init_from_snapshot(snapshot)
        snapshot.world_machine = self._world_mgr.init_from_snapshot(snapshot)
        return snapshot

    def merge_diff(self, snapshot: StateSnapshot, diff: StateDiff) -> StateSnapshot:
        if diff.status == DiffStatus.MERGED:
            return snapshot
        s = deepcopy(snapshot)
        for change in diff.character_changes:
            char = s.characters.find(change["char_id"])
            if char:
                new_state = change["new_state"]
                char.current_state = new_state
                if new_state not in char.state_history:
                    char.state_history.append(new_state)
        for event in diff.timeline_events:
            entry = self._find_or_create_timeline_entry(s.timeline, diff.chapter_index)
            if event not in entry.events:
                entry.events.append(event)
        for wc in diff.world_changes:
            if wc not in s.world.rules:
                s.world.rules.append(wc)
        s.diff_log.append(diff)
        diff.status = DiffStatus.MERGED
        s.updated_at = datetime.now().isoformat()
        return s

    def append_chapter(self, snapshot: StateSnapshot, record: ChapterRecord) -> StateSnapshot:
        s = deepcopy(snapshot)
        s.chapters.records.append(record)
        s.current_chapter = record.index
        s.updated_at = datetime.now().isoformat()
        return s

    def _find_or_create_timeline_entry(self, timeline: TimelineState,
                                         chapter: int) -> TimelineEntry:
        for e in timeline.entries:
            if e.chapter == chapter:
                return e
        entry = TimelineEntry(chapter=chapter)
        timeline.entries.append(entry)
        return entry

    def _serialize(self, s: StateSnapshot) -> dict:
        result = {
            "project_id": s.project_id, "title": s.title, "seed": s.seed,
            "genre": s.genre, "total_chapters_planned": s.total_chapters_planned,
            "current_chapter": s.current_chapter,
            "story_outline": s.story_outline,
            "world": {"rules": s.world.rules, "locations": s.world.locations},
            "characters": {
                "characters": [
                    {"char_id": c.char_id, "name": c.name, "role": c.role,
                     "personality": c.personality, "goals": c.goals,
                     "current_state": c.current_state,
                     "state_history": c.state_history}
                    for c in s.characters.characters
                ]
            },
            "timeline": {
                "entries": [
                    {"chapter": e.chapter, "events": e.events}
                    for e in s.timeline.entries
                ]
            },
            "chapters": {
                "records": [
                    self._serialize_record(r) for r in s.chapters.records
                ]
            },
            "diff_log": [
                {"chapter_index": d.chapter_index,
                 "character_changes": d.character_changes,
                 "timeline_events": d.timeline_events,
                 "world_changes": d.world_changes,
                 "status": d.status.value, "created_at": d.created_at}
                for d in s.diff_log
            ],
            "created_at": s.created_at, "updated_at": s.updated_at,
        }
        # Serialize outlines if present
        if s.novel_outline:
            result["novel_outline"] = {
                "title": s.novel_outline.title,
                "theme": s.novel_outline.theme,
                "main_plot": s.novel_outline.main_plot,
                "ending": s.novel_outline.ending,
                "genre": s.novel_outline.genre,
            }
        if s.volume_outlines:
            result["volume_outlines"] = [
                {
                    "volume_index": v.volume_index,
                    "title": v.title,
                    "description": v.description,
                    "chapter_range": list(v.chapter_range),
                    "theme": v.theme,
                    "goal": v.goal,
                    "key_events": v.key_events,
                    "character_development": v.character_development,
                } for v in s.volume_outlines
            ]
        if s.chapter_outlines:
            result["chapter_outlines"] = [
                {
                    "chapter_index": c.chapter_index,
                    "volume_index": c.volume_index,
                    "title": c.title,
                    "goal": c.goal,
                    "key_events": c.key_events,
                    "character_focus": c.character_focus,
                    "character_actions": c.character_actions,
                    "foreshadowing": c.foreshadowing,
                    "tension": c.tension,
                } for c in s.chapter_outlines
            ]
        # Phase 4: Consistency engine
        result["character_growth"] = [
            {
                "char_id": t.char_id,
                "name": t.name,
                "initial_traits": t.initial_traits,
                "growth_path": [
                    {
                        "chapter": n.chapter,
                        "power_level": n.power_level,
                        "state": n.state,
                        "key_development": n.key_development,
                        "relationships": n.relationships,
                    } for n in t.growth_path
                ],
            } for t in s.character_growth
        ]
        result["timeline_system"] = {
            "story_day": s.timeline_system.story_day,
            "events": [
                {
                    "event_id": e.event_id,
                    "chapter": e.chapter,
                    "title": e.title,
                    "description": e.description,
                    "causes": e.causes,
                    "effects": e.effects,
                    "characters_involved": e.characters_involved,
                    "location": e.location,
                } for e in s.timeline_system.events
            ],
        }
        result["world_machine"] = {
            "factions": [
                {
                    "name": f.name,
                    "alignment": f.alignment,
                    "power_level": f.power_level,
                    "relationships": f.relationships,
                    "controlled_locations": f.controlled_locations,
                    "current_goal": f.current_goal,
                } for f in s.world_machine.factions
            ],
            "map_state": s.world_machine.map_state,
            "active_rules": s.world_machine.active_rules,
            "rule_history": s.world_machine.rule_history,
            "locations": s.world_machine.locations,
        }
        return result

    def _serialize_record(self, r: ChapterRecord) -> dict:
        return {
            "index": r.index, "title": r.title, "content": r.content,
            "word_count": r.word_count,
            "chapter_plan": {
                "chapter_index": r.chapter_plan.chapter_index,
                "chapter_goal": r.chapter_plan.chapter_goal,
                "key_events": r.chapter_plan.key_events,
                "character_actions": r.chapter_plan.character_actions,
                "tension_curve": r.chapter_plan.tension_curve,
                "foreshadowing": r.chapter_plan.foreshadowing,
                "stage_theme": r.chapter_plan.stage_theme,
                "stage_conflict": r.chapter_plan.stage_conflict,
            } if r.chapter_plan else None,
            "audit_result": {
                "status": r.audit_result.status.value,
                "chapter_index": r.audit_result.chapter_index,
                "issues": r.audit_result.issues,
                "fix_suggestions": r.audit_result.fix_suggestions,
                "checks_detail": r.audit_result.checks_detail,
            } if r.audit_result else None,
            "diff": {
                "chapter_index": r.diff.chapter_index,
                "character_changes": r.diff.character_changes,
                "timeline_events": r.diff.timeline_events,
                "world_changes": r.diff.world_changes,
                "status": r.diff.status.value,
            } if r.diff else None,
            "generated_at": r.generated_at,
        }

    def _deserialize(self, raw: dict) -> StateSnapshot:
        from models import ChapterPlan, AuditResult, AuditStatus
        world_raw = raw.get("world", {})
        chars_raw = raw.get("characters", {})
        tl_raw = raw.get("timeline", {})
        ch_raw = raw.get("chapters", {})

        world = WorldState(
            rules=world_raw.get("rules", []),
            locations=world_raw.get("locations", {}),
        )
        characters = CharacterState(
            characters=[
                CharacterInfo(
                    char_id=c["char_id"], name=c["name"], role=c["role"],
                    personality=c["personality"], goals=c.get("goals", []),
                    current_state=c.get("current_state", ""),
                    state_history=c.get("state_history", []),
                ) for c in chars_raw.get("characters", [])
            ]
        )
        timeline = TimelineState(
            entries=[
                TimelineEntry(chapter=e["chapter"], events=e.get("events", []))
                for e in tl_raw.get("entries", [])
            ]
        )
        records = []
        for r in ch_raw.get("records", []):
            plan = None
            if r.get("chapter_plan"):
                p = r["chapter_plan"]
                plan = ChapterPlan(
                    chapter_index=p["chapter_index"], chapter_goal=p["chapter_goal"],
                    key_events=p.get("key_events", []),
                    character_actions=p.get("character_actions", []),
                    tension_curve=p.get("tension_curve", ""),
                    foreshadowing=p.get("foreshadowing", ""),
                    stage_theme=p.get("stage_theme", ""),
                    stage_conflict=p.get("stage_conflict", ""),
                )
            audit = None
            if r.get("audit_result"):
                a = r["audit_result"]
                audit = AuditResult(
                    status=AuditStatus(a["status"]),
                    chapter_index=a["chapter_index"],
                    issues=a.get("issues", []),
                    fix_suggestions=a.get("fix_suggestions", []),
                    checks_detail=a.get("checks_detail", {}),
                )
            diff = None
            if r.get("diff"):
                d = r["diff"]
                diff = StateDiff(
                    chapter_index=d["chapter_index"],
                    character_changes=d.get("character_changes", []),
                    timeline_events=d.get("timeline_events", []),
                    world_changes=d.get("world_changes", []),
                    status=DiffStatus(d.get("status", "pending")),
                )
            records.append(ChapterRecord(
                index=r["index"], title=r["title"], content=r["content"],
                word_count=r.get("word_count", 0), chapter_plan=plan,
                audit_result=audit, diff=diff,
                generated_at=r.get("generated_at", ""),
            ))

        diff_log = []
        for d in raw.get("diff_log", []):
            diff_log.append(StateDiff(
                chapter_index=d["chapter_index"],
                character_changes=d.get("character_changes", []),
                timeline_events=d.get("timeline_events", []),
                world_changes=d.get("world_changes", []),
                status=DiffStatus(d.get("status", "pending")),
                created_at=d.get("created_at", ""),
            ))

        return StateSnapshot(
            project_id=raw["project_id"], title=raw["title"], seed=raw["seed"],
            genre=raw["genre"],
            total_chapters_planned=raw["total_chapters_planned"],
            current_chapter=raw["current_chapter"],
            story_outline=raw.get("story_outline", {}),
            world=world, characters=characters, timeline=timeline,
            chapters=ChapterState(records=records),
            diff_log=diff_log,
            novel_outline=self._deserialize_novel_outline(raw.get("novel_outline")),
            volume_outlines=self._deserialize_volume_outlines(raw.get("volume_outlines", [])),
            chapter_outlines=self._deserialize_chapter_outlines(raw.get("chapter_outlines", [])),
            # Phase 4: Consistency engine
            character_growth=self._deserialize_character_growth(raw.get("character_growth", [])),
            timeline_system=self._deserialize_timeline_system(raw.get("timeline_system")),
            world_machine=self._deserialize_world_machine(raw.get("world_machine")),
            created_at=raw.get("created_at", ""),
            updated_at=raw.get("updated_at", ""),
        )

    @staticmethod
    def _deserialize_novel_outline(raw: dict | None) -> Optional[NovelOutline]:
        if not raw:
            return None
        return NovelOutline(
            title=raw.get("title", ""),
            theme=raw.get("theme", ""),
            main_plot=raw.get("main_plot", ""),
            ending=raw.get("ending", ""),
            genre=raw.get("genre", ""),
        )

    @staticmethod
    def _deserialize_volume_outlines(raw: list) -> list[VolumeOutline]:
        return [
            VolumeOutline(
                volume_index=v.get("volume_index", 0),
                title=v.get("title", ""),
                description=v.get("description", ""),
                chapter_range=tuple(v.get("chapter_range", [0, 0])),
                theme=v.get("theme", ""),
                goal=v.get("goal", ""),
                key_events=v.get("key_events", []),
                character_development=v.get("character_development", []),
            ) for v in raw
        ]

    @staticmethod
    def _deserialize_chapter_outlines(raw: list) -> list[ChapterOutline]:
        return [
            ChapterOutline(
                chapter_index=c.get("chapter_index", 0),
                volume_index=c.get("volume_index", 0),
                title=c.get("title", ""),
                goal=c.get("goal", ""),
                key_events=c.get("key_events", []),
                character_focus=c.get("character_focus", ""),
                character_actions=c.get("character_actions", []),
                foreshadowing=c.get("foreshadowing", ""),
                tension=c.get("tension", ""),
            ) for c in raw
        ]

    # ── Phase 4: Consistency Engine Deserialization ──

    @staticmethod
    def _deserialize_character_growth(raw: list) -> list[CharacterGrowthTree]:
        return [
            CharacterGrowthTree(
                char_id=t.get("char_id", ""),
                name=t.get("name", ""),
                initial_traits=t.get("initial_traits", {}),
                growth_path=[
                    CharacterGrowthNode(
                        chapter=n.get("chapter", 0),
                        power_level=n.get("power_level", 50),
                        state=n.get("state", ""),
                        key_development=n.get("key_development", ""),
                        relationships=n.get("relationships", {}),
                    ) for n in t.get("growth_path", [])
                ],
            ) for t in raw
        ]

    @staticmethod
    def _deserialize_timeline_system(raw: dict | None) -> TimelineSystem:
        if not raw:
            return TimelineSystem()
        return TimelineSystem(
            story_day=raw.get("story_day", 1),
            events=[
                StoryEvent(
                    event_id=e.get("event_id", ""),
                    chapter=e.get("chapter", 0),
                    title=e.get("title", ""),
                    description=e.get("description", ""),
                    causes=e.get("causes", []),
                    effects=e.get("effects", []),
                    characters_involved=e.get("characters_involved", []),
                    location=e.get("location", ""),
                ) for e in raw.get("events", [])
            ],
        )

    @staticmethod
    def _deserialize_world_machine(raw: dict | None) -> WorldStateMachine:
        if not raw:
            return WorldStateMachine()
        return WorldStateMachine(
            factions=[
                FactionState(
                    name=f.get("name", ""),
                    alignment=f.get("alignment", "neutral"),
                    power_level=f.get("power_level", 50),
                    relationships=f.get("relationships", {}),
                    controlled_locations=f.get("controlled_locations", []),
                    current_goal=f.get("current_goal", ""),
                ) for f in raw.get("factions", [])
            ],
            map_state=raw.get("map_state", {}),
            active_rules=raw.get("active_rules", []),
            rule_history=raw.get("rule_history", []),
            locations=raw.get("locations", {}),
        )