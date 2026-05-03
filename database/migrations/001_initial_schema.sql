-- BioRisk Analyzer Database Schema
-- PostgreSQL 14+

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    role VARCHAR(50) DEFAULT 'user' CHECK (role IN ('user', 'admin', 'researcher')),
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP
);

-- Create index on email for faster lookups
CREATE INDEX idx_users_email ON users(email);

-- Compounds table
CREATE TABLE IF NOT EXISTS compounds (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    smiles TEXT NOT NULL,
    cas_number VARCHAR(50),
    molecular_weight FLOAT,
    molecular_formula VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create index on SMILES for faster lookups
CREATE INDEX idx_compounds_smiles ON compounds(smiles);
CREATE INDEX idx_compounds_cas ON compounds(cas_number);

-- Analyses table
CREATE TABLE IF NOT EXISTS analyses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    compound_id UUID REFERENCES compounds(id) ON DELETE SET NULL,
    compound_name VARCHAR(255),
    compound_smiles TEXT,
    cas_number VARCHAR(50),
    status VARCHAR(50) DEFAULT 'pending' CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
    overall_risk VARCHAR(50) CHECK (overall_risk IN ('low', 'moderate', 'high', 'critical')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    error_message TEXT
);

-- Create indexes for analyses
CREATE INDEX idx_analyses_user_id ON analyses(user_id);
CREATE INDEX idx_analyses_status ON analyses(status);
CREATE INDEX idx_analyses_created_at ON analyses(created_at DESC);

-- Toxicity results table
CREATE TABLE IF NOT EXISTS toxicity_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    analysis_id UUID REFERENCES analyses(id) ON DELETE CASCADE,
    hepatotoxicity_score FLOAT CHECK (hepatotoxicity_score >= 0 AND hepatotoxicity_score <= 1),
    hepatotoxicity_risk VARCHAR(50),
    cardiotoxicity_score FLOAT CHECK (cardiotoxicity_score >= 0 AND cardiotoxicity_score <= 1),
    cardiotoxicity_risk VARCHAR(50),
    nephrotoxicity_score FLOAT CHECK (nephrotoxicity_score >= 0 AND nephrotoxicity_score <= 1),
    nephrotoxicity_risk VARCHAR(50),
    neurotoxicity_score FLOAT CHECK (neurotoxicity_score >= 0 AND neurotoxicity_score <= 1),
    neurotoxicity_risk VARCHAR(50),
    overall_risk VARCHAR(50),
    confidence FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_toxicity_analysis_id ON toxicity_results(analysis_id);

-- ADR (Adverse Drug Reactions) results table
CREATE TABLE IF NOT EXISTS adr_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    analysis_id UUID REFERENCES analyses(id) ON DELETE CASCADE,
    category VARCHAR(100),
    reaction VARCHAR(255),
    probability FLOAT CHECK (probability >= 0 AND probability <= 1),
    severity VARCHAR(50),
    confidence FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_adr_analysis_id ON adr_results(analysis_id);
CREATE INDEX idx_adr_severity ON adr_results(severity);

-- DDI (Drug-Drug Interactions) results table
CREATE TABLE IF NOT EXISTS ddi_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    analysis_id UUID REFERENCES analyses(id) ON DELETE CASCADE,
    drug_name VARCHAR(255),
    interaction_type VARCHAR(255),
    severity VARCHAR(50),
    probability FLOAT CHECK (probability >= 0 AND probability <= 1),
    mechanism TEXT,
    recommendation TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ddi_analysis_id ON ddi_results(analysis_id);
CREATE INDEX idx_ddi_severity ON ddi_results(severity);

-- LLM reports table
CREATE TABLE IF NOT EXISTS llm_reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    analysis_id UUID REFERENCES analyses(id) ON DELETE CASCADE,
    report_text TEXT NOT NULL,
    model_id VARCHAR(100),
    word_count INTEGER,
    character_count INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_llm_reports_analysis_id ON llm_reports(analysis_id);

-- Analysis recommendations table
CREATE TABLE IF NOT EXISTS analysis_recommendations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    analysis_id UUID REFERENCES analyses(id) ON DELETE CASCADE,
    recommendation TEXT NOT NULL,
    priority INTEGER DEFAULT 0,
    category VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_recommendations_analysis_id ON analysis_recommendations(analysis_id);

-- Audit log table
CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(100),
    resource_id UUID,
    details JSONB,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at DESC);
CREATE INDEX idx_audit_logs_action ON audit_logs(action);

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers for updated_at
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_compounds_updated_at BEFORE UPDATE ON compounds
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Create views for common queries

-- View: Recent analyses with user info
CREATE OR REPLACE VIEW recent_analyses AS
SELECT 
    a.id,
    a.compound_name,
    a.status,
    a.overall_risk,
    a.created_at,
    a.completed_at,
    u.email as user_email,
    u.full_name as user_name
FROM analyses a
LEFT JOIN users u ON a.user_id = u.id
ORDER BY a.created_at DESC;

-- View: Analysis summary with all results
CREATE OR REPLACE VIEW analysis_summary AS
SELECT 
    a.id as analysis_id,
    a.compound_name,
    a.status,
    a.overall_risk,
    a.created_at,
    t.overall_risk as toxicity_risk,
    COUNT(DISTINCT adr.id) as adr_count,
    COUNT(DISTINCT ddi.id) as ddi_count,
    lr.report_text IS NOT NULL as has_report
FROM analyses a
LEFT JOIN toxicity_results t ON a.id = t.analysis_id
LEFT JOIN adr_results adr ON a.id = adr.analysis_id
LEFT JOIN ddi_results ddi ON a.id = ddi.analysis_id
LEFT JOIN llm_reports lr ON a.id = lr.analysis_id
GROUP BY a.id, a.compound_name, a.status, a.overall_risk, a.created_at, t.overall_risk, lr.report_text;

-- Insert default admin user (password: admin123 - CHANGE IN PRODUCTION!)
-- Password hash for 'admin123' using bcrypt
INSERT INTO users (email, password_hash, full_name, role) 
VALUES (
    'admin@biorisk.com',
    '$2a$10$rXKvZpjzuaCXXOdVXz5Ziu8qvhpKX7KGKqVJ8h3qKqYqKqYqKqYqK',
    'System Administrator',
    'admin'
) ON CONFLICT (email) DO NOTHING;

-- Grant permissions (adjust as needed)
-- GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO biorisk_user;
-- GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO biorisk_user;

-- Made with Bob
