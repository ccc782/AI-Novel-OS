from __future__ import annotations
from models import StateSnapshot, ChapterPlan, AuditResult, AuditStatus


class AuditorAgent:
    """Checks chapter content against state for consistency."""

    def audit(self, snapshot: StateSnapshot, plan: ChapterPlan,
               content: str) -> AuditResult:
        checks = {}

        ooc_check = self._check_ooc(snapshot, content)
        checks["ooc"] = ooc_check

        timeline_check = self._check_timeline(snapshot, plan, content)
        checks["timeline"] = timeline_check

        world_check = self._check_world(snapshot, content)
        checks["world"] = world_check

        char_action_check = self._check_character_actions(plan, content)
        checks["character_actions"] = char_action_check

        issues = []
        suggestions = []
        for key, check in checks.items():
            if check["status"] == "FAIL":
                issues.append(check["issue"])
                suggestions.append(check["suggestion"])

        status = AuditStatus.PASS if len(issues) == 0 else AuditStatus.FAIL
        return AuditResult(
            status=status,
            chapter_index=plan.chapter_index,
            issues=issues,
            fix_suggestions=suggestions,
            checks_detail=checks,
        )

    def _check_ooc(self, snapshot: StateSnapshot, content: str) -> dict:
        chars = snapshot.characters.characters
        content_lower = content.lower()
        missing = []
        for c in chars[:2]:
            if c.name not in content:
                missing.append(c.name)
        if chars and chars[0].name not in content:
            return {
                "status": "FAIL",
                "issue": f"主角{chars[0].name}未在章节中出场",
                "suggestion": f"在章节开头或关键场景中加入主角{chars[0].name}的出场",
            }
        if len(missing) >= 2:
            return {
                "status": "FAIL",
                "issue": f"重要角色未出场: {missing}",
                "suggestion": f"确保至少主角({chars[0].name})在章节中有出场",
            }
        return {"status": "PASS", "issue": "", "suggestion": ""}

    def _check_timeline(self, snapshot: StateSnapshot, plan: ChapterPlan,
                         content: str) -> dict:
        entries = snapshot.timeline.entries
        if entries:
            last_ch = entries[-1].chapter
            if plan.chapter_index != last_ch + 1:
                return {
                    "status": "FAIL",
                    "issue": f"章节序号跳变: 上章{last_ch} -> 本章{plan.chapter_index}",
                    "suggestion": "检查章节生成顺序是否正确",
                }
        if plan.chapter_index <= snapshot.current_chapter and entries:
            return {
                "status": "FAIL",
                "issue": f"章节{plan.chapter_index}已经存在",
                "suggestion": "跳过已存在的章节",
            }
        return {"status": "PASS", "issue": "", "suggestion": ""}

    def _check_world(self, snapshot: StateSnapshot, content: str) -> dict:
        rules = snapshot.world.rules
        if not rules:
            return {"status": "PASS", "issue": "", "suggestion": ""}
        content_lower = content.lower()
        matched = 0
        for rule in rules[:3]:
            for i in range(0, len(rule) - 1, 2):
                chunk = rule[i:i+2].lower()
                if chunk in content_lower:
                    matched += 1
                    break
        if matched == 0 and len(rules) >= 1:
            return {
                "status": "FAIL",
                "issue": "章节内容未体现世界观规则",
                "suggestion": f"在叙述中融入世界元素（如：{rules[0][:10]}...）",
            }
        return {"status": "PASS", "issue": "", "suggestion": ""}

    def _check_character_actions(self, plan: ChapterPlan, content: str) -> dict:
        if not plan.character_actions:
            return {"status": "PASS", "issue": "", "suggestion": ""}
        main_action = plan.character_actions[0] if plan.character_actions else None
        if main_action and main_action.get("name", "") not in content:
            return {
                "status": "FAIL",
                "issue": f"主角{main_action['name']}的计划行为未在章节中体现",
                "suggestion": f"在章节中加入{main_action.get('action', '')}的相关描述",
            }
        return {"status": "PASS", "issue": "", "suggestion": ""}