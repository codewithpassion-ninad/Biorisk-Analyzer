"""
Drug-Drug Interaction (DDI) Prediction Model
Predicts drug-drug interactions using IBM watsonx.ai.
"""

import sys
import os
import logging
from typing import Dict, List, Optional, Any, Tuple
import pandas as pd
import numpy as np

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from models.common.model_base import BasePredictionModel
from models.common.feature_extractor import MolecularFeatureExtractor
from models.common.watsonx_client import WatsonXClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DDIPredictor(BasePredictionModel):
    """
    DDI Prediction Model using IBM watsonx.ai.
    
    Predicts drug-drug interactions with:
    - Interaction detection
    - Severity classification
    - Mechanism identification
    - Clinical effects
    - Alternative recommendations
    """
    
    def __init__(
        self,
        feature_extractor: Optional[MolecularFeatureExtractor] = None,
        rag_retriever=None,
        watsonx_client: Optional[WatsonXClient] = None
    ):
        """
        Initialize DDI Predictor.
        
        Args:
            feature_extractor: Molecular feature extractor
            rag_retriever: RAG system for context retrieval
            watsonx_client: watsonx.ai client
        """
        super().__init__(
            model_name="DDIPredictor",
            feature_extractor=feature_extractor or MolecularFeatureExtractor(),
            rag_retriever=rag_retriever,
            watsonx_client=watsonx_client or WatsonXClient()
        )
        
        # Severity levels
        self.severity_levels = [
            'None',
            'Minor',
            'Moderate',
            'Major',
            'Contraindicated'
        ]
        
        # Mechanism types
        self.mechanism_types = [
            'Pharmacokinetic',
            'Pharmacodynamic'
        ]
        
        logger.info("DDIPredictor initialized")
    
    def predict(
        self,
        drug_a_name: str,
        drug_a_smiles: str,
        drug_b_name: str,
        drug_b_smiles: str,
        use_rag: bool = True,
        return_features: bool = False
    ) -> Dict[str, Any]:
        """
        Predict interaction between two drugs.
        
        Args:
            drug_a_name: Name of first drug
            drug_a_smiles: SMILES of first drug
            drug_b_name: Name of second drug
            drug_b_smiles: SMILES of second drug
            use_rag: Whether to use RAG for context
            return_features: Whether to return extracted features
            
        Returns:
            DDI prediction with severity and mechanisms
        """
        logger.info(f"Predicting interaction between {drug_a_name} and {drug_b_name}")
        
        try:
            # Step 1: Extract molecular features for both drugs
            features_a = self.extract_features(drug_a_smiles)
            features_b = self.extract_features(drug_b_smiles)
            
            if not features_a or not features_b:
                return {
                    'error': 'Failed to extract molecular features',
                    'drug_pair': {
                        'drug_a': drug_a_name,
                        'drug_b': drug_b_name
                    }
                }
            
            # Step 2: Retrieve context from RAG (if enabled)
            context = ""
            if use_rag and self.rag_retriever:
                query = f"interaction {drug_a_name} {drug_b_name}"
                context = self.retrieve_context(query, top_k=5)
            
            # Step 3: Get prediction from watsonx.ai
            prediction = self.watsonx_client.predict_ddi(
                drug_a_name=drug_a_name,
                drug_a_smiles=drug_a_smiles,
                drug_b_name=drug_b_name,
                drug_b_smiles=drug_b_smiles,
                context=context
            )
            
            # Step 4: Post-process prediction
            processed_prediction = self._post_process_prediction(
                prediction,
                drug_a_name,
                drug_a_smiles,
                drug_b_name,
                drug_b_smiles,
                features_a,
                features_b
            )
            
            # Add features if requested
            if return_features:
                processed_prediction['molecular_features'] = {
                    'drug_a': features_a,
                    'drug_b': features_b
                }
            
            return processed_prediction
            
        except Exception as e:
            logger.error(f"Error predicting DDI: {e}")
            return {
                'error': str(e),
                'drug_pair': {
                    'drug_a': drug_a_name,
                    'drug_b': drug_b_name
                }
            }
    
    def predict_batch(
        self,
        inputs: List[Dict[str, str]],
        use_rag: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Predict interactions for multiple drug pairs.
        
        Args:
            inputs: List of dicts with drug pair information
            use_rag: Whether to use RAG for context
            
        Returns:
            List of DDI predictions
        """
        logger.info(f"Batch predicting DDIs for {len(inputs)} drug pairs")
        
        results = []
        for i, input_data in enumerate(inputs):
            logger.info(f"Processing {i+1}/{len(inputs)}: {input_data.get('drug_a_name')} + {input_data.get('drug_b_name')}")
            
            result = self.predict(
                drug_a_name=input_data.get('drug_a_name', 'Unknown'),
                drug_a_smiles=input_data.get('drug_a_smiles', ''),
                drug_b_name=input_data.get('drug_b_name', 'Unknown'),
                drug_b_smiles=input_data.get('drug_b_smiles', ''),
                use_rag=use_rag
            )
            results.append(result)
        
        return results
    
    def predict_multi_drug(
        self,
        drugs: List[Dict[str, str]],
        use_rag: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Predict all pairwise interactions for multiple drugs.
        
        Args:
            drugs: List of dicts with 'name' and 'smiles'
            use_rag: Whether to use RAG for context
            
        Returns:
            List of all pairwise DDI predictions
        """
        logger.info(f"Predicting all pairwise interactions for {len(drugs)} drugs")
        
        results = []
        
        # Generate all pairs
        for i in range(len(drugs)):
            for j in range(i + 1, len(drugs)):
                drug_a = drugs[i]
                drug_b = drugs[j]
                
                result = self.predict(
                    drug_a_name=drug_a.get('name', 'Unknown'),
                    drug_a_smiles=drug_a.get('smiles', ''),
                    drug_b_name=drug_b.get('name', 'Unknown'),
                    drug_b_smiles=drug_b.get('smiles', ''),
                    use_rag=use_rag
                )
                results.append(result)
        
        logger.info(f"Predicted {len(results)} pairwise interactions")
        return results
    
    def _post_process_prediction(
        self,
        prediction: Dict[str, Any],
        drug_a_name: str,
        drug_a_smiles: str,
        drug_b_name: str,
        drug_b_smiles: str,
        features_a: Dict[str, float],
        features_b: Dict[str, float]
    ) -> Dict[str, Any]:
        """
        Post-process and validate prediction.
        
        Args:
            prediction: Raw prediction from watsonx.ai
            drug_a_name: First drug name
            drug_a_smiles: First drug SMILES
            drug_b_name: Second drug name
            drug_b_smiles: Second drug SMILES
            features_a: First drug features
            features_b: Second drug features
            
        Returns:
            Processed prediction
        """
        # Add drug pair information
        processed = {
            'drug_pair': {
                'drug_a': drug_a_name,
                'drug_b': drug_b_name,
                'drug_a_smiles': drug_a_smiles,
                'drug_b_smiles': drug_b_smiles
            },
            'model_version': '1.0.0'
        }
        
        # Check if prediction has error
        if 'error' in prediction:
            processed['error'] = prediction['error']
            processed['interaction_detected'] = False
            processed['severity'] = 'Unknown'
            processed['confidence'] = 0.0
            return processed
        
        # Extract interaction detection
        processed['interaction_detected'] = prediction.get('interaction_detected', False)
        
        # Validate severity
        severity = prediction.get('severity', 'Moderate')
        if severity not in self.severity_levels:
            severity = 'Moderate'
        processed['severity'] = severity
        
        # Validate confidence
        confidence = prediction.get('confidence', 0.5)
        processed['confidence'] = max(0.0, min(1.0, confidence))
        
        # Validate mechanisms
        mechanisms = prediction.get('mechanisms', [])
        processed['mechanisms'] = [
            self._validate_mechanism(m) for m in mechanisms
        ]
        
        # Validate clinical effects
        clinical_effects = prediction.get('clinical_effects', [])
        processed['clinical_effects'] = [
            self._validate_clinical_effect(e) for e in clinical_effects
        ]
        
        # Add evidence
        processed['evidence'] = prediction.get('evidence', [])
        
        # Add recommendations
        processed['recommendations'] = prediction.get('recommendations', [])
        
        # Add alternative drugs
        processed['alternative_drugs'] = prediction.get('alternative_drugs', [])
        
        # Add interaction risk factors
        processed['interaction_risk_factors'] = self._identify_interaction_risk_factors(
            features_a,
            features_b
        )
        
        return processed
    
    def _validate_mechanism(self, mechanism: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate interaction mechanism.
        
        Args:
            mechanism: Mechanism dictionary
            
        Returns:
            Validated mechanism
        """
        validated = mechanism.copy()
        
        # Validate type
        if 'type' not in validated or validated['type'] not in self.mechanism_types:
            validated['type'] = 'Pharmacokinetic'
        
        # Ensure description exists
        if 'description' not in validated:
            validated['description'] = 'Mechanism not specified'
        
        # Ensure impact exists
        if 'impact' not in validated:
            validated['impact'] = 'Unknown clinical impact'
        
        return validated
    
    def _validate_clinical_effect(self, effect: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate clinical effect.
        
        Args:
            effect: Clinical effect dictionary
            
        Returns:
            Validated effect
        """
        validated = effect.copy()
        
        # Ensure effect description exists
        if 'effect' not in validated:
            validated['effect'] = 'Unknown effect'
        
        # Validate probability
        if 'probability' in validated:
            validated['probability'] = max(0.0, min(1.0, validated['probability']))
        else:
            validated['probability'] = 0.5
        
        # Validate severity
        if 'severity' not in validated or validated['severity'] not in ['Mild', 'Moderate', 'Serious']:
            validated['severity'] = 'Moderate'
        
        # Validate onset
        if 'onset' not in validated:
            validated['onset'] = 'Short-term'
        
        return validated
    
    def _identify_interaction_risk_factors(
        self,
        features_a: Dict[str, float],
        features_b: Dict[str, float]
    ) -> List[str]:
        """
        Identify risk factors for drug-drug interactions.
        
        Args:
            features_a: First drug features
            features_b: Second drug features
            
        Returns:
            List of risk factors
        """
        risk_factors = []
        
        # Check if both drugs are highly lipophilic
        logp_a = features_a.get('logp', 0)
        logp_b = features_b.get('logp', 0)
        
        if logp_a > 5 and logp_b > 5:
            risk_factors.append('Both drugs highly lipophilic - potential for accumulation')
        
        # Check molecular weight similarity
        mw_a = features_a.get('molecular_weight', 0)
        mw_b = features_b.get('molecular_weight', 0)
        
        if abs(mw_a - mw_b) < 50:
            risk_factors.append('Similar molecular weights - potential for competitive binding')
        
        # Check for structural alerts in both drugs
        alerts_a = sum(1 for k, v in features_a.items() if k.startswith('alert_') and v > 0)
        alerts_b = sum(1 for k, v in features_b.items() if k.startswith('alert_') and v > 0)
        
        if alerts_a > 0 and alerts_b > 0:
            risk_factors.append(f'Structural alerts present in both drugs (A:{alerts_a}, B:{alerts_b})')
        
        # Check TPSA similarity
        tpsa_a = features_a.get('tpsa', 0)
        tpsa_b = features_b.get('tpsa', 0)
        
        if abs(tpsa_a - tpsa_b) < 20:
            risk_factors.append('Similar polar surface areas - potential for similar absorption/distribution')
        
        return risk_factors
    
    def evaluate(
        self,
        predictions: List[Dict[str, Any]],
        ground_truth: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """
        Evaluate DDI predictions.
        
        Args:
            predictions: List of model predictions
            ground_truth: List of ground truth labels
            
        Returns:
            Dictionary of evaluation metrics
        """
        logger.info(f"Evaluating {len(predictions)} DDI predictions")
        
        if len(predictions) != len(ground_truth):
            logger.error("Predictions and ground truth must have same length")
            return {}
        
        # Binary classification metrics (interaction detected or not)
        pred_detected = [p.get('interaction_detected', False) for p in predictions]
        true_detected = [t.get('interaction_detected', False) for t in ground_truth]
        
        # Calculate confusion matrix
        tp = sum(1 for p, t in zip(pred_detected, true_detected) if p and t)
        tn = sum(1 for p, t in zip(pred_detected, true_detected) if not p and not t)
        fp = sum(1 for p, t in zip(pred_detected, true_detected) if p and not t)
        fn = sum(1 for p, t in zip(pred_detected, true_detected) if not p and t)
        
        # Calculate metrics
        accuracy = (tp + tn) / len(predictions) if len(predictions) > 0 else 0.0
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
        
        return {
            'accuracy': float(accuracy),
            'precision': float(precision),
            'recall': float(recall),
            'f1_score': float(f1),
            'true_positives': tp,
            'true_negatives': tn,
            'false_positives': fp,
            'false_negatives': fn,
            'n_samples': len(predictions)
        }


# Example usage
if __name__ == "__main__":
    print("\n" + "="*80)
    print("DDI Prediction Model - Example Usage")
    print("="*80)
    
    # Initialize predictor
    predictor = DDIPredictor()
    
    # Example: Predict interaction between Warfarin and Aspirin
    print("\nPredicting interaction between Warfarin and Aspirin...")
    print("-" * 80)
    
    result = predictor.predict(
        drug_a_name="Warfarin",
        drug_a_smiles="CC(=O)CC(C1=CC=CC=C1)C2=C(C3=CC=CC=C3OC2=O)O",
        drug_b_name="Aspirin",
        drug_b_smiles="CC(=O)OC1=CC=CC=C1C(=O)O",
        use_rag=False  # Disable RAG for this example
    )
    
    print(f"\nDrug Pair: {result['drug_pair']['drug_a']} + {result['drug_pair']['drug_b']}")
    print(f"Interaction Detected: {result.get('interaction_detected', False)}")
    print(f"Severity: {result.get('severity', 'N/A')}")
    print(f"Confidence: {result.get('confidence', 0):.2f}")
    
    print("\nMechanisms:")
    for mech in result.get('mechanisms', []):
        print(f"  - Type: {mech.get('type', 'N/A')}")
        print(f"    Description: {mech.get('description', 'N/A')}")
        print(f"    Impact: {mech.get('impact', 'N/A')}")
    
    print("\nClinical Effects:")
    for effect in result.get('clinical_effects', []):
        print(f"  - {effect.get('effect', 'N/A')}")
        print(f"    Probability: {effect.get('probability', 0):.2f}")
        print(f"    Severity: {effect.get('severity', 'N/A')}")
    
    print("\nRecommendations:")
    for rec in result.get('recommendations', []):
        print(f"  - {rec}")
    
    print("\n" + "="*80)
    print("DDI Predictor ready!")
    print("="*80)

# Made with Bob
