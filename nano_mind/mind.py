"""Mind — collective/org-level knowledge base for nano-eco."""
from __future__ import annotations
import hashlib
import os
from datetime import datetime
from typing import List, Optional

from nano_mind.store import MindStore


def _default_path() -> str:
    custom = os.environ.get("NANO_MIND_PATH")
    if custom:
        return custom
    return os.path.join(os.path.expanduser("~"), ".nano-mind", "mind.db")


def _make_id(topic: str, content: str) -> str:
    h = hashlib.sha256(f"{topic}:{content[:200]}".encode()).hexdigest()[:12]
    return f"{topic.replace(' ','_')}_{h}"


class Mind:
    """
    Collective knowledge base — shared across all agents in the organization.
    Unlike nano-memory (per-agent), nano-mind is org-wide institutional knowledge.

    Door 1 — standalone:
        mind = Mind()
        mind.learn("finance", "Q2 revenue was $2.4M, up 18% YoY.", source="finance-agent")
        results = mind.recall("revenue growth")

    Door 2 — nano-eco (shared via NANO_MIND_PATH env var):
        import os; os.environ["NANO_MIND_PATH"] = "~/.nano-org/mind.db"
        mind = Mind()
    """

    def __init__(self, path: str = "") -> None:
        self._store = MindStore(path or _default_path())

    # ── Write ──────────────────────────────────────────────────────────────────

    def learn(
        self,
        topic: str,
        content: str,
        source: str = "",
        agent_id: str = "",
        tags: List[str] = None,
        id: str = "",
    ) -> str:
        """
        Store a piece of knowledge in the org mind.
        Returns the knowledge ID.

        topic:   category/domain (e.g. "finance", "product", "customer")
        content: the actual knowledge text
        source:  where it came from (agent name, document, URL)
        agent_id: which agent wrote this
        tags:    optional labels for filtering
        id:      custom ID (auto-generated if not provided)
        """
        kid = id or _make_id(topic, content)
        self._store.write(
            id=kid,
            topic=topic,
            content=content,
            source=source,
            agent_id=agent_id,
            tags=tags or [],
        )
        return kid

    def update(self, id: str, content: str, agent_id: str = "") -> None:
        """Update existing knowledge entry."""
        existing = self._store.get(id)
        if not existing:
            raise KeyError(f"Knowledge '{id}' not found.")
        self._store.write(
            id=id,
            topic=existing["topic"],
            content=content,
            source=existing["source"],
            agent_id=agent_id or existing["agent_id"],
            tags=existing.get("tags", []),
        )

    def forget(self, id: str) -> None:
        """Remove knowledge entry."""
        self._store.delete(id)

    # ── Read ───────────────────────────────────────────────────────────────────

    def recall(self, query: str, topic: str = "", limit: int = 5) -> List[dict]:
        """
        Full-text search across org knowledge.
        Returns list of matching records, most relevant first.
        """
        return self._store.search(query, topic=topic, limit=limit)

    def get(self, id: str) -> Optional[dict]:
        """Get specific knowledge entry by ID."""
        return self._store.get(id)

    def by_topic(self, topic: str, limit: int = 50) -> List[dict]:
        """List all knowledge under a topic."""
        return self._store.list_by_topic(topic, limit=limit)

    def topics(self) -> List[str]:
        """List all known topics in org mind."""
        return self._store.list_topics()

    def stats(self) -> dict:
        """Return org mind statistics."""
        return self._store.stats()

    # ── Context builder (for agents) ───────────────────────────────────────────

    def context_for(self, query: str, topic: str = "", limit: int = 5) -> str:
        """
        Build a context string from relevant knowledge for injection into agent prompts.
        Agents call this to get org knowledge before answering.

        Example:
            prompt = f"Org knowledge:\\n{mind.context_for('Q2 revenue')}\\n\\nTask: {task}"
        """
        records = self.recall(query, topic=topic, limit=limit)
        if not records:
            return ""
        lines = ["[Org Knowledge]"]
        for r in records:
            lines.append(f"- [{r['topic']}] {r['content']} (source: {r['source']})")
        return "\n".join(lines)
