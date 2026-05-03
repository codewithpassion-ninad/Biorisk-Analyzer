"""
Hybrid RAG (Retrieval-Augmented Generation) Module
Combines vector search with knowledge graph reasoning
"""

# Import only what's available
try:
    from .vector_store_simple import SimpleVectorStore
except ImportError:
    SimpleVectorStore = None

try:
    from .embeddings import EmbeddingGenerator
except ImportError:
    EmbeddingGenerator = None

try:
    from .hybrid_retriever_fixed import HybridRetriever
except ImportError:
    HybridRetriever = None

__version__ = "0.1.0"

__all__ = [
    "SimpleVectorStore",
    "EmbeddingGenerator",
    "HybridRetriever",
]
