from __future__ import annotations
import uuid
import json
import threading
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
import asyncio
import os

from config import DB_PATH, DATA_DIR, BASE_DIR
from models.project import (
    Project, ProjectStatus, ProjectMode, ChapterStatus, ChapterStateData,
)
from state_engine.engine import StateEngine, StateMergeEngine
from storage.database import Database
from loop_controller.controller import get_loop_controller, LoopPhase

app = FastAPI(title="AI Novel OS", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(DATA_DIR, exist_ok=True)

db = Database(DB_PATH)
merge_engine = StateMergeEngine()
state_engine = StateEngine(merge_engine)
loop_ctrl = get_loop_controller(state_engine)

_sse_clients: dict[str, list[asyncio.Queue]] = {}


class CreateProjectRequest(BaseModel):
    title: str
    seed: str
    mode: str = "auto"
    num_volumes: int = 3
    chapters_per_volume: int = 3


class ProjectResponse(BaseModel):
    id: str
    title: str
    input_seed: str
    status: str
    mode: str
    created_at: str
    updated_at: str


def _register_sse(project_id: str) -> asyncio.Queue:
    if project_id not in _sse_clients:
        _sse_clients[project_id] = []
    q: asyncio.Queue = asyncio.Queue()
    _sse_clients[project_id].append(q)
    return q


def _unregister_sse(project_id: str, q: asyncio.Queue):
    if project_id in _sse_clients:
        try:
            _sse_clients[project_id].remove(q)
        except ValueError:
            pass


def _sse_callback(project_id: str):
    def callback(event: dict):
        for q in _sse_clients.get(project_id, []):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                pass
    return callback


def _project_to_response(p: Project) -> dict:
    return {
        "id": p.id,
        "title": p.title,
        "input_seed": p.input_seed,
        "status": p.status.value,
        "mode": p.mode.value,
        "created_at": p.created_at,
        "updated_at": p.updated_at,
    }


@app.get("/api/projects")
def list_projects():
    projects = db.list_projects()
    return [_project_to_response(p) for p in projects]


@app.post("/api/projects")
def create_project(req: CreateProjectRequest):
    project_id = str(uuid.uuid4())[:8]
    now = datetime.now().isoformat()
    project = Project(
        id=project_id,
        title=req.title,
        input_seed=req.seed,
        status=ProjectStatus.GENERATING,
        mode=ProjectMode.AUTO if req.mode == "auto" else ProjectMode.SEMI,
        created_at=now,
        updated_at=now,
    )
    db.save_project(project)
    state_engine.init_project_states(project_id)
    loop_ctrl.on_event(project_id, _sse_callback(project_id))

    plan_result = loop_ctrl.init_project(
        project, req.num_volumes, req.chapters_per_volume
    )

    db.save_story_outline(plan_result["story_outline"])
    for vo in plan_result["volume_outlines"]:
        db.save_volume_outline(vo)
    for co in plan_result["chapter_outlines"]:
        db.save_chapter_outline(co)

    db.save_world_state(state_engine.world.get(project_id))
    db.save_character_state(state_engine.characters.get(project_id))
    db.save_timeline_state(state_engine.timeline.get(project_id))

    project.status = ProjectStatus.WRITING
    project.updated_at = datetime.now().isoformat()
    db.save_project(project)

    return {
        "project": _project_to_response(project),
        "story_outline": {
            "core_premise": plan_result["story_outline"].core_premise,
            "genre": plan_result["story_outline"].genre,
            "tone": plan_result["story_outline"].tone,
            "main_conflict": plan_result["story_outline"].main_conflict,
            "ending_direction": plan_result["story_outline"].ending_direction,
            "major_themes": plan_result["story_outline"].major_themes,
        },
        "volume_outlines": [
            {
                "volume_index": vo.volume_index,
                "title": vo.title,
                "goal": vo.goal,
                "conflict": vo.conflict,
                "key_events": vo.key_events,
            }
            for vo in plan_result["volume_outlines"]
        ],
        "chapter_outlines": [
            {
                "volume_index": co.volume_index,
                "chapter_index": co.chapter_index,
                "title": co.title,
                "goal": co.goal,
                "events": co.events,
                "status": co.status.value,
            }
            for co in plan_result["chapter_outlines"]
        ],
        "status": loop_ctrl.get_status(project_id),
    }


@app.get("/api/projects/{project_id}")
def get_project(project_id: str):
    project = db.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    story = db.get_story_outline(project_id)
    volumes = db.get_volume_outlines(project_id)
    chapters = db.get_all_chapter_outlines(project_id)
    world = db.get_world_state(project_id)
    chars = db.get_character_state(project_id)
    timeline = db.get_timeline_state(project_id)
    chapter_state = db.get_chapter_state(project_id)
    patches = db.get_patches(project_id)
    status = loop_ctrl.get_status(project_id)

    return {
        "project": _project_to_response(project),
        "story_outline": {
            "core_premise": story.core_premise if story else "",
            "genre": story.genre if story else "",
            "tone": story.tone if story else "",
            "main_conflict": story.main_conflict if story else "",
            "ending_direction": story.ending_direction if story else "",
            "major_themes": story.major_themes if story else [],
        } if story else None,
        "volume_outlines": [
            {"volume_index": v.volume_index, "title": v.title, "goal": v.goal,
             "conflict": v.conflict, "key_events": v.key_events}
            for v in volumes
        ],
        "chapter_outlines": [
            {"volume_index": c.volume_index, "chapter_index": c.chapter_index,
             "title": c.title, "goal": c.goal, "events": c.events,
             "status": c.status.value}
            for c in chapters
        ],
        "world_state": {
            "world_rules": world.world_rules if world else [],
            "factions": world.factions if world else {},
            "locations": world.locations if world else {},
            "ability_system": world.ability_system if world else {},
        } if world else None,
        "character_state": {
            "characters": [
                {"id": cid, "name": c.name, "role": c.role, "personality": c.personality,
                 "goals": c.goals, "current_state": c.current_state}
                for cid, c in (chars.characters.items() if chars else {})
            ],
            "relationships": [
                {"from": r.from_char_id, "to": r.to_char_id,
                 "type": r.relation_type, "description": r.description}
                for r in (chars.relationships if chars else [])
            ],
        } if chars else None,
        "timeline": {
            "events": [
                {"event_id": e.event_id, "description": e.description,
                 "sequence_index": e.sequence_index}
                for e in (timeline.events if timeline else [])
            ],
        } if timeline else None,
        "chapters_content": {
            key: {
                "title": csd.content.title if csd.content else "",
                "content": csd.content.content if csd.content else "",
                "word_count": csd.content.word_count if csd.content else 0,
                "status": csd.status.value,
                "revision_count": csd.revision_count,
            }
            for key, csd in (chapter_state.chapters.items() if chapter_state else {})
        },
        "patches": [
            {"patch_id": p.patch_id, "chapter_key": p.chapter_key,
             "applied": p.applied}
            for p in patches
        ],
        "status": status,
    }


@app.post("/api/projects/{project_id}/next-chapter")
def generate_next_chapter(project_id: str):
    result = loop_ctrl.generate_next_chapter(project_id)
    if result is None:
        status = loop_ctrl.get_status(project_id)
        if status.get("phase") == "completed":
            project = db.get_project(project_id)
            if project:
                project.status = ProjectStatus.FINISHED
                project.updated_at = datetime.now().isoformat()
                db.save_project(project)
            return {"message": "小说已完成", "status": "completed"}
        return {"message": "无法生成下一章", "status": status.get("phase", "unknown")}

    chapter = result["chapter"]
    content = result["content"]
    chapter_key = f"v{chapter.volume_index}_c{chapter.chapter_index}"

    db.save_chapter_outline(chapter)
    db.save_chapter_state(state_engine.chapters.get(project_id))
    db.save_world_state(state_engine.world.get(project_id))
    db.save_character_state(state_engine.characters.get(project_id))
    db.save_timeline_state(state_engine.timeline.get(project_id))

    project = db.get_project(project_id)
    if project:
        project.updated_at = datetime.now().isoformat()
        db.save_project(project)

    return {
        "chapter": {
            "volume_index": chapter.volume_index,
            "chapter_index": chapter.chapter_index,
            "title": chapter.title,
            "events": chapter.events,
        },
        "content": {
            "chapter_key": content.chapter_key,
            "title": content.title,
            "content": content.content,
            "word_count": content.word_count,
        },
        "audit_result": result["audit_result"],
        "progress": {
            "completed": result["completed"],
            "total": result["total"],
        },
        "phase": result["phase"],
    }


@app.post("/api/projects/{project_id}/generate-all")
def generate_all_chapters(project_id: str):
    results = loop_ctrl.generate_all_chapters(project_id)

    db.save_chapter_state(state_engine.chapters.get(project_id))
    db.save_world_state(state_engine.world.get(project_id))
    db.save_character_state(state_engine.characters.get(project_id))
    db.save_timeline_state(state_engine.timeline.get(project_id))

    project = db.get_project(project_id)
    if project:
        project.status = ProjectStatus.FINISHED
        project.updated_at = datetime.now().isoformat()
        db.save_project(project)

    return {
        "message": "全部章节生成完毕",
        "total_chapters": len(results),
        "chapters": [
            {
                "volume": r["chapter"].volume_index,
                "chapter": r["chapter"].chapter_index,
                "title": r["content"].title,
                "word_count": r["content"].word_count,
                "audit": r["audit_result"]["result"],
            }
            for r in results
        ],
    }


@app.post("/api/projects/{project_id}/pause")
def pause_generation(project_id: str):
    loop_ctrl.pause(project_id)
    return {"message": "生成已暂停", "status": loop_ctrl.get_status(project_id)}


@app.post("/api/projects/{project_id}/resume")
def resume_generation(project_id: str):
    loop_ctrl.resume(project_id)
    return {"message": "生成已恢复", "status": loop_ctrl.get_status(project_id)}


@app.get("/api/projects/{project_id}/status")
def get_status(project_id: str):
    return loop_ctrl.get_status(project_id)


@app.get("/api/projects/{project_id}/sse")
async def sse_stream(project_id: str):
    q = _register_sse(project_id)
    async def event_generator():
        try:
            while True:
                try:
                    event = await asyncio.wait_for(q.get(), timeout=30.0)
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                except asyncio.TimeoutError:
                    yield f"data: {json.dumps({'type': 'ping'})}\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            _unregister_sse(project_id, q)
    return StreamingResponse(event_generator(), media_type="text/event-stream")


FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")


@app.get("/")
def serve_frontend():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)