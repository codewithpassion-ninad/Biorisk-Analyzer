export interface User {
  id: string;
  email: string;
  name: string;
}

export interface AuthResponse {
  token: string;
  user: User;
}

export interface DrugAnalysisRequest {
  drug_name: string;
  smiles: string;
  analysis_types?: string[];
}

export interface ToxicityResult {
  prediction: string;
  confidence: number;
  risk_level: 'low' | 'medium' | 'high';
}

export interface ADRResult {
  adverse_reactions: string[];
  severity: string;
  frequency: string;
}

export interface DDIResult {
  interactions: Array<{
    drug: string;
    severity: string;
    description: string;
  }>;
}

export interface AnalysisResult {
  id: string;
  drug_name: string;
  smiles: string;
  toxicity?: ToxicityResult;
  adr?: ADRResult;
  ddi?: DDIResult;
  created_at: string;
  status: 'pending' | 'completed' | 'failed';
}

export interface AnalysisHistory {
  analyses: AnalysisResult[];
  total: number;
}

// Made with Bob
