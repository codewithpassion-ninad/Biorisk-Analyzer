import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '';

// Auth API
export const authAPI = {
  register: async (data: { email: string; password: string; full_name: string }) => {
    const response = await axios.post(`${API_BASE_URL}/api/auth/register`, data);
    return response.data;
  },
  
  login: async (data: { email: string; password: string }) => {
    const response = await axios.post(`${API_BASE_URL}/api/auth/login`, data);
    return response.data;
  },
  
  getProfile: async (token: string) => {
    const response = await axios.get(`${API_BASE_URL}/api/auth/profile`, {
      headers: { Authorization: `Bearer ${token}` }
    });
    return response.data;
  }
};

// ML Service API
export const mlAPI = {
  analyzeDrug: async (data: { 
    drug_name: string; 
    smiles: string;
    analysis_types?: {
      toxicity?: boolean;
      adr?: boolean;
      ddi?: boolean;
    };
  }, token: string) => {
    // Transform frontend data to backend schema
    const requestData = {
      compound_data: {
        name: data.drug_name,
        smiles: data.smiles
      },
      analysis_options: {
        include_toxicity: data.analysis_types?.toxicity ?? true,
        include_adr: data.analysis_types?.adr ?? true,
        include_ddi: data.analysis_types?.ddi ?? true,
        generate_report: true
      }
    };

    const response = await axios.post(`${API_BASE_URL}/api/ml/api/analyze`, requestData, {
      headers: { Authorization: `Bearer ${token}` }
    });
    return response.data;
  },
  
  getAnalysis: async (analysisId: string, token: string) => {
    const response = await axios.get(`${API_BASE_URL}/api/ml/api/analysis/${analysisId}`, {
      headers: { Authorization: `Bearer ${token}` }
    });
    return response.data;
  },
  
  getAnalysisHistory: async (token: string) => {
    const response = await axios.get(`${API_BASE_URL}/api/ml/api/analysis`, {
      headers: { Authorization: `Bearer ${token}` }
    });
    return response.data;
  },
  
  healthCheck: async () => {
    const response = await axios.get(`${API_BASE_URL}/api/ml/health`);
    return response.data;
  }
};

export default { authAPI, mlAPI };

// Made with Bob
