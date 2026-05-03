# BioRisk Analyzer - Implementation Guide

## Quick Start Guide

This guide provides step-by-step instructions for setting up and implementing the BioRisk Analyzer system.

---

## Prerequisites

### Required Software
- **Python 3.10+** - [Download](https://www.python.org/downloads/)
- **Node.js 18+** - [Download](https://nodejs.org/)
- **PostgreSQL 14+** - [Download](https://www.postgresql.org/download/)
- **MongoDB 6+** - [Download](https://www.mongodb.com/try/download/community)
- **Git** - [Download](https://git-scm.com/downloads/)
- **Docker** (optional) - [Download](https://www.docker.com/products/docker-desktop/)

### Required Accounts
- GitHub account for version control
- API keys for biomedical databases (ChEMBL, etc.)

---

## Phase 1: Project Setup (Week 1)

### Step 1: Create Project Structure

```bash
# Create main project directory
mkdir BioRisk-Analyzer
cd BioRisk-Analyzer

# Initialize Git repository
git init
git branch -M main

# Create directory structure
mkdir -p backend/ml-service/{agents,models,data_integration,utils,schemas}
mkdir -p backend/auth-service/{controllers,middleware,models,routes,config}
mkdir -p frontend/src/{components,services,hooks,types,utils}
mkdir -p frontend/public
mkdir -p database/{migrations,seeds}
mkdir -p models/{toxicity,adr,ddi,notebooks}
mkdir -p docs
mkdir -p tests/{backend,frontend}
mkdir -p docker
mkdir -p logs

# Create README
touch README.md
```

### Step 2: Create .gitignore

```bash
cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
ENV/
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Node
node_modules/
npm-debug.log*
yarn-debug.log*
yarn-error.log*
.pnpm-debug.log*

# Environment variables
.env
.env.local
.env.*.local

# IDEs
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# Logs
logs/
*.log

# Database
*.db
*.sqlite

# Models (large files)
models/**/*.pt
models/**/*.pth
models/**/*.h5
models/**/*.pkl

# Temporary files
tmp/
temp/
*.tmp

# Build outputs
build/
dist/
*.egg-info/
EOF
```

### Step 3: Initialize Backend Services

#### ML Service Setup

```bash
cd backend/ml-service

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Linux/Mac:
source venv/bin/activate

# Create requirements.txt
cat > requirements.txt << 'EOF'
# Web Framework
fastapi==0.109.0
uvicorn[standard]==0.27.0
pydantic==2.5.3
python-multipart==0.0.6

# Machine Learning
torch==2.1.2
transformers==4.36.2
scikit-learn==1.4.0
numpy==1.26.3
pandas==2.1.4

# Chemistry
rdkit==2023.9.4

# Database
sqlalchemy==2.0.25
psycopg2-binary==2.9.9
pymongo==4.6.1
chromadb==0.4.22

# LLM & Safety
guardrails-ai==0.4.0

# Async & Caching
celery==5.3.6
redis==5.0.1
aiofiles==23.2.1

# HTTP Clients
requests==2.31.0
httpx==0.26.0

# Utilities
python-dotenv==1.0.0
pydantic-settings==2.1.0
EOF

# Install dependencies
pip install -r requirements.txt
```

#### Create Main FastAPI Application

```bash
cat > main.py << 'EOF'
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any
import uvicorn

app = FastAPI(
    title="BioRisk Analyzer ML Service",
    description="AI-driven drug safety assessment system",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:80"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response Models
class CompoundData(BaseModel):
    smiles: str
    name: str
    cas_number: Optional[str] = None

class AnalysisRequest(BaseModel):
    compound_data: CompoundData
    biomarker_data: Optional[Dict[str, Any]] = None
    patient_context: Optional[Dict[str, Any]] = None
    analysis_options: Optional[Dict[str, bool]] = None

class AnalysisResponse(BaseModel):
    analysis_id: str
    status: str
    estimated_time: int
    message: str

@app.get("/")
async def root():
    return {
        "service": "BioRisk Analyzer ML Service",
        "status": "running",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/api/analyze", response_model=AnalysisResponse)
async def analyze_compound(request: AnalysisRequest):
    """
    Trigger full analysis pipeline for a compound
    """
    # TODO: Implement analysis logic
    return AnalysisResponse(
        analysis_id="temp-id-123",
        status="processing",
        estimated_time=25,
        message="Analysis started successfully"
    )

@app.get("/api/analysis/{analysis_id}")
async def get_analysis(analysis_id: str):
    """
    Get analysis results by ID
    """
    # TODO: Implement result retrieval
    return {
        "analysis_id": analysis_id,
        "status": "completed",
        "results": {}
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
EOF
```

#### Create Configuration File

```bash
cat > config.py << 'EOF'
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://biorisk_user:password@localhost:5432/biorisk"
    mongodb_url: str = "mongodb://localhost:27017"
    redis_url: str = "redis://localhost:6379"
    
    # API Keys
    chembl_api_key: Optional[str] = None
    etox_api_key: Optional[str] = None
    
    # LLM Configuration
    llm_model_path: str = "models/llama-2-7b"
    llm_max_tokens: int = 2000
    llm_temperature: float = 0.7
    
    # Application
    debug: bool = False
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"

settings = Settings()
EOF
```

### Step 4: Initialize Authentication Service

```bash
cd ../auth-service

# Initialize Node.js project
npm init -y

# Install dependencies
npm install express jsonwebtoken bcryptjs pg dotenv cors helmet express-validator

# Install dev dependencies
npm install --save-dev nodemon typescript @types/node @types/express @types/jsonwebtoken @types/bcryptjs

# Initialize TypeScript
npx tsc --init
```

#### Create Express Server

```bash
cat > server.js << 'EOF'
const express = require('express');
const cors = require('cors');
const helmet = require('helmet');
const dotenv = require('dotenv');

dotenv.config();

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(helmet());
app.use(cors());
app.use(express.json());

// Routes
app.get('/', (req, res) => {
  res.json({
    service: 'BioRisk Analyzer Auth Service',
    status: 'running',
    version: '1.0.0'
  });
});

app.get('/health', (req, res) => {
  res.json({ status: 'healthy' });
});

// TODO: Add authentication routes

app.listen(PORT, () => {
  console.log(`Auth service running on port ${PORT}`);
});
EOF
```

### Step 5: Initialize Frontend

```bash
cd ../../frontend

# Create React app with TypeScript
npx create-react-app . --template typescript

# Install additional dependencies
npm install axios react-router-dom plotly.js react-plotly.js
npm install --save-dev @types/react-router-dom @types/plotly.js
```

### Step 6: Set Up Database

#### PostgreSQL Setup

```sql
-- Create database and user
CREATE DATABASE biorisk;
CREATE USER biorisk_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE biorisk TO biorisk_user;

-- Connect to database
\c biorisk

-- Create tables (from Technical-Specifications.md)
-- Copy the SQL schema from the technical specs
```

#### Create Migration Script

```bash
cd ../database/migrations

cat > 001_initial_schema.sql << 'EOF'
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

-- Add other tables from technical specs...
EOF
```

---

## Phase 2: Implement Core Features (Weeks 2-7)

### Step 7: Implement Base Agent Class

```bash
cd ../../backend/ml-service/agents

cat > base_agent.py << 'EOF'
from abc import ABC, abstractmethod
from typing import Dict, Any
import logging

class BaseAgent(ABC):
    """Base class for all prediction agents"""
    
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
            self.logger.info(f"Starting analysis with {self.__class__.__name__}")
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
EOF
```

### Step 8: Implement Toxicity Agent

```bash
cat > toxicity_agent.py << 'EOF'
import torch
from rdkit import Chem
from rdkit.Chem import Descriptors
from typing import Dict, Any
from .base_agent import BaseAgent

class ToxicityAgent(BaseAgent):
    """Agent for predicting organ-specific toxicity"""
    
    def load_model(self):
        """Load toxicity prediction model"""
        # TODO: Load actual trained model
        self.logger.info(f"Loading model from {self.model_path}")
        # self.model = torch.load(self.model_path)
        # self.model.eval()
        pass
        
    def preprocess(self, input_data: Dict[str, Any]) -> torch.Tensor:
        """Convert SMILES to molecular features"""
        smiles = input_data.get("compound_data", {}).get("smiles")
        
        if not smiles:
            raise ValueError("SMILES notation is required")
        
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            raise ValueError("Invalid SMILES notation")
        
        # Extract molecular descriptors
        features = [
            Descriptors.MolWt(mol),
            Descriptors.MolLogP(mol),
            Descriptors.NumHDonors(mol),
            Descriptors.NumHAcceptors(mol),
            Descriptors.TPSA(mol),
            Descriptors.NumRotatableBonds(mol),
            Descriptors.NumAromaticRings(mol),
        ]
        
        return torch.tensor(features, dtype=torch.float32)
    
    def predict(self, processed_data: torch.Tensor) -> Dict[str, float]:
        """Predict organ-specific toxicity"""
        # TODO: Use actual model for prediction
        # For now, return mock predictions
        return {
            "hepatotoxicity": 0.65,
            "cardiotoxicity": 0.23,
            "nephrotoxicity": 0.41,
            "neurotoxicity": 0.18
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
                "confidence": 0.85
            }
        
        return results
EOF
```

### Step 9: Create React Components

```bash
cd ../../../frontend/src/components

# Create InputForm directory
mkdir InputForm
cd InputForm

cat > CompoundInput.tsx << 'EOF'
import React, { useState } from 'react';
import './CompoundInput.css';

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

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(formData);
  };

  return (
    <form onSubmit={handleSubmit} className="compound-input-form">
      <h2>Compound Analysis</h2>
      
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
        <small>Enter the SMILES notation of the compound</small>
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
EOF
```

---

## Phase 3: Testing & Integration (Weeks 8-13)

### Step 10: Set Up Testing Framework

#### Backend Tests

```bash
cd ../../../backend/ml-service

# Install testing dependencies
pip install pytest pytest-asyncio pytest-cov httpx

# Create test directory
mkdir -p tests

cat > tests/test_toxicity_agent.py << 'EOF'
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
EOF
```

#### Frontend Tests

```bash
cd ../../frontend

# Install testing dependencies
npm install --save-dev @testing-library/react @testing-library/jest-dom @testing-library/user-event

cat > src/components/InputForm/CompoundInput.test.tsx << 'EOF'
import { render, screen, fireEvent } from '@testing-library/react';
import { CompoundInput } from './CompoundInput';

describe('CompoundInput', () => {
  it('renders input fields', () => {
    render(<CompoundInput onSubmit={jest.fn()} />);
    
    expect(screen.getByLabelText(/SMILES Notation/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Compound Name/i)).toBeInTheDocument();
  });

  it('calls onSubmit with form data', () => {
    const onSubmit = jest.fn();
    render(<CompoundInput onSubmit={onSubmit} />);
    
    const smilesInput = screen.getByLabelText(/SMILES Notation/i);
    const nameInput = screen.getByLabelText(/Compound Name/i);
    
    fireEvent.change(smilesInput, { target: { value: 'CC(C)C' } });
    fireEvent.change(nameInput, { target: { value: 'Test Compound' } });
    
    const submitButton = screen.getByText(/Analyze Compound/i);
    fireEvent.click(submitButton);
    
    expect(onSubmit).toHaveBeenCalledWith({
      smiles: 'CC(C)C',
      name: 'Test Compound',
      casNumber: ''
    });
  });
});
EOF
```

---

## Phase 4: Deployment (Week 14)

### Step 11: Create Docker Configuration

```bash
cd ../../docker

# ML Service Dockerfile
cat > Dockerfile.ml-service << 'EOF'
FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY backend/ml-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY backend/ml-service/ .

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
EOF

# Frontend Dockerfile
cat > Dockerfile.frontend << 'EOF'
FROM node:18-alpine as build

WORKDIR /app

# Copy package files
COPY frontend/package*.json ./
RUN npm install

# Copy source code
COPY frontend/ .

# Build application
RUN npm run build

# Production stage
FROM nginx:alpine
COPY --from=build /app/build /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
EOF
```

### Step 12: Create Environment Configuration

```bash
cd ..

cat > .env.example << 'EOF'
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
EOF
```

---

## Running the Application

### Development Mode

#### Start Backend Services

```bash
# Terminal 1: ML Service
cd backend/ml-service
source venv/bin/activate  # or venv\Scripts\activate on Windows
python main.py

# Terminal 2: Auth Service
cd backend/auth-service
npm run dev

# Terminal 3: Frontend
cd frontend
npm start
```

#### Start Databases

```bash
# PostgreSQL (if not running as service)
pg_ctl -D /usr/local/var/postgres start

# MongoDB (if not running as service)
mongod --dbpath /path/to/data/db

# Redis (if not running as service)
redis-server
```

### Production Mode (Docker)

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

---

## Verification Steps

### 1. Check Backend Services

```bash
# ML Service
curl http://localhost:8000/health

# Auth Service
curl http://localhost:3000/health
```

### 2. Check Frontend

Open browser and navigate to `http://localhost:3000`

### 3. Run Tests

```bash
# Backend tests
cd backend/ml-service
pytest

# Frontend tests
cd frontend
npm test
```

---

## Next Steps

1. **Implement ML Models:** Train and integrate actual toxicity, ADR, and DDI models
2. **Add Authentication:** Complete user registration and login flows
3. **Integrate LLM:** Set up and configure the LLM reasoning agent
4. **Add Visualizations:** Implement Plotly charts and dashboards
5. **Data Integration:** Connect to biomedical databases
6. **Performance Optimization:** Add caching and async processing
7. **Security Hardening:** Implement rate limiting and input validation
8. **Documentation:** Complete API docs and user guides

---

## Troubleshooting

### Common Issues

#### Port Already in Use
```bash
# Find process using port
lsof -i :8000  # Linux/Mac
netstat -ano | findstr :8000  # Windows

# Kill process
kill -9 <PID>  # Linux/Mac
taskkill /PID <PID> /F  # Windows
```

#### Database Connection Issues
- Verify PostgreSQL is running
- Check connection string in `.env`
- Ensure database and user exist

#### Module Not Found
```bash
# Reinstall dependencies
pip install -r requirements.txt  # Python
npm install  # Node.js
```

---

## Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [React Documentation](https://react.dev/)
- [PyTorch Documentation](https://pytorch.org/docs/)
- [RDKit Documentation](https://www.rdkit.org/docs/)
- [Guardrails AI Documentation](https://www.guardrailsai.com/docs)

---

## Support

For issues and questions:
1. Check the documentation in `/docs`
2. Review the technical specifications
3. Open an issue on GitHub
4. Contact the development team

---

This implementation guide provides a comprehensive roadmap for building the BioRisk Analyzer system from scratch. Follow each phase sequentially for best results.