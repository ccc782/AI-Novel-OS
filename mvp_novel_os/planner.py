from __future__ import annotations
import random
import hashlib
from models import StateSnapshot, ChapterPlan
from narrative_lib import GENRE_TEMPLATES, DEFAULT_GENRE


class PlannerAgent:
    """Generates ChapterPlan from story_outline + current state."""

    def __init__(self):
        self._rng = random.Random()

    def plan(self, snapshot: StateSnapshot) -> ChapterPlan:
        chapter_idx = snapshot.current_chapter + 1
        genre = snapshot.genre
        template = GENRE_TEMPLATES.get(genre, GENRE_TEMPLATES[DEFAULT_GENRE])
        stages = template["plot_stages"]
        total = snapshot.total_chapters_planned

        stage_idx = min(chapter_idx * len(stages) // max(total, 1), len(stages) - 1)
        event_idx = (chapter_idx - 1) % len(stages[0]["events"])
        stage = stages[stage_idx]

        self._rng.seed(hashlib.md5(
            f"{snapshot.project_id}_plan_{chapter_idx}".encode()
        ).hexdigest()[:8])

        char_actions = []
        for i, c in enumerate(snapshot.characters.characters):
            action_templates = [
                f"{c.name}在{stage['theme']}中发挥关键作用",
                f"{c.name}面对{stage['conflict']}做出重要选择",
                f"{c.name}发现了关于{stage['theme']}的新线索",
            ]
            char_actions.append({
                "char_id": c.char_id,
                "name": c.name,
                "action": self._rng.choice(action_templates),
            })

        tension_idx = min(chapter_idx % len(stage.get("tension_curve",
            template.get("tension_patterns", ["缓升"]))),
            len(template.get("tension_patterns", ["缓升"])) - 1)
        tension = template.get("tension_patterns", ["缓升"])[tension_idx]

        foreshadowing = ""
        foreshadowing_pool = template.get("foreshadowing_pool", [])
        if foreshadowing_pool and chapter_idx % 5 == 0:
            foreshadowing = self._rng.choice(foreshadowing_pool)

        return ChapterPlan(
            chapter_index=chapter_idx,
            chapter_goal=f"推进剧情：{stage['theme']} — {stage['events'][event_idx]}",
            key_events=[stage["events"][event_idx]],
            character_actions=char_actions,
            tension_curve=tension,
            foreshadowing=foreshadowing,
            stage_theme=stage["theme"],
            stage_conflict=stage["conflict"],
        )