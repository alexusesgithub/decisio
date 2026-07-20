"""
Behavior Engine
Analyzes text for psychological markers (Stress, Confidence, Risk Appetite, Decision Fatigue).
"""
import re

BEHAVIOR_MARKERS = {
    "Decision Fatigue": {
        "patterns": [r"don't know", r"not sure", r"confused", r"overwhelmed", r"too many options"],
        "trait": "Decision Confidence",
        "value": "Low",
        "recommendation": "Recommend phased, single-step experiments instead of aggressive multi-front expansion."
    },
    "Defensive Mindset": {
        "patterns": [r"economy", r"government", r"competitors", r"market conditions", r"unfair"],
        "trait": "Locus of Control",
        "value": "External",
        "recommendation": "Refocus the founder on internal levers they can control (e.g. operational efficiency)."
    },
    "High Stress": {
        "patterns": [r"tired", r"burnout", r"exhausted", r"sleepless", r"struggling"],
        "trait": "Stress",
        "value": "High",
        "recommendation": "Prioritize operational bottlenecks and delegation over aggressive sales growth."
    },
    "Aggressive Risk Appetite": {
        "patterns": [r"grow fast", r"dominate", r"scale rapidly", r"invest heavily", r"disrupt"],
        "trait": "Risk Tolerance",
        "value": "High",
        "recommendation": "Ensure cash flow runway can support aggressive expansion plans."
    }
}

def analyze_behavior(text: str) -> list:
    """
    Returns a list of behavioral observations.
    """
    text_lower = text.lower()
    observations = []

    for name, data in BEHAVIOR_MARKERS.items():
        for pattern in data["patterns"]:
            if re.search(pattern, text_lower):
                observations.append({
                    "marker": name,
                    "trait": data["trait"],
                    "value": data["value"],
                    "recommendation": data["recommendation"]
                })
                break # Only trigger once per marker category

    return observations
