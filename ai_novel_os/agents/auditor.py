from __future__ import annotations
from models.project import (
    ChapterOutline, ChapterContent, ChapterStateData, ChapterStatus,
    AuditResult, CharacterState, WorldState, TimelineState, ChapterState,
)
from state_engine.engine import StateEngine


class AuditorAgent:
    def __init__(self, state_engine: StateEngine):
        self._state = state_engine

    def audit(self, project_id: str, chapter: ChapterOutline,
               content: ChapterContent) -> dict:
        working_memory = self._state.get_working_memory(project_id)
        chars = working_memory["characters"]
        world = working_memory["world"]
        timeline = working_memory["timeline"]
        chapters = working_memory["chapters"]

        checks = []

        ooc_result = self._check_ooc(chapter, content, chars)
        checks.append(ooc_result)

        timeline_result = self._check_timeline(chapter, timeline, chapters)
        checks.append(timeline_result)

        world_result = self._check_world_consistency(chapter, content, world)
        checks.append(world_result)

        character_result = self._check_character_consistency(chapter, content, chars)
        checks.append(character_result)

        all_pass = all(c["result"] == "pass" for c in checks)
        overall = AuditResult.PASS if all_pass else AuditResult.FAIL

        suggestions = []
        for c in checks:
            if c["result"] == "fail":
                suggestions.append(c["suggestion"])

        return {
            "result": overall.value,
            "checks": checks,
            "suggestions": suggestions,
            "chapter_key": f"v{chapter.volume_index}_c{chapter.chapter_index}",
        }

    def _check_ooc(self, chapter: ChapterOutline, content: ChapterContent,
                    chars: CharacterState) -> dict:
        char_list = list(chars.characters.values())
        if not char_list:
            return {"type": "ooc", "result": "pass", "detail": "无角色数据", "suggestion": ""}

        main_char = char_list[0]
        if main_char.name not in content.content:
            return {
                "type": "ooc",
                "result": "fail",
                "detail": f"章节内容中未提及主角{main_char.name}",
                "suggestion": f"需要在章节中加入主角{main_char.name}的出场内容",
            }

        return {"type": "ooc", "result": "pass", "detail": "角色出场正常", "suggestion": ""}

    def _check_timeline(self, chapter: ChapterOutline, timeline: TimelineState,
                         chapters: ChapterState) -> dict:
        chapter_key = f"v{chapter.volume_index}_c{chapter.chapter_index}"
        existing_events = [e for e in timeline.events if e.chapter_key == chapter_key and e.event_type == "chapter_event"]
        if existing_events:
            return {
                "type": "timeline",
                "result": "fail",
                "detail": f"章节{chapter_key}已在时间线中存在",
                "suggestion": "可能需要检查是否存在重复写入",
            }
        return {"type": "timeline", "result": "pass", "detail": "时间线检查通过", "suggestion": ""}

    def _check_world_consistency(self, chapter: ChapterOutline,
                                   content: ChapterContent,
                                   world: WorldState) -> dict:
        if not world.world_rules:
            return {"type": "world", "result": "pass", "detail": "无世界规则可检查", "suggestion": ""}

        content_lower = content.content.lower()
        rule_violations = []
        for rule in world.world_rules:
            key_terms = self._extract_key_terms(rule)
            for term in key_terms:
                if term.lower() in content_lower:
                    break
            else:
                if len(world.world_rules) > 2:
                    rule_violations.append(rule)

        if len(rule_violations) >= len(world.world_rules):
            return {
                "type": "world",
                "result": "fail",
                "detail": f"章节内容可能偏离世界规则",
                "suggestion": "建议在章节中融入更多世界设定元素",
            }

        return {"type": "world", "result": "pass", "detail": "世界观一致性通过", "suggestion": ""}

    def _check_character_consistency(self, chapter: ChapterOutline,
                                       content: ChapterContent,
                                       chars: CharacterState) -> dict:
        for char in chars.characters.values():
            if char.current_state and char.current_state not in content.content and chapter.chapter_index > 0:
                return {
                    "type": "character_state",
                    "result": "fail",
                    "detail": f"角色{char.name}的状态变化未在章节中体现",
                    "suggestion": f"需要描述角色{char.name}当前的成长状态：{char.current_state}",
                }
        return {"type": "character_state", "result": "pass", "detail": "角色状态一致", "suggestion": ""}

    def _extract_key_terms(self, rule: str) -> list[str]:
        terms = []
        for word in rule.replace("，", " ").replace("、", " ").split():
            if len(word) >= 2:
                terms.append(word)
        if not terms and len(rule) >= 2:
            for i in range(0, len(rule) - 1, 2):
                terms.append(rule[i:i+2])
        return terms[:5]


auditor_agent: AuditorAgent = None


def get_auditor(state_engine: StateEngine) -> AuditorAgent:
    global auditor_agent
    if auditor_agent is None:
        auditor_agent = AuditorAgent(state_engine)
    return auditor_agent