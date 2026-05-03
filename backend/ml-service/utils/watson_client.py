"""
IBM Watson AI Integration Client
Provides unified interface to IBM Watson services for drug analysis
"""

import logging
from typing import Dict, Any, Optional, List
from ibm_watson import DiscoveryV2
from ibm_cloud_sdk_core.authenticators import IAMAuthenticator
from ibm_watsonx_ai import APIClient, Credentials
from ibm_watsonx_ai.foundation_models import Model
from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams


logger = logging.getLogger(__name__)


class WatsonMLClient:
    """
    Client for IBM Watson Machine Learning (WatsonX.ai)
    Used for toxicity predictions and drug property analysis
    """
    
    def __init__(self, api_key: str, project_id: str, url: str = "https://us-south.ml.cloud.ibm.com"):
        """Initialize Watson ML client"""
        self.api_key = api_key
        self.project_id = project_id
        self.url = url
        self.client = None
        self.model = None
        
    def connect(self) -> bool:
        """Establish connection to Watson ML"""
        try:
            credentials = Credentials(
                api_key=self.api_key,
                url=self.url
            )
            
            self.client = APIClient(credentials)
            logger.info("Successfully connected to IBM Watson ML")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to Watson ML: {str(e)}")
            return False
    
    def initialize_model(self, model_id: str = "ibm/granite-13b-chat-v2") -> bool:
        """Initialize foundation model for predictions"""
        try:
            parameters = {
                GenParams.DECODING_METHOD: "greedy",
                GenParams.MAX_NEW_TOKENS: 2000,
                GenParams.MIN_NEW_TOKENS: 1,
                GenParams.TEMPERATURE: 0.7,
                GenParams.TOP_K: 50,
                GenParams.TOP_P: 0.9,
                GenParams.REPETITION_PENALTY: 1.1
            }
            
            self.model = Model(
                model_id=model_id,
                params=parameters,
                credentials=Credentials(api_key=self.api_key, url=self.url),
                project_id=self.project_id
            )
            
            logger.info(f"Successfully initialized model: {model_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize model: {str(e)}")
            return False
    
    def predict_toxicity(self, smiles: str, molecular_features: Dict[str, float]) -> Dict[str, Any]:
        """
        Use Watson ML to predict drug toxicity
        
        Args:
            smiles: SMILES notation of compound
            molecular_features: Dictionary of molecular descriptors
            
        Returns:
            Dictionary with toxicity predictions
        """
        try:
            # Create prompt for toxicity prediction
            prompt = f"""You are a pharmaceutical toxicology expert AI. Analyze the following drug compound and predict organ-specific toxicity risks.

Compound SMILES: {smiles}

Molecular Properties:
- Molecular Weight: {molecular_features.get('MolWt', 'N/A')} g/mol
- LogP (Lipophilicity): {molecular_features.get('MolLogP', 'N/A')}
- H-Bond Donors: {molecular_features.get('NumHDonors', 'N/A')}
- H-Bond Acceptors: {molecular_features.get('NumHAcceptors', 'N/A')}
- TPSA: {molecular_features.get('TPSA', 'N/A')} Ų
- Rotatable Bonds: {molecular_features.get('NumRotatableBonds', 'N/A')}
- Aromatic Rings: {molecular_features.get('NumAromaticRings', 'N/A')}

Predict toxicity scores (0.0-1.0) for:
1. Hepatotoxicity (liver toxicity)
2. Cardiotoxicity (heart toxicity)
3. Nephrotoxicity (kidney toxicity)
4. Neurotoxicity (nervous system toxicity)

Provide scores and brief explanations in JSON format:
{{
  "hepatotoxicity": {{"score": 0.0-1.0, "explanation": "..."}},
  "cardiotoxicity": {{"score": 0.0-1.0, "explanation": "..."}},
  "nephrotoxicity": {{"score": 0.0-1.0, "explanation": "..."}},
  "neurotoxicity": {{"score": 0.0-1.0, "explanation": "..."}}
}}"""

            # Generate prediction using Watson
            response = self.model.generate_text(prompt=prompt)
            
            # Parse response (simplified - in production, use robust JSON parsing)
            return self._parse_toxicity_response(response)
            
        except Exception as e:
            logger.error(f"Watson ML toxicity prediction failed: {str(e)}")
            # Fallback to rule-based prediction
            return self._fallback_toxicity_prediction(molecular_features)
    
    def _parse_toxicity_response(self, response: str) -> Dict[str, Any]:
        """Parse Watson ML response into structured format"""
        import json
        import re
        
        try:
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                return data
        except:
            pass
        
        # If parsing fails, return default structure
        return {
            "hepatotoxicity": {"score": 0.5, "explanation": "Unable to parse Watson response"},
            "cardiotoxicity": {"score": 0.5, "explanation": "Unable to parse Watson response"},
            "nephrotoxicity": {"score": 0.5, "explanation": "Unable to parse Watson response"},
            "neurotoxicity": {"score": 0.5, "explanation": "Unable to parse Watson response"}
        }
    
    def _fallback_toxicity_prediction(self, features: Dict[str, float]) -> Dict[str, Any]:
        """Fallback rule-based prediction if Watson fails"""
        import numpy as np
        
        mol_wt = features.get('MolWt', 200)
        logp = features.get('MolLogP', 2.0)
        base_risk = min(0.9, (mol_wt / 500) * 0.5 + abs(logp) * 0.1)
        
        return {
            "hepatotoxicity": {
                "score": min(0.95, base_risk + np.random.uniform(0, 0.2)),
                "explanation": "Prediction based on molecular properties (Watson unavailable)"
            },
            "cardiotoxicity": {
                "score": min(0.95, base_risk * 0.7 + np.random.uniform(0, 0.15)),
                "explanation": "Prediction based on molecular properties (Watson unavailable)"
            },
            "nephrotoxicity": {
                "score": min(0.95, base_risk * 0.8 + np.random.uniform(0, 0.15)),
                "explanation": "Prediction based on molecular properties (Watson unavailable)"
            },
            "neurotoxicity": {
                "score": min(0.95, base_risk * 0.6 + np.random.uniform(0, 0.1)),
                "explanation": "Prediction based on molecular properties (Watson unavailable)"
            }
        }


class WatsonDiscoveryClient:
    """
    Client for IBM Watson Discovery
    Used for drug-drug interaction and adverse event research
    """
    
    def __init__(self, api_key: str, url: str, project_id: str):
        """Initialize Watson Discovery client"""
        self.api_key = api_key
        self.url = url
        self.project_id = project_id
        self.discovery = None
        
    def connect(self) -> bool:
        """Establish connection to Watson Discovery"""
        try:
            authenticator = IAMAuthenticator(self.api_key)
            self.discovery = DiscoveryV2(
                version='2023-03-31',
                authenticator=authenticator
            )
            self.discovery.set_service_url(self.url)
            
            logger.info("Successfully connected to IBM Watson Discovery")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to Watson Discovery: {str(e)}")
            return False
    
    def search_drug_interactions(self, drug_name: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search for drug-drug interactions using Watson Discovery
        
        Args:
            drug_name: Name of the drug to search
            limit: Maximum number of results
            
        Returns:
            List of interaction findings
        """
        try:
            query = f"drug interactions {drug_name}"
            
            response = self.discovery.query(
                project_id=self.project_id,
                natural_language_query=query,
                count=limit
            ).get_result()
            
            results = []
            for result in response.get('results', []):
                results.append({
                    'title': result.get('title', ''),
                    'text': result.get('text', ''),
                    'confidence': result.get('result_metadata', {}).get('confidence', 0.0)
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Watson Discovery search failed: {str(e)}")
            return []
    
    def search_adverse_events(self, drug_name: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search for adverse drug reactions using Watson Discovery
        
        Args:
            drug_name: Name of the drug to search
            limit: Maximum number of results
            
        Returns:
            List of adverse event findings
        """
        try:
            query = f"adverse drug reactions {drug_name} side effects"
            
            response = self.discovery.query(
                project_id=self.project_id,
                natural_language_query=query,
                count=limit
            ).get_result()
            
            results = []
            for result in response.get('results', []):
                results.append({
                    'title': result.get('title', ''),
                    'text': result.get('text', ''),
                    'confidence': result.get('result_metadata', {}).get('confidence', 0.0)
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Watson Discovery search failed: {str(e)}")
            return []


class WatsonClientManager:
    """
    Manager for all Watson AI clients
    Provides unified interface to Watson services
    """
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize Watson client manager"""
        self.config = config
        self.ml_client: Optional[WatsonMLClient] = None
        self.discovery_client: Optional[WatsonDiscoveryClient] = None
        self.is_initialized = False
        
    def initialize(self) -> bool:
        """Initialize all Watson clients"""
        try:
            # Initialize Watson ML
            if self.config.get('ibm_cloud_api_key') and self.config.get('ibm_watsonx_project_id'):
                self.ml_client = WatsonMLClient(
                    api_key=self.config['ibm_cloud_api_key'],
                    project_id=self.config['ibm_watsonx_project_id']
                )
                if self.ml_client.connect():
                    self.ml_client.initialize_model(self.config.get('llm_model_id', 'ibm/granite-13b-chat-v2'))
                    logger.info("Watson ML client initialized successfully")
            
            # Initialize Watson Discovery
            if (self.config.get('watson_discovery_api_key') and 
                self.config.get('watson_discovery_url') and 
                self.config.get('discovery_project_id')):
                self.discovery_client = WatsonDiscoveryClient(
                    api_key=self.config['watson_discovery_api_key'],
                    url=self.config['watson_discovery_url'],
                    project_id=self.config['discovery_project_id']
                )
                if self.discovery_client.connect():
                    logger.info("Watson Discovery client initialized successfully")
            
            self.is_initialized = True
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Watson clients: {str(e)}")
            return False
    
    def get_ml_client(self) -> Optional[WatsonMLClient]:
        """Get Watson ML client"""
        return self.ml_client
    
    def get_discovery_client(self) -> Optional[WatsonDiscoveryClient]:
        """Get Watson Discovery client"""
        return self.discovery_client


# Made with Bob