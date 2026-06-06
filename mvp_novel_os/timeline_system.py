from __future__ import annotations
import uuid
from datetime import datetime
from models import StoryEvent, TimelineSystem, StateSnapshot, StateDiff


class TimelineManager:
    """Manages enhanced timeline with causal tracking and story time."""

    # ── Initialization ──

    def init_from_snapshot(self, snapshot: StateSnapshot) -> TimelineSystem:
        """Create timeline system from existing timeline entries."""
        ts = TimelineSystem()
        for entry in snapshot.timeline.entries:
            for event_text in entry.events:
                se = StoryEvent(
                    event_id=self._make_id(entry.chapter, len(ts.events)),
                    chapter=entry.chapter,
                    title=event_text[:20],
                    description=event_text,
                )
                ts.events.append(se)
        return ts

    # ── Update ──

    def apply_diff(self, ts: TimelineSystem, diff: StateDiff) -> TimelineSystem:
        """Add events from StateDiff and link causal chains."""
        import copy
        ts = copy.deepcopy(ts)

        for event_text in diff.timeline_events:
            se = StoryEvent(
                event_id=self._make_id(diff.chapter_index, len(ts.events)),
                chapter=diff.chapter_index,
                title=event_text[:20],
                description=event_text,
            )
            # Auto-link to previous event as cause
            if ts.events:
                prev_event = ts.events[-1]
                se.causes.append(prev_event.event_id)
                prev_event.effects.append(se.event_id)
            ts.events.append(se)

        # Advance story day every 3 chapters
        if diff.chapter_index > 0 and diff.chapter_index % 3 == 0:
            ts.story_day += 1

        return ts

    # ── Analysis ──

    def detect_broken_chains(self, ts: TimelineSystem) -> list[dict]:
        """Detect events whose causes reference events that don't exist."""
        issues = []
        all_ids = {e.event_id for e in ts.events}
        for event in ts.events:
            for cause_id in event.causes:
                if cause_id not in all_ids:
                    issues.append({
                        "event_id": event.event_id,
                        "chapter": event.chapter,
                        "issue": f"事件「{event.title}」引用了不存在的前因({cause_id})",
                        "severity": "error",
                    })
        return issues

    def detect_missing_effects(self, ts: TimelineSystem) -> list[dict]:
        """Detect events that set up expectations but have no follow-through."""
        issues = []
        for event in ts.events:
            if event.causes and not event.effects:
                # Check if enough chapters passed
                remaining = 50 - event.chapter
                if remaining < 5:
                    issues.append({
                        "event_id": event.event_id,
                        "chapter": event.chapter,
                        "issue": f"事件「{event.title}」有前因无后果，可能成为悬空伏笔",
                        "severity": "warning",
                    })
        return issues

    def detect_time_paradox(self, ts: TimelineSystem) -> list[dict]:
        """Detect events that reference future events."""
        issues = []
        for event in ts.events:
            for effect_id in event.effects:
                effect = self._find_event(ts, effect_id)
                if effect and effect.chapter < event.chapter:
                    issues.append({
                        "event_id": event.event_id,
                        "chapter": event.chapter,
                        "issue": f"事件「{event.title}」的结果发生在之前(第{effect.chapter}章)",
                        "severity": "error",
                    })
        return issues

    def check_all(self, ts: TimelineSystem, total_chapters: int) -> list[dict]:
        """Run all timeline consistency checks."""
        issues = []
        issues.extend(self.detect_broken_chains(ts))
        issues.extend(self.detect_missing_effects(ts))
        issues.extend(self.detect_time_paradox(ts))
        return issues

    # ── Helpers ──

    @staticmethod
    def _make_id(chapter: int, index: int) -> str:
        return f"evt_{chapter}_{index}"

    @staticmethod
    def _find_event(ts: TimelineSystem, event_id: str) -> StoryEvent | None:
        for e in ts.events:
            if e.event_id == event_id:
                return e
        return None