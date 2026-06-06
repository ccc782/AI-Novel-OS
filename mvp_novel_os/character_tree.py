from __future__ import annotations
from models import CharacterGrowthTree, CharacterGrowthNode, StateSnapshot, StateDiff


class CharacterTreeManager:
    """Manages character growth trees — tracks power levels, states, relationships."""

    # ── Initialization ──

    def init_from_snapshot(self, snapshot: StateSnapshot) -> list[CharacterGrowthTree]:
        """Create initial growth trees from existing characters."""
        trees = []
        for c in snapshot.characters.characters:
            tree = CharacterGrowthTree(
                char_id=c.char_id,
                name=c.name,
                initial_traits={
                    "role": c.role,
                    "personality": c.personality,
                    "goals": c.goals,
                },
            )
            # Create initial node from current state
            node = CharacterGrowthNode(
                chapter=0,
                power_level=50,
                state=c.current_state or "登场",
                key_development=f"{c.name}加入故事",
            )
            tree.growth_path.append(node)
            trees.append(tree)
        return trees

    # ── Update ──

    def apply_diff(self, trees: list[CharacterGrowthTree],
                   diff: StateDiff) -> list[CharacterGrowthTree]:
        """Apply character changes from a StateDiff to growth trees."""
        import copy
        trees = copy.deepcopy(trees)

        for change in diff.character_changes:
            char_id = change.get("char_id", "")
            new_state = change.get("new_state", "")

            tree = self._find_tree(trees, char_id)
            if not tree:
                continue

            last = tree.last_node
            prev_power = last.power_level if last else 50
            prev_state = last.state if last else ""

            # Determine power level change from state description
            power_delta = self._estimate_power_delta(prev_state, new_state)
            power_level = max(1, min(100, prev_power + power_delta))

            # Track relationships mentioned in the change
            relationships = {}
            if last:
                relationships = dict(last.relationships)

            node = CharacterGrowthNode(
                chapter=diff.chapter_index,
                power_level=power_level,
                state=new_state or prev_state,
                key_development=new_state or "状态变化",
                relationships=relationships,
            )
            tree.growth_path.append(node)

        return trees

    # ── Analysis ──

    def detect_stagnation(self, trees: list[CharacterGrowthTree],
                          threshold: int = 10) -> list[dict]:
        """Detect characters who haven't changed in N+ chapters."""
        issues = []
        for tree in trees:
            path = tree.growth_path
            if len(path) < threshold:
                continue
            recent = path[-threshold:]
            states = {n.state for n in recent}
            if len(states) <= 1:
                issues.append({
                    "char_id": tree.char_id,
                    "name": tree.name,
                    "issue": f"{tree.name}已连续{threshold}章无状态变化",
                    "severity": "warning",
                })
        return issues

    def detect_power_anomaly(self, trees: list[CharacterGrowthTree]) -> list[dict]:
        """Detect sudden power level spikes or drops."""
        issues = []
        for tree in trees:
            path = tree.growth_path
            if len(path) < 2:
                continue
            last_two = path[-2:]
            delta = last_two[1].power_level - last_two[0].power_level
            if abs(delta) > 30:
                issues.append({
                    "char_id": tree.char_id,
                    "name": tree.name,
                    "issue": f"{tree.name}战力突然{'提升' if delta > 0 else '下降'}{abs(delta)}点",
                    "severity": "error" if abs(delta) > 40 else "warning",
                })
        return issues

    def detect_relationship_drift(self, trees: list[CharacterGrowthTree]) -> list[dict]:
        """Detect unrealistic relationship changes."""
        issues = []
        for tree in trees:
            path = tree.growth_path
            if len(path) < 5:
                continue
            recent = path[-5:]
            for i in range(1, len(recent)):
                prev_rels = recent[i - 1].relationships
                curr_rels = recent[i].relationships
                for name, curr_rel in curr_rels.items():
                    if name in prev_rels:
                        prev_rel = prev_rels[name]
                        if prev_rel in ("亲密", "盟友") and curr_rel in ("敌对", "仇敌"):
                            issues.append({
                                "char_id": tree.char_id,
                                "name": tree.name,
                                "issue": f"{tree.name}与{name}的关系从{prev_rel}突变为{curr_rel}",
                                "severity": "warning",
                            })
        return issues

    def check_all(self, trees: list[CharacterGrowthTree]) -> list[dict]:
        """Run all consistency checks on character growth trees."""
        issues = []
        issues.extend(self.detect_stagnation(trees))
        issues.extend(self.detect_power_anomaly(trees))
        issues.extend(self.detect_relationship_drift(trees))
        return issues

    # ── Helpers ──

    def _find_tree(self, trees: list[CharacterGrowthTree],
                   char_id: str) -> CharacterGrowthTree | None:
        for t in trees:
            if t.char_id == char_id:
                return t
        return None

    @staticmethod
    def _estimate_power_delta(prev: str, curr: str) -> int:
        """Roughly estimate power change from state text."""
        gains = ["突破", "进阶", "觉醒", "领悟", "升级", "变强", "获得"]
        losses = ["受伤", "虚弱", "封印", "中毒", "耗尽", "重创"]
        delta = 0
        prev_lower = prev.lower()
        curr_lower = curr.lower()
        for g in gains:
            if g in curr_lower and g not in prev_lower:
                delta += 10
        for l in losses:
            if l in curr_lower and l not in prev_lower:
                delta -= 10
        return delta