from __future__ import annotations
import os
import sqlite3
import json
from datetime import datetime
from typing import Optional
from models.project import (
    Project, ProjectStatus, ProjectMode,
    StoryOutline, VolumeOutline, ChapterOutline, ChapterStatus,
    WorldState, CharacterState, TimelineState, ChapterState, ChapterStateData,
    CharacterInfo, Relationship, TimelineEvent, ChapterContent, Patch,
)


class Database:
    def __init__(self, db_path: str):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db_path = db_path
        self._init_db()

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init_db(self):
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    input_seed TEXT NOT NULL,
                    status TEXT DEFAULT 'draft',
                    mode TEXT DEFAULT 'auto',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS story_outlines (
                    project_id TEXT PRIMARY KEY,
                    core_premise TEXT,
                    genre TEXT,
                    tone TEXT,
                    main_conflict TEXT,
                    world_setting_direction TEXT,
                    ending_direction TEXT,
                    major_themes TEXT,
                    key_events_overview TEXT,
                    generated_at TEXT,
                    FOREIGN KEY (project_id) REFERENCES projects(id)
                );

                CREATE TABLE IF NOT EXISTS volume_outlines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id TEXT NOT NULL,
                    volume_index INTEGER NOT NULL,
                    title TEXT,
                    goal TEXT,
                    conflict TEXT,
                    key_events TEXT,
                    character_changes TEXT,
                    parent_story_outline_id TEXT,
                    generated_at TEXT,
                    UNIQUE(project_id, volume_index),
                    FOREIGN KEY (project_id) REFERENCES projects(id)
                );

                CREATE TABLE IF NOT EXISTS chapter_outlines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id TEXT NOT NULL,
                    volume_index INTEGER NOT NULL,
                    chapter_index INTEGER NOT NULL,
                    title TEXT,
                    goal TEXT,
                    events TEXT,
                    conflict TEXT,
                    character_actions TEXT,
                    timeline_position TEXT,
                    parent_volume_index INTEGER DEFAULT -1,
                    status TEXT DEFAULT 'planned',
                    generated_at TEXT,
                    UNIQUE(project_id, volume_index, chapter_index),
                    FOREIGN KEY (project_id) REFERENCES projects(id)
                );

                CREATE TABLE IF NOT EXISTS world_states (
                    project_id TEXT PRIMARY KEY,
                    world_rules TEXT,
                    factions TEXT,
                    locations TEXT,
                    ability_system TEXT,
                    version INTEGER DEFAULT 0,
                    FOREIGN KEY (project_id) REFERENCES projects(id)
                );

                CREATE TABLE IF NOT EXISTS character_states (
                    project_id TEXT PRIMARY KEY,
                    characters TEXT,
                    relationships TEXT,
                    version INTEGER DEFAULT 0,
                    FOREIGN KEY (project_id) REFERENCES projects(id)
                );

                CREATE TABLE IF NOT EXISTS timeline_states (
                    project_id TEXT PRIMARY KEY,
                    events TEXT,
                    version INTEGER DEFAULT 0,
                    FOREIGN KEY (project_id) REFERENCES projects(id)
                );

                CREATE TABLE IF NOT EXISTS chapter_states (
                    project_id TEXT PRIMARY KEY,
                    chapters TEXT,
                    version INTEGER DEFAULT 0,
                    FOREIGN KEY (project_id) REFERENCES projects(id)
                );

                CREATE TABLE IF NOT EXISTS patches (
                    patch_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    chapter_key TEXT NOT NULL,
                    character_changes TEXT,
                    timeline_events TEXT,
                    world_changes TEXT,
                    applied INTEGER DEFAULT 0,
                    created_at TEXT,
                    FOREIGN KEY (project_id) REFERENCES projects(id)
                );
            """)

    def save_project(self, project: Project):
        with self._connect() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO projects (id, title, input_seed, status, mode, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (project.id, project.title, project.input_seed,
                  project.status.value, project.mode.value,
                  project.created_at, project.updated_at))

    def get_project(self, project_id: str) -> Optional[Project]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
            if not row:
                return None
            return Project(
                id=row["id"], title=row["title"], input_seed=row["input_seed"],
                status=ProjectStatus(row["status"]), mode=ProjectMode(row["mode"]),
                created_at=row["created_at"], updated_at=row["updated_at"],
            )

    def list_projects(self) -> list[Project]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM projects ORDER BY updated_at DESC").fetchall()
            return [
                Project(
                    id=r["id"], title=r["title"], input_seed=r["input_seed"],
                    status=ProjectStatus(r["status"]), mode=ProjectMode(r["mode"]),
                    created_at=r["created_at"], updated_at=r["updated_at"],
                ) for r in rows
            ]

    def save_story_outline(self, outline: StoryOutline):
        with self._connect() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO story_outlines
                (project_id, core_premise, genre, tone, main_conflict,
                 world_setting_direction, ending_direction, major_themes,
                 key_events_overview, generated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                outline.project_id, outline.core_premise, outline.genre, outline.tone,
                outline.main_conflict, outline.world_setting_direction,
                outline.ending_direction, json.dumps(outline.major_themes),
                json.dumps(outline.key_events_overview), outline.generated_at,
            ))

    def get_story_outline(self, project_id: str) -> Optional[StoryOutline]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM story_outlines WHERE project_id = ?", (project_id,)
            ).fetchone()
            if not row:
                return None
            return StoryOutline(
                project_id=row["project_id"], core_premise=row["core_premise"],
                genre=row["genre"], tone=row["tone"], main_conflict=row["main_conflict"],
                world_setting_direction=row["world_setting_direction"],
                ending_direction=row["ending_direction"],
                major_themes=json.loads(row["major_themes"] or "[]"),
                key_events_overview=json.loads(row["key_events_overview"] or "[]"),
                generated_at=row["generated_at"],
            )

    def save_volume_outline(self, outline: VolumeOutline):
        with self._connect() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO volume_outlines
                (project_id, volume_index, title, goal, conflict, key_events,
                 character_changes, parent_story_outline_id, generated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                outline.project_id, outline.volume_index, outline.title,
                outline.goal, outline.conflict, json.dumps(outline.key_events),
                json.dumps(outline.character_changes),
                outline.parent_story_outline_id, outline.generated_at,
            ))

    def get_volume_outlines(self, project_id: str) -> list[VolumeOutline]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM volume_outlines WHERE project_id = ? ORDER BY volume_index",
                (project_id,)
            ).fetchall()
            return [
                VolumeOutline(
                    project_id=r["project_id"], volume_index=r["volume_index"],
                    title=r["title"], goal=r["goal"], conflict=r["conflict"],
                    key_events=json.loads(r["key_events"] or "[]"),
                    character_changes=json.loads(r["character_changes"] or "[]"),
                    parent_story_outline_id=r["parent_story_outline_id"] or "",
                    generated_at=r["generated_at"],
                ) for r in rows
            ]

    def save_chapter_outline(self, outline: ChapterOutline):
        with self._connect() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO chapter_outlines
                (project_id, volume_index, chapter_index, title, goal, events,
                 conflict, character_actions, timeline_position,
                 parent_volume_index, status, generated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                outline.project_id, outline.volume_index, outline.chapter_index,
                outline.title, outline.goal, json.dumps(outline.events),
                outline.conflict, json.dumps(outline.character_actions),
                outline.timeline_position, outline.parent_volume_index,
                outline.status.value, outline.generated_at,
            ))

    def get_chapter_outline(self, project_id: str, volume_index: int, chapter_index: int) -> Optional[ChapterOutline]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM chapter_outlines WHERE project_id = ? AND volume_index = ? AND chapter_index = ?",
                (project_id, volume_index, chapter_index)
            ).fetchone()
            if not row:
                return None
            return ChapterOutline(
                project_id=row["project_id"], volume_index=row["volume_index"],
                chapter_index=row["chapter_index"], title=row["title"],
                goal=row["goal"], events=json.loads(row["events"] or "[]"),
                conflict=row["conflict"],
                character_actions=json.loads(row["character_actions"] or "{}"),
                timeline_position=row["timeline_position"] or "",
                parent_volume_index=row["parent_volume_index"],
                status=ChapterStatus(row["status"]),
                generated_at=row["generated_at"],
            )

    def get_chapter_outlines_for_volume(self, project_id: str, volume_index: int) -> list[ChapterOutline]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM chapter_outlines WHERE project_id = ? AND volume_index = ? ORDER BY chapter_index",
                (project_id, volume_index)
            ).fetchall()
            return [
                ChapterOutline(
                    project_id=r["project_id"], volume_index=r["volume_index"],
                    chapter_index=r["chapter_index"], title=r["title"],
                    goal=r["goal"], events=json.loads(r["events"] or "[]"),
                    conflict=r["conflict"],
                    character_actions=json.loads(r["character_actions"] or "{}"),
                    timeline_position=r["timeline_position"] or "",
                    parent_volume_index=r["parent_volume_index"],
                    status=ChapterStatus(r["status"]),
                    generated_at=r["generated_at"],
                ) for r in rows
            ]

    def get_all_chapter_outlines(self, project_id: str) -> list[ChapterOutline]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM chapter_outlines WHERE project_id = ? ORDER BY volume_index, chapter_index",
                (project_id,)
            ).fetchall()
            return [
                ChapterOutline(
                    project_id=r["project_id"], volume_index=r["volume_index"],
                    chapter_index=r["chapter_index"], title=r["title"],
                    goal=r["goal"], events=json.loads(r["events"] or "[]"),
                    conflict=r["conflict"],
                    character_actions=json.loads(r["character_actions"] or "{}"),
                    timeline_position=r["timeline_position"] or "",
                    parent_volume_index=r["parent_volume_index"],
                    status=ChapterStatus(r["status"]),
                    generated_at=r["generated_at"],
                ) for r in rows
            ]

    def save_world_state(self, state: WorldState):
        with self._connect() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO world_states
                (project_id, world_rules, factions, locations, ability_system, version)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                state.project_id, json.dumps(state.world_rules),
                json.dumps(state.factions), json.dumps(state.locations),
                json.dumps(state.ability_system), state.version,
            ))

    def get_world_state(self, project_id: str) -> Optional[WorldState]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM world_states WHERE project_id = ?", (project_id,)
            ).fetchone()
            if not row:
                return None
            return WorldState(
                project_id=row["project_id"],
                world_rules=json.loads(row["world_rules"] or "[]"),
                factions=json.loads(row["factions"] or "{}"),
                locations=json.loads(row["locations"] or "{}"),
                ability_system=json.loads(row["ability_system"] or "{}"),
                version=row["version"],
            )

    def save_character_state(self, state: CharacterState):
        chars_serializable = {}
        for cid, char in state.characters.items():
            chars_serializable[cid] = {
                "id": char.id, "name": char.name, "age": char.age,
                "role": char.role, "personality": char.personality,
                "background": char.background, "goals": char.goals,
                "abilities": char.abilities, "current_state": char.current_state,
                "growth_path": char.growth_path,
            }
        rels_serializable = [
            {"from": r.from_char_id, "to": r.to_char_id,
             "type": r.relation_type, "desc": r.description, "status": r.status}
            for r in state.relationships
        ]
        with self._connect() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO character_states
                (project_id, characters, relationships, version)
                VALUES (?, ?, ?, ?)
            """, (state.project_id, json.dumps(chars_serializable),
                  json.dumps(rels_serializable), state.version))

    def get_character_state(self, project_id: str) -> Optional[CharacterState]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM character_states WHERE project_id = ?", (project_id,)
            ).fetchone()
            if not row:
                return None
            chars_raw = json.loads(row["characters"] or "{}")
            characters = {}
            for cid, cd in chars_raw.items():
                characters[cid] = CharacterInfo(
                    id=cd["id"], name=cd["name"], age=cd.get("age", ""),
                    role=cd["role"], personality=cd["personality"],
                    background=cd["background"], goals=cd.get("goals", []),
                    abilities=cd.get("abilities", []),
                    current_state=cd.get("current_state", ""),
                    growth_path=cd.get("growth_path", []),
                )
            rels_raw = json.loads(row["relationships"] or "[]")
            relationships = [
                Relationship(
                    from_char_id=r["from"], to_char_id=r["to"],
                    relation_type=r["type"], description=r["desc"],
                    status=r.get("status", "neutral"),
                ) for r in rels_raw
            ]
            return CharacterState(
                project_id=row["project_id"], characters=characters,
                relationships=relationships, version=row["version"],
            )

    def save_timeline_state(self, state: TimelineState):
        events_serializable = [
            {"event_id": e.event_id, "chapter_key": e.chapter_key,
             "event_type": e.event_type, "description": e.description,
             "sequence_index": e.sequence_index, "timestamp": e.timestamp}
            for e in state.events
        ]
        with self._connect() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO timeline_states
                (project_id, events, version)
                VALUES (?, ?, ?)
            """, (state.project_id, json.dumps(events_serializable), state.version))

    def get_timeline_state(self, project_id: str) -> Optional[TimelineState]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM timeline_states WHERE project_id = ?", (project_id,)
            ).fetchone()
            if not row:
                return None
            events_raw = json.loads(row["events"] or "[]")
            events = [
                TimelineEvent(
                    event_id=e["event_id"], chapter_key=e["chapter_key"],
                    event_type=e["event_type"], description=e["description"],
                    sequence_index=e["sequence_index"], timestamp=e.get("timestamp", ""),
                ) for e in events_raw
            ]
            return TimelineState(
                project_id=row["project_id"], events=events, version=row["version"],
            )

    def save_chapter_state(self, state: ChapterState):
        chapters_serializable = {}
        for key, csd in state.chapters.items():
            chapters_serializable[key] = {
                "chapter_key": csd.chapter_key,
                "outline": self._outline_to_dict(csd.outline) if csd.outline else None,
                "content": {
                    "chapter_key": csd.content.chapter_key,
                    "title": csd.content.title,
                    "content": csd.content.content,
                    "word_count": csd.content.word_count,
                } if csd.content else None,
                "status": csd.status.value,
                "audit_results": csd.audit_results,
                "revision_count": csd.revision_count,
            }
        with self._connect() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO chapter_states
                (project_id, chapters, version)
                VALUES (?, ?, ?)
            """, (state.project_id, json.dumps(chapters_serializable), state.version))

    def get_chapter_state(self, project_id: str) -> Optional[ChapterState]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM chapter_states WHERE project_id = ?", (project_id,)
            ).fetchone()
            if not row:
                return None
            raw = json.loads(row["chapters"] or "{}")
            chapters = {}
            for key, cd in raw.items():
                outline = None
                if cd.get("outline"):
                    o = cd["outline"]
                    outline = ChapterOutline(
                        project_id=o.get("project_id", ""),
                        volume_index=o.get("volume_index", 0),
                        chapter_index=o.get("chapter_index", 0),
                        title=o.get("title", ""),
                        goal=o.get("goal", ""),
                        events=o.get("events", []),
                        conflict=o.get("conflict", ""),
                        character_actions=o.get("character_actions", {}),
                        timeline_position=o.get("timeline_position", ""),
                        parent_volume_index=o.get("parent_volume_index", -1),
                        status=ChapterStatus(o.get("status", "planned")),
                        generated_at=o.get("generated_at", ""),
                    )
                content = None
                if cd.get("content"):
                    ct = cd["content"]
                    content = ChapterContent(
                        chapter_key=ct["chapter_key"],
                        title=ct["title"],
                        content=ct["content"],
                        word_count=ct.get("word_count", 0),
                    )
                chapters[key] = ChapterStateData(
                    chapter_key=cd["chapter_key"],
                    outline=outline,
                    content=content,
                    status=ChapterStatus(cd.get("status", "planned")),
                    audit_results=cd.get("audit_results", []),
                    revision_count=cd.get("revision_count", 0),
                )
            return ChapterState(
                project_id=row["project_id"], chapters=chapters,
                version=row["version"],
            )

    def _outline_to_dict(self, outline: Optional[ChapterOutline]) -> Optional[dict]:
        if outline is None:
            return None
        return {
            "project_id": outline.project_id,
            "volume_index": outline.volume_index,
            "chapter_index": outline.chapter_index,
            "title": outline.title,
            "goal": outline.goal,
            "events": outline.events,
            "conflict": outline.conflict,
            "character_actions": outline.character_actions,
            "timeline_position": outline.timeline_position,
            "parent_volume_index": outline.parent_volume_index,
            "status": outline.status.value,
            "generated_at": outline.generated_at,
        }

    def save_patch(self, patch: Patch):
        events_serializable = [
            {"event_id": e.event_id, "chapter_key": e.chapter_key,
             "event_type": e.event_type, "description": e.description,
             "sequence_index": e.sequence_index, "timestamp": e.timestamp}
            for e in patch.timeline_events
        ]
        with self._connect() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO patches
                (patch_id, project_id, chapter_key, character_changes,
                 timeline_events, world_changes, applied, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                patch.patch_id, patch.chapter_key.split("_v")[0].rsplit("_c", 1)[0],
                patch.chapter_key, json.dumps(patch.character_changes),
                json.dumps(events_serializable),
                json.dumps(patch.world_changes),
                1 if patch.applied else 0, patch.created_at,
            ))

    def get_patches(self, project_id: str) -> list[Patch]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM patches WHERE project_id = ? ORDER BY created_at",
                (project_id,)
            ).fetchall()
            patches = []
            for r in rows:
                events_raw = json.loads(r["timeline_events"] or "[]")
                events = [
                    TimelineEvent(
                        event_id=e["event_id"], chapter_key=e["chapter_key"],
                        event_type=e["event_type"], description=e["description"],
                        sequence_index=e["sequence_index"],
                        timestamp=e.get("timestamp", ""),
                    ) for e in events_raw
                ]
                patches.append(Patch(
                    patch_id=r["patch_id"],
                    chapter_key=r["chapter_key"],
                    character_changes=json.loads(r["character_changes"] or "{}"),
                    timeline_events=events,
                    world_changes=json.loads(r["world_changes"] or "{}"),
                    applied=bool(r["applied"]),
                    created_at=r["created_at"],
                ))
            return patches