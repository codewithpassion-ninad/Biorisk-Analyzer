# BioRisk Analyzer - Technical Specifications

## 1. System Requirements

### Hardware Requirements (Production)
- **CPU:** 8+ cores (for parallel agent execution)
- **RAM:** 32GB minimum (64GB recommended for LLM)
- **Storage:** 500GB SSD (for models, data cache, and databases)
- **GPU:** NVIDIA GPU with 16GB+ VRAM (for ML inference and LLM)

### Software Requirements
- **OS:** Linux (Ubuntu 22.04 LTS recommended) or Windows 11
- **Python:** 3.10 or higher
- **Node.js:** 18.x or higher
- **PostgreSQL:** 14.x or higher
- **MongoDB:** 6.x or higher (or ChromaDB)
- **Docker:** 24.x or higher (for containerization)

---

## 2. Backend Architecture

### 2.1 FastAPI ML Service

#### Directory Structure
```
ml-service/
├── agents/
│   ├── __init__.py
│   ├── base_agent.py
│   ├── toxicity_agent.py
│   ├── adr_agent.py
│   ├── ddi_agent.py
│   └── llm_agent.py
├── models/
│   ├── toxicity/
│   │   ├── model.pt
│   │   └── config.json
│   ├── adr/
│   │   ├── model.pt
│   │   └── config.json
│   └── ddi/
│       ├── model.pt
│       └── config.json
├── data_integration/
│   ├── __init__.py
│   ├── base_connector.py
│   ├── etox_connector.py
│   ├── tggates_connector.py
│   ├── faers_connector.py
│   ├── disgenet_connector.py
│   └── chembl_connector.py
├── utils/
│   ├── __init__.py
│   ├── preprocessing.py
│   ├── feature_extraction.py
│   ├── validation.py
│   └── logging.py
├── schemas/
│   ├── __init__.py
│   ├── request.py
│   └── response.py
├── config.py
├── main.py
└── requirements.txt
```

#### Key Dependencies (requirements.txt)
```txt
fastapi==0.109.0
uvicorn[standard]==0.27.0
pydantic==2.5.3
torch==2.1.2
transformers==4.36.2
scikit-learn==1.4.0
rdkit==2023.9.4
numpy==1.26.3
pandas==2.1.4
sqlalchemy==2.0.25
psycopg2-binary==2.9.9
pymongo==4.6.1
chromadb==0.4.22
guardrails-ai==0.4.0
python-multipart==0.0.6
aiofiles==23.2.1
celery==5.3.6
redis==5.0.1
```

#### API Endpoints Specification

##### POST /api/analyze
**Description:** Trigger full analysis pipeline

**Request Body:**
```json
{
  "compound_data": {
    "smiles": "CC(C)Cc1ccc(cc1)C(C)C(O)=O",
    "name": "Ibuprofen",
    "cas_number": "15687-27-1"
  },
  "biomarker_data": {
    "liver_enzymes": {
      "ALT": 45,
      "AST": 38
    },
    "kidney_function": {
      "creatinine": 1.1
    }
  },
  "patient_context": {
    "age": 45,
    "gender": "M",
    "concurrent_medications": ["aspirin"]
  },
  "analysis_options": {
    "include_toxicity": true,
    "include_adr": true,
    "include_ddi": true,
    "generate_report": true
  }
}
```

**Response:**
```json
{
  "analysis_id": "uuid-string",
  "status": "processing",
  "estimated_time": 25,
  "message": "Analysis started successfully"
}
```

##### GET /api/analysis/{analysis_id}
**Description:** Get analysis results

**Response:**
```json
{
  "analysis_id": "uuid-string",
  "status": "completed",
  "created_at": "2026-05-01T14:30:00Z",
  "completed_at": "2026-05-01T14:30:25Z",
  "results": {
    "toxicity": {
      "hepatotoxicity": {
        "score": 0.65,
        "risk_level": "moderate",
        "confidence": 0.87
      },
      "cardiotoxicity": {
        "score": 0.23,
        "risk_level": "low",
        "confidence": 0.92
      },
      "nephrotoxicity": {
        "score": 0.41,
        "risk_level": "low-moderate",
        "confidence": 0.85
      },
      "neurotoxicity": {
        "score": 0.18,
        "risk_level": "low",
        "confidence": 0.89
      }
    },
    "adr": {
      "gastrointestinal": [
        {
          "reaction": "nausea",
          "probability": 0.34,
          "severity": "mild"
        },
        {
          "reaction": "dyspepsia",
          "probability": 0.42,
          "severity": "mild"
        }
      ],
      "cardiovascular": [
        {
          "reaction": "hypertension",
          "probability": 0.15,
          "severity": "moderate"
        }
      ]
    },
    "ddi": {
      "interactions": [
        {
          "drug": "aspirin",
          "interaction_type": "pharmacodynamic",
          "risk_score": 0.72,
          "severity": "moderate",
          "mechanism": "Increased bleeding risk",
          "recommendation": "Monitor for bleeding, consider dose adjustment"
        }
      ]
    },
    "report": {
      "summary": "Moderate hepatotoxicity risk detected...",
      "detailed_analysis": "...",
      "recommendations": ["Monitor liver function", "Consider alternative if..."]
    }
  }
}
```

### 2.2 Agent Implementation

#### Base Agent Class
```python
# agents/base_agent.py
from abc import ABC, abstractmethod
from typing import Dict, Any
import logging

class BaseAgent(ABC):
    def __init__(self, model_path: str, config: Dict[str, Any]):
        self.model_path = model_path
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        self.model = None
        
    @abstractmethod
    def load_model(self):
        """Load the ML model"""
        pass
    
    @abstractmethod
    def preprocess(self, input_data: Dict[str, Any]) -> Any:
        """Preprocess input data"""
        pass
    
    @abstractmethod
    def predict(self, processed_data: Any) -> Dict[str, Any]:
        """Make predictions"""
        pass
    
    @abstractmethod
    def postprocess(self, predictions: Any) -> Dict[str, Any]:
        """Postprocess predictions"""
        pass
    
    def analyze(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Main analysis pipeline"""
        try:
            processed = self.preprocess(input_data)
            predictions = self.predict(processed)
            results = self.postprocess(predictions)
            return {
                "status": "success",
                "results": results
            }
        except Exception as e:
            self.logger.error(f"Analysis failed: {str(e)}")
            return {
                "status": "error",
                "error": str(e)
            }
```

#### Toxicity Agent
```python
# agents/toxicity_agent.py
import torch
from rdkit import Chem
from rdkit.Chem import Descriptors
from .base_agent import BaseAgent

class ToxicityAgent(BaseAgent):
    def load_model(self):
        """Load toxicity prediction model"""
        self.model = torch.load(self.model_path)
        self.model.eval()
        
    def preprocess(self, input_data: Dict[str, Any]) -> torch.Tensor:
        """Convert SMILES to molecular features"""
        smiles = input_data.get("compound_data", {}).get("smiles")
        mol = Chem.MolFromSmiles(smiles)
        
        # Extract molecular descriptors
        features = [
            Descriptors.MolWt(mol),
            Descriptors.MolLogP(mol),
            Descriptors.NumHDonors(mol),
            Descriptors.NumHAcceptors(mol),
            Descriptors.TPSA(mol),
            # Add more descriptors...
        ]
        
        return torch.tensor(features, dtype=torch.float32)
    
    def predict(self, processed_data: torch.Tensor) -> Dict[str, float]:
        """Predict organ-specific toxicity"""
        with torch.no_grad():
            outputs = self.model(processed_data.unsqueeze(0))
            
        return {
            "hepatotoxicity": outputs[0][0].item(),
            "cardiotoxicity": outputs[0][1].item(),
            "nephrotoxicity": outputs[0][2].item(),
            "neurotoxicity": outputs[0][3].item()
        }
    
    def postprocess(self, predictions: Dict[str, float]) -> Dict[str, Any]:
        """Convert scores to risk levels"""
        def get_risk_level(score):
            if score < 0.3:
                return "low"
            elif score < 0.6:
                return "moderate"
            else:
                return "high"
        
        results = {}
        for organ, score in predictions.items():
            results[organ] = {
                "score": round(score, 2),
                "risk_level": get_risk_level(score),
                "confidence": 0.85  # From model calibration
            }
        
        return results
```

#### LLM Agent with Guardrails
```python
# agents/llm_agent.py
from guardrails import Guard
from guardrails.validators import ValidLength, ValidChoices
from transformers import AutoTokenizer, AutoModelForCausalLM
from .base_agent import BaseAgent

class LLMAgent(BaseAgent):
    def load_model(self):
        """Load LLM for report generation"""
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_path)
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_path,
            device_map="auto",
            torch_dtype=torch.float16
        )
        
        # Define Guardrails schema
        self.guard = Guard.from_string(
            validators=[
                ValidLength(min=100, max=5000),
                ValidChoices(choices=["low", "moderate", "high"], on_fail="reask")
            ]
        )
    
    def preprocess(self, input_data: Dict[str, Any]) -> str:
        """Create prompt from analysis results"""
        toxicity = input_data.get("toxicity", {})
        adr = input_data.get("adr", {})
        ddi = input_data.get("ddi", {})
        
        prompt = f"""
        You are a clinical pharmacology expert. Generate a comprehensive drug safety report.
        
        Compound: {input_data.get("compound_name")}
        
        Toxicity Analysis:
        - Hepatotoxicity: {toxicity.get("hepatotoxicity", {}).get("risk_level")}
        - Cardiotoxicity: {toxicity.get("cardiotoxicity", {}).get("risk_level")}
        - Nephrotoxicity: {toxicity.get("nephrotoxicity", {}).get("risk_level")}
        - Neurotoxicity: {toxicity.get("neurotoxicity", {}).get("risk_level")}
        
        Adverse Drug Reactions: {adr}
        
        Drug-Drug Interactions: {ddi}
        
        Generate a report with:
        1. Executive Summary
        2. Detailed Risk Analysis
        3. Clinical Recommendations
        4. Monitoring Requirements
        """
        
        return prompt
    
    def predict(self, processed_data: str) -> str:
        """Generate report using LLM"""
        inputs = self.tokenizer(processed_data, return_tensors="pt").to(self.model.device)
        
        outputs = self.model.generate(
            **inputs,
            max_new_tokens=2000,
            temperature=0.7,
            top_p=0.9,
            do_sample=True
        )
        
        report = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        return report
    
    def postprocess(self, predictions: str) -> Dict[str, Any]:
        """Validate and structure the report"""
        # Apply Guardrails validation
        validated_output = self.guard.parse(predictions)
        
        # Structure the report
        sections = self._parse_report_sections(validated_output)
        
        return {
            "summary": sections.get("summary"),
            "detailed_analysis": sections.get("analysis"),
            "recommendations": sections.get("recommendations"),
            "full_report": validated_output
        }
    
    def _parse_report_sections(self, report: str) -> Dict[str, str]:
        """Parse report into sections"""
        # Implementation to extract sections
        pass
```

### 2.3 Data Integration Layer

#### Base Connector
```python
# data_integration/base_connector.py
from abc import ABC, abstractmethod
import requests
from typing import Dict, Any, List
import logging

class BaseConnector(ABC):
    def __init__(self, api_key: str = None, base_url: str = None):
        self.api_key = api_key
        self.base_url = base_url
        self.logger = logging.getLogger(self.__class__.__name__)
        self.session = requests.Session()
        
    @abstractmethod
    def fetch_data(self, query: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Fetch data from external source"""
        pass
    
    @abstractmethod
    def transform_data(self, raw_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Transform data to standard format"""
        pass
    
    def get_data(self, query: Dict[str, Any]) -> Dict[str, Any]:
        """Main data retrieval pipeline"""
        try:
            raw_data = self.fetch_data(query)
            transformed = self.transform_data(raw_data)
            return {
                "status": "success",
                "data": transformed
            }
        except Exception as e:
            self.logger.error(f"Data retrieval failed: {str(e)}")
            return {
                "status": "error",
                "error": str(e)
            }
```

#### ChEMBL Connector Example
```python
# data_integration/chembl_connector.py
from .base_connector import BaseConnector
from chembl_webresource_client.new_client import new_client

class ChEMBLConnector(BaseConnector):
    def __init__(self):
        super().__init__()
        self.molecule = new_client.molecule
        self.activity = new_client.activity
        
    def fetch_data(self, query: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Fetch compound data from ChEMBL"""
        smiles = query.get("smiles")
        
        # Search for similar compounds
        results = self.molecule.filter(
            molecule_structures__canonical_smiles__flexmatch=smiles
        ).only(['molecule_chembl_id', 'pref_name', 'max_phase'])
        
        return list(results)
    
    def transform_data(self, raw_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Transform ChEMBL data to standard format"""
        return {
            "compounds": [
                {
                    "id": item.get("molecule_chembl_id"),
                    "name": item.get("pref_name"),
                    "development_phase": item.get("max_phase")
                }
                for item in raw_data
            ]
        }
```

---

## 3. Frontend Architecture

### 3.1 React Component Structure

```
src/
├── components/
│   ├── Auth/
│   │   ├── Login.tsx
│   │   ├── Register.tsx
│   │   └── ProtectedRoute.tsx
│   ├── InputForm/
│   │   ├── CompoundInput.tsx
│   │   ├── BiomarkerInput.tsx
│   │   ├── FileUpload.tsx
│   │   └── AnalysisOptions.tsx
│   ├── Dashboard/
│   │   ├── Dashboard.tsx
│   │   ├── AnalysisProgress.tsx
│   │   ├── ResultsSummary.tsx
│   │   └── HistoryList.tsx
│   ├── Visualization/
│   │   ├── ToxicityChart.tsx
│   │   ├── ADRDistribution.tsx
│   │   ├── DDINetwork.tsx
│   │   └── RiskHeatmap.tsx
│   ├── ReportViewer/
│   │   ├── ReportViewer.tsx
│   │   ├── ReportSection.tsx
│   │   └── ExportButton.tsx
│   └── Common/
│       ├── Header.tsx
│       ├── Footer.tsx
│       ├── Loading.tsx
│       └── ErrorBoundary.tsx
├── services/
│   ├── api.ts
│   ├── auth.ts
│   └── storage.ts
├── hooks/
│   ├── useAuth.ts
│   ├── useAnalysis.ts
│   └── useWebSocket.ts
├── types/
│   ├── analysis.ts
│   ├── user.ts
│   └── api.ts
├── utils/
│   ├── validation.ts
│   ├── formatting.ts
│   └── constants.ts
├── App.tsx
└── index.tsx
```

### 3.2 Key Components

#### CompoundInput Component
```typescript
// components/InputForm/CompoundInput.tsx
import React, { useState } from 'react';
import { validateSMILES } from '../../utils/validation';

interface CompoundInputProps {
  onSubmit: (data: CompoundData) => void;
}

interface CompoundData {
  smiles: string;
  name: string;
  casNumber?: string;
}

export const CompoundInput: React.FC<CompoundInputProps> = ({ onSubmit }) => {
  const [formData, setFormData] = useState<CompoundData>({
    smiles: '',
    name: '',
    casNumber: ''
  });
  
  const [errors, setErrors] = useState<Record<string, string>>({});

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    
    // Validate SMILES
    const validationErrors: Record<string, string> = {};
    if (!validateSMILES(formData.smiles)) {
      validationErrors.smiles = 'Invalid SMILES notation';
    }
    
    if (Object.keys(validationErrors).length > 0) {
      setErrors(validationErrors);
      return;
    }
    
    onSubmit(formData);
  };

  return (
    <form onSubmit={handleSubmit} className="compound-input-form">
      <div className="form-group">
        <label htmlFor="smiles">SMILES Notation *</label>
        <input
          type="text"
          id="smiles"
          value={formData.smiles}
          onChange={(e) => setFormData({ ...formData, smiles: e.target.value })}
          placeholder="CC(C)Cc1ccc(cc1)C(C)C(O)=O"
          required
        />
        {errors.smiles && <span className="error">{errors.smiles}</span>}
      </div>
      
      <div className="form-group">
        <label htmlFor="name">Compound Name *</label>
        <input
          type="text"
          id="name"
          value={formData.name}
          onChange={(e) => setFormData({ ...formData, name: e.target.value })}
          placeholder="Ibuprofen"
          required
        />
      </div>
      
      <div className="form-group">
        <label htmlFor="casNumber">CAS Number (Optional)</label>
        <input
          type="text"
          id="casNumber"
          value={formData.casNumber}
          onChange={(e) => setFormData({ ...formData, casNumber: e.target.value })}
          placeholder="15687-27-1"
        />
      </div>
      
      <button type="submit" className="btn-primary">
        Analyze Compound
      </button>
    </form>
  );
};
```

#### ToxicityChart Component
```typescript
// components/Visualization/ToxicityChart.tsx
import React from 'react';
import Plot from 'react-plotly.js';

interface ToxicityData {
  hepatotoxicity: number;
  cardiotoxicity: number;
  nephrotoxicity: number;
  neurotoxicity: number;
}

interface ToxicityChartProps {
  data: ToxicityData;
}

export const ToxicityChart: React.FC<ToxicityChartProps> = ({ data }) => {
  const chartData = [
    {
      type: 'bar',
      x: ['Hepatotoxicity', 'Cardiotoxicity', 'Nephrotoxicity', 'Neurotoxicity'],
      y: [
        data.hepatotoxicity,
        data.cardiotoxicity,
        data.nephrotoxicity,
        data.neurotoxicity
      ],
      marker: {
        color: [
          data.hepatotoxicity > 0.6 ? '#dc3545' : data.hepatotoxicity > 0.3 ? '#ffc107' : '#28a745',
          data.cardiotoxicity > 0.6 ? '#dc3545' : data.cardiotoxicity > 0.3 ? '#ffc107' : '#28a745',
          data.nephrotoxicity > 0.6 ? '#dc3545' : data.nephrotoxicity > 0.3 ? '#ffc107' : '#28a745',
          data.neurotoxicity > 0.6 ? '#dc3545' : data.neurotoxicity > 0.3 ? '#ffc107' : '#28a745'
        ]
      }
    }
  ];

  const layout = {
    title: 'Organ-Specific Toxicity Scores',
    yaxis: {
      title: 'Risk Score',
      range: [0, 1]
    },
    xaxis: {
      title: 'Organ System'
    }
  };

  return <Plot data={chartData} layout={layout} />;
};
```

### 3.3 API Service

```typescript
// services/api.ts
import axios, { AxiosInstance } from 'axios';

class APIService {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000',
      timeout: 60000,
      headers: {
        'Content-Type': 'application/json'
      }
    });

    // Add auth token to requests
    this.client.interceptors.request.use((config) => {
      const token = localStorage.getItem('auth_token');
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
      return config;
    });
  }

  async analyzeCompound(data: AnalysisRequest): Promise<AnalysisResponse> {
    const response = await this.client.post('/api/analyze', data);
    return response.data;
  }

  async getAnalysisStatus(analysisId: string): Promise<AnalysisStatus> {
    const response = await this.client.get(`/api/analysis/${analysisId}`);
    return response.data;
  }

  async getAnalysisHistory(): Promise<AnalysisHistory[]> {
    const response = await this.client.get('/api/analysis/history');
    return response.data;
  }

  async uploadFile(file: File): Promise<UploadResponse> {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await this.client.post('/api/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    });
    
    return response.data;
  }
}

export const apiService = new APIService();
```

---

## 4. Database Schema

### 4.1 PostgreSQL Schema

```sql
-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    role VARCHAR(50) DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Analysis table
CREATE TABLE analyses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    compound_name VARCHAR(255),
    compound_smiles TEXT,
    cas_number VARCHAR(50),
    status VARCHAR(50) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    error_message TEXT
);

-- Toxicity results table
CREATE TABLE toxicity_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    analysis_id UUID REFERENCES analyses(id),
    hepatotoxicity_score FLOAT,
    cardiotoxicity_score FLOAT,
    nephrotoxicity_score FLOAT,
    neurotoxicity_score FLOAT,
    confidence_score FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ADR results table
CREATE TABLE adr_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    analysis_id UUID REFERENCES analyses(id),
    reaction_type VARCHAR(100),
    reaction_name VARCHAR(255),
    probability FLOAT,
    severity VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- DDI results table
CREATE TABLE ddi_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    analysis_id UUID REFERENCES analyses(id),
    interacting_drug VARCHAR(255),
    interaction_type VARCHAR(100),
    risk_score FLOAT,
    severity VARCHAR(50),
    mechanism TEXT,
    recommendation TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Reports table
CREATE TABLE reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    analysis_id UUID REFERENCES analyses(id),
    summary TEXT,
    detailed_analysis TEXT,
    recommendations TEXT,
    full_report TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes
CREATE INDEX idx_analyses_user_id ON analyses(user_id);
CREATE INDEX idx_analyses_status ON analyses(status);
CREATE INDEX idx_toxicity_analysis_id ON toxicity_results(analysis_id);
CREATE INDEX idx_adr_analysis_id ON adr_results(analysis_id);
CREATE INDEX idx_ddi_analysis_id ON ddi_results(analysis_id);
CREATE INDEX idx_reports_analysis_id ON reports(analysis_id);
```

### 4.2 MongoDB Collections

```javascript
// compounds collection
{
  _id: ObjectId,
  smiles: String,
  name: String,
  cas_number: String,
  molecular_weight: Number,
  properties: {
    logP: Number,
    tpsa: Number,
    hbd: Number,
    hba: Number
  },
  embeddings: [Number], // Vector embeddings
  created_at: Date
}

// biomedical_context collection
{
  _id: ObjectId,
  compound_id: ObjectId,
  source: String, // "etox", "tggates", "faers", etc.
  data: Object,
  embeddings: [Number],
  created_at: Date
}
```

---

## 5. Deployment Configuration

### 5.1 Docker Compose

```yaml
# docker-compose.yml
version: '3.8'

services:
  postgres:
    image: postgres:14
    environment:
      POSTGRES_DB: biorisk
      POSTGRES_USER: biorisk_user
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  mongodb:
    image: mongo:6
    environment:
      MONGO_INITDB_ROOT_USERNAME: admin
      MONGO_INITDB_ROOT_PASSWORD: ${MONGO_PASSWORD}
    volumes:
      - mongo_data:/data/db
    ports:
      - "27017:27017"

  redis:
    image: redis:7
    ports:
      - "6379:6379"

  ml-service:
    build:
      context: ./backend/ml-service
      dockerfile: ../../docker/Dockerfile.ml-service
    environment:
      DATABASE_URL: postgresql://biorisk_user:${DB_PASSWORD}@postgres:5432/biorisk
      MONGODB_URL: mongodb://admin:${MONGO_PASSWORD}@mongodb:27017
      REDIS_URL: redis://redis:6379
    volumes:
      - ./backend/ml-service:/app
      - model_cache:/app/models
    ports:
      - "8000:8000"
    depends_on:
      - postgres
      - mongodb
      - redis

  auth-service:
    build:
      context: ./backend/auth-service
      dockerfile: ../../docker/Dockerfile.auth-service
    environment:
      DATABASE_URL: postgresql://biorisk_user:${DB_PASSWORD}@postgres:5432/biorisk
      JWT_SECRET: ${JWT_SECRET}
    ports:
      - "3000:3000"
    depends_on:
      - postgres

  frontend:
    build:
      context: ./frontend
      dockerfile: ../docker/Dockerfile.frontend
    environment:
      REACT_APP_API_URL: http://localhost:8000
      REACT_APP_AUTH_URL: http://localhost:3000
    ports:
      - "80:80"
    depends_on:
      - ml-service
      - auth-service

volumes:
  postgres_data:
  mongo_data:
  model_cache:
```

### 5.2 Environment Variables

```bash
# .env.example
# Database
DB_PASSWORD=your_secure_password
MONGO_PASSWORD=your_mongo_password

# Authentication
JWT_SECRET=your_jwt_secret_key
JWT_EXPIRATION=24h

# API Keys
CHEMBL_API_KEY=your_chembl_key
ETOX_API_KEY=your_etox_key

# LLM Configuration
LLM_MODEL_PATH=/models/llama-2-7b
LLM_MAX_TOKENS=2000
LLM_TEMPERATURE=0.7

# Redis
REDIS_URL=redis://localhost:6379

# Application
DEBUG=false
LOG_LEVEL=INFO
```

---

## 6. Testing Strategy

### 6.1 Backend Tests

```python
# tests/test_toxicity_agent.py
import pytest
from agents.toxicity_agent import ToxicityAgent

@pytest.fixture
def toxicity_agent():
    return ToxicityAgent(
        model_path="models/toxicity/model.pt",
        config={}
    )

def test_toxicity_prediction(toxicity_agent):
    input_data = {
        "compound_data": {
            "smiles": "CC(C)Cc1ccc(cc1)C(C)C(O)=O"
        }
    }
    
    result = toxicity_agent.analyze(input_data)
    
    assert result["status"] == "success"
    assert "hepatotoxicity" in result["results"]
    assert 0 <= result["results"]["hepatotoxicity"]["score"] <= 1

def test_invalid_smiles(toxicity_agent):
    input_data = {
        "compound_data": {
            "smiles": "INVALID_SMILES"
        }
    }
    
    result = toxicity_agent.analyze(input_data)
    assert result["status"] == "error"
```

### 6.2 Frontend Tests

```typescript
// tests/CompoundInput.test.tsx
import { render, screen, fireEvent } from '@testing-library/react';
import { CompoundInput } from '../components/InputForm/CompoundInput';

describe('CompoundInput', () => {
  it('renders input fields', () => {
    render(<CompoundInput onSubmit={jest.fn()} />);
    
    expect(screen.getByLabelText(/SMILES Notation/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Compound Name/i)).toBeInTheDocument();
  });

  it('validates SMILES input', () => {
    const onSubmit = jest.fn();
    render(<CompoundInput onSubmit={onSubmit} />);
    
    const smilesInput = screen.getByLabelText(/SMILES Notation/i);
    fireEvent.change(smilesInput, { target: { value: 'INVALID' } });
    
    const submitButton = screen.getByText(/Analyze Compound/i);
    fireEvent.click(submitButton);
    
    expect(screen.getByText(/Invalid SMILES notation/i)).toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();
  });
});
```

---

## 7. Performance Optimization

### 7.1 Caching Strategy
- **Redis:** Cache frequently accessed compound data
- **Model Caching:** Keep models in memory
- **Database Query Optimization:** Use indexes and query optimization

### 7.2 Async Processing
```python
# Use Celery for long-running tasks
from celery import Celery

celery_app = Celery('biorisk', broker='redis://localhost:6379')

@celery_app.task
def run_full_analysis(analysis_id: str, input_data: dict):
    # Run analysis asynchronously
    pass
```

---

## 8. Security Measures

1. **Input Validation:** Sanitize all user inputs
2. **SQL Injection Prevention:** Use parameterized queries
3. **XSS Protection:** Escape output in frontend
4. **CORS Configuration:** Restrict allowed origins
5. **Rate Limiting:** Implement API rate limits
6. **Encryption:** Use HTTPS and encrypt sensitive data

---

## 9. Monitoring & Logging

```python
# utils/logging.py
import logging
from logging.handlers import RotatingFileHandler

def setup_logging():
    logger = logging.getLogger('biorisk')
    logger.setLevel(logging.INFO)
    
    handler = RotatingFileHandler(
        'logs/biorisk.log',
        maxBytes=10485760,  # 10MB
        backupCount=5
    )
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    
    return logger
```

---

This technical specification provides the detailed implementation guidelines for building the BioRisk Analyzer system. Each component is designed to be modular, scalable, and maintainable.