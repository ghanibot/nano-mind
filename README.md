# nano-mind

**Collective org knowledge base for nano-eco — institutional memory shared across all agents.**

Unlike `nano-memory` (per-agent, session-scoped), nano-mind is **org-wide**. Every agent can read and write to it. Knowledge persists forever. The organization gets smarter over time.

## What it does

- Stores knowledge by **topic** (finance, product, customer, research...)
- **Full-text search** across all org knowledge
- Any agent can **learn** new facts and **recall** relevant context
- Agents inject org knowledge into their prompts via `context_for()`
- Pure SQLite, zero dependencies, WAL mode for concurrent access

## Install

```bash
pip install nano-mind
```

## Quick start

```python
from nano_mind import Mind

mind = Mind()

# Finance agent learns something
mind.learn("finance", "Q2 revenue was $2.4M, up 18% YoY.",
           source="finance-agent", agent_id="finance")

# Research agent learns something
mind.learn("product", "Users want dark mode. Requested by 340 customers in Q2.",
           source="support-analysis", agent_id="research")

# Any agent can recall
results = mind.recall("revenue growth")
for r in results:
    print(r["content"])

# Build context string for agent prompt injection
context = mind.context_for("Q2 performance")
prompt = f"{context}\n\nTask: Write executive summary."
```

## CLI

```bash
nano-mind learn finance "Q3 budget approved at $1.2M" --source cfo-memo
nano-mind recall "budget approved"
nano-mind topics
nano-mind stats
nano-mind forget finance_abc123
```

## Agent integration pattern

```python
from nano_mind import Mind
from nano_agent import BaseAgent

class FinanceAgent(BaseAgent):
    agent_id = "finance"

    def on_message(self, msg):
        mind = Mind()
        # Inject org context before answering
        context = mind.context_for(msg.body, topic="finance")
        enriched = f"{context}\n\nTask: {msg.body}"
        result = self.chat(enriched)
        # Write result back to org mind
        mind.learn("finance", result, source="finance-agent", agent_id=self.agent_id)
        return result
```

## How it fits in nano-eco

```
nano-agent A → mind.learn("finance", result)
                        ↓
                   nano-mind (org SQLite)
                        ↓
nano-agent B → mind.context_for("finance") → enriched prompt → better answer
```

nano-mind is the **collective intelligence** layer — the organization knows more than any single agent.
