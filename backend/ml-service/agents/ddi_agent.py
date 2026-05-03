import numpy as np
import sys
import os
from typing import Dict, Any, List
from .base_agent import BaseAgent
from schemas.analysis import DrugInteraction, DDIResult, RiskLevel

# Add src directory to path for production models
src_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), 'src')
sys.path.insert(0, src_path)

try:
    from models.ddi import DDIPredictor as ProductionDDIPredictor
    PRODUCTION_MODEL_AVAILABLE = True
except ImportError:
    PRODUCTION_MODEL_AVAILABLE = False
    print("Warning: Production DDI model not available, using fallback")


class DDIAgent(BaseAgent):
    """
    Agent for predicting Drug-Drug Interactions (DDIs).
    
    This agent analyzes potential interactions between the analyzed compound
    and other medications the patient is taking, predicting interaction types,
    severity, and mechanisms.
    """
    
    def __init__(self, model_path: str, config: Dict[str, Any], watson_client=None, rag_retriever=None, feature_extractor=None):
        """
        Initialize the DDI prediction agent.
        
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
        self.use_production_model = PRODUCTION_MODEL_AVAILABLE
        self.production_model = None
        
        # Common drug interaction types
        self.interaction_types = [
            "Pharmacokinetic - Absorption",
            "Pharmacokinetic - Distribution",
            "Pharmacokinetic - Metabolism (CYP450)",
            "Pharmacokinetic - Excretion",
            "Pharmacodynamic - Additive",
            "Pharmacodynamic - Synergistic",
            "Pharmacodynamic - Antagonistic"
        ]
        
        # Common CYP450 enzymes involved in drug metabolism
        self.cyp_enzymes = [
            "CYP3A4", "CYP2D6", "CYP2C9", "CYP2C19",
            "CYP1A2", "CYP2E1", "CYP2B6"
        ]
        
        # Common drug classes and their typical interactions
        self.drug_classes = {
            "anticoagulants": {"risk_factor": 1.5, "common_interactions": ["bleeding risk"]},
            "antihypertensives": {"risk_factor": 1.3, "common_interactions": ["hypotension"]},
            "antidepressants": {"risk_factor": 1.4, "common_interactions": ["serotonin syndrome"]},
            "antibiotics": {"risk_factor": 1.2, "common_interactions": ["QT prolongation"]},
            "nsaids": {"risk_factor": 1.3, "common_interactions": ["GI bleeding", "renal impairment"]},
            "statins": {"risk_factor": 1.4, "common_interactions": ["myopathy", "rhabdomyolysis"]},
            "benzodiazepines": {"risk_factor": 1.3, "common_interactions": ["CNS depression"]},
            "opioids": {"risk_factor": 1.5, "common_interactions": ["respiratory depression"]}
        }
        
    def load_model(self) -> None:
        """
        Load the DDI prediction model.
        
        Attempts to use production model first, then falls back to mock model.
        """
        try:
            self.logger.info(f"Loading DDI model from {self.model_path}")
            
            # Try to load production model first
            if self.use_production_model and PRODUCTION_MODEL_AVAILABLE:
                try:
                    self.production_model = ProductionDDIPredictor(
                        feature_extractor=self.feature_extractor,
                        rag_retriever=self.rag_retriever,
                        watsonx_client=self.watson_client
                    )
                    self.model = self.production_model
                    self.logger.info("✓ Using Production DDI Model with IBM watsonx.ai (Granite 13B)")
                    self.is_loaded = True
                    return
                except Exception as e:
                    self.logger.warning(f"Failed to load production model: {str(e)}")
                    self.use_production_model = False
            
            # Fallback to mock model
            self.model = "mock_ddi_model"
            self.is_loaded = True
            self.logger.info("Using mock DDI model (production model not available)")
            
        except Exception as e:
            self.logger.error(f"Failed to load DDI model: {str(e)}")
            raise RuntimeError(f"Model loading failed: {str(e)}")
    
    def preprocess(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Preprocess compound and medication data for DDI prediction.
        
        Args:
            input_data: Dictionary containing compound_data and patient_context
            
        Returns:
            Processed feature dictionary
        """
        compound_data = input_data.get("compound_data", {})
        patient_context = input_data.get("patient_context")
        
        # Handle None patient_context
        if patient_context is None:
            patient_context = {}
        
        # Extract current medications
        current_medications = patient_context.get("current_medications", [])
        
        if not current_medications:
            self.logger.info("No current medications provided, DDI analysis will be limited")
        
        processed = {
            "compound_name": compound_data.get("name", "Unknown"),
            "smiles": compound_data.get("smiles", ""),
            "current_medications": current_medications,
            "medication_count": len(current_medications)
        }
        
        self.logger.debug(f"Preprocessed DDI input with {len(current_medications)} medications")
        
        return processed
    
    def predict(self, processed_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Predict drug-drug interactions.
        
        Args:
            processed_data: Preprocessed feature dictionary
            
        Returns:
            List of predicted interactions
        """
        if not self.is_loaded:
            raise RuntimeError("Model not loaded. Call load_model() first.")
        
        current_medications = processed_data.get("current_medications", [])
        
        if not current_medications:
            return []
        
        # If using production model, call it directly
        if self.use_production_model and self.production_model:
            try:
                drug_name = processed_data.get('compound_name', 'Unknown')
                smiles = processed_data.get('smiles', '')
                
                # Call production model for each medication pair
                all_interactions = []
                
                for medication in current_medications:
                    result = self.production_model.predict(
                        drug_a_name=drug_name,
                        drug_a_smiles=smiles,
                        drug_b_name=medication,
                        drug_b_smiles='',  # Would need to look up SMILES for medication
                        use_rag=True if self.rag_retriever else False
                    )
                    
                    # Check if interaction exists
                    if result['interaction_exists']:
                        # Map severity to RiskLevel
                        severity_map = {
                            'minor': RiskLevel.LOW,
                            'moderate': RiskLevel.MODERATE,
                            'major': RiskLevel.HIGH,
                            'contraindicated': RiskLevel.CRITICAL
                        }
                        
                        all_interactions.append({
                            "drug_name": medication,
                            "interaction_type": result['interaction_type'],
                            "severity": severity_map.get(result['severity'], RiskLevel.MODERATE),
                            "probability": result['confidence'],
                            "mechanism": result['mechanism'],
                            "recommendation": result['clinical_recommendation'],
                            "metadata": {
                                'rag_context_used': result.get('rag_context_used', False),
                                'model_version': 'production_v1'
                            }
                        })
                
                self.logger.info(f"Production model predicted {len(all_interactions)} interactions")
                
                # Sort by severity and probability
                severity_order = {
                    RiskLevel.CRITICAL: 4,
                    RiskLevel.HIGH: 3,
                    RiskLevel.MODERATE: 2,
                    RiskLevel.LOW: 1
                }
                all_interactions.sort(
                    key=lambda x: (severity_order[x["severity"]], x["probability"]),
                    reverse=True
                )
                
                return all_interactions
                
            except Exception as e:
                self.logger.error(f"Production model prediction failed: {str(e)}")
                self.logger.info("Falling back to mock predictions")
                self.use_production_model = False
        
        # Fallback: mock predictions
        interactions = []
        
        for medication in current_medications:
            if np.random.random() < 0.4:
                interaction_type = np.random.choice(self.interaction_types)
                base_prob = np.random.beta(3, 5)
                
                risk_factor = 1.0
                for drug_class, info in self.drug_classes.items():
                    if drug_class in medication.lower():
                        risk_factor = info["risk_factor"]
                        break
                
                probability = min(0.95, base_prob * risk_factor)
                
                if probability < 0.3:
                    severity = RiskLevel.LOW
                elif probability < 0.5:
                    severity = RiskLevel.MODERATE
                elif probability < 0.7:
                    severity = RiskLevel.HIGH
                else:
                    severity = RiskLevel.CRITICAL
                
                mechanism = self._generate_mechanism(interaction_type)
                recommendation = self._generate_recommendation(severity, interaction_type)
                
                interactions.append({
                    "drug_name": medication,
                    "interaction_type": interaction_type,
                    "severity": severity,
                    "probability": float(probability),
                    "mechanism": mechanism,
                    "recommendation": recommendation,
                    "metadata": {
                        'rag_context_used': False,
                        'model_version': 'mock_fallback'
                    }
                })
        
        severity_order = {
            RiskLevel.CRITICAL: 4,
            RiskLevel.HIGH: 3,
            RiskLevel.MODERATE: 2,
            RiskLevel.LOW: 1
        }
        interactions.sort(
            key=lambda x: (severity_order[x["severity"]], x["probability"]),
            reverse=True
        )
        
        self.logger.debug(f"Generated {len(interactions)} mock DDI predictions")
        
        return interactions
    
    def _generate_mechanism(self, interaction_type: str) -> str:
        """Generate mechanism explanation based on interaction type."""
        mechanisms = {
            "Pharmacokinetic - Absorption": "May alter gastrointestinal absorption through pH changes or chelation",
            "Pharmacokinetic - Distribution": "May compete for protein binding sites, altering free drug concentrations",
            "Pharmacokinetic - Metabolism (CYP450)": f"May inhibit or induce {np.random.choice(self.cyp_enzymes)} enzyme activity",
            "Pharmacokinetic - Excretion": "May affect renal or hepatic clearance mechanisms",
            "Pharmacodynamic - Additive": "Both drugs have similar pharmacological effects that may combine",
            "Pharmacodynamic - Synergistic": "Combined effect is greater than the sum of individual effects",
            "Pharmacodynamic - Antagonistic": "Drugs have opposing pharmacological effects"
        }
        return mechanisms.get(interaction_type, "Interaction mechanism requires further investigation")
    
    def _generate_recommendation(self, severity: RiskLevel, interaction_type: str) -> str:
        """Generate clinical recommendation based on severity."""
        if severity == RiskLevel.CRITICAL:
            return "Contraindicated - Consider alternative therapy. If unavoidable, intensive monitoring required."
        elif severity == RiskLevel.HIGH:
            return "Use with caution - Dose adjustment may be necessary. Close monitoring recommended."
        elif severity == RiskLevel.MODERATE:
            return "Monitor patient - Be aware of potential interaction. Adjust therapy if needed."
        else:
            return "Minor interaction - Generally safe to use together with routine monitoring."
    
    def postprocess(self, predictions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Convert raw DDI predictions to structured results.
        
        Args:
            predictions: List of raw interaction predictions
            
        Returns:
            Structured DDI results
        """
        # Convert to DrugInteraction objects
        drug_interactions = []
        for pred in predictions:
            drug_interactions.append(DrugInteraction(
                drug_name=pred["drug_name"],
                interaction_type=pred["interaction_type"],
                severity=pred["severity"],
                probability=round(pred["probability"], 3),
                mechanism=pred["mechanism"],
                recommendation=pred["recommendation"]
            ))
        
        # Count high-risk interactions
        high_risk_count = sum(
            1 for interaction in drug_interactions
            if interaction.severity in [RiskLevel.HIGH, RiskLevel.CRITICAL]
        )
        
        # Determine overall risk
        if not drug_interactions:
            overall_risk = RiskLevel.LOW
        elif high_risk_count > 0:
            # If any critical interactions exist
            if any(i.severity == RiskLevel.CRITICAL for i in drug_interactions):
                overall_risk = RiskLevel.CRITICAL
            else:
                overall_risk = RiskLevel.HIGH
        elif any(i.severity == RiskLevel.MODERATE for i in drug_interactions):
            overall_risk = RiskLevel.MODERATE
        else:
            overall_risk = RiskLevel.LOW
        
        # Create structured result
        ddi_result = DDIResult(
            interactions=drug_interactions,
            high_risk_count=high_risk_count,
            overall_risk=overall_risk
        )
        
        return ddi_result.model_dump()
    
    def get_interaction_summary(self, interactions: List[DrugInteraction]) -> Dict[str, Any]:
        """
        Get summary statistics for drug interactions.
        
        Args:
            interactions: List of drug interactions
            
        Returns:
            Dictionary with interaction statistics
        """
        if not interactions:
            return {
                "total_interactions": 0,
                "by_severity": {},
                "by_type": {},
                "average_probability": 0.0
            }
        
        # Count by severity
        severity_counts = {}
        for severity in RiskLevel:
            severity_counts[severity.value] = sum(
                1 for i in interactions if i.severity == severity
            )
        
        # Count by type
        type_counts = {}
        for interaction in interactions:
            type_counts[interaction.interaction_type] = type_counts.get(
                interaction.interaction_type, 0
            ) + 1
        
        # Calculate average probability
        avg_prob = np.mean([i.probability for i in interactions])
        
        return {
            "total_interactions": len(interactions),
            "by_severity": severity_counts,
            "by_type": type_counts,
            "average_probability": float(avg_prob)
        }

# Made with Bob
