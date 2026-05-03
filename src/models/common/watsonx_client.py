"""
IBM watsonx.ai Client for Model Predictions
Handles communication with IBM watsonx.ai foundation models.
"""

import os
import json
import logging
from typing import Dict, List, Optional, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WatsonXClient:
    """
    Client for IBM watsonx.ai foundation models.
    
    Supports:
    - Text generation (LLM predictions)
    - Embeddings generation
    - Fine-tuned model inference
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        project_id: Optional[str] = None,
        url: Optional[str] = None,
        model_id: str = "meta-llama/llama-3-3-70b-instruct"
    ):
        """
        Initialize watsonx.ai client.
        
        Args:
            api_key: IBM Cloud API key
            project_id: watsonx.ai project ID
            url: watsonx.ai service URL
            model_id: Foundation model ID to use
        """
        self.api_key = api_key or os.getenv('IBM_CLOUD_API_KEY')
        self.project_id = project_id or os.getenv('IBM_WATSONX_PROJECT_ID')
        self.url = url or os.getenv('WATSONX_URL', 'https://us-south.ml.cloud.ibm.com')
        self.model_id = model_id
        
        # Initialize client
        self.client = None
        self.model = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the watsonx.ai client."""
        try:
            from ibm_watson_machine_learning.foundation_models import Model
            from ibm_watson_machine_learning.metanames import GenTextParamsMetaNames as GenParams
            
            if not self.api_key or not self.project_id:
                logger.warning("watsonx.ai credentials not found. Using fallback mode.")
                return
            
            # Set up credentials
            credentials = {
                "apikey": self.api_key,
                "url": self.url
            }
            
            # Initialize model
            self.model = Model(
                model_id=self.model_id,
                credentials=credentials,
                project_id=self.project_id
            )
            
            logger.info(f"watsonx.ai client initialized with model: {self.model_id}")
            
        except ImportError:
            logger.warning("ibm-watson-machine-learning not installed. Using fallback mode.")
        except Exception as e:
            logger.error(f"Error initializing watsonx.ai client: {e}")
    
    def generate_text(
        self,
        prompt: str,
        max_tokens: int = 500,
        temperature: float = 0.7,
        top_p: float = 1.0,
        top_k: int = 50,
        repetition_penalty: float = 1.0
    ) -> str:
        """
        Generate text using watsonx.ai foundation model.
        
        Args:
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0-1)
            top_p: Nucleus sampling parameter
            top_k: Top-k sampling parameter
            repetition_penalty: Penalty for repetition
            
        Returns:
            Generated text
        """
        if self.model is None:
            logger.warning("watsonx.ai model not available. Returning placeholder.")
            return "Model not available. Please configure watsonx.ai credentials."
        
        try:
            # Set generation parameters
            params = {
                "max_new_tokens": max_tokens,
                "temperature": temperature,
                "top_p": top_p,
                "top_k": top_k,
                "repetition_penalty": repetition_penalty
            }
            
            # Generate text
            response = self.model.generate_text(prompt=prompt, params=params)
            
            return response
            
        except Exception as e:
            logger.error(f"Error generating text: {e}")
            return f"Error: {str(e)}"
    
    def generate_structured_prediction(
        self,
        prompt: str,
        output_format: str = "json",
        max_tokens: int = 1000
    ) -> Dict[str, Any]:
        """
        Generate structured prediction (JSON output).
        
        Args:
            prompt: Input prompt with instructions for JSON output
            output_format: Expected output format
            max_tokens: Maximum tokens to generate
            
        Returns:
            Parsed JSON response
        """
        # Add JSON formatting instruction to prompt
        formatted_prompt = f"""{prompt}

Please provide your response in valid JSON format only, without any additional text or explanation.
"""
        
        # Generate text
        response_text = self.generate_text(
            prompt=formatted_prompt,
            max_tokens=max_tokens,
            temperature=0.3  # Lower temperature for structured output
        )
        
        # Try to parse JSON
        try:
            # Extract JSON from response (handle markdown code blocks)
            if "```json" in response_text:
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                response_text = response_text[json_start:json_end].strip()
            elif "```" in response_text:
                json_start = response_text.find("```") + 3
                json_end = response_text.find("```", json_start)
                response_text = response_text[json_start:json_end].strip()
            
            # Parse JSON
            result = json.loads(response_text)
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing JSON response: {e}")
            logger.error(f"Response text: {response_text}")
            return {"error": "Failed to parse JSON", "raw_response": response_text}
    
    def predict_toxicity(
        self,
        drug_name: str,
        smiles: str,
        molecular_features: Dict[str, float],
        context: str = ""
    ) -> Dict[str, Any]:
        """
        Predict drug toxicity using watsonx.ai.
        
        Args:
            drug_name: Name of the drug
            smiles: SMILES notation
            molecular_features: Extracted molecular features
            context: Additional context from RAG
            
        Returns:
            Toxicity prediction with scores and explanations
        """
        # Build prompt
        prompt = f"""You are an expert pharmaceutical toxicologist. Analyze the following drug for potential toxicity.

Drug Name: {drug_name}
SMILES: {smiles}

Molecular Properties:
- Molecular Weight: {molecular_features.get('molecular_weight', 'N/A')}
- LogP: {molecular_features.get('logp', 'N/A')}
- H-Bond Donors: {molecular_features.get('h_bond_donors', 'N/A')}
- H-Bond Acceptors: {molecular_features.get('h_bond_acceptors', 'N/A')}
- TPSA: {molecular_features.get('tpsa', 'N/A')}
- Lipinski Violations: {molecular_features.get('lipinski_violations', 'N/A')}

{f"Additional Context: {context}" if context else ""}

Predict the toxicity risk for the following organ systems. For each, provide:
1. A risk score (0.0 to 1.0, where 0 is no risk and 1 is high risk)
2. A risk level (Low, Moderate, High, Very High)
3. Confidence score (0.0 to 1.0)
4. Brief evidence/reasoning

Organ systems to evaluate:
- Hepatotoxicity (liver)
- Cardiotoxicity (heart)
- Nephrotoxicity (kidney)
- Neurotoxicity (nervous system)
- Hematotoxicity (blood)

Provide your response in the following JSON format:
{{
  "toxicity_predictions": {{
    "hepatotoxicity": {{"score": 0.0-1.0, "risk_level": "Low/Moderate/High/Very High", "confidence": 0.0-1.0, "evidence": ["reason1", "reason2"]}},
    "cardiotoxicity": {{"score": 0.0-1.0, "risk_level": "Low/Moderate/High/Very High", "confidence": 0.0-1.0, "evidence": ["reason1", "reason2"]}},
    "nephrotoxicity": {{"score": 0.0-1.0, "risk_level": "Low/Moderate/High/Very High", "confidence": 0.0-1.0, "evidence": ["reason1", "reason2"]}},
    "neurotoxicity": {{"score": 0.0-1.0, "risk_level": "Low/Moderate/High/Very High", "confidence": 0.0-1.0, "evidence": ["reason1", "reason2"]}},
    "hematotoxicity": {{"score": 0.0-1.0, "risk_level": "Low/Moderate/High/Very High", "confidence": 0.0-1.0, "evidence": ["reason1", "reason2"]}}
  }},
  "overall_risk": "Low/Moderate/High/Very High",
  "recommendations": ["recommendation1", "recommendation2"]
}}
"""
        
        return self.generate_structured_prediction(prompt)
    
    def predict_adr(
        self,
        drug_name: str,
        smiles: str,
        patient_profile: Dict[str, Any],
        context: str = ""
    ) -> Dict[str, Any]:
        """
        Predict adverse drug reactions using watsonx.ai.
        
        Args:
            drug_name: Name of the drug
            smiles: SMILES notation
            patient_profile: Patient demographics and medical history
            context: Additional context from RAG
            
        Returns:
            ADR predictions with probabilities and severity
        """
        prompt = f"""You are an expert clinical pharmacologist. Predict potential adverse drug reactions (ADRs) for the following scenario.

Drug Name: {drug_name}
SMILES: {smiles}

Patient Profile:
- Age: {patient_profile.get('age', 'N/A')}
- Gender: {patient_profile.get('gender', 'N/A')}
- Weight: {patient_profile.get('weight', 'N/A')} kg
- Medical Conditions: {', '.join(patient_profile.get('conditions', ['None']))}
- Current Medications: {', '.join(patient_profile.get('medications', ['None']))}

{f"Historical Data: {context}" if context else ""}

Predict the top 5 most likely adverse drug reactions. For each ADR, provide:
1. Reaction name
2. Probability (0.0 to 1.0)
3. Severity (Mild/Moderate/Serious/Life-threatening/Fatal)
4. Expected onset time (Immediate/Short-term/Medium-term/Long-term)
5. Risk factors
6. Evidence/reasoning

Provide your response in the following JSON format:
{{
  "adr_predictions": [
    {{
      "reaction": "reaction name",
      "probability": 0.0-1.0,
      "severity": "Mild/Moderate/Serious/Life-threatening/Fatal",
      "onset_time": "Immediate/Short-term/Medium-term/Long-term",
      "risk_factors": ["factor1", "factor2"],
      "evidence": ["evidence1", "evidence2"]
    }}
  ],
  "overall_risk_score": 0.0-1.0,
  "recommendations": ["recommendation1", "recommendation2"]
}}
"""
        
        return self.generate_structured_prediction(prompt)
    
    def predict_ddi(
        self,
        drug_a_name: str,
        drug_a_smiles: str,
        drug_b_name: str,
        drug_b_smiles: str,
        context: str = ""
    ) -> Dict[str, Any]:
        """
        Predict drug-drug interactions using watsonx.ai.
        
        Args:
            drug_a_name: Name of first drug
            drug_a_smiles: SMILES of first drug
            drug_b_name: Name of second drug
            drug_b_smiles: SMILES of second drug
            context: Additional context from RAG
            
        Returns:
            DDI prediction with severity and mechanisms
        """
        prompt = f"""You are an expert clinical pharmacologist. Analyze the potential drug-drug interaction between the following two drugs.

Drug A:
- Name: {drug_a_name}
- SMILES: {drug_a_smiles}

Drug B:
- Name: {drug_b_name}
- SMILES: {drug_b_smiles}

{f"Known Interactions: {context}" if context else ""}

Analyze the potential interaction and provide:
1. Whether an interaction is detected (true/false)
2. Severity level (None/Minor/Moderate/Major/Contraindicated)
3. Confidence score (0.0 to 1.0)
4. Interaction mechanisms (Pharmacokinetic/Pharmacodynamic)
5. Clinical effects
6. Evidence/reasoning
7. Recommendations
8. Alternative drugs (if interaction is serious)

Provide your response in the following JSON format:
{{
  "interaction_detected": true/false,
  "severity": "None/Minor/Moderate/Major/Contraindicated",
  "confidence": 0.0-1.0,
  "mechanisms": [
    {{
      "type": "Pharmacokinetic/Pharmacodynamic",
      "description": "mechanism description",
      "impact": "clinical impact"
    }}
  ],
  "clinical_effects": [
    {{
      "effect": "effect description",
      "probability": 0.0-1.0,
      "severity": "Mild/Moderate/Serious",
      "onset": "Immediate/Short-term/Medium-term/Long-term"
    }}
  ],
  "evidence": ["evidence1", "evidence2"],
  "recommendations": ["recommendation1", "recommendation2"],
  "alternative_drugs": [
    {{
      "drug": "alternative drug name",
      "interaction_severity": "severity level",
      "rationale": "why this is better"
    }}
  ]
}}
"""
        
        return self.generate_structured_prediction(prompt)
    
    def batch_predict(
        self,
        predictions: List[Dict[str, Any]],
        prediction_type: str = "toxicity"
    ) -> List[Dict[str, Any]]:
        """
        Batch prediction for multiple inputs.
        
        Args:
            predictions: List of prediction inputs
            prediction_type: Type of prediction (toxicity/adr/ddi)
            
        Returns:
            List of prediction results
        """
        results = []
        
        for i, pred_input in enumerate(predictions):
            logger.info(f"Processing prediction {i+1}/{len(predictions)}")
            
            try:
                if prediction_type == "toxicity":
                    result = self.predict_toxicity(**pred_input)
                elif prediction_type == "adr":
                    result = self.predict_adr(**pred_input)
                elif prediction_type == "ddi":
                    result = self.predict_ddi(**pred_input)
                else:
                    raise ValueError(f"Unknown prediction type: {prediction_type}")
                
                results.append(result)
                
            except Exception as e:
                logger.error(f"Error in prediction {i+1}: {e}")
                results.append({"error": str(e)})
        
        return results


# Example usage
if __name__ == "__main__":
    # Initialize client
    client = WatsonXClient()
    
    print("\n" + "="*80)
    print("IBM watsonx.ai Client Initialized")
    print("="*80)
    
    # Example: Toxicity prediction
    molecular_features = {
        'molecular_weight': 180.16,
        'logp': 1.19,
        'h_bond_donors': 1,
        'h_bond_acceptors': 4,
        'tpsa': 63.6,
        'lipinski_violations': 0
    }
    
    print("\nExample: Toxicity Prediction for Aspirin")
    print("-" * 80)
    
    result = client.predict_toxicity(
        drug_name="Aspirin",
        smiles="CC(=O)OC1=CC=CC=C1C(=O)O",
        molecular_features=molecular_features,
        context="NSAIDs are known to cause gastrointestinal and renal toxicity"
    )
    
    print(json.dumps(result, indent=2))
    
    print("\n" + "="*80)
    print("watsonx.ai client ready for predictions!")
    print("="*80)

# Made with Bob
