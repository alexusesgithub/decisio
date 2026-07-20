"""
Business State Engine
Creates a live representation (Digital Twin) of the business.
Tracks metrics across domains: Revenue, Marketing, Customers, Operations, Inventory, Finance, Employees, Cash Flow.
"""
from dataclasses import dataclass, field
from typing import Dict, Any

@dataclass
class DomainState:
    health: str = "Unknown"  # "Healthy", "Warning", "Critical", "Unknown"
    metrics: Dict[str, Any] = field(default_factory=dict)
    trend: str = "Stable"    # "Increasing", "Decreasing", "Stable"
    uncertainty: float = 1.0 # 0.0 to 1.0 (1.0 = completely uncertain)

    def to_dict(self):
        return {
            "health": self.health,
            "metrics": self.metrics,
            "trend": self.trend,
            "uncertainty": self.uncertainty
        }

    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            health=data.get("health", "Unknown"),
            metrics=data.get("metrics", {}),
            trend=data.get("trend", "Stable"),
            uncertainty=data.get("uncertainty", 1.0)
        )

class BusinessState:
    def __init__(self):
        self.domains = {
            "Revenue": DomainState(),
            "Marketing": DomainState(),
            "Customers": DomainState(),
            "Operations": DomainState(),
            "Inventory": DomainState(),
            "Finance": DomainState(),
            "Employees": DomainState(),
            "Cash Flow": DomainState()
        }

    def update_metric(self, domain_name: str, metric_name: str, value: Any, confidence: float = 0.8):
        """Updates a specific metric and recalculates domain uncertainty."""
        if domain_name in self.domains:
            domain = self.domains[domain_name]
            domain.metrics[metric_name] = value
            # Simple uncertainty reduction formula
            domain.uncertainty = max(0.0, domain.uncertainty - (confidence * 0.2))

    def to_dict(self):
        return {name: domain.to_dict() for name, domain in self.domains.items()}

    @classmethod
    def from_dict(cls, data: dict):
        instance = cls()
        if data:
            for name, domain_data in data.items():
                if name in instance.domains:
                    instance.domains[name] = DomainState.from_dict(domain_data)
        return instance
