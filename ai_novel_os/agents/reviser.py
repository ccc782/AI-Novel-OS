from __future__ import annotations
from models.project import (
    ChapterOutline, ChapterContent, ChapterStateData, ChapterStatus,
    Patch, CharacterState, WorldState, TimelineState, ChapterState,
)
from state_engine.engine import StateEngine


class ReviserAgent:
    def __init__(self, state_engine: StateEngine):
        self._state = state_engine

    def revise(self, project_id: str, chapter: ChapterOutline,
                content: ChapterContent, audit_result: dict,
                original_patch: Patch) -> tuple[ChapterContent, Patch, dict]:
        if audit_result["result"] == "pass":
            return content, original_patch, {"revised": False, "changes": []}

        working_memory = self._state.get_working_memory(project_id)
        chars = working_memory["characters"]
        changes = []
        revised_content = content.content

        for check in audit_result.get("checks", []):
            if check["type"] == "ooc" and check["result"] == "fail":
                main_char = list(chars.characters.values())[0] if chars.characters else None
                if main_char and main_char.name not in revised_content:
                    insert = f"\n\n{main_char.name}的身影出现在视野之中，他的目光坚定而深邃。"
                    revised_content = insert + revised_content
                    changes.append(f"添加了主角{main_char.name}的出场")

            if check["type"] == "world" and check["result"] == "fail":
                world = working_memory["world"]
                if world.world_rules:
                    rule = world.world_rules[0]
                    if rule not in revised_content:
                        insert = f"\n\n在这片天地之间，{rule}。"
                        revised_content = revised_content + insert
                        changes.append(f"添加了世界规则描述")

            if check["type"] == "character_state" and check["result"] == "fail":
                for char in chars.characters.values():
                    if char.current_state and char.current_state not in revised_content:
                        insert = f"\n\n经历了这些之后，{char.name}感到自己{char.current_state}。"
                        revised_content = revised_content + insert
                        changes.append(f"添加了角色{char.name}的状态描述")
                        break

        revised = ChapterContent(
            chapter_key=content.chapter_key,
            title=content.title,
            content=revised_content,
            word_count=len(revised_content),
        )

        revised_patch = original_patch

        return revised, revised_patch, {"revised": True, "changes": changes}


reviser_agent: ReviserAgent = None


def get_reviser(state_engine: StateEngine) -> ReviserAgent:
    global reviser_agent
    if reviser_agent is None:
        reviser_agent = ReviserAgent(state_engine)
    return reviser_agent