"""
Business Knowledge Graph
Builds a relationship graph between business domains to trace downstream/upstream effects.
"""
from typing import Dict, List, Set

class Node:
    def __init__(self, name: str, domain: str):
        self.name = name
        self.domain = domain
        self.downstream: List[str] = [] # Things this node affects
        self.upstream: List[str] = []   # Things that affect this node
        self.evidence: List[dict] = []  # Evidence tied to this node

class KnowledgeGraph:
    def __init__(self):
        self.nodes: Dict[str, Node] = {}
        self._initialize_graph()

    def _initialize_graph(self):
        """Build the default business relationships."""
        # Define nodes
        default_nodes = [
            ("Marketing Spend", "Marketing"),
            ("Traffic", "Marketing"),
            ("Leads", "Marketing"),
            ("Conversion", "Marketing"),
            ("Customers", "Customers"),
            ("Orders", "Revenue"),
            ("Revenue", "Revenue"),
            ("Supplier Cost", "Finance"),
            ("Operating Cost", "Finance"),
            ("Profit", "Finance"),
            ("Cash Flow", "Cash Flow"),
            ("Growth", "Growth"),
            ("Fulfillment Time", "Operations"),
            ("Inventory Level", "Inventory"),
            ("Employee Turnover", "Employees"),
            ("Burnout", "Employees")
        ]
        
        for name, domain in default_nodes:
            self.nodes[name] = Node(name, domain)

        # Define connections (Source -> Target)
        connections = [
            ("Marketing Spend", "Traffic"),
            ("Traffic", "Leads"),
            ("Leads", "Customers"),
            ("Conversion", "Customers"),
            ("Customers", "Orders"),
            ("Orders", "Revenue"),
            ("Orders", "Fulfillment Time"),
            ("Orders", "Inventory Level"),
            ("Supplier Cost", "Profit"),
            ("Operating Cost", "Profit"),
            ("Revenue", "Profit"),
            ("Profit", "Cash Flow"),
            ("Cash Flow", "Growth"),
            ("Employee Turnover", "Operating Cost"),
            ("Burnout", "Employee Turnover"),
            ("Fulfillment Time", "Customers") # Delays affect retention/customers
        ]

        for source, target in connections:
            if source in self.nodes and target in self.nodes:
                self.nodes[source].downstream.append(target)
                self.nodes[target].upstream.append(source)

    def add_evidence(self, metric: str, evidence_data: dict):
        """Attaches evidence to a node."""
        # Find closest matching node
        target_node = None
        for name in self.nodes:
            if metric.lower() in name.lower() or name.lower() in metric.lower():
                target_node = name
                break
        
        if target_node:
            self.nodes[target_node].evidence.append(evidence_data)

    def get_upstream_path(self, start_node: str, depth: int = 3) -> List[str]:
        """Finds root causes (things that affect this node)."""
        if start_node not in self.nodes:
            return []
            
        path = []
        queue = [(start_node, 0)]
        visited = {start_node}
        
        while queue:
            current, d = queue.pop(0)
            if d > 0:
                path.append(current)
            if d < depth:
                for up in self.nodes[current].upstream:
                    if up not in visited:
                        visited.add(up)
                        queue.append((up, d + 1))
        return path

    def get_downstream_path(self, start_node: str, depth: int = 3) -> List[str]:
        """Finds impact (things this node affects)."""
        if start_node not in self.nodes:
            return []
            
        path = []
        queue = [(start_node, 0)]
        visited = {start_node}
        
        while queue:
            current, d = queue.pop(0)
            if d > 0:
                path.append(current)
            if d < depth:
                for down in self.nodes[current].downstream:
                    if down not in visited:
                        visited.add(down)
                        queue.append((down, d + 1))
        return path
        
    def to_dict(self):
        """Serialize for session and Jinja2 rendering."""
        return {
            "nodes": [
                {
                    "id": name,
                    "domain": node.domain,
                    "evidence_count": len(node.evidence),
                    "downstream": node.downstream,
                    "upstream": node.upstream
                } for name, node in self.nodes.items()
            ]
        }
