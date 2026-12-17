"""
Decisio — Follow-up Question Entry Point
========================================
Thin wrapper kept for backwards compatibility. The investigation itself (which
question to ask next, the analyst reasoning, and how answers change the
diagnosis) lives in ``engine.investigation`` and is fully deterministic.
"""
from typing import Any, Dict, List, Optional

try:
    from engine.investigation import next_step
except ImportError:
    from investigation import next_step


def generate_dynamic_followup(
    knowledge_base: Any = None,
    past_qa: Optional[List[Dict[str, Any]]] = None,
    behavioral_signals: Optional[Dict[str, Any]] = None,
    context: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Return the next investigation step for a company.

    ``context`` is the canonical business context. ``knowledge_base`` and
    ``behavioral_signals`` are accepted for older callers and ignored.
    """
    return next_step(context or {}, past_qa or [])
