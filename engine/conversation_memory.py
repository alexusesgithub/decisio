"""
Conversation Memory
===================
Persistent investigation state across HTTP requests.

Stores: evidence, asked questions, answers, contradictions, behavioral insights,
        investigation feed events, and the knowledge graph.

Every HTTP round-trip serializes/deserializes this via Flask session.
"""
import datetime
from typing import List, Dict, Any
from business_state import BusinessState
from knowledge_graph import KnowledgeGraph


class Evidence:
    """Atomic unit of business knowledge extracted from any source."""

    def __init__(
        self,
        category: str,
        metric: str,
        value: str,
        confidence: float,
        source: str = "interview",
    ):
        self.category = category
        self.metric = metric
        self.value = str(value)
        self.confidence = float(confidence)
        self.source = source  # "intake", "intake_change", "interview", "excel"
        self.timestamp = datetime.datetime.now().isoformat()

    def to_dict(self) -> dict:
        return {
            "category": self.category,
            "metric": self.metric,
            "value": self.value,
            "confidence": self.confidence,
            "source": self.source,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Evidence":
        ev = cls(
            category=data.get("category", ""),
            metric=data.get("metric", ""),
            value=data.get("value", ""),
            confidence=data.get("confidence", 0.0),
            source=data.get("source", "unknown"),
        )
        ev.timestamp = data.get("timestamp", ev.timestamp)
        return ev


class FeedEvent:
    """A timestamped event in the investigation timeline (like GitHub activity)."""

    ICONS = {
        "evidence":    "✓",
        "hypothesis":  "🔬",
        "contradiction": "⚠",
        "opportunity": "💡",
        "confidence":  "📈",
        "question":    "❓",
        "warning":     "🚨",
        "info":        "ℹ",
    }

    def __init__(self, category: str, text: str, delta: str = ""):
        self.category = category
        self.text = text
        self.delta = delta  # e.g. "+8%" for confidence changes
        self.icon = self.ICONS.get(category, "•")
        self.timestamp = datetime.datetime.now().strftime("%H:%M:%S")

    def to_dict(self) -> dict:
        return {
            "category": self.category,
            "text": self.text,
            "delta": self.delta,
            "icon": self.icon,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "FeedEvent":
        ev = cls(data.get("category", "info"), data.get("text", ""), data.get("delta", ""))
        ev.timestamp = data.get("timestamp", ev.timestamp)
        return ev


class BusinessContext:
    """
    Complete investigation state for a single business analysis session.

    This is the single source of truth shared across all engine modules.
    Serialized to Flask session after every HTTP round-trip.
    """

    def __init__(self):
        # ── Core identity ─────────────────────────────────────────────────────
        self.business_name: str = ""
        self.industry: str = ""
        self.goal: str = ""
        self.decision_needed: str = ""

        # ── Investigation memory ──────────────────────────────────────────────
        self.asked_questions: List[str] = []
        self.raw_answers: Dict[str, str] = {}
        self.evidence_db: List[Evidence] = []
        self.contradictions: List[dict] = []
        self.behavioral_insights: List[dict] = []

        # ── Investigation feed (timeline) ─────────────────────────────────────
        self.feed: List[FeedEvent] = []

        # ── AI Brain sub-systems ──────────────────────────────────────────────
        self.state: BusinessState = BusinessState()
        self.kg: KnowledgeGraph = KnowledgeGraph()

    # ── Loading ───────────────────────────────────────────────────────────────

    def load_intake(self, form_data: dict) -> None:
        """Seeds initial context from intake form data."""
        self.business_name = form_data.get("business_name", "")
        self.industry = form_data.get("industry", "Unknown")
        self.goal = form_data.get("biggest_problem", "")
        self.decision_needed = form_data.get("decision_needed", "")

        # Add feed event
        self.add_feed_event(
            "info",
            f"Investigation started: {self.business_name} ({self.industry})",
        )
        if self.goal:
            self.add_feed_event(
                "info",
                f"Primary concern: {self.goal}",
            )

    # ── Evidence management ───────────────────────────────────────────────────

    def add_evidence(self, evidence: Evidence) -> bool:
        """
        Adds evidence to the database.
        Deduplicates on (category, metric, value) key.
        Returns True if added, False if duplicate.
        """
        dedup_key = (evidence.category, evidence.metric, evidence.value)
        for existing in self.evidence_db:
            if (existing.category, existing.metric, existing.value) == dedup_key:
                return False

        self.evidence_db.append(evidence)
        self.state.update_metric(evidence.category, evidence.metric, evidence.value, evidence.confidence)
        self.kg.add_evidence(evidence.metric, evidence.to_dict())
        return True

    def add_evidence_batch(self, evidence_list: List[Evidence]) -> int:
        """Adds multiple evidence items, returns count of new items added."""
        added = 0
        for ev in evidence_list:
            if self.add_evidence(ev):
                added += 1
        return added

    # ── Feed management ───────────────────────────────────────────────────────

    def add_feed_event(self, category: str, text: str, delta: str = "") -> None:
        """Adds a timestamped event to the investigation feed."""
        self.feed.append(FeedEvent(category, text, delta))
        # Keep only last 20 events for session size
        if len(self.feed) > 20:
            self.feed = self.feed[-20:]

    # ── Serialization ─────────────────────────────────────────────────────────

    def to_dict(self) -> dict:
        """Serialize for Flask session storage."""
        return {
            "business_name": self.business_name,
            "industry": self.industry,
            "goal": self.goal,
            "decision_needed": self.decision_needed,
            "asked_questions": self.asked_questions,
            "raw_answers": self.raw_answers,
            "evidence_db": [e.to_dict() for e in self.evidence_db],
            "contradictions": self.contradictions,
            "behavioral_insights": self.behavioral_insights,
            "feed": [f.to_dict() for f in self.feed],
            "state": self.state.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "BusinessContext":
        """Reconstruct from Flask session dict."""
        ctx = cls()
        ctx.business_name = data.get("business_name", "")
        ctx.industry = data.get("industry", "Unknown")
        ctx.goal = data.get("goal", "")
        ctx.decision_needed = data.get("decision_needed", "")
        ctx.asked_questions = data.get("asked_questions", [])
        ctx.raw_answers = data.get("raw_answers", {})
        ctx.contradictions = data.get("contradictions", [])
        ctx.behavioral_insights = data.get("behavioral_insights", [])

        # Restore feed
        ctx.feed = [FeedEvent.from_dict(f) for f in data.get("feed", [])]

        # Restore state
        ctx.state = BusinessState.from_dict(data.get("state", {}))

        # Restore evidence and rebuild KG
        for ev_data in data.get("evidence_db", []):
            ev = Evidence.from_dict(ev_data)
            ctx.evidence_db.append(ev)
            ctx.kg.add_evidence(ev.metric, ev.to_dict())

        return ctx
