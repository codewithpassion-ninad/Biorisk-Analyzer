"""
Simple Vector Store Manager
In-memory vector storage for semantic search (no external dependencies)
"""

import numpy as np
from typing import List, Dict, Optional
import logging
import pickle
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SimpleVectorStore:
    """
    Simple in-memory vector store for development
    No external database required!
    """
    
    def __init__(self, collection_name: str = "biomedical_embeddings"):
        """
        Initialize simple vector store
        
        Args:
            collection_name: Name of the collection
        """
        self.collection_name = collection_name
        self.embeddings = []
        self.metadata = []
        self.dimension = None
        
        logger.info(f"✅ Initialized simple vector store: {collection_name}")
    
    def create_collection(self, embedding_dim: int = 384):
        """
        Create a new collection
        
        Args:
            embedding_dim: Dimension of embeddings
        """
        self.dimension = embedding_dim
        logger.info(f"✅ Created collection with dimension: {embedding_dim}")
    
    def insert_embeddings(
        self,
        entity_ids: List[str],
        entity_types: List[str],
        texts: List[str],
        embeddings: np.ndarray,
        metadata: List[Dict] = None
    ) -> List[int]:
        """
        Insert embeddings into collection
        
        Args:
            entity_ids: List of entity IDs
            entity_types: List of entity types
            texts: List of text descriptions
            embeddings: numpy array of embeddings
            metadata: List of metadata dictionaries
            
        Returns:
            List of inserted IDs
        """
        if metadata is None:
            metadata = [{}] * len(entity_ids)
        
        start_id = len(self.embeddings)
        
        for i, (entity_id, entity_type, text, embedding) in enumerate(
            zip(entity_ids, entity_types, texts, embeddings)
        ):
            self.embeddings.append(embedding)
            self.metadata.append({
                'id': start_id + i,
                'entity_id': entity_id,
                'entity_type': entity_type,
                'text': text,
                'metadata': metadata[i]
            })
        
        logger.info(f"✅ Inserted {len(entity_ids)} embeddings (total: {len(self.embeddings)})")
        return list(range(start_id, start_id + len(entity_ids)))
    
    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 10,
        entity_type: Optional[str] = None
    ) -> List[Dict]:
        """
        Search for similar embeddings using cosine similarity
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return
            entity_type: Filter by entity type
            
        Returns:
            List of search results with scores
        """
        if len(self.embeddings) == 0:
            logger.warning("No embeddings in store")
            return []
        
        # Convert to numpy array
        embeddings_array = np.array(self.embeddings)
        
        # Normalize vectors for cosine similarity
        query_norm = query_embedding / (np.linalg.norm(query_embedding) + 1e-10)
        embeddings_norm = embeddings_array / (np.linalg.norm(embeddings_array, axis=1, keepdims=True) + 1e-10)
        
        # Calculate cosine similarity
        similarities = np.dot(embeddings_norm, query_norm)
        
        # Filter by entity type if specified
        if entity_type:
            filtered_indices = [
                i for i, meta in enumerate(self.metadata)
                if meta['entity_type'] == entity_type
            ]
            if not filtered_indices:
                return []
            
            filtered_similarities = similarities[filtered_indices]
            sorted_indices = np.argsort(-filtered_similarities)[:top_k]
            result_indices = [filtered_indices[i] for i in sorted_indices]
        else:
            result_indices = np.argsort(-similarities)[:top_k]
        
        # Format results
        results = []
        for idx in result_indices:
            meta = self.metadata[idx]
            results.append({
                'id': meta['id'],
                'entity_id': meta['entity_id'],
                'entity_type': meta['entity_type'],
                'text': meta['text'],
                'metadata': meta['metadata'],
                'score': float(similarities[idx]),
                'distance': float(1 - similarities[idx])
            })
        
        return results
    
    def hybrid_search(
        self,
        query_embedding: np.ndarray,
        query_text: str,
        top_k: int = 10,
        alpha: float = 0.7
    ) -> List[Dict]:
        """
        Hybrid search combining vector similarity and text matching
        
        Args:
            query_embedding: Query embedding vector
            query_text: Query text for keyword matching
            top_k: Number of results
            alpha: Weight for vector search (1-alpha for text search)
            
        Returns:
            List of search results
        """
        # Vector search
        vector_results = self.search(query_embedding, top_k=top_k * 2)
        
        # Text matching
        query_keywords = set(query_text.lower().split())
        
        # Score results
        for result in vector_results:
            text = result.get('text', '').lower()
            text_keywords = set(text.split())
            
            # Keyword overlap score
            overlap = len(query_keywords & text_keywords)
            text_score = overlap / max(len(query_keywords), 1)
            
            # Combine scores
            result['vector_score'] = result['score']
            result['text_score'] = text_score
            result['hybrid_score'] = alpha * result['vector_score'] + (1 - alpha) * text_score
        
        # Sort by hybrid score
        vector_results.sort(key=lambda x: x['hybrid_score'], reverse=True)
        
        return vector_results[:top_k]
    
    def get_collection_stats(self) -> Dict:
        """Get collection statistics"""
        return {
            "name": self.collection_name,
            "num_entities": len(self.embeddings),
            "dimension": self.dimension
        }
    
    def save(self, filepath: str):
        """Save vector store to file"""
        data = {
            'collection_name': self.collection_name,
            'embeddings': self.embeddings,
            'metadata': self.metadata,
            'dimension': self.dimension
        }
        with open(filepath, 'wb') as f:
            pickle.dump(data, f)
        logger.info(f"✅ Saved vector store to {filepath}")
    
    def load(self, filepath: str):
        """Load vector store from file"""
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
        
        self.collection_name = data['collection_name']
        self.embeddings = data['embeddings']
        self.metadata = data['metadata']
        self.dimension = data['dimension']
        
        logger.info(f"✅ Loaded vector store from {filepath}")
        logger.info(f"   Entities: {len(self.embeddings)}, Dimension: {self.dimension}")


def index_all_embeddings(
    embeddings_dir: str = "data/embeddings",
    data_dir: str = "data/raw",
    output_file: str = "data/vector_store.pkl"
):
    """
    Index all generated embeddings with RICH CONTEXT into simple vector store
    
    Args:
        embeddings_dir: Directory containing embedding files
        data_dir: Directory containing original data files
        output_file: Output file for vector store
    """
    logger.info("=" * 80)
    logger.info("Indexing Embeddings with Rich Context")
    logger.info("=" * 80)
    
    import pandas as pd
    
    embeddings_path = Path(embeddings_dir)
    data_path = Path(data_dir)
    
    # Initialize vector store
    vector_store = SimpleVectorStore()
    
    # Determine embedding dimension from first file
    drug_emb_file = embeddings_path / "drug_embeddings.pkl"
    if drug_emb_file.exists():
        with open(drug_emb_file, 'rb') as f:
            drug_embeddings = pickle.load(f)
        
        # Get dimension
        if 'combined' in drug_embeddings:
            dim = drug_embeddings['combined'].shape[1]
        elif 'name' in drug_embeddings:
            dim = drug_embeddings['name'].shape[1]
        else:
            dim = 384  # default
        
        vector_store.create_collection(embedding_dim=dim)
    else:
        vector_store.create_collection(embedding_dim=384)
    
    # Index drug embeddings WITH RICH CONTEXT
    logger.info("\n1. Indexing drug embeddings with full context...")
    if drug_emb_file.exists():
        with open(drug_emb_file, 'rb') as f:
            drug_embeddings = pickle.load(f)
        
        # Load actual drug data
        drug_csv = data_path / "pubchem" / "pubchem_compounds.csv"
        if drug_csv.exists():
            df_drugs = pd.read_csv(drug_csv)
            
            # Use combined embeddings if available
            if 'combined' in drug_embeddings:
                embeddings = drug_embeddings['combined']
            elif 'name' in drug_embeddings:
                embeddings = drug_embeddings['name']
            else:
                logger.warning("No suitable drug embeddings found")
                embeddings = None
            
            if embeddings is not None and len(embeddings) == len(df_drugs):
                # Create rich text descriptions
                entity_ids = []
                texts = []
                metadata_list = []
                
                for idx, row in df_drugs.iterrows():
                    # Entity ID
                    drug_name = row.get('drug_name', f'Drug_{idx}')
                    entity_ids.append(f"DRUG_{drug_name.upper().replace(' ', '_')}")
                    
                    # Rich text context for LLM
                    text_parts = [
                        f"Drug: {drug_name}",
                        f"Chemical Name: {row.get('IUPACName', 'N/A')}",
                        f"Formula: {row.get('MolecularFormula', 'N/A')}",
                        f"Molecular Weight: {row.get('MolecularWeight', 'N/A')}",
                        f"SMILES: {row.get('SMILES', 'N/A')}"
                    ]
                    texts.append(" | ".join(text_parts))
                    
                    # Metadata for detailed lookup
                    metadata_list.append({
                        'drug_name': drug_name,
                        'iupac_name': row.get('IUPACName', ''),
                        'formula': row.get('MolecularFormula', ''),
                        'molecular_weight': row.get('MolecularWeight', ''),
                        'smiles': row.get('SMILES', ''),
                        'pubchem_cid': row.get('pubchem_cid', ''),
                        'xlogp': row.get('XLogP', ''),
                        'complexity': row.get('Complexity', '')
                    })
                
                vector_store.insert_embeddings(
                    entity_ids=entity_ids,
                    entity_types=["drug"] * len(df_drugs),
                    texts=texts,
                    embeddings=embeddings,
                    metadata=metadata_list
                )
                logger.info(f"✅ Indexed {len(df_drugs)} drugs with full context")
    
    # Index adverse event embeddings WITH RICH CONTEXT
    logger.info("\n2. Indexing adverse event embeddings with full context...")
    adr_emb_file = embeddings_path / "adr_embeddings.pkl"
    if adr_emb_file.exists():
        with open(adr_emb_file, 'rb') as f:
            adr_embeddings = pickle.load(f)
        
        # Load actual adverse event data
        adr_csv = data_path / "faers" / "faers_adverse_events.csv"
        if adr_csv.exists() and 'adverse_events' in adr_embeddings:
            df_adr = pd.read_csv(adr_csv)
            embeddings = adr_embeddings['adverse_events']
            
            if len(embeddings) == len(df_adr):
                # Create rich text descriptions
                entity_ids = []
                texts = []
                metadata_list = []
                
                for idx, row in df_adr.iterrows():
                    # Entity ID
                    reaction = row.get('reaction_term', f'ADR_{idx}')
                    entity_ids.append(f"ADR_{reaction.upper().replace(' ', '_')}")
                    
                    # Rich text context for LLM
                    text_parts = [
                        f"Adverse Event: {reaction}",
                        f"Associated Drug: {row.get('drug_name', 'Unknown')}",
                        f"Indication: {row.get('drug_indication', 'N/A')}",
                        f"Serious: {'Yes' if row.get('serious', 0) == 1 else 'No'}",
                        f"Outcome: {row.get('reaction_outcome', 'Unknown')}"
                    ]
                    
                    # Add severity indicators
                    if row.get('seriousnessdeath'):
                        text_parts.append("⚠️ Can be fatal")
                    if row.get('seriousnesslifethreatening'):
                        text_parts.append("⚠️ Life-threatening")
                    if row.get('seriousnesshospitalization'):
                        text_parts.append("⚠️ May require hospitalization")
                    
                    texts.append(" | ".join(text_parts))
                    
                    # Metadata for detailed lookup
                    metadata_list.append({
                        'reaction_term': reaction,
                        'drug_name': row.get('drug_name', ''),
                        'drug_indication': row.get('drug_indication', ''),
                        'serious': row.get('serious', 0),
                        'death': row.get('seriousnessdeath', 0),
                        'life_threatening': row.get('seriousnesslifethreatening', 0),
                        'hospitalization': row.get('seriousnesshospitalization', 0),
                        'patient_age': row.get('patient_age', ''),
                        'patient_sex': row.get('patient_sex', ''),
                        'outcome': row.get('reaction_outcome', '')
                    })
                
                vector_store.insert_embeddings(
                    entity_ids=entity_ids,
                    entity_types=["adverse_event"] * len(df_adr),
                    texts=texts,
                    embeddings=embeddings,
                    metadata=metadata_list
                )
                logger.info(f"✅ Indexed {len(df_adr)} adverse events with full context")
    
    # Index protein embeddings WITH RICH CONTEXT
    logger.info("\n3. Indexing protein embeddings with full context...")
    protein_emb_file = embeddings_path / "protein_embeddings.pkl"
    if protein_emb_file.exists():
        with open(protein_emb_file, 'rb') as f:
            protein_embeddings = pickle.load(f)
        
        # Load actual protein data
        protein_csv = data_path / "uniprot" / "uniprot_drug_enzymes.csv"
        if protein_csv.exists() and 'proteins' in protein_embeddings:
            df_proteins = pd.read_csv(protein_csv)
            embeddings = protein_embeddings['proteins']
            
            if len(embeddings) == len(df_proteins):
                # Create rich text descriptions
                entity_ids = []
                texts = []
                metadata_list = []
                
                for idx, row in df_proteins.iterrows():
                    # Entity ID
                    protein_name = row.get('protein_name', f'Protein_{idx}')
                    entity_ids.append(f"PROTEIN_{protein_name.upper().replace(' ', '_')[:50]}")
                    
                    # Rich text context for LLM
                    text_parts = [
                        f"Protein: {protein_name}",
                        f"Gene: {row.get('gene_name', 'N/A')}",
                        f"UniProt ID: {row.get('uniprot_id', 'N/A')}",
                        f"Organism: {row.get('organism', 'Human')}"
                    ]
                    texts.append(" | ".join(text_parts))
                    
                    # Metadata for detailed lookup
                    metadata_list.append({
                        'protein_name': protein_name,
                        'gene_name': row.get('gene_name', ''),
                        'uniprot_id': row.get('uniprot_id', ''),
                        'organism': row.get('organism', 'Human'),
                        'function': row.get('function', '')
                    })
                
                vector_store.insert_embeddings(
                    entity_ids=entity_ids,
                    entity_types=["protein"] * len(df_proteins),
                    texts=texts,
                    embeddings=embeddings,
                    metadata=metadata_list
                )
                logger.info(f"✅ Indexed {len(df_proteins)} proteins with full context")
            #     entity_ids=entity_ids,
            #     entity_types=entity_types,
            #     texts=texts,
            #     embeddings=embeddings
            # )
    
    # Save vector store
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    vector_store.save(str(output_path))
    
    # Print statistics
    stats = vector_store.get_collection_stats()
    logger.info("\n" + "=" * 80)
    logger.info("Indexing Complete!")
    logger.info(f"Total entities indexed: {stats['num_entities']}")
    logger.info(f"Embedding dimension: {stats['dimension']}")
    logger.info(f"Vector store saved to: {output_file}")
    logger.info("=" * 80)


if __name__ == "__main__":
    index_all_embeddings()

# Made with Bob
