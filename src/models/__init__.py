"""
Clinical Safety Platform - Prediction Models
Unified interface for all prediction models.
"""

from .toxicity import ToxicityPredictor
from .adr import ADRPredictor
from .ddi import DDIPredictor
from .common import MolecularFeatureExtractor, WatsonXClient, BasePredictionModel

__all__ = [
    'ToxicityPredictor',
    'ADRPredictor',
    'DDIPredictor',
    'MolecularFeatureExtractor',
    'WatsonXClient',
    'BasePredictionModel',
    'ClinicalSafetyPlatform'
]


class ClinicalSafetyPlatform:
    """
    Unified Clinical Safety Platform.
    
    Provides a single interface for all three prediction models:
    - Toxicity Prediction
    - ADR Prediction
    - DDI Prediction
    """
    
    def __init__(
        self,
        feature_extractor=None,
        rag_retriever=None,
        watsonx_client=None
    ):
        """
        Initialize Clinical Safety Platform.
        
        Args:
            feature_extractor: Molecular feature extractor
            rag_retriever: RAG system for context retrieval
            watsonx_client: watsonx.ai client
        """
        # Initialize shared components
        self.feature_extractor = feature_extractor or MolecularFeatureExtractor()
        self.watsonx_client = watsonx_client or WatsonXClient()
        self.rag_retriever = rag_retriever
        
        # Initialize all three models
        self.toxicity_predictor = ToxicityPredictor(
            feature_extractor=self.feature_extractor,
            rag_retriever=self.rag_retriever,
            watsonx_client=self.watsonx_client
        )
        
        self.adr_predictor = ADRPredictor(
            feature_extractor=self.feature_extractor,
            rag_retriever=self.rag_retriever,
            watsonx_client=self.watsonx_client
        )
        
        self.ddi_predictor = DDIPredictor(
            feature_extractor=self.feature_extractor,
            rag_retriever=self.rag_retriever,
            watsonx_client=self.watsonx_client
        )
    
    def predict_toxicity(self, drug_name: str, smiles: str, **kwargs):
        """Predict drug toxicity."""
        return self.toxicity_predictor.predict(drug_name, smiles, **kwargs)
    
    def predict_adr(self, drug_name: str, smiles: str, patient_profile=None, **kwargs):
        """Predict adverse drug reactions."""
        return self.adr_predictor.predict(drug_name, smiles, patient_profile, **kwargs)
    
    def predict_ddi(self, drug_a_name: str, drug_a_smiles: str, 
                    drug_b_name: str, drug_b_smiles: str, **kwargs):
        """Predict drug-drug interactions."""
        return self.ddi_predictor.predict(
            drug_a_name, drug_a_smiles,
            drug_b_name, drug_b_smiles,
            **kwargs
        )
    
    def comprehensive_safety_assessment(
        self,
        drug_name: str,
        smiles: str,
        patient_profile=None,
        concurrent_medications=None
    ):
        """
        Perform comprehensive safety assessment.
        
        Args:
            drug_name: Name of the drug
            smiles: SMILES notation
            patient_profile: Patient demographics and medical history
            concurrent_medications: List of concurrent medications
            
        Returns:
            Complete safety assessment with all predictions
        """
        results = {
            'drug_name': drug_name,
            'smiles': smiles,
            'assessment_type': 'comprehensive'
        }
        
        # 1. Toxicity prediction
        results['toxicity'] = self.predict_toxicity(drug_name, smiles)
        
        # 2. ADR prediction
        results['adr'] = self.predict_adr(drug_name, smiles, patient_profile)
        
        # 3. DDI predictions (if concurrent medications provided)
        if concurrent_medications:
            ddi_results = []
            for med in concurrent_medications:
                ddi = self.predict_ddi(
                    drug_name, smiles,
                    med.get('name', 'Unknown'),
                    med.get('smiles', '')
                )
                ddi_results.append(ddi)
            results['ddi'] = ddi_results
        
        # 4. Overall risk assessment
        results['overall_assessment'] = self._calculate_overall_risk(results)
        
        return results
    
    def _calculate_overall_risk(self, results):
        """Calculate overall risk from all predictions."""
        risk_scores = []
        
        # Toxicity risk
        tox_risk = results.get('toxicity', {}).get('overall_risk', 'Unknown')
        risk_map = {'Low': 0.25, 'Moderate': 0.5, 'High': 0.75, 'Very High': 1.0}
        if tox_risk in risk_map:
            risk_scores.append(risk_map[tox_risk])
        
        # ADR risk
        adr_score = results.get('adr', {}).get('overall_risk_score', 0.5)
        risk_scores.append(adr_score)
        
        # DDI risk
        ddi_results = results.get('ddi', [])
        if ddi_results:
            severity_map = {'None': 0.0, 'Minor': 0.2, 'Moderate': 0.5, 'Major': 0.8, 'Contraindicated': 1.0}
            for ddi in ddi_results:
                severity = ddi.get('severity', 'Moderate')
                if severity in severity_map:
                    risk_scores.append(severity_map[severity])
        
        # Calculate overall
        if risk_scores:
            avg_risk = sum(risk_scores) / len(risk_scores)
            max_risk = max(risk_scores)
            
            # Use weighted average (70% max, 30% average)
            overall_score = 0.7 * max_risk + 0.3 * avg_risk
            
            if overall_score < 0.3:
                risk_level = 'Low'
            elif overall_score < 0.6:
                risk_level = 'Moderate'
            elif overall_score < 0.8:
                risk_level = 'High'
            else:
                risk_level = 'Very High'
            
            return {
                'overall_risk_score': round(overall_score, 2),
                'overall_risk_level': risk_level,
                'recommendation': self._get_recommendation(risk_level)
            }
        
        return {
            'overall_risk_score': 0.5,
            'overall_risk_level': 'Unknown',
            'recommendation': 'Insufficient data for assessment'
        }
    
    def _get_recommendation(self, risk_level):
        """Get recommendation based on risk level."""
        recommendations = {
            'Low': 'Drug appears safe for use. Continue with standard monitoring.',
            'Moderate': 'Use with caution. Enhanced monitoring recommended.',
            'High': 'Significant safety concerns. Consider alternatives or intensive monitoring.',
            'Very High': 'Serious safety concerns. Strongly consider alternative treatments.'
        }
        return recommendations.get(risk_level, 'Consult with healthcare provider.')

# Made with Bob
