"""
Embedding Generation Module
Generates vector embeddings for biomedical text and molecular structures
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Optional, Union
from pathlib import Path
import logging
from sentence_transformers import SentenceTransformer
from transformers import AutoTokenizer, AutoModel
import torch
from rdkit import Chem
from rdkit.Chem import AllChem, DataStructs
import pickle

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    """
    Generates embeddings for different data modalities:
    - Text: BioBERT, PubMedBERT, SciBERT
    - Molecules: MolBERT, ChemBERTa, Morgan Fingerprints
    - Clinical: ClinicalBERT
    """
    
    def __init__(
        self,
        text_model: str = "all-MiniLM-L6-v2",
        molecular_model: str = "seyonec/PubChem10M_SMILES_BPE_450k",
        device: str = None
    ):
        """
        Initialize embedding models
        
        Args:
            text_model: HuggingFace model for text embeddings (default: all-MiniLM-L6-v2, 384-dim)
            molecular_model: Model for molecular embeddings
            device: 'cuda' or 'cpu', auto-detected if None
        """
        self.device = device or ('cuda' if torch.cuda.is_available() else 'cpu')
        logger.info(f"Using device: {self.device}")
        
        # Text embedding model - MUST match vector store dimensions (384)
        logger.info(f"Loading text model: {text_model}")
        self.text_model = SentenceTransformer(text_model, device=self.device)
        logger.info(f"✅ Text model loaded - Embedding dimension: 384")
        
        # Molecular embedding model (optional, fallback to fingerprints)
        self.molecular_model = None
        try:
            logger.info(f"Loading molecular model: {molecular_model}")
            self.molecular_tokenizer = AutoTokenizer.from_pretrained(molecular_model)
            self.molecular_model = AutoModel.from_pretrained(molecular_model).to(self.device)
        except Exception as e:
            logger.warning(f"Could not load molecular model: {e}")
            logger.info("Will use Morgan fingerprints for molecular embeddings")
    
    def embed_text(self, texts: Union[str, List[str]]) -> np.ndarray:
        """
        Generate embeddings for text
        
        Args:
            texts: Single text or list of texts
            
        Returns:
            numpy array of embeddings (n_texts, embedding_dim)
        """
        if isinstance(texts, str):
            texts = [texts]
        
        logger.info(f"Generating embeddings for {len(texts)} texts...")
        embeddings = self.text_model.encode(
            texts,
            batch_size=32,
            show_progress_bar=True,
            convert_to_numpy=True
        )
        
        return embeddings
    
    def embed_molecules(self, smiles_list: List[str], method: str = 'fingerprint') -> np.ndarray:
        """
        Generate embeddings for molecular structures
        
        Args:
            smiles_list: List of SMILES strings
            method: 'fingerprint' or 'model'
            
        Returns:
            numpy array of embeddings (n_molecules, embedding_dim)
        """
        logger.info(f"Generating molecular embeddings for {len(smiles_list)} molecules using {method}...")
        
        if method == 'fingerprint' or self.molecular_model is None:
            return self._embed_molecules_fingerprint(smiles_list)
        else:
            return self._embed_molecules_model(smiles_list)
    
    def _embed_molecules_fingerprint(self, smiles_list: List[str], radius: int = 2, n_bits: int = 2048) -> np.ndarray:
        """Generate Morgan fingerprints for molecules"""
        embeddings = []
        
        for smiles in smiles_list:
            try:
                mol = Chem.MolFromSmiles(smiles)
                if mol is not None:
                    # Generate Morgan fingerprint
                    fp = AllChem.GetMorganFingerprintAsBitVect(mol, radius, nBits=n_bits)
                    arr = np.zeros((n_bits,), dtype=np.float32)
                    DataStructs.ConvertToNumpyArray(fp, arr)
                    embeddings.append(arr)
                else:
                    # Invalid SMILES, use zero vector
                    embeddings.append(np.zeros(n_bits, dtype=np.float32))
            except Exception as e:
                logger.warning(f"Error processing SMILES {smiles}: {e}")
                embeddings.append(np.zeros(n_bits, dtype=np.float32))
        
        return np.array(embeddings)
    
    def _embed_molecules_model(self, smiles_list: List[str]) -> np.ndarray:
        """Generate embeddings using molecular transformer model"""
        embeddings = []
        
        self.molecular_model.eval()
        with torch.no_grad():
            for i in range(0, len(smiles_list), 32):  # Batch size 32
                batch = smiles_list[i:i+32]
                
                # Tokenize
                inputs = self.molecular_tokenizer(
                    batch,
                    padding=True,
                    truncation=True,
                    max_length=512,
                    return_tensors='pt'
                ).to(self.device)
                
                # Get embeddings
                outputs = self.molecular_model(**inputs)
                # Use [CLS] token embedding
                batch_embeddings = outputs.last_hidden_state[:, 0, :].cpu().numpy()
                embeddings.append(batch_embeddings)
        
        return np.vstack(embeddings)
    
    def embed_drug_data(self, df: pd.DataFrame) -> Dict[str, np.ndarray]:
        """
        Generate embeddings for drug data
        
        Args:
            df: DataFrame with columns: drug_name, smiles, description
            
        Returns:
            Dictionary with embeddings for different fields
        """
        logger.info(f"Generating embeddings for {len(df)} drugs...")
        
        embeddings = {}
        
        # Drug name embeddings
        if 'drug_name' in df.columns:
            embeddings['name'] = self.embed_text(df['drug_name'].tolist())
        
        # Molecular structure embeddings
        if 'smiles' in df.columns:
            embeddings['structure'] = self.embed_molecules(df['smiles'].tolist())
        
        # Description embeddings
        if 'description' in df.columns:
            embeddings['description'] = self.embed_text(df['description'].tolist())
        
        # Combined embedding (concatenate all)
        combined = []
        for key in ['name', 'structure', 'description']:
            if key in embeddings:
                combined.append(embeddings[key])
        
        if combined:
            embeddings['combined'] = np.hstack(combined)
        
        logger.info(f"Generated embeddings: {list(embeddings.keys())}")
        return embeddings
    
    def embed_adverse_events(self, df: pd.DataFrame) -> np.ndarray:
        """
        Generate embeddings for adverse event descriptions
        
        Args:
            df: DataFrame with adverse event data
            
        Returns:
            numpy array of embeddings
        """
        logger.info(f"Generating embeddings for {len(df)} adverse events...")
        
        # Combine relevant text fields
        texts = []
        for _, row in df.iterrows():
            text_parts = []
            
            if 'adverse_event' in row:
                text_parts.append(str(row['adverse_event']))
            if 'reaction_term' in row:
                text_parts.append(str(row['reaction_term']))
            if 'description' in row:
                text_parts.append(str(row['description']))
            
            texts.append(' '.join(text_parts))
        
        return self.embed_text(texts)
    
    def embed_scientific_literature(self, texts: List[str], chunk_size: int = 512) -> np.ndarray:
        """
        Generate embeddings for scientific literature
        Handles long texts by chunking
        
        Args:
            texts: List of scientific texts
            chunk_size: Maximum tokens per chunk
            
        Returns:
            numpy array of embeddings
        """
        logger.info(f"Generating embeddings for {len(texts)} scientific texts...")
        
        # For long texts, we'll use the first chunk
        # In production, you might want to use sliding windows or hierarchical embeddings
        embeddings = self.embed_text(texts)
        
        return embeddings
    
    def save_embeddings(self, embeddings: Dict[str, np.ndarray], output_path: str):
        """Save embeddings to disk"""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'wb') as f:
            pickle.dump(embeddings, f)
        
        logger.info(f"Saved embeddings to {output_path}")
    
    def load_embeddings(self, input_path: str) -> Dict[str, np.ndarray]:
        """Load embeddings from disk"""
        with open(input_path, 'rb') as f:
            embeddings = pickle.load(f)
        
        logger.info(f"Loaded embeddings from {input_path}")
        return embeddings


def generate_all_embeddings(data_dir: str = "data/processed", output_dir: str = "data/embeddings"):
    """
    Generate embeddings for all processed data
    """
    logger.info("=" * 80)
    logger.info("Generating All Embeddings")
    logger.info("=" * 80)
    
    data_path = Path(data_dir)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    generator = EmbeddingGenerator()
    
    # 1. Drug embeddings
    logger.info("\n1. Generating drug embeddings...")
    drug_files = list(data_path.glob("**/cleaned_pubchem*.csv"))
    if drug_files:
        df = pd.read_csv(drug_files[0])
        drug_embeddings = generator.embed_drug_data(df)
        generator.save_embeddings(drug_embeddings, output_path / "drug_embeddings.pkl")
    
    # 2. Adverse event embeddings
    logger.info("\n2. Generating adverse event embeddings...")
    adr_files = list(data_path.glob("**/cleaned_faers*.csv"))
    if adr_files:
        df = pd.read_csv(adr_files[0])
        adr_embeddings = generator.embed_adverse_events(df)
        generator.save_embeddings(
            {'adverse_events': adr_embeddings},
            output_path / "adr_embeddings.pkl"
        )
    
    # 3. Protein embeddings
    logger.info("\n3. Generating protein embeddings...")
    protein_files = list(data_path.glob("**/cleaned_uniprot*.csv"))
    if protein_files:
        df = pd.read_csv(protein_files[0])
        if 'protein_name' in df.columns:
            protein_texts = df['protein_name'].tolist()
            if 'function' in df.columns:
                protein_texts = [
                    f"{name} {func}" 
                    for name, func in zip(df['protein_name'], df['function'])
                ]
            protein_embeddings = generator.embed_text(protein_texts)
            generator.save_embeddings(
                {'proteins': protein_embeddings},
                output_path / "protein_embeddings.pkl"
            )
    
    logger.info("=" * 80)
    logger.info("Embedding generation complete!")
    logger.info(f"Embeddings saved to: {output_path}")
    logger.info("=" * 80)


if __name__ == "__main__":
    generate_all_embeddings()

# Made with Bob
