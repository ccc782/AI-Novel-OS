"""
AI Novel OS — Upgraded MVP
Plan → Write → Audit → (Pass → Diff → Merge | Fail → Rewrite)
"""
from __future__ import annotations
import uuid
import os
import threading
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import uvicorn

from models import CharacterInfo, CharacterState, WorldState
from narrative_lib import GENRE_TEMPLATES, DEFAULT_GENRE
from loop_controller import LoopController
from story_planner import StoryPlannerAgent
from proposal import ProposalGenerator, ProjectProposal
from card_system import CardDrawer, card_to_dict
from model_center import get_model_center, ModelCenter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
STATE_DIR = os.path.join(BASE_DIR, "projects")

app = FastAPI(title="AI Novel OS v2", version="2.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

if os.path.isdir(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

controller = LoopController()


class StartProjectRequest(BaseModel):
    title: str
    seed: str
    total_chapters: int = 30


@app.post("/start_project")
def start_project(req: StartProjectRequest):
    if req.total_chapters < 1 or req.total_chapters > 100:
        raise HTTPException(400, "total_chapters 必须在 1-100 之间")
    pid = str(uuid.uuid4())[:8]

    genre = _detect_genre(req.seed)
    template = GENRE_TEMPLATES.get(genre, GENRE_TEMPLATES[DEFAULT_GENRE])

    characters = CharacterState(characters=[
        CharacterInfo(
            char_id=f"char_{i}", name=template["name_map"].get(arch["role"], ["无名氏"])[min(i, len(template["name_map"].get(arch["role"], ["无名氏"])) - 1)],
            role=arch["role"], personality=arch["personality"],
            goals=arch.get("goals", []), current_state="故事开始时",
            state_history=["初始状态"],
        ) for i, arch in enumerate(template["character_archetypes"])
    ])

    world = WorldState(
        rules=template["world_rules"],
        locations=template["locations"],
    )

    stages = template["plot_stages"]
    midpoint = req.total_chapters // 2
    story_outline = {
        "theme": stages[min(midpoint * len(stages) // req.total_chapters, len(stages) - 1)]["theme"],
        "main_conflict": stages[-1]["conflict"],
        "ending_direction": "主角经历了重重考验，最终实现了自我超越，守护了所珍视的一切。",
    }

    snapshot = controller.engine.init_snapshot(
        pid, req.title, req.seed, genre, world, characters,
        story_outline, req.total_chapters,
    )

    # Generate hierarchical outline
    story_planner = StoryPlannerAgent()
    outline = story_planner.plan(pid, req.title, req.seed, genre, req.total_chapters)
    snapshot.novel_outline = outline["novel_outline"]
    snapshot.volume_outlines = outline["volume_outlines"]
    snapshot.chapter_outlines = outline["chapter_outlines"]

    controller.engine.save(snapshot)

    return {
        "project_id": pid,
        "title": req.title,
        "genre": genre,
        "total_chapters": req.total_chapters,
        "story_outline": story_outline,
        "characters": [{"name": c.name, "role": c.role, "personality": c.personality} for c in characters.characters],
        "world": {"rules": world.rules, "locations": world.locations},
        "novel_outline": {
            "title": outline["novel_outline"].title,
            "theme": outline["novel_outline"].theme,
            "main_plot": outline["novel_outline"].main_plot,
            "ending": outline["novel_outline"].ending,
        },
        "volume_outlines": [
            {
                "volume_index": v.volume_index,
                "title": v.title,
                "description": v.description,
                "chapter_range": list(v.chapter_range),
                "theme": v.theme,
                "goal": v.goal,
                "key_events": v.key_events,
                "character_development": v.character_development,
            } for v in outline["volume_outlines"]
        ],
        "chapter_outlines": [
            {
                "chapter_index": c.chapter_index,
                "volume_index": c.volume_index,
                "title": c.title,
                "goal": c.goal,
                "key_events": c.key_events,
                "character_actions": c.character_actions,
                "tension": c.tension,
            } for c in outline["chapter_outlines"]
        ],
    }


@app.post("/generate_next_chapter")
def generate_next_chapter(project_id: str):
    if not controller.engine.exists(project_id):
        raise HTTPException(404, "项目不存在")
    result = controller.generate_chapter(project_id)
    if "error" in result:
        raise HTTPException(409, result["error"])
    return result


# ── Phase 6: Batch Generation ──

_batch_tasks: dict[str, dict] = {}


@app.post("/generate_all")
def start_batch_generation(project_id: str):
    """Start background batch generation of all remaining chapters."""
    if not controller.engine.exists(project_id):
        raise HTTPException(404, "项目不存在")

    # Check existing task
    existing = _batch_tasks.get(project_id)
    if existing and existing.get("running"):
        raise HTTPException(409, "已有批量生成任务正在进行")

    snapshot = controller.engine.load(project_id)
    if snapshot.current_chapter >= snapshot.total_chapters_planned:
        return {"done": True, "message": "全部章节已生成完毕"}

    total = snapshot.total_chapters_planned - snapshot.current_chapter
    _batch_tasks[project_id] = {
        "running": True,
        "current": snapshot.current_chapter,
        "total": total,
        "status": "running",
        "cancelled": False,
        "error": None,
    }

    t = threading.Thread(target=_batch_worker, args=(project_id,), daemon=True)
    t.start()

    return {"task": project_id, "total": total, "status": "started"}


@app.get("/batch_status")
def batch_status(project_id: str):
    """Poll batch generation progress."""
    task = _batch_tasks.get(project_id)
    if not task:
        return {"running": False, "done": True, "current": 0, "total": 0, "status": "not_found"}
    return {
        "running": task["running"],
        "current": task["current"],
        "total": task["total"],
        "status": task["status"],
        "cancelled": task.get("cancelled", False),
        "error": task.get("error"),
    }


@app.post("/batch_cancel")
def batch_cancel(project_id: str):
    """Cancel a running batch generation."""
    task = _batch_tasks.get(project_id)
    if task:
        task["cancelled"] = True
    return {"status": "cancelled"}


def _batch_worker(project_id: str):
    """Background worker that generates remaining chapters."""
    task = _batch_tasks[project_id]
    try:
        while task["running"] and not task["cancelled"]:
            # Re-check cancellation and completion each iteration
            snapshot = controller.engine.load(project_id)
            if snapshot.current_chapter >= snapshot.total_chapters_planned:
                task["status"] = "completed"
                break

            result = controller.generate_chapter(project_id)
            if "error" in result:
                task["status"] = "error"
                task["error"] = result["error"]
                break

            task["current"] = result["chapter_index"]
            task["status"] = "running"

        if task["cancelled"]:
            task["status"] = "cancelled"
    except Exception as e:
        task["status"] = "error"
        task["error"] = str(e)
    finally:
        task["running"] = False
        if task["status"] == "running":
            task["status"] = "completed"


# ── Phase 7: Model Center API ──

_model_center = get_model_center()


class ModelSwitchRequest(BaseModel):
    model_id: str


class ModelConfigRequest(BaseModel):
    provider: str = ""
    api_key: str = ""
    api_base: str = ""


@app.get("/models")
def list_models():
    """List all available model providers."""
    return {"models": _model_center.list_models()}


@app.get("/models/active")
def active_model():
    """Get currently active model."""
    active = _model_center.active
    info = active.model_info
    return {
        "active_id": _model_center.active_id,
        "name": info.name,
        "provider": info.provider,
        "is_available": info.is_available,
    }


@app.post("/models/switch")
def switch_model(req: ModelSwitchRequest):
    """Switch the active model provider."""
    try:
        msg = _model_center.activate(req.model_id)
        return {"status": "ok", "message": msg, "active_id": _model_center.active_id}
    except (ValueError, RuntimeError) as e:
        raise HTTPException(400, str(e))


@app.post("/models/configure")
def configure_model(req: ModelConfigRequest):
    """Configure API keys for a provider (in-memory)."""
    provider = _model_center.get_provider(req.provider)
    if not provider:
        raise HTTPException(404, f"未知提供者: {req.provider}")
    # Update provider's API key/base
    if hasattr(provider, 'api_key') and req.api_key:
        provider.api_key = req.api_key
    if hasattr(provider, 'api_base') and req.api_base:
        provider.api_base = req.api_base
    return {"status": "ok", "provider": req.provider, "configured": True}


@app.get("/get_state")
def get_state(project_id: str):
    if not controller.engine.exists(project_id):
        raise HTTPException(404, "项目不存在")
    s = controller.engine.load(project_id)
    return {
        "project_id": s.project_id,
        "title": s.title,
        "genre": s.genre,
        "current_chapter": s.current_chapter,
        "total_chapters_planned": s.total_chapters_planned,
        "story_outline": s.story_outline,
        "world": {"rules": s.world.rules, "locations": s.world.locations},
        "characters": [
            {
                "name": c.name, "role": c.role,
                "current_state": c.current_state,
                "state_history": c.state_history,
            } for c in s.characters.characters
        ],
        "timeline": [
            {"chapter": e.chapter, "events": e.events}
            for e in s.timeline.entries
        ],
        "chapters": [
            {
                "index": r.index, "title": r.title,
                "word_count": r.word_count,
                "audit_status": r.audit_result.status.value if r.audit_result else "none",
                "plan": {
                    "goal": r.chapter_plan.chapter_goal,
                    "key_events": r.chapter_plan.key_events,
                    "tension": r.chapter_plan.tension_curve,
                } if r.chapter_plan else None,
            } for r in s.chapters.records
        ],
        "chapters_full": [
            {"index": r.index, "title": r.title, "content": r.content}
            for r in s.chapters.records
        ],
        "diff_log": [
            {
                "chapter_index": d.chapter_index,
                "character_changes": d.character_changes,
                "timeline_events": d.timeline_events,
                "status": d.status.value,
            } for d in s.diff_log
        ],
        "novel_outline": {
            "title": s.novel_outline.title,
            "theme": s.novel_outline.theme,
            "main_plot": s.novel_outline.main_plot,
            "ending": s.novel_outline.ending,
        } if s.novel_outline else None,
        "volume_outlines": [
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
        ],
        "chapter_outlines": [
            {
                "chapter_index": c.chapter_index,
                "volume_index": c.volume_index,
                "title": c.title,
                "goal": c.goal,
                "key_events": c.key_events,
                "character_focus": c.character_focus,
                "character_actions": c.character_actions,
                "tension": c.tension,
            } for c in s.chapter_outlines
        ],
        # Phase 4: Consistency engine
        "character_growth": [
            {
                "char_id": t.char_id,
                "name": t.name,
                "initial_traits": t.initial_traits,
                "power_trend": t.power_trend,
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
        ],
        "timeline_system": {
            "story_day": s.timeline_system.story_day,
            "events": [
                {
                    "event_id": e.event_id,
                    "chapter": e.chapter,
                    "title": e.title,
                    "description": e.description,
                    "causes": e.causes,
                    "effects": e.effects,
                } for e in s.timeline_system.events
            ],
        },
        "world_machine": {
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
        },
    }


@app.get("/list_projects")
def list_projects():
    import json as _json
    import glob as _glob
    projects = []
    for fpath in _glob.glob(os.path.join(STATE_DIR, "*.json")):
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                raw = _json.load(f)
            projects.append({
                "project_id": raw.get("project_id", ""),
                "title": raw.get("title", ""),
                "genre": raw.get("genre", ""),
                "current_chapter": raw.get("current_chapter", 0),
                "total_chapters_planned": raw.get("total_chapters_planned", 0),
                "updated_at": raw.get("updated_at", ""),
            })
        except Exception:
            continue
    projects.sort(key=lambda p: p.get("updated_at", ""), reverse=True)
    return projects


# ── Phase: Trash Bin ──


@app.post("/trash_project")
def trash_project(project_id: str):
    """Move project to trash."""
    ok = controller.engine.trash(project_id)
    if not ok:
        raise HTTPException(404, "项目不存在")
    return {"status": "trashed", "project_id": project_id}


@app.post("/restore_project")
def restore_project(project_id: str):
    """Restore project from trash."""
    ok = controller.engine.restore(project_id)
    if not ok:
        raise HTTPException(404, "回收站中未找到该项目")
    return {"status": "restored", "project_id": project_id}


@app.get("/list_trash")
def list_trash():
    """List all projects in trash."""
    return controller.engine.list_trash()


@app.post("/empty_trash")
def empty_trash():
    """Permanently delete all trashed projects."""
    count = controller.engine.empty_trash()
    return {"status": "emptied", "count": count}


@app.post("/delete_forever")
def delete_forever(project_id: str):
    """Permanently delete a single project from trash."""
    import os as _os
    import glob as _glob
    trash_dir = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "projects", "trash"
    )
    fpath = os.path.join(trash_dir, f"{project_id}.json")
    if _os.path.exists(fpath):
        _os.remove(fpath)
        return {"status": "deleted", "project_id": project_id}
    raise HTTPException(404, "回收站中未找到该项目")


@app.get("/")
def root():
    if os.path.isdir(STATIC_DIR):
        index_path = os.path.join(STATIC_DIR, "index.html")
        if os.path.isfile(index_path):
            return FileResponse(index_path)
    return {
        "service": "AI Novel OS v2 (Upgraded)",
        "architecture": "Plan → Write → Audit → (Pass → Diff → Merge | Fail → Rewrite)",
        "endpoints": {
            "POST /start_project": "创建项目 {title, seed, total_chapters}",
            "POST /generate_next_chapter": "生成下一章 ?project_id=xxx",
            "GET /get_state": "获取完整状态 ?project_id=xxx",
        },
    }


# ── Phase 2: Proposal System ──
proposal_generator = ProposalGenerator()


class ProposalRequest(BaseModel):
    seed: str


@app.post("/generate_proposal")
def generate_proposal(req: ProposalRequest):
    """Generate a complete project proposal from a creative seed."""
    proposal = proposal_generator.generate(req.seed)
    return _proposal_to_response(proposal)


# ── Phase 3: Proposal Card Drawing ──

class ReshuffleRequest(BaseModel):
    seed: str
    genre: str = ""
    section: str  # 'world', 'character', 'golden_finger'


@app.post("/proposal_reshuffle")
def proposal_reshuffle(req: ReshuffleRequest):
    """Re-draw a single section of the proposal (world/character/golden_finger)."""
    if req.section not in ("world", "character", "golden_finger"):
        raise HTTPException(400, f"Unknown section: {req.section}")
    genre = req.genre or proposal_generator._detect_genre(req.seed)
    result = proposal_generator.reshuffle_section(req.seed, genre, req.section)
    if "error" in result:
        raise HTTPException(400, result["error"])
    return result


def _proposal_to_response(proposal: ProjectProposal) -> dict:
    """Serialize a ProjectProposal to API response dict."""
    resp = {
        "title": proposal.title,
        "blurb": proposal.blurb,
        "selling_points": proposal.selling_points,
        "world_setting": proposal.world_setting,
        "protagonist": proposal.protagonist,
        "golden_finger": proposal.golden_finger,
        "target_audience": proposal.target_audience,
        "core_pleasures": proposal.core_pleasures,
        "genre": proposal.genre,
        "estimated_chapters": proposal.estimated_chapters,
    }
    # Include card data if present (Phase 3)
    if proposal.world_card:
        resp["world_card"] = proposal.world_card
    if proposal.character_card:
        resp["character_card"] = proposal.character_card
    if proposal.golden_finger_card:
        resp["golden_finger_card"] = proposal.golden_finger_card
    return resp


card_drawer = CardDrawer()


@app.post("/draw_cards")
def draw_cards(genre: str = "修仙", world_count: int = 3,
               char_count: int = 5, finger_count: int = 3):
    """Draw cards from all three pools. Returns world, character, and golden finger cards."""
    result = card_drawer.draw_all(genre, world_count, char_count, finger_count)
    return {
        "world_cards": [card_to_dict(c) for c in result["world_cards"]],
        "character_cards": [card_to_dict(c) for c in result["character_cards"]],
        "golden_finger_cards": [card_to_dict(c) for c in result["golden_finger_cards"]],
    }


@app.post("/draw_world_cards")
def draw_world_cards(genre: str = "修仙", count: int = 3):
    result = card_drawer.draw_world_cards(genre, count)
    return {"cards": [card_to_dict(c) for c in result]}


@app.post("/draw_character_cards")
def draw_character_cards(genre: str = "修仙", count: int = 5):
    result = card_drawer.draw_character_cards(genre, count)
    return {"cards": [card_to_dict(c) for c in result]}


@app.post("/draw_golden_finger_cards")
def draw_golden_finger_cards(genre: str = "修仙", count: int = 3):
    result = card_drawer.draw_golden_finger_cards(genre, count)
    return {"cards": [card_to_dict(c) for c in result]}


def _detect_genre(seed: str) -> str:
    kw = {
        "修仙": ["修仙", "仙侠", "修真", "灵气", "飞升", "渡劫", "宗门"],
        "都市": ["都市", "职场", "商战", "现代", "城市", "公司"],
        "科幻": ["科幻", "外星", "宇宙", "AI", "人工智能", "未来", "星际"],
    }
    seed_lower = seed.lower()
    for g, keys in kw.items():
        for k in keys:
            if k in seed_lower:
                return g
    return "修仙"


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)