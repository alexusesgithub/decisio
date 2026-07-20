"""
Contradiction Engine
Compares newly extracted evidence against previously established facts to detect inconsistencies.
"""

def detect_contradictions(evidence_db: list) -> list:
    """
    Scans the evidence database for conflicting metrics across different sources (e.g. intake vs excel).
    Returns a list of contradiction dictionaries.
    """
    contradictions = []
    
    # We will group evidence by Category + Metric, then look for conflicts in Values
    grouped = {}
    for ev in evidence_db:
        key = (ev.category, ev.metric)
        if key not in grouped:
            grouped[key] = []
        grouped[key].append(ev)

    for (cat, metric), ev_list in grouped.items():
        if len(ev_list) > 1:
            # Check for logical contradictions
            # Simplistic heuristic: if one value says "increasing" and another says "decreasing"
            vals = [str(e.value).lower() for e in ev_list]
            
            has_up = any("increas" in v or "grow" in v or "up" in v for v in vals)
            has_down = any("decreas" in v or "declin" in v or "down" in v for v in vals)
            
            if has_up and has_down:
                sources = list(set([e.source for e in ev_list]))
                contradictions.append({
                    "domain": cat,
                    "metric": metric,
                    "description": f"Conflicting data regarding {metric}. Some sources indicate growth while others indicate decline.",
                    "sources": sources
                })

    return contradictions
