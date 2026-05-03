from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class RiskLevel(str, Enum):
    """Risk level classification"""
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class AnalysisStatus(str, Enum):
    """Analysis status"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class CompoundData(BaseModel):
    """Compound input data"""
    smiles: str = Field(..., description="SMILES notation of the compound")
    name: str = Field(..., description="Compound name")
    cas_number: Optional[str] = Field(None, description="CAS registry number")
    
    class Config:
        json_schema_extra = {
            "example": {
                "smiles": "CC(C)Cc1ccc(cc1)C(C)C(O)=O",
                "name": "Ibuprofen",
                "cas_number": "15687-27-1"
            }
        }


class BiomarkerData(BaseModel):
    """Biomarker data for analysis"""
    liver_enzymes: Optional[Dict[str, float]] = None
    kidney_function: Optional[Dict[str, float]] = None
    cardiac_markers: Optional[Dict[str, float]] = None
    other_markers: Optional[Dict[str, Any]] = None


class PatientContext(BaseModel):
    """Patient context information"""
    age: Optional[int] = None
    gender: Optional[str] = None
    weight: Optional[float] = None
    existing_conditions: Optional[List[str]] = None
    current_medications: Optional[List[str]] = None


class AnalysisOptions(BaseModel):
    """Analysis configuration options"""
    include_toxicity: bool = True
    include_adr: bool = True
    include_ddi: bool = True
    generate_report: bool = True
    detailed_analysis: bool = False


class AnalysisRequest(BaseModel):
    """Request model for compound analysis"""
    compound_data: CompoundData
    biomarker_data: Optional[BiomarkerData] = None
    patient_context: Optional[PatientContext] = None
    analysis_options: Optional[AnalysisOptions] = AnalysisOptions()
    
    class Config:
        json_schema_extra = {
            "example": {
                "compound_data": {
                    "smiles": "CC(C)Cc1ccc(cc1)C(C)C(O)=O",
                    "name": "Ibuprofen",
                    "cas_number": "15687-27-1"
                },
                "analysis_options": {
                    "include_toxicity": True,
                    "include_adr": True,
                    "include_ddi": True,
                    "generate_report": True
                }
            }
        }


class OrganToxicity(BaseModel):
    """Organ-specific toxicity prediction"""
    score: float = Field(..., ge=0.0, le=1.0, description="Toxicity score (0-1)")
    risk_level: RiskLevel = Field(..., description="Risk classification")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Prediction confidence")
    explanation: Optional[str] = None


class ToxicityResult(BaseModel):
    """Toxicity prediction results"""
    hepatotoxicity: OrganToxicity
    cardiotoxicity: OrganToxicity
    nephrotoxicity: OrganToxicity
    neurotoxicity: OrganToxicity
    overall_risk: RiskLevel
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ADRPrediction(BaseModel):
    """Adverse drug reaction prediction"""
    category: str
    reaction: str
    probability: float = Field(..., ge=0.0, le=1.0)
    severity: RiskLevel
    confidence: float = Field(..., ge=0.0, le=1.0)


class ADRResult(BaseModel):
    """ADR prediction results"""
    predictions: List[ADRPrediction]
    top_risks: List[str]
    overall_risk: RiskLevel
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class DrugInteraction(BaseModel):
    """Drug-drug interaction prediction"""
    drug_name: str
    interaction_type: str
    severity: RiskLevel
    probability: float = Field(..., ge=0.0, le=1.0)
    mechanism: Optional[str] = None
    recommendation: Optional[str] = None


class DDIResult(BaseModel):
    """DDI prediction results"""
    interactions: List[DrugInteraction]
    high_risk_count: int
    overall_risk: RiskLevel
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class AnalysisResult(BaseModel):
    """Complete analysis results"""
    analysis_id: str
    compound_data: CompoundData
    toxicity_result: Optional[ToxicityResult] = None
    adr_result: Optional[ADRResult] = None
    ddi_result: Optional[DDIResult] = None
    llm_report: Optional[str] = None
    overall_risk: RiskLevel
    recommendations: List[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None


class AnalysisResponse(BaseModel):
    """Response model for analysis request"""
    analysis_id: str
    status: AnalysisStatus
    estimated_time: int = Field(..., description="Estimated completion time in seconds")
    message: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "analysis_id": "550e8400-e29b-41d4-a716-446655440000",
                "status": "processing",
                "estimated_time": 25,
                "message": "Analysis started successfully"
            }
        }


class ErrorResponse(BaseModel):
    """Error response model"""
    error: str
    detail: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

# Made with Bob
