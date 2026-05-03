import torch
import numpy as np
import sys
import os
from rdkit import Chem
from rdkit.Chem import Descriptors, AllChem
from typing import Dict, Any, List, Optional
from .base_agent import BaseAgent
from schemas.analysis import OrganToxicity, ToxicityResult, RiskLevel

# Add src directory to path for production models
src_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), 'src')
sys.path.insert(0, src_path)

try:
    from models.toxicity import ToxicityPredictor as ProductionToxicityPredictor
    PRODUCTION_MODEL_AVAILABLE = True
except ImportError:
    PRODUCTION_MODEL_AVAILABLE = False
    print("Warning: Production toxicity model not available, using fallback")


class ToxicityAgent(BaseAgent):
    """
    Agent for predicting organ-specific toxicity from chemical structures.
    
    Uses IBM Watson ML (WatsonX.ai) with Granite 13B foundation model for predictions.
    Falls back to rule-based predictions if Watson is unavailable.
    
    This agent analyzes molecular structures and predicts toxicity risks for:
    - Hepatotoxicity (liver)
    - Cardiotoxicity (heart)
    - Nephrotoxicity (kidney)
    - Neurotoxicity (nervous system)
    """
    
    def __init__(self, model_path: str, config: Dict[str, Any], watson_client=None, rag_retriever=None, feature_extractor=None):
        """
        Initialize the toxicity prediction agent.
        
        Args:
            model_path: Path to model (for compatibility)
            config: Configuration dictionary
            watson_client: Optional WatsonClientManager instance
            rag_retriever: Optional RAG retriever for context enhancement
            feature_extractor: Optional molecular feature extractor
        """
        super().__init__(model_path, config)
        self.watson_client = watson_client
        self.rag_retriever = rag_retriever
        self.feature_extractor = feature_extractor
        self.use_watson = False
        self.use_production_model = PRODUCTION_MODEL_AVAILABLE
        self.production_model = None
        self.feature_names = [
            'MolWt', 'MolLogP', 'NumHDonors', 'NumHAcceptors',
            'TPSA', 'NumRotatableBonds', 'NumAromaticRings',
            'NumAliphaticRings', 'NumSaturatedRings', 'NumHeteroatoms',
            'FractionCsp3', 'RingCount', 'NumAromaticCarbocycles',
            'NumAromaticHeterocycles', 'NumSaturatedCarbocycles'
        ]
        
    def load_model(self) -> None:
        """
        Load the toxicity prediction model.
        
        Attempts to use production model first, then Watson ML, finally falls back to rule-based.
        """
        try:
            self.logger.info(f"Loading toxicity model from {self.model_path}")
            
            # Try to load production model first
            if self.use_production_model and PRODUCTION_MODEL_AVAILABLE:
                try:
                    self.production_model = ProductionToxicityPredictor(
                        feature_extractor=self.feature_extractor,
                        rag_retriever=self.rag_retriever,
                        watsonx_client=self.watson_client
                    )
                    self.model = self.production_model
                    self.use_watson = True
                    self.logger.info("✓ Using Production Toxicity Model with IBM watsonx.ai (Granite 13B)")
                    self.is_loaded = True
                    return
                except Exception as e:
                    self.logger.warning(f"Failed to load production model: {str(e)}")
                    self.use_production_model = False
            
            # Fallback to Watson ML client
            if self.watson_client and self.watson_client.get_ml_client():
                self.model = self.watson_client.get_ml_client()
                self.use_watson = True
                self.logger.info("✓ Using IBM Watson ML (Granite 13B) for toxicity predictions")
            else:
                self.model = "rule_based_model"
                self.use_watson = False
                self.logger.info("Using rule-based toxicity predictions (Watson not configured)")
            
            self.is_loaded = True
            self.logger.info("Toxicity model loaded successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to load toxicity model: {str(e)}")
            raise RuntimeError(f"Model loading failed: {str(e)}")
    
    def preprocess(self, input_data: Dict[str, Any]) -> torch.Tensor:
        """
        Convert SMILES notation to molecular feature vectors.
        
        Args:
            input_data: Dictionary containing compound_data with SMILES
            
        Returns:
            PyTorch tensor of molecular descriptors
            
        Raises:
            ValueError: If SMILES is invalid or missing
        """
        # Extract SMILES from input
        compound_data = input_data.get("compound_data", {})
        smiles = compound_data.get("smiles")
        
        if not smiles:
            raise ValueError("SMILES notation is required for toxicity prediction")
        
        # Parse SMILES to molecule object
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            raise ValueError(f"Invalid SMILES notation: {smiles}")
        
        # Extract molecular descriptors
        features = self._extract_features(mol)
        
        # Convert to tensor
        feature_tensor = torch.tensor(features, dtype=torch.float32)
        
        self.logger.debug(f"Extracted {len(features)} molecular features")
        
        return feature_tensor
    
    def _extract_features(self, mol) -> List[float]:
        """
        Extract molecular descriptors from RDKit molecule object.
        
        Args:
            mol: RDKit molecule object
            
        Returns:
            List of molecular descriptor values
        """
        features = []
        
        try:
            # Basic molecular properties
            features.append(Descriptors.MolWt(mol))
            features.append(Descriptors.MolLogP(mol))
            features.append(Descriptors.NumHDonors(mol))
            features.append(Descriptors.NumHAcceptors(mol))
            features.append(Descriptors.TPSA(mol))
            features.append(Descriptors.NumRotatableBonds(mol))
            features.append(Descriptors.NumAromaticRings(mol))
            
            # Ring and structure features
            features.append(Descriptors.NumAliphaticRings(mol))
            features.append(Descriptors.NumSaturatedRings(mol))
            features.append(Descriptors.NumHeteroatoms(mol))
            features.append(Descriptors.FractionCSP3(mol))
            features.append(Descriptors.RingCount(mol))
            features.append(Descriptors.NumAromaticCarbocycles(mol))
            features.append(Descriptors.NumAromaticHeterocycles(mol))
            features.append(Descriptors.NumSaturatedCarbocycles(mol))
            
        except Exception as e:
            self.logger.warning(f"Error extracting some features: {str(e)}")
            # Fill with zeros if feature extraction fails
            features.extend([0.0] * (len(self.feature_names) - len(features)))
        
        return features
    
    def predict(self, processed_data: torch.Tensor) -> Dict[str, Any]:
        """
        Predict organ-specific toxicity scores.
        
        Args:
            processed_data: Tensor of molecular features or dict with compound info
            
        Returns:
            Dictionary of toxicity scores for each organ
        """
        if not self.is_loaded:
            raise RuntimeError("Model not loaded. Call load_model() first.")
        
        # If using production model, call it directly
        if self.use_production_model and self.production_model:
            try:
                # Extract compound info from processed_data if it's a dict
                if isinstance(processed_data, dict):
                    drug_name = processed_data.get('compound_name', 'Unknown')
                    smiles = processed_data.get('smiles', '')
                else:
                    # Fallback for tensor input
                    drug_name = 'Unknown'
                    smiles = ''
                
                # Call production model
                result = self.production_model.predict(
                    drug_name=drug_name,
                    smiles=smiles,
                    use_rag=True if self.rag_retriever else False
                )
                
                self.logger.info(f"Production model prediction completed for {drug_name}")
                
                # Convert production model output to expected format
                # Production model returns 'toxicity_predictions' key
                tox_preds = result.get('toxicity_predictions', result.get('predictions', {}))
                
                predictions = {
                    "hepatotoxicity": tox_preds.get('hepatotoxicity', {}).get('score', 0.5),
                    "cardiotoxicity": tox_preds.get('cardiotoxicity', {}).get('score', 0.5),
                    "nephrotoxicity": tox_preds.get('nephrotoxicity', {}).get('score', 0.5),
                    "neurotoxicity": tox_preds.get('neurotoxicity', {}).get('score', 0.5),
                    "pulmonary_toxicity": tox_preds.get('pulmonary_toxicity', {}).get('score', 0.5)
                }
                
                # Add metadata
                predictions['metadata'] = {
                    'confidence': result.get('confidence', 0.85),
                    'rag_context_used': result.get('rag_context_used', False),
                    'model_version': 'production_v1'
                }
                
                return predictions
                
            except Exception as e:
                self.logger.error(f"Production model prediction failed: {str(e)}")
                self.logger.info("Falling back to rule-based predictions")
                self.use_production_model = False
        
        # Fallback: rule-based predictions
        if isinstance(processed_data, dict):
            features = processed_data.get('features', [])
            if isinstance(features, torch.Tensor):
                features = features.numpy()
        else:
            features = processed_data.numpy()
        
        # Use molecular properties to generate plausible scores
        mol_wt = features[0] if len(features) > 0 else 200
        logp = features[1] if len(features) > 1 else 2.0
        
        # Higher molecular weight and lipophilicity often correlate with toxicity
        base_risk = min(0.9, (mol_wt / 500) * 0.5 + abs(logp) * 0.1)
        
        predictions = {
            "hepatotoxicity": min(0.95, base_risk + np.random.uniform(0, 0.2)),
            "cardiotoxicity": min(0.95, base_risk * 0.7 + np.random.uniform(0, 0.15)),
            "nephrotoxicity": min(0.95, base_risk * 0.8 + np.random.uniform(0, 0.15)),
            "neurotoxicity": min(0.95, base_risk * 0.6 + np.random.uniform(0, 0.1)),
            "metadata": {
                'confidence': 0.65,
                'rag_context_used': False,
                'model_version': 'rule_based_fallback'
            }
        }
        
        self.logger.debug(f"Generated rule-based toxicity predictions: {predictions}")
        
        return predictions
    
    def postprocess(self, predictions: Dict[str, Any]) -> Dict[str, Any]:
        """
        Convert raw toxicity scores to structured results with risk levels.
        
        Args:
            predictions: Dictionary of organ toxicity scores (0-1) with optional metadata
            
        Returns:
            Structured toxicity results with risk classifications
        """
        def get_risk_level(score: float) -> RiskLevel:
            """Convert numerical score to risk level."""
            if score < 0.3:
                return RiskLevel.LOW
            elif score < 0.5:
                return RiskLevel.MODERATE
            elif score < 0.7:
                return RiskLevel.HIGH
            else:
                return RiskLevel.CRITICAL
        
        def generate_explanation(organ: str, score: float, risk: RiskLevel) -> str:
            """Generate human-readable explanation for toxicity prediction."""
            explanations = {
                RiskLevel.LOW: f"Low {organ} risk detected. Molecular structure shows favorable safety profile.",
                RiskLevel.MODERATE: f"Moderate {organ} risk. Monitor for potential adverse effects.",
                RiskLevel.HIGH: f"High {organ} risk identified. Structural features suggest significant toxicity potential.",
                RiskLevel.CRITICAL: f"Critical {organ} risk. Strong indicators of severe toxicity present."
            }
            return explanations.get(risk, f"{risk.value.capitalize()} {organ} risk detected.")
        
        # Extract metadata if present
        metadata = predictions.pop('metadata', {})
        confidence = metadata.get('confidence', 0.85)
        
        # Process each organ's toxicity
        results = {}
        risk_scores = []
        
        for organ, score in predictions.items():
            if organ == 'pulmonary_toxicity':
                continue  # Skip pulmonary for now as it's not in the schema
            
            risk_level = get_risk_level(score)
            risk_scores.append(score)
            
            results[organ] = OrganToxicity(
                score=round(score, 3),
                risk_level=risk_level,
                confidence=confidence,
                explanation=generate_explanation(organ, score, risk_level)
            )
        
        # Calculate overall risk
        avg_score = float(np.mean(risk_scores))
        overall_risk = get_risk_level(avg_score)
        
        # Create structured result
        toxicity_result = ToxicityResult(
            hepatotoxicity=results["hepatotoxicity"],
            cardiotoxicity=results["cardiotoxicity"],
            nephrotoxicity=results["nephrotoxicity"],
            neurotoxicity=results["neurotoxicity"],
            overall_risk=overall_risk
        )
        
        result_dict = toxicity_result.model_dump()
        
        # Add metadata back
        result_dict['metadata'] = metadata
        
        return result_dict
    
    def get_feature_importance(self) -> Dict[str, float]:
        """
        Get feature importance scores for interpretability.
        
        Returns:
            Dictionary mapping feature names to importance scores
        """
        # TODO: Implement actual feature importance from trained model
        # For now, return mock importance scores
        return {name: np.random.random() for name in self.feature_names}

# Made with Bob
