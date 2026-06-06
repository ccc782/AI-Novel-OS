from __future__ import annotations
from models import StateSnapshot, AuditResult, AuditStatus, ChapterPlan
from character_tree import CharacterTreeManager
from timeline_system import TimelineManager
from world_state_machine import WorldStateManager


class ConsistencyAuditor:
    """Enhanced consistency checks: character growth, timeline, world state."""

    def __init__(self):
        self._char_mgr = CharacterTreeManager()
        self._timeline_mgr = TimelineManager()
        self._world_mgr = WorldStateManager()

    def audit(self, snapshot: StateSnapshot, plan: ChapterPlan,
              content: str) -> dict:
        """Run all consistency checks and return issues.

        Returns a dict with:
            status: 'PASS' | 'FAIL'
            issues: list of issue dicts
            details: per-module check results
        """
        issues = []
        details = {}

        # 1. Character growth checks
        if snapshot.character_growth:
            char_issues = self._char_mgr.check_all(snapshot.character_growth)
            if char_issues:
                details["character_growth"] = char_issues
                for i in char_issues:
                    issues.append(f"[角色] {i['issue']}")

        # 2. Timeline causality checks
        if snapshot.timeline_system:
            tl_issues = self._timeline_mgr.check_all(
                snapshot.timeline_system,
                snapshot.total_chapters_planned,
            )
            if tl_issues:
                details["timeline"] = tl_issues
                for i in tl_issues:
                    issues.append(f"[时间线] {i['issue']}")

        # 3. World state checks
        if snapshot.world_machine:
            w_issues = self._world_mgr.check_all(snapshot.world_machine)
            if w_issues:
                details["world"] = w_issues
                for i in w_issues:
                    issues.append(f"[世界] {i['issue']}")

        return {
            "status": "PASS" if len(issues) == 0 else "FAIL",
            "issues": issues,
            "details": details,
        }

    # ── Post-generation updates ──

    def update_after_generation(self, snapshot: StateSnapshot,
                                 content: str) -> StateSnapshot:
        """Update consistency systems after a chapter is generated.
        
        Called from LoopController after a chapter passes audit.
        """
        import copy
        sn = copy.deepcopy(snapshot)
        diff = sn.diff_log[-1] if sn.diff_log else None
        if not diff:
            return sn

        # 1. Update character growth trees
        if sn.character_growth:
            sn.character_growth = self._char_mgr.apply_diff(
                sn.character_growth, diff
            )

        # 2. Update timeline system
        if sn.timeline_system:
            sn.timeline_system = self._timeline_mgr.apply_diff(
                sn.timeline_system, diff
            )

        # 3. Update world state machine
        if sn.world_machine:
            sn.world_machine = self._world_mgr.apply_diff(
                sn.world_machine, diff
            )

        return sn