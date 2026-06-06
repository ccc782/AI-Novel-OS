from __future__ import annotations
from copy import deepcopy
from models import FactionState, WorldStateMachine, StateSnapshot, StateDiff


class WorldStateManager:
    """Manages world state machine — factions, map, active rules."""

    # ── Initialization ──

    def init_from_snapshot(self, snapshot: StateSnapshot) -> WorldStateMachine:
        """Create world state machine from existing world state."""
        wm = WorldStateMachine(
            active_rules=list(snapshot.world.rules),
            locations=dict(snapshot.world.locations),
        )
        # Create default factions if world has rules/locations
        if snapshot.world.rules or snapshot.world.locations:
            wm.factions.append(FactionState(
                name="主角势力",
                alignment="good",
                power_level=50,
                current_goal="生存与发展",
            ))
            if len(snapshot.world.locations) > 0:
                first_loc = list(snapshot.world.locations.keys())[0]
                wm.map_state[first_loc] = "主角势力"
                if first_loc not in wm.factions[0].controlled_locations:
                    wm.factions[0].controlled_locations.append(first_loc)
        return wm

    # ── Update ──

    def apply_diff(self, wm: WorldStateMachine, diff: StateDiff) -> WorldStateMachine:
        """Apply world changes from a StateDiff."""
        wm = deepcopy(wm)

        for rule_change in diff.world_changes:
            wm.active_rules.append(rule_change)
            wm.rule_history.append({
                "chapter": diff.chapter_index,
                "rule": rule_change,
                "change": "added",
            })

        # Update story_day advancement from timeline events (handled by TimelineManager)
        return wm

    # ── Analysis ──

    def detect_alignment_flip(self, wm: WorldStateMachine) -> list[dict]:
        """Detect factions that change alignment too suddenly."""
        issues = []
        history = wm.rule_history
        if len(history) < 3:
            return issues

        for faction in wm.factions:
            recent = history[-3:]
            alignments = [r.get("alignment", faction.alignment) for r in recent]
            if len(set(alignments)) > 1:
                issues.append({
                    "faction": faction.name,
                    "issue": f"势力「{faction.name}」阵营近期频繁变化: {alignments}",
                    "severity": "warning",
                })
        return issues

    def detect_rules_conflict(self, wm: WorldStateMachine) -> list[dict]:
        """Detect contradictory world rules."""
        issues = []
        rules = wm.active_rules
        contradictions = [
            ("无法", "可以"),
            ("禁止", "允许"),
            ("枯竭", "充沛"),
            ("毁灭", "重建"),
        ]
        for a, b in contradictions:
            has_a = any(a in r for r in rules)
            has_b = any(b in r for r in rules)
            if has_a and has_b:
                issues.append({
                    "issue": f"世界规则中存在矛盾：同时存在「{a}」和「{b}」相关规则",
                    "severity": "error",
                })
        return issues

    def detect_location_drift(self, wm: WorldStateMachine) -> list[dict]:
        """Detect locations mentioned but not in map or locations dict."""
        issues = []
        # This is a placeholder — the real location check needs content analysis
        return issues

    def check_all(self, wm: WorldStateMachine) -> list[dict]:
        """Run all world consistency checks."""
        issues = []
        issues.extend(self.detect_alignment_flip(wm))
        issues.extend(self.detect_rules_conflict(wm))
        issues.extend(self.detect_location_drift(wm))
        return issues