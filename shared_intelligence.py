"""Project-scoped semantic exchange. In-memory reference implementation, not a network runtime."""
from dataclasses import dataclass
from enum import Enum

class Kind(str, Enum):
    EVIDENCE = "evidence"
    HYPOTHESIS = "hypothesis"
    PROPOSAL = "proposal"
    CRITIQUE = "critique"

@dataclass(frozen=True)
class Intent:
    project_id: str
    objective: str
    constraints: tuple[str, ...]
    success_criteria: tuple[str, ...]

@dataclass(frozen=True)
class Contribution:
    id: str
    author: str
    kind: Kind
    topic: str
    statement: str
    sources: tuple[str, ...] = ()
    parents: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()

@dataclass(frozen=True)
class Decision:
    topic: str
    selected: str
    considered: tuple[str, ...]
    reviewer: str
    rationale: str

class SharedContext:
    """Single-process append-only exchange; actor IDs must be authenticated upstream."""
    def __init__(self, intent: Intent, participants: set[str], human_reviewers: set[str]):
        if not intent.project_id.strip() or not intent.objective.strip():
            raise ValueError("project and objective required")
        if not human_reviewers or not human_reviewers <= participants:
            raise ValueError("human reviewers must be participants")
        self.intent = intent
        self._participants = frozenset(participants)
        self._reviewers = frozenset(human_reviewers)
        self._records = {}
        self._decisions = []

    def _check(self, actor):
        if actor not in self._participants:
            raise PermissionError("not a project participant")

    def publish(self, actor: str, item: Contribution):
        self._check(actor)
        if actor != item.author:
            raise PermissionError("author mismatch")
        if not isinstance(item.kind, Kind):
            raise ValueError("unknown contribution kind")
        if not all(s.strip() for s in (item.id, item.topic, item.statement)):
            raise ValueError("id, topic and statement required")
        if item.id in self._records:
            raise ValueError("duplicate contribution")
        if any(p not in self._records for p in item.parents):
            raise ValueError("unknown parent")
        if item.kind == Kind.EVIDENCE and not any(s.strip() for s in item.sources):
            raise ValueError("evidence requires source reference")
        self._records[item.id] = item

    def snapshot(self, actor: str, topic: str | None = None):
        self._check(actor)
        return tuple(x for x in self._records.values() if topic is None or x.topic == topic)

    def decide(self, actor: str, topic: str, selected: str, rationale: str):
        self._check(actor)
        if actor not in self._reviewers:
            raise PermissionError("human approval required")
        records = self.snapshot(actor, topic)
        if not any(x.id == selected and x.kind == Kind.PROPOSAL for x in records):
            raise ValueError("select an existing proposal for this topic")
        if not rationale.strip():
            raise ValueError("decision rationale required")
        result = Decision(topic, selected, tuple(x.id for x in records), actor, rationale)
        self._decisions.append(result)
        return result

    def decisions(self, actor: str):
        self._check(actor)
        return tuple(self._decisions)
