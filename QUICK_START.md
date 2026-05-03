# Quick Start Guide - Clinical Safety Platform

## Prerequisites

- Python 3.12+
- IBM Cloud Account with watsonx.ai access
- Neo4j Database (for Knowledge Graph)
- Redis (optional, for caching)

## Step 1: Environment Setup

### 1.1 Copy Environment Template
```bash
cd backend/ml-service
cp .env.example .env
```

### 1.2 Configure Environment Variables

Edit `.env` file and add your credentials:

```bash
# Required: IBM watsonx.ai credentials
IBM_CLOUD_API_KEY=your_actual_api_key_here
IBM_WATSONX_PROJECT_ID=your_actual_project_id_here

# Optional: Other services
WATSON_DISCOVERY_API_KEY=your_discovery_key
WATSON_DISCOVERY_URL=https://api.us-south.discovery.watson.cloud.ibm.com
```

**Important**: The CORS_ORIGINS should be a comma-separated string:
```bash
CORS_ORIGINS=http://localhost:3000,http://localhost:80,http://localhost:8000
```

## Step 2: Install Dependencies

### 2.1 Create Virtual Environment
```bash
# From project root (d:/ibm_2026/)
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate
```

### 2.2 Install Requirements
```bash
# Install backend dependencies
cd backend/ml-service
pip install -r requirements.txt

# Install production model dependencies
cd ../../src
pip install -r requirements.txt
```

## Step 3: Initialize Data & Models

### 3.1 Set Up Knowledge Graph (Optional but Recommended)
```bash
# Start Neo4j (if using Docker)
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password \
  neo4j:latest

# Build knowledge graph
cd src/data
python knowledge_graph_builder.py
```

### 3.2 Initialize RAG System (Optional but Recommended)
```bash
cd src/rag
python rag_system.py
```

## Step 4: Run the Backend Service

### 4.1 Start FastAPI Server
```bash
cd backend/ml-service
python main.py
```

Or using uvicorn directly:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 4.2 Verify Server is Running

Open your browser and navigate to:
- **API Documentation**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/

## Step 5: Test the API

### 5.1 Using Swagger UI (Recommended for First Test)

1. Go to http://localhost:8000/docs
2. Click on "POST /api/toxicity/predict"
3. Click "Try it out"
4. Use this sample request:

```json
{
  "compound_data": {
    "name": "Aspirin",
    "smiles": "CC(=O)Oc1ccccc1C(=O)O"
  }
}
```

5. Click "Execute"

### 5.2 Using cURL

```bash
# Test Toxicity Prediction
curl -X POST "http://localhost:8000/api/toxicity/predict" \
  -H "Content-Type: application/json" \
  -d '{
    "compound_data": {
      "name": "Aspirin",
      "smiles": "CC(=O)Oc1ccccc1C(=O)O"
    }
  }'

# Test Complete Analysis
curl -X POST "http://localhost:8000/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "compound_data": {
      "name": "Aspirin",
      "smiles": "CC(=O)Oc1ccccc1C(=O)O"
    },
    "patient_context": {
      "age": 45,
      "gender": "male",
      "existing_conditions": ["hypertension"],
      "current_medications": ["lisinopril"]
    }
  }'
```

### 5.3 Using Python

```python
import requests

# Test endpoint
url = "http://localhost:8000/api/toxicity/predict"

# Sample data
data = {
    "compound_data": {
        "name": "Aspirin",
        "smiles": "CC(=O)Oc1ccccc1C(=O)O"
    }
}

# Make request
response = requests.post(url, json=data)
print(response.json())
```

## Troubleshooting

### Issue 1: CORS Origins Error
```
pydantic_settings.exceptions.SettingsError: error parsing value for field "cors_origins"
```

**Solution**: Ensure CORS_ORIGINS in .env is a comma-separated string:
```bash
CORS_ORIGINS=http://localhost:3000,http://localhost:80
```

### Issue 2: Production Model Not Loading
```
Warning: Production toxicity model not available, using fallback
```

**Solution**: 
1. Verify `src/models/` is accessible
2. Check all dependencies are installed: `pip install -r src/requirements.txt`
3. Ensure IBM Cloud credentials are set in .env

### Issue 3: Watson ML Authentication Failed
```
Failed to authenticate with IBM Watson ML
```

**Solution**:
1. Verify IBM_CLOUD_API_KEY is correct
2. Verify IBM_WATSONX_PROJECT_ID is correct
3. Check your IBM Cloud account has watsonx.ai access

### Issue 4: Import Errors
```
ModuleNotFoundError: No module named 'rdkit'
```

**Solution**:
```bash
pip install rdkit-pypi
# or
conda install -c conda-forge rdkit
```

### Issue 5: Port Already in Use
```
ERROR: [Errno 10048] error while attempting to bind on address ('0.0.0.0', 8000)
```

**Solution**: Use a different port:
```bash
uvicorn main:app --port 8001
```

## Model Behavior

### Three-Tier Fallback Strategy

The system uses a three-tier approach for predictions:

1. **Production Model** (Best Quality)
   - Uses IBM watsonx.ai with Granite 13B
   - RAG-enhanced with biomedical context
   - Molecular feature extraction with RDKit
   - ✅ Logs: "✓ Using Production Model"

2. **Watson ML Client** (Good Quality)
   - Direct IBM Watson ML API calls
   - No RAG enhancement
   - ✅ Logs: "✓ Using Watson ML"

3. **Rule-Based Model** (Development/Fallback)
   - Mock predictions based on molecular properties
   - Used when Watson is unavailable
   - ⚠️ Logs: "Using rule-based predictions"

### Checking Which Model is Active

Check the logs when the server starts:

```
INFO:agents.toxicity_agent:✓ Using Production Toxicity Model with IBM watsonx.ai (Granite 13B)
INFO:agents.adr_agent:✓ Using Production ADR Model with IBM watsonx.ai (Granite 13B)
INFO:agents.ddi_agent:✓ Using Production DDI Model with IBM watsonx.ai (Granite 13B)
```

## Performance Tips

### 1. Enable Caching
```bash
# In .env
REDIS_URL=redis://localhost:6379
```

### 2. Pre-compute Embeddings
```bash
cd src/rag
python precompute_embeddings.py
```

### 3. Use Production Mode
```bash
# In .env
DEBUG=false
LOG_LEVEL=WARNING
```

### 4. Optimize Concurrent Requests
```bash
# In .env
MAX_CONCURRENT_ANALYSES=20
```

## Next Steps

1. **Frontend Integration**: Connect your React/Vue/Angular frontend to the API
2. **Database Setup**: Configure PostgreSQL for persistent storage
3. **Monitoring**: Set up Prometheus + Grafana for metrics
4. **Deployment**: Use Docker Compose or Kubernetes for production

## Documentation

- **API Documentation**: http://localhost:8000/docs
- **Integration Guide**: See `AGENT_INTEGRATION_GUIDE.md`
- **Model Guide**: See `MODEL_EXECUTION_GUIDE.md`
- **RAG Guide**: See `RAG_SYSTEM_GUIDE.md`
- **Strategic Plan**: See `Clinical_Safety_Platform_Strategic_Plan.md`

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the comprehensive guides in the documentation
3. Check logs in `backend/ml-service/logs/`
4. Verify all environment variables are set correctly

---

**Last Updated**: 2026-05-03  
**Version**: 1.0.0