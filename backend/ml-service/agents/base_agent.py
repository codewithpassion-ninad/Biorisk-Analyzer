from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import logging
from datetime import datetime


class BaseAgent(ABC):
    """
    Base class for all prediction agents in the BioRisk Analyzer system.
    
    All specialized agents (Toxicity, ADR, DDI, LLM) inherit from this class
    and implement the required abstract methods.
    """
    
    def __init__(self, model_path: str, config: Dict[str, Any]):
        """
        Initialize the base agent.
        
        Args:
            model_path: Path to the trained model file
            config: Configuration dictionary for the agent
        """
        self.model_path = model_path
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        self.model = None
        self.is_loaded = False
        
    @abstractmethod
    def load_model(self) -> None:
        """
        Load the ML model from disk.
        
        This method should:
        1. Load the model from self.model_path
        2. Set self.model to the loaded model
        3. Set self.is_loaded to True
        4. Handle any loading errors appropriately
        """
        pass
    
    @abstractmethod
    def preprocess(self, input_data: Dict[str, Any]) -> Any:
        """
        Preprocess input data before prediction.
        
        Args:
            input_data: Raw input data dictionary
            
        Returns:
            Processed data ready for model inference
            
        Raises:
            ValueError: If input data is invalid or missing required fields
        """
        pass
    
    @abstractmethod
    def predict(self, processed_data: Any) -> Any:
        """
        Make predictions using the loaded model.
        
        Args:
            processed_data: Preprocessed data from preprocess()
            
        Returns:
            Raw model predictions
            
        Raises:
            RuntimeError: If model is not loaded
        """
        pass
    
    @abstractmethod
    def postprocess(self, predictions: Any) -> Dict[str, Any]:
        """
        Postprocess model predictions into structured output.
        
        Args:
            predictions: Raw predictions from predict()
            
        Returns:
            Structured dictionary with processed results
        """
        pass
    
    def analyze(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main analysis pipeline that orchestrates the entire prediction process.
        
        This method:
        1. Ensures model is loaded
        2. Preprocesses input data
        3. Makes predictions
        4. Postprocesses results
        5. Handles errors gracefully
        
        Args:
            input_data: Raw input data dictionary
            
        Returns:
            Dictionary with status and results:
            {
                "status": "success" | "error",
                "results": {...} | None,
                "error": str | None,
                "timestamp": datetime,
                "agent": str
            }
        """
        start_time = datetime.utcnow()
        
        try:
            self.logger.info(f"Starting analysis with {self.__class__.__name__}")
            
            # Ensure model is loaded
            if not self.is_loaded:
                self.logger.info("Loading model...")
                self.load_model()
            
            # Execute pipeline
            self.logger.debug("Preprocessing input data...")
            processed = self.preprocess(input_data)
            
            self.logger.debug("Making predictions...")
            predictions = self.predict(processed)
            
            self.logger.debug("Postprocessing results...")
            results = self.postprocess(predictions)
            
            end_time = datetime.utcnow()
            duration = (end_time - start_time).total_seconds()
            
            self.logger.info(f"Analysis completed successfully in {duration:.2f}s")
            
            return {
                "status": "success",
                "results": results,
                "error": None,
                "timestamp": end_time,
                "agent": self.__class__.__name__,
                "duration_seconds": duration
            }
            
        except ValueError as e:
            self.logger.error(f"Validation error: {str(e)}")
            return {
                "status": "error",
                "results": None,
                "error": f"Validation error: {str(e)}",
                "timestamp": datetime.utcnow(),
                "agent": self.__class__.__name__
            }
            
        except RuntimeError as e:
            self.logger.error(f"Runtime error: {str(e)}")
            return {
                "status": "error",
                "results": None,
                "error": f"Runtime error: {str(e)}",
                "timestamp": datetime.utcnow(),
                "agent": self.__class__.__name__
            }
            
        except Exception as e:
            self.logger.error(f"Unexpected error: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "results": None,
                "error": f"Unexpected error: {str(e)}",
                "timestamp": datetime.utcnow(),
                "agent": self.__class__.__name__
            }
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the loaded model.
        
        Returns:
            Dictionary with model metadata
        """
        return {
            "agent_name": self.__class__.__name__,
            "model_path": self.model_path,
            "is_loaded": self.is_loaded,
            "config": self.config
        }
    
    def validate_input(self, input_data: Dict[str, Any], required_fields: list) -> None:
        """
        Validate that input data contains all required fields.
        
        Args:
            input_data: Input data dictionary
            required_fields: List of required field names
            
        Raises:
            ValueError: If any required field is missing
        """
        missing_fields = [field for field in required_fields if field not in input_data]
        if missing_fields:
            raise ValueError(f"Missing required fields: {', '.join(missing_fields)}")

# Made with Bob
