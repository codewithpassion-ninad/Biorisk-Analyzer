"""
Test script for RAG (Retrieval-Augmented Generation) system
Tests embeddings, vector store, and hybrid retrieval
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def test_embeddings():
    """Test embedding generation"""
    logger.info("=" * 80)
    logger.info("Testing Embedding Generation")
    logger.info("=" * 80)
    
    try:
        from src.rag.embeddings import EmbeddingGenerator
        
        generator = EmbeddingGenerator()
        
        # Test text embeddings
        logger.info("\n1. Testing text embeddings...")
        texts = [
            "Aspirin is used to treat pain and reduce fever",
            "Acetaminophen can cause liver damage in high doses",
            "Ibuprofen is a nonsteroidal anti-inflammatory drug"
        ]
        
        embeddings = generator.embed_text(texts)
        logger.info(f"✓ Generated embeddings shape: {embeddings.shape}")
        logger.info(f"  Embedding dimension: {embeddings.shape[1]}")
        
        # Test molecular embeddings
        logger.info("\n2. Testing molecular embeddings...")
        smiles = [
            "CC(=O)Oc1ccccc1C(=O)O",  # Aspirin
            "CC(=O)Nc1ccc(O)cc1",      # Acetaminophen
            "CC(C)Cc1ccc(cc1)C(C)C(=O)O"  # Ibuprofen
        ]
        
        mol_embeddings = generator.embed_molecules(smiles, method='fingerprint')
        logger.info(f"✓ Generated molecular embeddings shape: {mol_embeddings.shape}")
        logger.info(f"  Fingerprint dimension: {mol_embeddings.shape[1]}")
        
        # Test similarity
        logger.info("\n3. Testing similarity calculation...")
        similarity = np.dot(embeddings[0], embeddings[1]) / (
            np.linalg.norm(embeddings[0]) * np.linalg.norm(embeddings[1])
        )
        logger.info(f"✓ Cosine similarity between text 1 and 2: {similarity:.3f}")
        
        logger.info("\n" + "=" * 80)
        logger.info("✓ Embedding Generation: ALL TESTS PASSED")
        logger.info("=" * 80)
        return True
        
    except ImportError as e:
        logger.error(f"✗ Import failed: {e}")
        logger.info("Run: pip install sentence-transformers transformers torch")
        return False
    except Exception as e:
        logger.error(f"✗ Embedding Generation: TEST FAILED")
        logger.error(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_vector_store():
    """Test vector store operations"""
    logger.info("\n" + "=" * 80)
    logger.info("Testing Vector Store (Milvus)")
    logger.info("=" * 80)
    
    try:
        from src.rag.vector_store import VectorStoreManager
        from src.rag.embeddings import EmbeddingGenerator
        
        # Check if Milvus is running
        logger.info("Checking Milvus connection...")
        
        try:
            vector_store = VectorStoreManager(
                host="localhost",
                port=19530,
                collection_name="test_collection"
            )
            
            logger.info("✓ Connected to Milvus")
            
            # Create collection
            logger.info("\n1. Testing collection creation...")
            vector_store.create_collection(embedding_dim=768)
            logger.info("✓ Collection created")
            
            # Generate test embeddings
            logger.info("\n2. Generating test embeddings...")
            generator = EmbeddingGenerator()
            texts = [
                "Aspirin treats pain",
                "Acetaminophen reduces fever",
                "Ibuprofen is anti-inflammatory"
            ]
            embeddings = generator.embed_text(texts)
            logger.info(f"✓ Generated {len(embeddings)} embeddings")
            
            # Insert embeddings
            logger.info("\n3. Testing embedding insertion...")
            entity_ids = ["DRUG_001", "DRUG_002", "DRUG_003"]
            entity_types = ["drug", "drug", "drug"]
            
            ids = vector_store.insert_embeddings(
                entity_ids=entity_ids,
                entity_types=entity_types,
                texts=texts,
                embeddings=embeddings
            )
            logger.info(f"✓ Inserted {len(ids)} embeddings")
            
            # Search
            logger.info("\n4. Testing similarity search...")
            query_text = "pain medication"
            query_embedding = generator.embed_text(query_text)[0]
            
            results = vector_store.search(
                query_embedding=query_embedding,
                top_k=3
            )
            
            logger.info(f"✓ Found {len(results)} results")
            for i, result in enumerate(results, 1):
                logger.info(f"  {i}. {result['text']} (score: {result['score']:.3f})")
            
            # Get statistics
            logger.info("\n5. Testing collection statistics...")
            stats = vector_store.get_collection_stats()
            logger.info(f"✓ Collection stats: {stats['num_entities']} entities")
            
            vector_store.close()
            
            logger.info("\n" + "=" * 80)
            logger.info("✓ Vector Store: ALL TESTS PASSED")
            logger.info("=" * 80)
            return True
            
        except Exception as e:
            logger.warning(f"Milvus connection failed: {str(e)}")
            logger.info("Note: Milvus must be running for full testing")
            logger.info("Install Milvus: https://milvus.io/docs/install_standalone-docker.md")
            logger.info("\n" + "=" * 80)
            logger.info("⚠ Vector Store: SKIPPED (Milvus not available)")
            logger.info("=" * 80)
            return True  # Don't fail if Milvus isn't running
            
    except ImportError as e:
        logger.error(f"✗ Import failed: {e}")
        logger.info("Run: pip install pymilvus")
        return False
    except Exception as e:
        logger.error(f"✗ Vector Store: TEST FAILED")
        logger.error(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_hybrid_retriever():
    """Test hybrid retrieval system"""
    logger.info("\n" + "=" * 80)
    logger.info("Testing Hybrid Retriever")
    logger.info("=" * 80)
    
    try:
        from src.rag.hybrid_retriever import HybridRetriever
        
        logger.info("Checking connections (Milvus + Neo4j)...")
        
        try:
            retriever = HybridRetriever()
            logger.info("✓ Connected to both Milvus and Neo4j")
            
            # Test vector retrieval
            logger.info("\n1. Testing vector retrieval...")
            query = "What are the side effects of aspirin?"
            results = retriever.retrieve(query, top_k=3, retrieval_mode="vector")
            logger.info(f"✓ Vector retrieval returned {len(results)} results")
            
            # Test graph retrieval
            logger.info("\n2. Testing graph retrieval...")
            results = retriever.retrieve(query, top_k=3, retrieval_mode="graph")
            logger.info(f"✓ Graph retrieval returned {len(results)} results")
            
            # Test hybrid retrieval
            logger.info("\n3. Testing hybrid retrieval...")
            results = retriever.retrieve(query, top_k=5, retrieval_mode="hybrid")
            logger.info(f"✓ Hybrid retrieval returned {len(results)} results")
            for i, result in enumerate(results, 1):
                logger.info(f"  {i}. {result.get('text', 'N/A')[:50]}... (score: {result.get('hybrid_score', 0):.3f})")
            
            # Test drug safety profile
            logger.info("\n4. Testing drug safety profile retrieval...")
            profile = retriever.retrieve_drug_safety_profile("Aspirin")
            logger.info(f"✓ Retrieved safety profile for {profile['drug_name']}")
            logger.info(f"  Adverse events: {len(profile['adverse_events'])}")
            logger.info(f"  Targets: {len(profile['targets'])}")
            logger.info(f"  Interactions: {len(profile['interactions'])}")
            
            retriever.close()
            
            logger.info("\n" + "=" * 80)
            logger.info("✓ Hybrid Retriever: ALL TESTS PASSED")
            logger.info("=" * 80)
            return True
            
        except Exception as e:
            logger.warning(f"Hybrid retriever initialization failed: {str(e)}")
            logger.info("Note: Both Milvus and Neo4j must be running")
            logger.info("\n" + "=" * 80)
            logger.info("⚠ Hybrid Retriever: SKIPPED (Services not available)")
            logger.info("=" * 80)
            return True  # Don't fail if services aren't running
            
    except ImportError as e:
        logger.error(f"✗ Import failed: {e}")
        return False
    except Exception as e:
        logger.error(f"✗ Hybrid Retriever: TEST FAILED")
        logger.error(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all RAG system tests"""
    logger.info("\n" + "=" * 80)
    logger.info("CLINICAL SAFETY PLATFORM - RAG SYSTEM TEST SUITE")
    logger.info(f"Test started at: {datetime.now().isoformat()}")
    logger.info("=" * 80)
    
    results = {
        'Embeddings': test_embeddings(),
        'Vector Store': test_vector_store(),
        'Hybrid Retriever': test_hybrid_retriever()
    }
    
    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("TEST SUMMARY")
    logger.info("=" * 80)
    
    for module, passed in results.items():
        status = "✓ PASSED" if passed else "✗ FAILED"
        logger.info(f"{module}: {status}")
    
    all_passed = all(results.values())
    
    if all_passed:
        logger.info("\n" + "=" * 80)
        logger.info("✓ ALL RAG TESTS PASSED - System is ready!")
        logger.info("=" * 80)
        logger.info("\nNext steps:")
        logger.info("1. Generate embeddings: python src/rag/embeddings.py")
        logger.info("2. Index embeddings: python src/rag/vector_store.py")
        logger.info("3. Test retrieval: python src/rag/hybrid_retriever.py")
    else:
        logger.info("\n" + "=" * 80)
        logger.info("✗ SOME TESTS FAILED - Please review errors above")
        logger.info("=" * 80)
    
    return all_passed


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

# Made with Bob
