"""
Knowledge Graph Module
Constructs and manages biomedical knowledge graph using Neo4j
"""

from .graph_builder import KnowledgeGraphBuilder
from .graph_query import KnowledgeGraphQuery

__version__ = "0.1.0"

__all__ = [
    "KnowledgeGraphBuilder",
    "KnowledgeGraphQuery",
]

# Made with Bob
