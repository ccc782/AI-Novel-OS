from __future__ import annotations
from models import StateSnapshot, AuditResult, AuditStatus


class RewriterAgent:
    """Local fix on audit failure. Only repairs broken parts, doesn't rewrite everything."""

    def rewrite(self, snapshot: StateSnapshot, content: str,
                 audit: AuditResult) -> str:
        if audit.status == AuditStatus.PASS:
            return content

        fixed = content
        for issue in audit.issues:
            for check_type, suggestion in zip(
                audit.checks_detail.keys(), audit.fix_suggestions
            ):
                detail = audit.checks_detail.get(check_type, {})
                if detail.get("status") == "FAIL":
                    fixed = self._apply_fix(check_type, fixed, snapshot, suggestion)

        return fixed

    def _apply_fix(self, check_type: str, content: str,
                    snapshot: StateSnapshot, suggestion: str) -> str:
        if check_type == "ooc":
            chars = snapshot.characters.characters
            if chars:
                main = chars[0]
                if main.name not in content:
                    insert = f"\n\n{main.name}的身影出现在视野之中，他的目光中透露出{main.personality[:4]}的特质。"
                    content = insert + content
            return content

        if check_type == "world":
            rules = snapshot.world.rules
            if rules:
                insert = f"\n\n这方天地的规则从未改变——{rules[0]}。"
                if insert not in content:
                    content = content + insert
            return content

        if check_type == "character_actions":
            main = snapshot.characters.characters[0] if snapshot.characters.characters else None
            if main:
                insert = f"\n\n{main.name}按照计划，开始执行下一步行动。"
                if insert not in content:
                    content = content + insert
            return content

        if check_type == "timeline":
            return content

        return content