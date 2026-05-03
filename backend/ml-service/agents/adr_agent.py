import numpy as np
import sys
import os
from typing import Dict, Any, List
from .base_agent import BaseAgent
from schemas.analysis import ADRPrediction, ADRResult, RiskLevel

# Add src directory to path for production models
src_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), 'src')
sys.path.insert(0, src_path)

try:
    from models.adr import ADRPredictor as ProductionADRPredictor
    PRODUCTION_MODEL_AVAILABLE = True
except ImportError:
    PRODUCTION_MODEL_AVAILABLE = False
    print("Warning: Production ADR model not available, using fallback")


class ADRAgent(BaseAgent):
    """
    Agent for predicting Adverse Drug Reactions (ADRs).
    
    This agent analyzes compound properties and patient context to predict
    the likelihood and severity of various adverse drug reactions across
    different body systems.
    """
    
    def __init__(self, model_path: str, config: Dict[str, Any], watson_client=None, rag_retriever=None, feature_extractor=None):
        """
        Initialize the ADR prediction agent.
        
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
        
        # ADR categories and common reactions
        self.adr_categories = {
            "gastrointestinal": [
                "nausea", "vomiting", "diarrhea", "constipation",
                "abdominal pain", "dyspepsia"
            ],
            "cardiovascular": [
                "hypertension", "hypotension", "arrhythmia",
                "chest pain", "palpitations"
            ],
            "neurological": [
                "headache", "dizziness", "drowsiness", "insomnia",
                "tremor", "seizures"
            ],
            "dermatological": [
                "rash", "pruritus", "urticaria", "photosensitivity",
                "Stevens-Johnson syndrome"
            ],
            "hematological": [
                "anemia", "thrombocytopenia", "leukopenia",
                "bleeding", "coagulation disorders"
            ],
            "hepatic": [
                "elevated liver enzymes", "hepatitis", "jaundice",
                "hepatotoxicity"
            ],
            "renal": [
                "acute kidney injury", "proteinuria", "hematuria",
                "electrolyte imbalance"
            ],
            "respiratory": [
                "dyspnea", "cough", "bronchospasm",
                "pulmonary fibrosis"
            ]
        }
        
    def load_model(self) -> None:
        """
        Load the ADR prediction model.
        
        Attempts to use production model first, then falls back to mock model.
        """
        try:
            self.logger.info(f"Loading ADR model from {self.model_path}")
            
            # Try to load production model first
            if self.use_production_model and PRODUCTION_MODEL_AVAILABLE:
                try:
                    self.production_model = ProductionADRPredictor(
                        feature_extractor=self.feature_extractor,
                        rag_retriever=self.rag_retriever,
                        watsonx_client=self.watson_client
                    )
                    self.model = self.production_model
                    self.logger.info("✓ Using Production ADR Model with IBM watsonx.ai (Granite 13B)")
                    self.is_loaded = True
                    return
                except Exception as e:
                    self.logger.warning(f"Failed to load production model: {str(e)}")
                    self.use_production_model = False
            
            # Fallback to mock model
            self.model = "mock_adr_model"
            self.is_loaded = True
            self.logger.info("Using mock ADR model (production model not available)")
            
        except Exception as e:
            self.logger.error(f"Failed to load ADR model: {str(e)}")
            raise RuntimeError(f"Model loading failed: {str(e)}")
    
    def preprocess(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Preprocess compound and patient data for ADR prediction.
        
        Args:
            input_data: Dictionary containing compound_data and optional patient_context
            
        Returns:
            Processed feature dictionary
        """
        compound_data = input_data.get("compound_data", {})
        patient_context = input_data.get("patient_context")
        biomarker_data = input_data.get("biomarker_data", {})
        
        # Handle None patient_context
        if patient_context is None:
            patient_context = {}
        
        # Extract relevant features
        processed = {
            "compound_name": compound_data.get("name", "Unknown"),
            "smiles": compound_data.get("smiles", ""),
            "patient_age": patient_context.get("age", 50),
            "patient_gender": patient_context.get("gender", "unknown"),
            "existing_conditions": patient_context.get("existing_conditions", []),
            "current_medications": patient_context.get("current_medications", []),
            "biomarkers": biomarker_data
        }
        
        self.logger.debug(f"Preprocessed ADR input for {processed['compound_name']}")
        
        return processed
    
    def predict(self, processed_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Predict ADR probabilities across different categories.
        
        Args:
            processed_data: Preprocessed feature dictionary
            
        Returns:
            List of ADR predictions with probabilities
        """
        if not self.is_loaded:
            raise RuntimeError("Model not loaded. Call load_model() first.")
        
        # If using production model, call it directly
        if self.use_production_model and self.production_model:
            try:
                drug_name = processed_data.get('compound_name', 'Unknown')
                smiles = processed_data.get('smiles', '')
                patient_profile = {
                    'age': processed_data.get('patient_age', 50),
                    'gender': processed_data.get('patient_gender', 'unknown'),
                    'weight': 70.0,  # Default
                    'existing_conditions': processed_data.get('existing_conditions', []),
                    'current_medications': processed_data.get('current_medications', []),
                    'allergies': []
                }
                
                # Call production model
                result = self.production_model.predict(
                    drug_name=drug_name,
                    smiles=smiles,
                    patient_profile=patient_profile,
                    use_rag=True if self.rag_retriever else False
                )
                
                self.logger.info(f"Production model prediction completed for {drug_name}")
                
                # Convert production model output to expected format
                # Production model returns 'adr_predictions' key
                adr_list = result.get('adr_predictions', result.get('predicted_adrs', []))
                
                predictions = []
                for adr in adr_list:
                    # Map severity to RiskLevel
                    severity_map = {
                        'mild': RiskLevel.LOW,
                        'moderate': RiskLevel.MODERATE,
                        'severe': RiskLevel.HIGH,
                        'life_threatening': RiskLevel.CRITICAL
                    }
                    
                    predictions.append({
                        "category": adr['system'],
                        "reaction": adr['reaction'],
                        "probability": adr['probability'],
                        "severity": severity_map.get(adr['severity'], RiskLevel.MODERATE),
                        "confidence": result.get('confidence', 0.85),
                        "metadata": {
                            'rag_context_used': result.get('rag_context_used', False),
                            'model_version': 'production_v1'
                        }
                    })
                
                # Sort by probability
                predictions.sort(key=lambda x: x["probability"], reverse=True)
                
                return predictions
                
            except Exception as e:
                self.logger.error(f"Production model prediction failed: {str(e)}")
                self.logger.info("Falling back to mock predictions")
                self.use_production_model = False
        
        # Fallback: mock predictions
        predictions = []
        
        # Consider patient risk factors
        age = processed_data.get("patient_age", 50)
        existing_conditions = processed_data.get("existing_conditions", [])
        
        # Age-based risk adjustment
        age_factor = 1.0 + (abs(age - 50) / 100)
        
        # Condition-based risk adjustment
        condition_factor = 1.0 + (len(existing_conditions) * 0.1)
        
        # Generate predictions for each category
        for category, reactions in self.adr_categories.items():
            num_reactions = np.random.randint(2, min(5, len(reactions) + 1))
            selected_reactions = np.random.choice(reactions, num_reactions, replace=False)
            
            for reaction in selected_reactions:
                base_prob = np.random.beta(2, 5)
                adjusted_prob = min(0.95, base_prob * age_factor * condition_factor)
                
                if adjusted_prob < 0.2:
                    severity = RiskLevel.LOW
                elif adjusted_prob < 0.4:
                    severity = RiskLevel.MODERATE
                elif adjusted_prob < 0.6:
                    severity = RiskLevel.HIGH
                else:
                    severity = RiskLevel.CRITICAL
                
                predictions.append({
                    "category": category,
                    "reaction": reaction,
                    "probability": float(adjusted_prob),
                    "severity": severity,
                    "confidence": 0.65,
                    "metadata": {
                        'rag_context_used': False,
                        'model_version': 'mock_fallback'
                    }
                })
        
        predictions.sort(key=lambda x: x["probability"], reverse=True)
        
        self.logger.debug(f"Generated {len(predictions)} mock ADR predictions")
        
        return predictions
    
    def postprocess(self, predictions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Convert raw ADR predictions to structured results.
        
        Args:
            predictions: List of raw ADR predictions
            
        Returns:
            Structured ADR results
        """
        # Convert to ADRPrediction objects
        adr_predictions = []
        for pred in predictions:
            adr_predictions.append(ADRPrediction(
                category=pred["category"],
                reaction=pred["reaction"],
                probability=round(pred["probability"], 3),
                severity=pred["severity"],
                confidence=pred["confidence"]
            ))
        
        # Identify top risks (probability > 0.5)
        top_risks = [
            f"{pred.reaction} ({pred.category})"
            for pred in adr_predictions
            if pred.probability > 0.5
        ]
        
        # Calculate overall risk level
        if not adr_predictions:
            overall_risk = RiskLevel.LOW
        else:
            max_prob = max(pred.probability for pred in adr_predictions)
            high_risk_count = sum(1 for pred in adr_predictions if pred.probability > 0.5)
            
            if max_prob > 0.7 or high_risk_count > 3:
                overall_risk = RiskLevel.HIGH
            elif max_prob > 0.5 or high_risk_count > 1:
                overall_risk = RiskLevel.MODERATE
            else:
                overall_risk = RiskLevel.LOW
        
        # Create structured result
        adr_result = ADRResult(
            predictions=adr_predictions[:20],  # Limit to top 20
            top_risks=top_risks[:10],  # Top 10 risks
            overall_risk=overall_risk
        )
        
        return adr_result.model_dump()
    
    def get_category_summary(self, predictions: List[ADRPrediction]) -> Dict[str, Dict[str, Any]]:
        """
        Get summary statistics for each ADR category.
        
        Args:
            predictions: List of ADR predictions
            
        Returns:
            Dictionary with category-level statistics
        """
        summary = {}
        
        for category in self.adr_categories.keys():
            category_preds = [p for p in predictions if p.category == category]
            
            if category_preds:
                summary[category] = {
                    "count": len(category_preds),
                    "max_probability": max(p.probability for p in category_preds),
                    "avg_probability": np.mean([p.probability for p in category_preds]),
                    "high_risk_count": sum(1 for p in category_preds if p.severity in [RiskLevel.HIGH, RiskLevel.CRITICAL])
                }
            else:
                summary[category] = {
                    "count": 0,
                    "max_probability": 0.0,
                    "avg_probability": 0.0,
                    "high_risk_count": 0
                }
        
        return summary

# Made with Bob
