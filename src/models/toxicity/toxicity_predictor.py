"""
Toxicity Prediction Model
Predicts drug toxicity across multiple organ systems using IBM watsonx.ai.
"""

import sys
import os
import logging
from typing import Dict, List, Optional, Any
import pandas as pd
import numpy as np

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from models.common.model_base import BasePredictionModel
from models.common.feature_extractor import MolecularFeatureExtractor
from models.common.watsonx_client import WatsonXClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ToxicityPredictor(BasePredictionModel):
    """
    Toxicity Prediction Model using IBM watsonx.ai.
    
    Predicts toxicity across organ systems:
    - Hepatotoxicity (liver)
    - Cardiotoxicity (heart)
    - Nephrotoxicity (kidney)
    - Neurotoxicity (nervous system)
    - Hematotoxicity (blood)
    """
    
    def __init__(
        self,
        feature_extractor: Optional[MolecularFeatureExtractor] = None,
        rag_retriever=None,
        watsonx_client: Optional[WatsonXClient] = None
    ):
        """
        Initialize Toxicity Predictor.
        
        Args:
            feature_extractor: Molecular feature extractor
            rag_retriever: RAG system for context retrieval
            watsonx_client: watsonx.ai client
        """
        super().__init__(
            model_name="ToxicityPredictor",
            feature_extractor=feature_extractor or MolecularFeatureExtractor(),
            rag_retriever=rag_retriever,
            watsonx_client=watsonx_client or WatsonXClient()
        )
        
        # Organ systems to evaluate
        self.organ_systems = [
            'hepatotoxicity',
            'cardiotoxicity',
            'nephrotoxicity',
            'neurotoxicity',
            'hematotoxicity'
        ]
        
        logger.info("ToxicityPredictor initialized")
    
    def predict(
        self,
        drug_name: str,
        smiles: str,
        use_rag: bool = True,
        return_features: bool = False
    ) -> Dict[str, Any]:
        """
        Predict toxicity for a single drug.
        
        Args:
            drug_name: Name of the drug
            smiles: SMILES notation
            use_rag: Whether to use RAG for context
            return_features: Whether to return extracted features
            
        Returns:
            Toxicity prediction with scores and explanations
        """
        logger.info(f"Predicting toxicity for {drug_name}")
        
        try:
            # Step 1: Extract molecular features
            features = self.extract_features(smiles)
            
            if not features:
                return {
                    'error': 'Failed to extract molecular features',
                    'drug_name': drug_name,
                    'smiles': smiles
                }
            
            # Step 2: Retrieve context from RAG (if enabled)
            context = ""
            if use_rag and self.rag_retriever:
                query = f"toxicity {drug_name} {smiles}"
                context = self.retrieve_context(query, top_k=5)
            
            # Step 3: Get prediction from watsonx.ai
            prediction = self.watsonx_client.predict_toxicity(
                drug_name=drug_name,
                smiles=smiles,
                molecular_features=features,
                context=context
            )
            
            # Step 4: Post-process prediction
            processed_prediction = self._post_process_prediction(
                prediction,
                drug_name,
                smiles,
                features
            )
            
            # Add features if requested
            if return_features:
                processed_prediction['molecular_features'] = features
            
            return processed_prediction
            
        except Exception as e:
            logger.error(f"Error predicting toxicity: {e}")
            return {
                'error': str(e),
                'drug_name': drug_name,
                'smiles': smiles
            }
    
    def predict_batch(
        self,
        inputs: List[Dict[str, str]],
        use_rag: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Predict toxicity for multiple drugs.
        
        Args:
            inputs: List of dicts with 'drug_name' and 'smiles'
            use_rag: Whether to use RAG for context
            
        Returns:
            List of toxicity predictions
        """
        logger.info(f"Batch predicting toxicity for {len(inputs)} drugs")
        
        results = []
        for i, input_data in enumerate(inputs):
            logger.info(f"Processing {i+1}/{len(inputs)}: {input_data.get('drug_name')}")
            
            result = self.predict(
                drug_name=input_data.get('drug_name', 'Unknown'),
                smiles=input_data.get('smiles', ''),
                use_rag=use_rag
            )
            results.append(result)
        
        return results
    
    def _post_process_prediction(
        self,
        prediction: Dict[str, Any],
        drug_name: str,
        smiles: str,
        features: Dict[str, float]
    ) -> Dict[str, Any]:
        """
        Post-process and validate prediction.
        
        Args:
            prediction: Raw prediction from watsonx.ai
            drug_name: Drug name
            smiles: SMILES notation
            features: Molecular features
            
        Returns:
            Processed prediction
        """
        # Add drug information
        processed = {
            'drug_name': drug_name,
            'smiles': smiles,
            'model_version': '1.0.0'
        }
        
        # Check if prediction has error
        if 'error' in prediction:
            processed['error'] = prediction['error']
            processed['toxicity_predictions'] = self._get_default_predictions()
            processed['overall_risk'] = 'Unknown'
            return processed
        
        # Extract toxicity predictions
        tox_predictions = prediction.get('toxicity_predictions', {})
        
        # Validate and normalize scores
        for organ in self.organ_systems:
            if organ in tox_predictions:
                organ_pred = tox_predictions[organ]
                
                # Ensure score is between 0 and 1
                if 'score' in organ_pred:
                    organ_pred['score'] = max(0.0, min(1.0, organ_pred['score']))
                
                # Ensure confidence is between 0 and 1
                if 'confidence' in organ_pred:
                    organ_pred['confidence'] = max(0.0, min(1.0, organ_pred['confidence']))
                
                # Validate risk level
                if 'risk_level' not in organ_pred or organ_pred['risk_level'] not in ['Low', 'Moderate', 'High', 'Very High']:
                    organ_pred['risk_level'] = self._score_to_risk_level(organ_pred.get('score', 0.5))
        
        processed['toxicity_predictions'] = tox_predictions
        
        # Calculate overall risk
        processed['overall_risk'] = self._calculate_overall_risk(tox_predictions)
        
        # Add recommendations
        processed['recommendations'] = prediction.get('recommendations', [])
        
        # Add risk factors based on molecular features
        processed['risk_factors'] = self._identify_risk_factors(features)
        
        return processed
    
    def _get_default_predictions(self) -> Dict[str, Dict[str, Any]]:
        """
        Get default predictions when model fails.
        
        Returns:
            Default prediction structure
        """
        default = {}
        for organ in self.organ_systems:
            default[organ] = {
                'score': 0.5,
                'risk_level': 'Unknown',
                'confidence': 0.0,
                'evidence': ['Prediction unavailable']
            }
        return default
    
    def _score_to_risk_level(self, score: float) -> str:
        """
        Convert numeric score to risk level.
        
        Args:
            score: Toxicity score (0-1)
            
        Returns:
            Risk level string
        """
        if score < 0.25:
            return 'Low'
        elif score < 0.5:
            return 'Moderate'
        elif score < 0.75:
            return 'High'
        else:
            return 'Very High'
    
    def _calculate_overall_risk(self, predictions: Dict[str, Dict[str, Any]]) -> str:
        """
        Calculate overall risk from organ-specific predictions.
        
        Args:
            predictions: Organ-specific predictions
            
        Returns:
            Overall risk level
        """
        if not predictions:
            return 'Unknown'
        
        # Get all scores
        scores = []
        for organ_pred in predictions.values():
            if 'score' in organ_pred:
                scores.append(organ_pred['score'])
        
        if not scores:
            return 'Unknown'
        
        # Use maximum score for overall risk
        max_score = max(scores)
        return self._score_to_risk_level(max_score)
    
    def _identify_risk_factors(self, features: Dict[str, float]) -> List[str]:
        """
        Identify risk factors from molecular features.
        
        Args:
            features: Molecular features
            
        Returns:
            List of risk factors
        """
        risk_factors = []
        
        # Check molecular weight
        mw = features.get('molecular_weight', 0)
        if mw > 500:
            risk_factors.append('High molecular weight (>500 Da) - may affect bioavailability')
        
        # Check lipophilicity
        logp = features.get('logp', 0)
        if logp > 5:
            risk_factors.append('High lipophilicity (LogP >5) - increased toxicity risk')
        elif logp < 0:
            risk_factors.append('Low lipophilicity (LogP <0) - poor membrane permeability')
        
        # Check Lipinski violations
        violations = features.get('lipinski_violations', 0)
        if violations > 1:
            risk_factors.append(f'Lipinski Rule violations ({violations}) - drug-likeness concerns')
        
        # Check TPSA
        tpsa = features.get('tpsa', 0)
        if tpsa > 140:
            risk_factors.append('High TPSA (>140 Ų) - poor oral bioavailability')
        
        # Check structural alerts
        for key, value in features.items():
            if key.startswith('alert_') and value > 0:
                alert_name = key.replace('alert_', '').replace('_', ' ').title()
                risk_factors.append(f'Structural alert: {alert_name} detected')
        
        return risk_factors
    
    def evaluate(
        self,
        predictions: List[Dict[str, Any]],
        ground_truth: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """
        Evaluate toxicity predictions.
        
        Args:
            predictions: List of model predictions
            ground_truth: List of ground truth labels
            
        Returns:
            Dictionary of evaluation metrics
        """
        logger.info(f"Evaluating {len(predictions)} toxicity predictions")
        
        if len(predictions) != len(ground_truth):
            logger.error("Predictions and ground truth must have same length")
            return {}
        
        metrics = {}
        
        # Evaluate each organ system
        for organ in self.organ_systems:
            organ_metrics = self._evaluate_organ_system(
                predictions,
                ground_truth,
                organ
            )
            metrics[organ] = organ_metrics
        
        # Calculate overall metrics
        metrics['overall'] = self._calculate_overall_metrics(metrics)
        
        return metrics
    
    def _evaluate_organ_system(
        self,
        predictions: List[Dict[str, Any]],
        ground_truth: List[Dict[str, Any]],
        organ: str
    ) -> Dict[str, float]:
        """
        Evaluate predictions for a specific organ system.
        
        Args:
            predictions: Model predictions
            ground_truth: Ground truth labels
            organ: Organ system name
            
        Returns:
            Evaluation metrics for organ
        """
        pred_scores = []
        true_scores = []
        
        for pred, truth in zip(predictions, ground_truth):
            pred_organ = pred.get('toxicity_predictions', {}).get(organ, {})
            truth_organ = truth.get('toxicity_predictions', {}).get(organ, {})
            
            if 'score' in pred_organ and 'score' in truth_organ:
                pred_scores.append(pred_organ['score'])
                true_scores.append(truth_organ['score'])
        
        if not pred_scores:
            return {'mae': 0.0, 'rmse': 0.0, 'r2': 0.0}
        
        pred_scores = np.array(pred_scores)
        true_scores = np.array(true_scores)
        
        # Calculate metrics
        mae = np.mean(np.abs(pred_scores - true_scores))
        rmse = np.sqrt(np.mean((pred_scores - true_scores) ** 2))
        
        # R² score
        ss_res = np.sum((true_scores - pred_scores) ** 2)
        ss_tot = np.sum((true_scores - np.mean(true_scores)) ** 2)
        r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
        
        return {
            'mae': float(mae),
            'rmse': float(rmse),
            'r2': float(r2)
        }
    
    def _calculate_overall_metrics(self, organ_metrics: Dict[str, Dict[str, float]]) -> Dict[str, float]:
        """
        Calculate overall metrics from organ-specific metrics.
        
        Args:
            organ_metrics: Metrics for each organ
            
        Returns:
            Overall metrics
        """
        all_mae = []
        all_rmse = []
        all_r2 = []
        
        for organ in self.organ_systems:
            if organ in organ_metrics:
                metrics = organ_metrics[organ]
                all_mae.append(metrics.get('mae', 0))
                all_rmse.append(metrics.get('rmse', 0))
                all_r2.append(metrics.get('r2', 0))
        
        return {
            'mae': float(np.mean(all_mae)) if all_mae else 0.0,
            'rmse': float(np.mean(all_rmse)) if all_rmse else 0.0,
            'r2': float(np.mean(all_r2)) if all_r2 else 0.0
        }


# Example usage
if __name__ == "__main__":
    print("\n" + "="*80)
    print("Toxicity Prediction Model - Example Usage")
    print("="*80)
    
    # Initialize predictor
    predictor = ToxicityPredictor()
    
    # Example: Predict toxicity for Aspirin
    print("\nPredicting toxicity for Aspirin...")
    print("-" * 80)
    
    result = predictor.predict(
        drug_name="Aspirin",
        smiles="CC(=O)OC1=CC=CC=C1C(=O)O",
        use_rag=False  # Disable RAG for this example
    )
    
    print(f"\nDrug: {result.get('drug_name')}")
    print(f"Overall Risk: {result.get('overall_risk')}")
    print("\nOrgan-Specific Predictions:")
    
    tox_preds = result.get('toxicity_predictions', {})
    for organ, pred in tox_preds.items():
        print(f"\n  {organ.title()}:")
        print(f"    Score: {pred.get('score', 'N/A'):.2f}")
        print(f"    Risk Level: {pred.get('risk_level', 'N/A')}")
        print(f"    Confidence: {pred.get('confidence', 'N/A'):.2f}")
    
    print("\nRisk Factors:")
    for factor in result.get('risk_factors', []):
        print(f"  - {factor}")
    
    print("\nRecommendations:")
    for rec in result.get('recommendations', []):
        print(f"  - {rec}")
    
    print("\n" + "="*80)
    print("Toxicity Predictor ready!")
    print("="*80)

# Made with Bob
