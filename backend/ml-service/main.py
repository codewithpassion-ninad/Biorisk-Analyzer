from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import logging
from typing import Dict, Any
import uuid
from datetime import datetime

from config import settings
from schemas import (
    AnalysisRequest,
    AnalysisResponse,
    AnalysisResult,
    AnalysisStatus,
    ErrorResponse,
    RiskLevel
)
from agents import ToxicityAgent, ADRAgent, DDIAgent, LLMAgent

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title=settings.app_name,
    description="AI-driven drug safety assessment system using multi-agent architecture",
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage for demo (replace with database in production)
analysis_store: Dict[str, Dict[str, Any]] = {}

# Initialize agents (lazy loading)
agents_cache = {
    "toxicity": None,
    "adr": None,
    "ddi": None,
    "llm": None
}


def get_agent(agent_type: str):
    """Get or initialize an agent."""
    if agents_cache[agent_type] is None:
        logger.info(f"Initializing {agent_type} agent...")
        
        if agent_type == "toxicity":
            agents_cache[agent_type] = ToxicityAgent(
                model_path=settings.toxicity_model_path,
                config={}
            )
        elif agent_type == "adr":
            agents_cache[agent_type] = ADRAgent(
                model_path=settings.adr_model_path,
                config={}
            )
        elif agent_type == "ddi":
            agents_cache[agent_type] = DDIAgent(
                model_path=settings.ddi_model_path,
                config={}
            )
        elif agent_type == "llm":
            agents_cache[agent_type] = LLMAgent(
                model_path=settings.llm_model_path,
                config={
                    "llm_model_id": settings.llm_model_id,
                    "llm_max_tokens": settings.llm_max_tokens,
                    "llm_temperature": settings.llm_temperature,
                    "llm_top_p": settings.llm_top_p,
                    "llm_repetition_penalty": settings.llm_repetition_penalty,
                    "ibm_cloud_api_key": settings.ibm_cloud_api_key,
                    "ibm_watsonx_project_id": settings.ibm_watsonx_project_id
                }
            )
    
    return agents_cache[agent_type]


async def run_analysis(analysis_id: str, request_data: AnalysisRequest):
    """
    Run the complete analysis pipeline in the background.
    
    This function orchestrates all agents and generates the final report.
    """
    try:
        logger.info(f"Starting analysis {analysis_id}")
        
        # Update status
        analysis_store[analysis_id]["status"] = AnalysisStatus.PROCESSING
        
        # Prepare input data
        input_data = {
            "compound_data": request_data.compound_data.model_dump(),
            "biomarker_data": request_data.biomarker_data.model_dump() if request_data.biomarker_data else None,
            "patient_context": request_data.patient_context.model_dump() if request_data.patient_context else None
        }
        
        results = {}
        
        # Run Toxicity Agent
        if request_data.analysis_options.include_toxicity:
            logger.info(f"Running toxicity analysis for {analysis_id}")
            toxicity_agent = get_agent("toxicity")
            toxicity_result = toxicity_agent.analyze(input_data)
            
            if toxicity_result["status"] == "success":
                results["toxicity_result"] = toxicity_result["results"]
            else:
                logger.error(f"Toxicity analysis failed: {toxicity_result.get('error')}")
        
        # Run ADR Agent
        if request_data.analysis_options.include_adr:
            logger.info(f"Running ADR analysis for {analysis_id}")
            adr_agent = get_agent("adr")
            adr_result = adr_agent.analyze(input_data)
            
            if adr_result["status"] == "success":
                results["adr_result"] = adr_result["results"]
            else:
                logger.error(f"ADR analysis failed: {adr_result.get('error')}")
        
        # Run DDI Agent
        if request_data.analysis_options.include_ddi:
            logger.info(f"Running DDI analysis for {analysis_id}")
            ddi_agent = get_agent("ddi")
            ddi_result = ddi_agent.analyze(input_data)
            
            if ddi_result["status"] == "success":
                results["ddi_result"] = ddi_result["results"]
            else:
                logger.error(f"DDI analysis failed: {ddi_result.get('error')}")
        
        # Generate LLM Report
        llm_report = None
        if request_data.analysis_options.generate_report:
            logger.info(f"Generating LLM report for {analysis_id}")
            llm_agent = get_agent("llm")
            
            llm_input = {
                "compound_data": input_data["compound_data"],
                "toxicity_result": results.get("toxicity_result"),
                "adr_result": results.get("adr_result"),
                "ddi_result": results.get("ddi_result")
            }
            
            llm_result = llm_agent.analyze(llm_input)
            
            if llm_result["status"] == "success":
                llm_report = llm_result["results"]["report_text"]
            else:
                logger.error(f"LLM report generation failed: {llm_result.get('error')}")
        
        # Calculate overall risk
        overall_risk = calculate_overall_risk(results)
        
        # Generate recommendations
        recommendations = generate_recommendations(results, llm_report)
        
        # Store final results
        analysis_store[analysis_id].update({
            "status": AnalysisStatus.COMPLETED,
            "results": results,
            "llm_report": llm_report,
            "overall_risk": overall_risk,
            "recommendations": recommendations,
            "completed_at": datetime.utcnow()
        })
        
        logger.info(f"Analysis {analysis_id} completed successfully")
        
    except Exception as e:
        logger.error(f"Analysis {analysis_id} failed: {str(e)}", exc_info=True)
        analysis_store[analysis_id].update({
            "status": AnalysisStatus.FAILED,
            "error": str(e),
            "completed_at": datetime.utcnow()
        })


def calculate_overall_risk(results: Dict[str, Any]) -> RiskLevel:
    """Calculate overall risk level from all agent results."""
    risk_scores = []
    
    # Toxicity risk
    if "toxicity_result" in results:
        toxicity = results["toxicity_result"]
        risk_map = {
            RiskLevel.LOW: 1,
            RiskLevel.MODERATE: 2,
            RiskLevel.HIGH: 3,
            RiskLevel.CRITICAL: 4
        }
        risk_scores.append(risk_map.get(toxicity.get("overall_risk"), 1))
    
    # ADR risk
    if "adr_result" in results:
        adr = results["adr_result"]
        risk_map = {
            RiskLevel.LOW: 1,
            RiskLevel.MODERATE: 2,
            RiskLevel.HIGH: 3,
            RiskLevel.CRITICAL: 4
        }
        risk_scores.append(risk_map.get(adr.get("overall_risk"), 1))
    
    # DDI risk
    if "ddi_result" in results:
        ddi = results["ddi_result"]
        risk_map = {
            RiskLevel.LOW: 1,
            RiskLevel.MODERATE: 2,
            RiskLevel.HIGH: 3,
            RiskLevel.CRITICAL: 4
        }
        risk_scores.append(risk_map.get(ddi.get("overall_risk"), 1))
    
    # Calculate average risk
    if not risk_scores:
        return RiskLevel.LOW
    
    avg_risk = sum(risk_scores) / len(risk_scores)
    
    if avg_risk >= 3.5:
        return RiskLevel.CRITICAL
    elif avg_risk >= 2.5:
        return RiskLevel.HIGH
    elif avg_risk >= 1.5:
        return RiskLevel.MODERATE
    else:
        return RiskLevel.LOW


def generate_recommendations(results: Dict[str, Any], llm_report: str = None) -> list:
    """Generate clinical recommendations based on analysis results."""
    recommendations = []
    
    # Extract from LLM report if available
    if llm_report:
        llm_agent = get_agent("llm")
        recommendations.extend(llm_agent.extract_recommendations(llm_report))
    
    # Add specific recommendations based on results
    if "toxicity_result" in results:
        toxicity = results["toxicity_result"]
        if toxicity.get("hepatotoxicity", {}).get("risk_level") in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            recommendations.append("Monitor liver function tests regularly")
        if toxicity.get("cardiotoxicity", {}).get("risk_level") in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            recommendations.append("Perform baseline and periodic ECG monitoring")
    
    if "ddi_result" in results:
        ddi = results["ddi_result"]
        if ddi.get("high_risk_count", 0) > 0:
            recommendations.append("Review all concurrent medications for potential interactions")
    
    return recommendations[:15]  # Limit to top 15


# API Endpoints

@app.get("/")
async def root():
    """Root endpoint with service information."""
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "description": "AI-driven drug safety assessment system",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "analyze": "/api/analyze",
            "get_analysis": "/api/analysis/{analysis_id}"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": settings.app_version
    }


@app.post("/api/analyze", response_model=AnalysisResponse)
async def analyze_compound(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks
):
    """
    Trigger full analysis pipeline for a compound.
    
    This endpoint initiates the analysis and returns immediately with an analysis ID.
    The actual analysis runs in the background.
    """
    try:
        # Generate unique analysis ID
        analysis_id = str(uuid.uuid4())
        
        # Initialize analysis record
        analysis_store[analysis_id] = {
            "analysis_id": analysis_id,
            "status": AnalysisStatus.PENDING,
            "compound_data": request.compound_data.model_dump(),
            "created_at": datetime.utcnow(),
            "completed_at": None,
            "results": None,
            "error": None
        }
        
        # Schedule background analysis
        background_tasks.add_task(run_analysis, analysis_id, request)
        
        logger.info(f"Analysis {analysis_id} queued for {request.compound_data.name}")
        
        return AnalysisResponse(
            analysis_id=analysis_id,
            status=AnalysisStatus.PROCESSING,
            estimated_time=25,
            message=f"Analysis started for {request.compound_data.name}"
        )
        
    except Exception as e:
        logger.error(f"Failed to start analysis: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analysis/{analysis_id}")
async def get_analysis(analysis_id: str):
    """
    Get analysis results by ID.
    
    Returns the current status and results (if completed) of the analysis.
    """
    if analysis_id not in analysis_store:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    analysis = analysis_store[analysis_id]
    
    return {
        "analysis_id": analysis_id,
        "status": analysis["status"],
        "compound_data": analysis["compound_data"],
        "created_at": analysis["created_at"].isoformat(),
        "completed_at": analysis["completed_at"].isoformat() if analysis["completed_at"] else None,
        "results": analysis.get("results"),
        "llm_report": analysis.get("llm_report"),
        "overall_risk": analysis.get("overall_risk"),
        "recommendations": analysis.get("recommendations"),
        "error": analysis.get("error")
    }


@app.get("/api/analysis")
async def list_analyses():
    """List all analyses (for demo purposes)."""
    return {
        "total": len(analysis_store),
        "analyses": [
            {
                "analysis_id": aid,
                "status": data["status"],
                "compound_name": data["compound_data"]["name"],
                "created_at": data["created_at"].isoformat()
            }
            for aid, data in analysis_store.items()
        ]
    }


@app.post("/api/toxicity/predict")
async def predict_toxicity(request: AnalysisRequest):
    """Run toxicity prediction only."""
    try:
        toxicity_agent = get_agent("toxicity")
        input_data = {"compound_data": request.compound_data.model_dump()}
        result = toxicity_agent.analyze(input_data)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/adr/predict")
async def predict_adr(request: AnalysisRequest):
    """Run ADR prediction only."""
    try:
        adr_agent = get_agent("adr")
        input_data = {
            "compound_data": request.compound_data.model_dump(),
            "patient_context": request.patient_context.model_dump() if request.patient_context else None
        }
        result = adr_agent.analyze(input_data)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/ddi/predict")
async def predict_ddi(request: AnalysisRequest):
    """Run DDI prediction only."""
    try:
        ddi_agent = get_agent("ddi")
        input_data = {
            "compound_data": request.compound_data.model_dump(),
            "patient_context": request.patient_context.model_dump() if request.patient_context else None
        }
        result = ddi_agent.analyze(input_data)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=exc.detail,
            detail=str(exc)
        ).model_dump()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Internal server error",
            detail=str(exc)
        ).model_dump()
    )


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level=settings.log_level.lower()
    )

# Made with Bob
