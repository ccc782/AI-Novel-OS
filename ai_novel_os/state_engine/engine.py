from __future__ import annotations
from copy import deepcopy
from models.project import (
    WorldState,
    CharacterState,
    TimelineState,
    ChapterState,
    ChapterStateData,
    ChapterStatus,
    Patch,
    TimelineEvent,
    CharacterInfo,
)


class StateMergeEngine:
    def merge_patch(self, world: WorldState, chars: CharacterState,
                    timeline: TimelineState, chapters: ChapterState,
                    patch: Patch) -> tuple[WorldState, CharacterState, TimelineState, ChapterState]:
        w = self._merge_world(world, patch)
        c = self._merge_characters(chars, patch)
        t = self._merge_timeline(timeline, patch)
        ch = deepcopy(chapters)
        return w, c, t, ch

    def _merge_world(self, world: WorldState, patch: Patch) -> WorldState:
        w = deepcopy(world)
        for key, change in patch.world_changes.items():
            action = change.get("action", "update")
            target = change.get("target", "")
            value = change.get("value", "")
            if action == "update_world_rule":
                if value and value not in w.world_rules:
                    w.world_rules.append(value)
            elif action == "update_faction":
                if target:
                    w.factions[target] = f"{w.factions.get(target, '')} | {value}".strip(" | ")
            elif action == "update_location":
                if target:
                    w.locations[target] = f"{w.locations.get(target, '')} | {value}".strip(" | ")
            elif action == "update_ability_system":
                if target:
                    w.ability_system[target] = f"{w.ability_system.get(target, '')} | {value}".strip(" | ")
        w.version += 1
        return w

    def _merge_characters(self, chars: CharacterState, patch: Patch) -> CharacterState:
        c = deepcopy(chars)
        for char_id, changes in patch.character_changes.items():
            if char_id not in c.characters:
                continue
            char = c.characters[char_id]
            for field, new_val in changes.items():
                if field == "goals" and isinstance(new_val, list):
                    for g in new_val:
                        if g not in char.goals:
                            char.goals.append(g)
                elif field == "abilities" and isinstance(new_val, list):
                    for a in new_val:
                        if a not in char.abilities:
                            char.abilities.append(a)
                elif field == "growth_path" and isinstance(new_val, list):
                    for gp in new_val:
                        if gp not in char.growth_path:
                            char.growth_path.append(gp)
                elif field == "current_state" and isinstance(new_val, str):
                    char.current_state = new_val
                elif field == "name" and isinstance(new_val, str):
                    char.name = new_val
                elif field == "personality" and isinstance(new_val, str):
                    char.personality = new_val
        c.version += 1
        return c

    def _merge_timeline(self, timeline: TimelineState, patch: Patch) -> TimelineState:
        t = deepcopy(timeline)
        for event in patch.timeline_events:
            existing_ids = {e.event_id for e in t.events}
            if event.event_id not in existing_ids:
                t.events.append(event)
        t.events.sort(key=lambda e: e.sequence_index)
        t.version += 1
        return t


class StateEngine:
    def __init__(self, merge_engine: StateMergeEngine):
        self.world: dict[str, WorldState] = {}
        self.characters: dict[str, CharacterState] = {}
        self.timeline: dict[str, TimelineState] = {}
        self.chapters: dict[str, ChapterState] = {}
        self._merge = merge_engine

    def init_project_states(self, project_id: str):
        self.world[project_id] = WorldState(project_id=project_id)
        self.characters[project_id] = CharacterState(project_id=project_id)
        self.timeline[project_id] = TimelineState(project_id=project_id)
        self.chapters[project_id] = ChapterState(project_id=project_id)

    def get_working_memory(self, project_id: str) -> dict:
        w = self.world.get(project_id, WorldState(project_id=project_id))
        c = self.characters.get(project_id, CharacterState(project_id=project_id))
        t = self.timeline.get(project_id, TimelineState(project_id=project_id))
        ch = self.chapters.get(project_id, ChapterState(project_id=project_id))
        return {
            "world": deepcopy(w),
            "characters": deepcopy(c),
            "timeline": deepcopy(t),
            "chapters": deepcopy(ch),
        }

    def apply_patch(self, project_id: str, patch: Patch) -> dict:
        w = self.world.get(project_id, WorldState(project_id=project_id))
        c = self.characters.get(project_id, CharacterState(project_id=project_id))
        t = self.timeline.get(project_id, TimelineState(project_id=project_id))
        ch = self.chapters.get(project_id, ChapterState(project_id=project_id))
        w, c, t, ch = self._merge.merge_patch(w, c, t, ch, patch)
        self.world[project_id] = w
        self.characters[project_id] = c
        self.timeline[project_id] = t
        self.chapters[project_id] = ch
        patch.applied = True
        return self.get_working_memory(project_id)

    def set_chapter_content(self, project_id: str, chapter_key: str, state_data: ChapterStateData):
        ch = self.chapters.get(project_id, ChapterState(project_id=project_id))
        ch.chapters[chapter_key] = state_data
        ch.version += 1
        self.chapters[project_id] = ch

    def get_chapter_state(self, project_id: str, chapter_key: str) -> ChapterStateData:
        ch = self.chapters.get(project_id, ChapterState(project_id=project_id))
        return ch.chapters.get(chapter_key, ChapterStateData(chapter_key=chapter_key))