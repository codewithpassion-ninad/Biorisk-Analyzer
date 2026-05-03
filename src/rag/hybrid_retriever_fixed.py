"""
Hybrid Retriever
Combines vector search with knowledge graph reasoning (Neo4j)
Works with simple vector store (no Milvus required)
"""

import numpy as np
from typing import List, Dict, Optional
import logging
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from vector_store_simple import SimpleVectorStore
from watsonx_embeddings import WatsonxEmbeddingGenerator

try:
    from neo4j import GraphDatabase
    NEO4J_AVAILABLE = True
except ImportError:
    NEO4J_AVAILABLE = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HybridRetriever:
    """
    Hybrid retrieval combining:
    1. Vector similarity search (Simple Vector Store)
    2. Knowledge graph traversal (Neo4j - optional)
    3. Re-ranking and fusion
    """
    
    def __init__(
        self,
        vector_store_path: str = "data/vector_store.pkl",
        neo4j_uri: str = "bolt://localhost:7687",
        neo4j_user: str = "neo4j",
        neo4j_password: str = "password"
    ):
        """
        Initialize hybrid retriever
        
        Args:
            vector_store_path: Path to saved vector store file
            neo4j_uri: Neo4j connection URI
            neo4j_user: Neo4j username
            neo4j_password: Neo4j password
        """
        # Initialize vector store
        self.vector_store = SimpleVectorStore()
        
        # Try to load existing vector store
        try:
            self.vector_store.load(vector_store_path)
            logger.info(f"✅ Loaded vector store from {vector_store_path}")
        except Exception as e:
            logger.warning(f"Could not load vector store: {e}")
            logger.info("Vector store will be empty. Run vector_store_simple.py first.")
        
        # Initialize knowledge graph connection
        self.neo4j_driver = None
        if NEO4J_AVAILABLE:
            try:
                self.neo4j_driver = GraphDatabase.driver(
                    neo4j_uri,
                    auth=(neo4j_user, neo4j_password)
                )
                logger.info("✅ Connected to Neo4j")
            except Exception as e:
                logger.warning(f"Could not connect to Neo4j: {e}")
                logger.info("Graph retrieval will be disabled.")
        else:
            logger.warning("Neo4j not available. Graph retrieval disabled.")
        
        # Initialize embedding generator
        self.embedding_generator = WatsonxEmbeddingGenerator()
        
        logger.info("✅ Hybrid retriever initialized")
    
    def retrieve(
        self,
        query: str,
        top_k: int = 10,
        retrieval_mode: str = "vector",
        alpha: float = 0.7
    ) -> List[Dict]:
        """
        Retrieve relevant information
        
        Args:
            query: Query text
            top_k: Number of results to return
            retrieval_mode: 'vector', 'graph', or 'hybrid'
            alpha: Weight for vector search (1-alpha for graph search)
            
        Returns:
            List of retrieved results with scores
        """
        if retrieval_mode == "vector":
            return self._vector_retrieval(query, top_k)
        elif retrieval_mode == "graph":
            return self._graph_retrieval(query, top_k)
        else:  # hybrid
            return self._hybrid_retrieval(query, top_k, alpha)
    
    def _vector_retrieval(self, query: str, top_k: int) -> List[Dict]:
        """Pure vector similarity search"""
        logger.info(f"Vector retrieval for: {query}")
        
        # Generate query embedding
        query_embedding = self.embedding_generator.embed_text(query)[0]
        
        # Search in vector store
        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k
        )
        
        # Add retrieval method
        for result in results:
            result['retrieval_method'] = 'vector'
        
        return results
    
    def _graph_retrieval(self, query: str, top_k: int) -> List[Dict]:
        """Knowledge graph traversal"""
        logger.info(f"Graph retrieval for: {query}")
        
        # Check if Neo4j is available
        if not self.neo4j_driver:
            logger.warning("Neo4j not available. Returning empty results.")
            return []
        
        query_lower = query.lower()
        results = []
        
        try:
            with self.neo4j_driver.session() as session:
                # Search for drugs
                if any(word in query_lower for word in ['drug', 'compound', 'medication']):
                    cypher = """
                    MATCH (d:Drug)
                    WHERE toLower(d.name) CONTAINS $query_term
                    OPTIONAL MATCH (d)-[r:CAUSES]->(a:AdverseEvent)
                    OPTIONAL MATCH (d)-[r2:TARGETS]->(p:Protein)
                    RETURN d.name as drug_name, 
                           collect(DISTINCT a.term) as adverse_events,
                           collect(DISTINCT p.name) as targets
                    LIMIT $limit
                    """
                    
                    result = session.run(cypher, query_term=query_lower, limit=top_k)
                    
                    for record in result:
                        results.append({
                            'entity_type': 'drug',
                            'entity_id': record['drug_name'],
                            'text': f"Drug: {record['drug_name']}",
                            'adverse_events': record['adverse_events'],
                            'targets': record['targets'],
                            'score': 1.0,
                            'retrieval_method': 'graph'
                        })
        except Exception as e:
            logger.error(f"Graph retrieval error: {e}")
        
        return results[:top_k]
    
    def _hybrid_retrieval(self, query: str, top_k: int, alpha: float) -> List[Dict]:
        """Hybrid retrieval combining vector and graph"""
        logger.info(f"Hybrid retrieval for: {query}")
        
        # Get results from both methods
        vector_results = self._vector_retrieval(query, top_k * 2)
        graph_results = self._graph_retrieval(query, top_k * 2)
        
        # Combine and re-rank
        all_results = {}
        
        # Add vector results
        for result in vector_results:
            entity_id = result.get('entity_id', '')
            if entity_id not in all_results:
                all_results[entity_id] = result
                all_results[entity_id]['vector_score'] = result['score']
                all_results[entity_id]['graph_score'] = 0.0
        
        # Add graph results
        for result in graph_results:
            entity_id = result.get('entity_id', '')
            if entity_id in all_results:
                all_results[entity_id]['graph_score'] = result['score']
                # Merge additional information
                for key, value in result.items():
                    if key not in all_results[entity_id]:
                        all_results[entity_id][key] = value
            else:
                all_results[entity_id] = result
                all_results[entity_id]['vector_score'] = 0.0
                all_results[entity_id]['graph_score'] = result['score']
        
        # Calculate hybrid scores
        for entity_id, result in all_results.items():
            vector_score = result.get('vector_score', 0.0)
            graph_score = result.get('graph_score', 0.0)
            result['hybrid_score'] = alpha * vector_score + (1 - alpha) * graph_score
            result['retrieval_method'] = 'hybrid'
        
        # Sort by hybrid score
        ranked_results = sorted(
            all_results.values(),
            key=lambda x: x['hybrid_score'],
            reverse=True
        )
        
        return ranked_results[:top_k]
    
    def retrieve_drug_safety_profile(self, drug_name: str) -> Dict:
        """
        Retrieve comprehensive safety profile for a drug
        
        Args:
            drug_name: Name of the drug
            
        Returns:
            Dictionary with safety information
        """
        logger.info(f"Retrieving safety profile for: {drug_name}")
        
        profile = {
            'drug_name': drug_name,
            'adverse_events': [],
            'targets': [],
            'interactions': []
        }
        
        if not self.neo4j_driver:
            logger.warning("Neo4j not available. Returning empty profile.")
            return profile
        
        try:
            with self.neo4j_driver.session() as session:
                # Get adverse events
                cypher = """
                MATCH (d:Drug)-[r:CAUSES]->(a:AdverseEvent)
                WHERE toLower(d.name) = toLower($drug_name)
                RETURN a.term as adverse_event, 
                       r.severity as severity,
                       r.frequency as frequency
                """
                
                result = session.run(cypher, drug_name=drug_name)
                for record in result:
                    profile['adverse_events'].append({
                        'term': record['adverse_event'],
                        'severity': record['severity'],
                        'frequency': record['frequency']
                    })
        except Exception as e:
            logger.error(f"Error retrieving safety profile: {e}")
        
        return profile
    
    def close(self):
        """Close connections"""
        if self.neo4j_driver:
            self.neo4j_driver.close()
            logger.info("Neo4j connection closed")


def test_hybrid_retriever():
    """Test hybrid retriever functionality"""
    logger.info("=" * 80)
    logger.info("Testing Hybrid Retriever")
    logger.info("=" * 80)
    
    try:
        retriever = HybridRetriever()
        
        # Test queries
        test_queries = [
            "What are the side effects of aspirin?",
            "Drug interactions with warfarin",
            "Hepatotoxicity in clinical trials"
        ]
        
        for query in test_queries:
            logger.info(f"\nQuery: {query}")
            
            # Vector retrieval
            logger.info("Vector retrieval:")
            vector_results = retriever.retrieve(query, top_k=3, retrieval_mode="vector")
            for i, result in enumerate(vector_results, 1):
                logger.info(f"  {i}. {result.get('text', 'N/A')} (score: {result['score']:.3f})")
        
        retriever.close()
        
        logger.info("\n" + "=" * 80)
        logger.info("✅ Hybrid Retriever Tests Passed")
        logger.info("=" * 80)
        
    except Exception as e:
        logger.error(f"❌ Hybrid Retriever Tests Failed: {e}")
        import traceback
        traceback.print_exc()


# if __name__ == "__main__":
#     test_hybrid_retriever()

# Made with Bob
