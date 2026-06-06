from __future__ import annotations
import threading
from enum import Enum
from datetime import datetime
from typing import Optional, Callable
from models.project import (
    Project, ProjectStatus, ChapterOutline, ChapterContent,
    ChapterStateData, ChapterStatus, Patch, StoryOutline, VolumeOutline,
)
from state_engine.engine import StateEngine
from agents.planner import get_planner
from agents.writer import get_writer
from agents.auditor import get_auditor
from agents.reviser import get_reviser
from config import MAX_REVISION_ROUNDS


class LoopPhase(str, Enum):
    IDLE = "idle"
    PLANNING = "planning"
    WRITING = "writing"
    AUDITING = "auditing"
    REVISING = "revising"
    PATCHING = "patching"
    PAUSED = "paused"
    COMPLETED = "completed"
    ERROR = "error"


class LoopController:
    def __init__(self, state_engine: StateEngine):
        self._state = state_engine
        self._planner = get_planner(state_engine)
        self._writer = get_writer(state_engine)
        self._auditor = get_auditor(state_engine)
        self._reviser = get_reviser(state_engine)

        self._projects: dict[str, dict] = {}
        self._callbacks: dict[str, list[Callable]] = {}
        self._lock = threading.Lock()

    ExecutionGraph = [
        "seed", "story_outline", "volume_outline", "chapter_outline",
        "write", "audit", "patch", "state_update", "loop",
    ]

    def on_event(self, project_id: str, callback: Callable):
        if project_id not in self._callbacks:
            self._callbacks[project_id] = []
        self._callbacks[project_id].append(callback)

    def _emit(self, project_id: str, event: dict):
        for cb in self._callbacks.get(project_id, []):
            try:
                cb(event)
            except Exception:
                pass

    def init_project(self, project: Project, num_volumes: int = 3,
                     chapters_per_volume: int = 3) -> dict:
        self._state.init_project_states(project.id)
        self._projects[project.id] = {
            "project": project,
            "phase": LoopPhase.IDLE,
            "volume_index": 0,
            "chapter_index": 0,
            "num_volumes": num_volumes,
            "chapters_per_volume": chapters_per_volume,
            "total_chapters": num_volumes * chapters_per_volume,
            "completed_chapters": 0,
            "story_outline": None,
            "volume_outlines": [],
            "chapter_outlines": [],
            "genre": "修仙",
            "paused": False,
            "error": None,
        }

        self._emit(project.id, {"type": "phase", "phase": LoopPhase.IDLE.value})

        plan_result = self._planner.generate_all(
            project.id, project.input_seed, num_volumes, chapters_per_volume
        )

        with self._lock:
            ctx = self._projects[project.id]
            ctx["story_outline"] = plan_result["story_outline"]
            ctx["volume_outlines"] = plan_result["volume_outlines"]
            ctx["chapter_outlines"] = plan_result["chapter_outlines"]
            ctx["genre"] = plan_result["story_outline"].genre

        self._emit(project.id, {
            "type": "planning_done",
            "story_outline": ctx["story_outline"],
            "volume_outlines": ctx["volume_outlines"],
            "chapter_outlines": ctx["chapter_outlines"],
            "phase": LoopPhase.PLANNING.value,
        })

        return {
            "story_outline": ctx["story_outline"],
            "volume_outlines": ctx["volume_outlines"],
            "chapter_outlines": ctx["chapter_outlines"],
        }

    def generate_next_chapter(self, project_id: str) -> Optional[dict]:
        with self._lock:
            if project_id not in self._projects:
                return None
            ctx = self._projects[project_id]
            if ctx["paused"]:
                return None
            if ctx["completed_chapters"] >= ctx["total_chapters"]:
                ctx["phase"] = LoopPhase.COMPLETED
                self._emit(project_id, {"type": "completed", "phase": LoopPhase.COMPLETED.value})
                return None

        self._emit(project_id, {"type": "phase", "phase": LoopPhase.WRITING.value})

        with self._lock:
            vi = ctx["volume_index"]
            ci = ctx["chapter_index"]
            chapter_outlines = ctx["chapter_outlines"]
            total = len(chapter_outlines)
            if ctx["completed_chapters"] >= total:
                return None
            chapter = chapter_outlines[ctx["completed_chapters"]]
            vi = chapter.volume_index
            ci = chapter.chapter_index
            ctx["volume_index"] = vi
            ctx["chapter_index"] = ci

        content, patch = self._writer.write_chapter(project_id, chapter, ctx["genre"])

        self._emit(project_id, {
            "type": "chapter_written",
            "chapter": chapter,
            "content": content,
            "phase": LoopPhase.WRITING.value,
        })

        self._emit(project_id, {"type": "phase", "phase": LoopPhase.AUDITING.value})

        audit_result = self._auditor.audit(project_id, chapter, content)

        self._emit(project_id, {
            "type": "audit_done",
            "audit_result": audit_result,
            "phase": LoopPhase.AUDITING.value,
        })

        revision_count = 0
        while audit_result["result"] == "fail" and revision_count < MAX_REVISION_ROUNDS:
            self._emit(project_id, {"type": "phase", "phase": LoopPhase.REVISING.value})
            content, patch, revise_info = self._reviser.revise(
                project_id, chapter, content, audit_result, patch
            )
            self._emit(project_id, {
                "type": "revision_done",
                "revise_info": revise_info,
                "phase": LoopPhase.REVISING.value,
            })
            audit_result = self._auditor.audit(project_id, chapter, content)
            revision_count += 1

        self._emit(project_id, {"type": "phase", "phase": LoopPhase.PATCHING.value})

        chapter_key = f"v{chapter.volume_index}_c{chapter.chapter_index}"
        csd = ChapterStateData(
            chapter_key=chapter_key,
            outline=chapter,
            content=content,
            status=ChapterStatus.DONE,
            audit_results=[audit_result],
            revision_count=revision_count,
        )
        self._state.set_chapter_content(project_id, chapter_key, csd)
        self._state.apply_patch(project_id, patch)

        with self._lock:
            ctx["completed_chapters"] += 1
            if ctx["completed_chapters"] >= ctx["total_chapters"]:
                ctx["phase"] = LoopPhase.COMPLETED
                self._emit(project_id, {"type": "completed", "phase": LoopPhase.COMPLETED.value})
            else:
                ctx["volume_index"] = (ctx["completed_chapters"] // ctx["chapters_per_volume"])
                ctx["chapter_index"] = (ctx["completed_chapters"] % ctx["chapters_per_volume"])

        self._emit(project_id, {
            "type": "chapter_done",
            "chapter_key": chapter_key,
            "chapter": chapter,
            "content": content,
            "audit_result": audit_result,
            "completed": ctx["completed_chapters"],
            "total": ctx["total_chapters"],
            "phase": LoopPhase.PATCHING.value,
        })

        return {
            "chapter": chapter,
            "content": content,
            "audit_result": audit_result,
            "completed": ctx["completed_chapters"],
            "total": ctx["total_chapters"],
            "phase": ctx["phase"].value,
        }

    def generate_all_chapters(self, project_id: str) -> list[dict]:
        results = []
        while True:
            result = self.generate_next_chapter(project_id)
            if result is None:
                break
            results.append(result)
            if result.get("phase") == "completed":
                break
        return results

    def pause(self, project_id: str):
        with self._lock:
            if project_id in self._projects:
                self._projects[project_id]["paused"] = True
                self._projects[project_id]["phase"] = LoopPhase.PAUSED

    def resume(self, project_id: str):
        with self._lock:
            if project_id in self._projects:
                self._projects[project_id]["paused"] = False

    def get_status(self, project_id: str) -> dict:
        with self._lock:
            if project_id not in self._projects:
                return {"phase": "unknown"}
            ctx = self._projects[project_id]
            return {
                "phase": ctx["phase"].value,
                "volume_index": ctx["volume_index"],
                "chapter_index": ctx["chapter_index"],
                "completed_chapters": ctx["completed_chapters"],
                "total_chapters": ctx["total_chapters"],
                "paused": ctx["paused"],
                "story_outline": ctx.get("story_outline"),
                "volume_outlines": ctx.get("volume_outlines", []),
                "chapter_outlines": ctx.get("chapter_outlines", []),
                "genre": ctx.get("genre", "修仙"),
            }


loop_controller: LoopController = None


def get_loop_controller(state_engine: StateEngine) -> LoopController:
    global loop_controller
    if loop_controller is None:
        loop_controller = LoopController(state_engine)
    return loop_controller