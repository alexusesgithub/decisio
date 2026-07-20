"""
Root Cause Engine
Traverses the Business Knowledge Graph to build root cause trees for active hypotheses.
"""
from knowledge_graph import KnowledgeGraph
from hypothesis_engine import Hypothesis

class RootCauseTree:
    def __init__(self, root_node: str, tree_data: dict):
        self.root_node = root_node
        self.tree_data = tree_data

def generate_root_cause_tree(kg: KnowledgeGraph, hypothesis: Hypothesis) -> dict:
    """
    Given a hypothesis and its related domain/metric, builds a tree tracking upstream to find the root cause.
    For MVP, we just build a simple depth-first representation of upstream nodes.
    """
    target = hypothesis.related_domain
    # Attempt to find a node in KG that matches
    start_node = None
    for name in kg.nodes:
        if target.lower() in name.lower() or name.lower() in target.lower():
            start_node = name
            break
            
    if not start_node:
        # Default to Revenue if we can't find a direct map
        start_node = "Revenue"

    def build_tree(node_name: str, depth: int):
        if depth > 3 or node_name not in kg.nodes:
            return {"name": node_name, "children": []}
            
        children = []
        for up in kg.nodes[node_name].upstream:
            children.append(build_tree(up, depth + 1))
            
        return {"name": node_name, "children": children}

    tree_data = build_tree(start_node, 0)
    return tree_data
