"""
Adverse Drug Reaction (ADR) Prediction Model
Predicts potential adverse drug reactions using IBM watsonx.ai.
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


class ADRPredictor(BasePredictionModel):
    """
    ADR Prediction Model using IBM watsonx.ai.
    
    Predicts adverse drug reactions with:
    - Reaction type
    - Probability
    - Severity classification
    - Temporal onset
    - Risk factors
    """
    
    def __init__(
        self,
        feature_extractor: Optional[MolecularFeatureExtractor] = None,
        rag_retriever=None,
        watsonx_client: Optional[WatsonXClient] = None
    ):
        """
        Initialize ADR Predictor.
        
        Args:
            feature_extractor: Molecular feature extractor
            rag_retriever: RAG system for context retrieval
            watsonx_client: watsonx.ai client
        """
        super().__init__(
            model_name="ADRPredictor",
            feature_extractor=feature_extractor or MolecularFeatureExtractor(),
            rag_retriever=rag_retriever,
            watsonx_client=watsonx_client or WatsonXClient()
        )
        
        # Severity levels
        self.severity_levels = [
            'Mild',
            'Moderate',
            'Serious',
            'Life-threatening',
            'Fatal'
        ]
        
        # Onset times
        self.onset_times = [
            'Immediate',      # 0-24 hours
            'Short-term',     # 1-7 days
            'Medium-term',    # 1-4 weeks
            'Long-term'       # >4 weeks
        ]
        
        logger.info("ADRPredictor initialized")
    
    def predict(
        self,
        drug_name: str,
        smiles: str,
        patient_profile: Optional[Dict[str, Any]] = None,
        use_rag: bool = True,
        return_features: bool = False
    ) -> Dict[str, Any]:
        """
        Predict ADRs for a drug-patient combination.
        
        Args:
            drug_name: Name of the drug
            smiles: SMILES notation
            patient_profile: Patient demographics and medical history
            use_rag: Whether to use RAG for context
            return_features: Whether to return extracted features
            
        Returns:
            ADR predictions with probabilities and severity
        """
        logger.info(f"Predicting ADRs for {drug_name}")
        
        try:
            # Use default patient profile if not provided
            if patient_profile is None:
                patient_profile = self._get_default_patient_profile()
            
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
                query = f"adverse reactions {drug_name} {smiles}"
                context = self.retrieve_context(query, top_k=5)
            
            # Step 3: Get prediction from watsonx.ai
            prediction = self.watsonx_client.predict_adr(
                drug_name=drug_name,
                smiles=smiles,
                patient_profile=patient_profile,
                context=context
            )
            
            # Step 4: Post-process prediction
            processed_prediction = self._post_process_prediction(
                prediction,
                drug_name,
                smiles,
                patient_profile,
                features
            )
            
            # Add features if requested
            if return_features:
                processed_prediction['molecular_features'] = features
            
            return processed_prediction
            
        except Exception as e:
            logger.error(f"Error predicting ADRs: {e}")
            return {
                'error': str(e),
                'drug_name': drug_name,
                'smiles': smiles
            }
    
    def predict_batch(
        self,
        inputs: List[Dict[str, Any]],
        use_rag: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Predict ADRs for multiple drug-patient combinations.
        
        Args:
            inputs: List of dicts with 'drug_name', 'smiles', and 'patient_profile'
            use_rag: Whether to use RAG for context
            
        Returns:
            List of ADR predictions
        """
        logger.info(f"Batch predicting ADRs for {len(inputs)} combinations")
        
        results = []
        for i, input_data in enumerate(inputs):
            logger.info(f"Processing {i+1}/{len(inputs)}: {input_data.get('drug_name')}")
            
            result = self.predict(
                drug_name=input_data.get('drug_name', 'Unknown'),
                smiles=input_data.get('smiles', ''),
                patient_profile=input_data.get('patient_profile'),
                use_rag=use_rag
            )
            results.append(result)
        
        return results
    
    def _get_default_patient_profile(self) -> Dict[str, Any]:
        """
        Get default patient profile.
        
        Returns:
            Default patient profile
        """
        return {
            'age': 50,
            'gender': 'Unknown',
            'weight': 70,
            'conditions': [],
            'medications': []
        }
    
    def _post_process_prediction(
        self,
        prediction: Dict[str, Any],
        drug_name: str,
        smiles: str,
        patient_profile: Dict[str, Any],
        features: Dict[str, float]
    ) -> Dict[str, Any]:
        """
        Post-process and validate prediction.
        
        Args:
            prediction: Raw prediction from watsonx.ai
            drug_name: Drug name
            smiles: SMILES notation
            patient_profile: Patient profile
            features: Molecular features
            
        Returns:
            Processed prediction
        """
        # Add drug and patient information
        processed = {
            'drug_name': drug_name,
            'smiles': smiles,
            'patient_profile': patient_profile,
            'model_version': '1.0.0'
        }
        
        # Check if prediction has error
        if 'error' in prediction:
            processed['error'] = prediction['error']
            processed['adr_predictions'] = []
            processed['overall_risk_score'] = 0.5
            return processed
        
        # Extract ADR predictions
        adr_predictions = prediction.get('adr_predictions', [])
        
        # Validate and normalize each ADR
        validated_adrs = []
        for adr in adr_predictions:
            validated_adr = self._validate_adr(adr)
            if validated_adr:
                validated_adrs.append(validated_adr)
        
        # Sort by probability (highest first)
        validated_adrs.sort(key=lambda x: x.get('probability', 0), reverse=True)
        
        processed['adr_predictions'] = validated_adrs
        
        # Calculate overall risk score
        processed['overall_risk_score'] = self._calculate_overall_risk_score(validated_adrs)
        
        # Add recommendations
        processed['recommendations'] = prediction.get('recommendations', [])
        
        # Add patient-specific risk factors
        processed['patient_risk_factors'] = self._identify_patient_risk_factors(
            patient_profile,
            features
        )
        
        return processed
    
    def _validate_adr(self, adr: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Validate and normalize a single ADR prediction.
        
        Args:
            adr: ADR prediction dictionary
            
        Returns:
            Validated ADR or None if invalid
        """
        if not adr or 'reaction' not in adr:
            return None
        
        validated = adr.copy()
        
        # Ensure probability is between 0 and 1
        if 'probability' in validated:
            validated['probability'] = max(0.0, min(1.0, validated['probability']))
        else:
            validated['probability'] = 0.5
        
        # Validate severity
        if 'severity' not in validated or validated['severity'] not in self.severity_levels:
            validated['severity'] = 'Moderate'
        
        # Validate onset time
        if 'onset_time' not in validated or validated['onset_time'] not in self.onset_times:
            validated['onset_time'] = 'Short-term'
        
        # Ensure risk_factors is a list
        if 'risk_factors' not in validated:
            validated['risk_factors'] = []
        elif not isinstance(validated['risk_factors'], list):
            validated['risk_factors'] = [str(validated['risk_factors'])]
        
        # Ensure evidence is a list
        if 'evidence' not in validated:
            validated['evidence'] = []
        elif not isinstance(validated['evidence'], list):
            validated['evidence'] = [str(validated['evidence'])]
        
        return validated
    
    def _calculate_overall_risk_score(self, adr_predictions: List[Dict[str, Any]]) -> float:
        """
        Calculate overall risk score from ADR predictions.
        
        Args:
            adr_predictions: List of ADR predictions
            
        Returns:
            Overall risk score (0-1)
        """
        if not adr_predictions:
            return 0.5
        
        # Weight by severity
        severity_weights = {
            'Mild': 0.2,
            'Moderate': 0.4,
            'Serious': 0.6,
            'Life-threatening': 0.8,
            'Fatal': 1.0
        }
        
        weighted_scores = []
        for adr in adr_predictions:
            prob = adr.get('probability', 0.5)
            severity = adr.get('severity', 'Moderate')
            weight = severity_weights.get(severity, 0.4)
            
            weighted_scores.append(prob * weight)
        
        # Use maximum weighted score
        if weighted_scores:
            return float(max(weighted_scores))
        return 0.5
    
    def _identify_patient_risk_factors(
        self,
        patient_profile: Dict[str, Any],
        features: Dict[str, float]
    ) -> List[str]:
        """
        Identify patient-specific risk factors.
        
        Args:
            patient_profile: Patient profile
            features: Molecular features
            
        Returns:
            List of risk factors
        """
        risk_factors = []
        
        # Age-related risks
        age = patient_profile.get('age', 0)
        if age > 65:
            risk_factors.append('Advanced age (>65) - increased ADR risk')
        elif age < 18:
            risk_factors.append('Pediatric patient - limited safety data')
        
        # Weight-related risks
        weight = patient_profile.get('weight', 0)
        if weight < 50:
            risk_factors.append('Low body weight (<50kg) - dosing concerns')
        elif weight > 100:
            risk_factors.append('High body weight (>100kg) - dosing adjustments needed')
        
        # Polypharmacy risk
        medications = patient_profile.get('medications', [])
        if len(medications) >= 5:
            risk_factors.append(f'Polypharmacy ({len(medications)} medications) - increased interaction risk')
        
        # Comorbidity risk
        conditions = patient_profile.get('conditions', [])
        if len(conditions) >= 3:
            risk_factors.append(f'Multiple comorbidities ({len(conditions)}) - complex medical profile')
        
        # Drug-specific risks from molecular features
        logp = features.get('logp', 0)
        if logp > 5:
            risk_factors.append('Highly lipophilic drug - potential for accumulation')
        
        return risk_factors
    
    def evaluate(
        self,
        predictions: List[Dict[str, Any]],
        ground_truth: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """
        Evaluate ADR predictions.
        
        Args:
            predictions: List of model predictions
            ground_truth: List of ground truth labels
            
        Returns:
            Dictionary of evaluation metrics
        """
        logger.info(f"Evaluating {len(predictions)} ADR predictions")
        
        if len(predictions) != len(ground_truth):
            logger.error("Predictions and ground truth must have same length")
            return {}
        
        # Calculate metrics
        pred_scores = []
        true_scores = []
        
        for pred, truth in zip(predictions, ground_truth):
            pred_scores.append(pred.get('overall_risk_score', 0.5))
            true_scores.append(truth.get('overall_risk_score', 0.5))
        
        pred_scores = np.array(pred_scores)
        true_scores = np.array(true_scores)
        
        # Calculate regression metrics
        mae = np.mean(np.abs(pred_scores - true_scores))
        rmse = np.sqrt(np.mean((pred_scores - true_scores) ** 2))
        
        # R² score
        ss_res = np.sum((true_scores - pred_scores) ** 2)
        ss_tot = np.sum((true_scores - np.mean(true_scores)) ** 2)
        r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
        
        return {
            'mae': float(mae),
            'rmse': float(rmse),
            'r2': float(r2),
            'n_samples': len(predictions)
        }


# Example usage
if __name__ == "__main__":
    print("\n" + "="*80)
    print("ADR Prediction Model - Example Usage")
    print("="*80)
    
    # Initialize predictor
    predictor = ADRPredictor()
    
    # Example patient profile
    patient_profile = {
        'age': 65,
        'gender': 'Male',
        'weight': 80,
        'conditions': ['Hypertension', 'Type 2 Diabetes'],
        'medications': ['Metformin', 'Lisinopril']
    }
    
    # Example: Predict ADRs for Aspirin
    print("\nPredicting ADRs for Aspirin...")
    print("-" * 80)
    
    result = predictor.predict(
        drug_name="Aspirin",
        smiles="CC(=O)OC1=CC=CC=C1C(=O)O",
        patient_profile=patient_profile,
        use_rag=False  # Disable RAG for this example
    )
    
    print(f"\nDrug: {result.get('drug_name')}")
    print(f"Overall Risk Score: {result.get('overall_risk_score', 0):.2f}")
    
    print("\nTop ADR Predictions:")
    for i, adr in enumerate(result.get('adr_predictions', [])[:5], 1):
        print(f"\n  {i}. {adr.get('reaction', 'Unknown')}")
        print(f"     Probability: {adr.get('probability', 0):.2f}")
        print(f"     Severity: {adr.get('severity', 'N/A')}")
        print(f"     Onset: {adr.get('onset_time', 'N/A')}")
    
    print("\nPatient Risk Factors:")
    for factor in result.get('patient_risk_factors', []):
        print(f"  - {factor}")
    
    print("\nRecommendations:")
    for rec in result.get('recommendations', []):
        print(f"  - {rec}")
    
    print("\n" + "="*80)
    print("ADR Predictor ready!")
    print("="*80)

# Made with Bob
