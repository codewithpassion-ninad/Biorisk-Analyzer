import { useState } from 'react';
import { mlAPI } from '../services/api';

interface DrugAnalysisProps {
  token: string;
  onAnalysisComplete: () => void;
}

export default function DrugAnalysis({ token, onAnalysisComplete }: DrugAnalysisProps) {
  const [drugName, setDrugName] = useState('');
  const [smiles, setSmiles] = useState('');
  const [analysisTypes, setAnalysisTypes] = useState({
    toxicity: true,
    adr: true,
    ddi: true,
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const exampleDrugs = [
    { name: 'Aspirin', smiles: 'CC(=O)Oc1ccccc1C(=O)O', icon: '💊' },
    { name: 'Ibuprofen', smiles: 'CC(C)Cc1ccc(cc1)C(C)C(=O)O', icon: '🔬' },
    { name: 'Paracetamol', smiles: 'CC(=O)Nc1ccc(O)cc1', icon: '⚕️' },
  ];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);

    try {
      await mlAPI.analyzeDrug(
        {
          drug_name: drugName,
          smiles: smiles,
          analysis_types: analysisTypes,
        },
        token
      );
      setSuccess('Analysis started successfully! Check history for results.');
      setDrugName('');
      setSmiles('');
      setTimeout(() => {
        onAnalysisComplete();
      }, 2000);
    } catch (err: any) {
      setError(err.response?.data?.message || 'Analysis failed');
    } finally {
      setLoading(false);
    }
  };

  const loadExample = (drug: typeof exampleDrugs[0]) => {
    setDrugName(drug.name);
    setSmiles(drug.smiles);
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Main Form */}
      <div className="lg:col-span-2">
        <div className="glass-card p-8">
          <div className="flex items-center space-x-3 mb-6">
            <div className="p-3 bg-gradient-to-r from-purple-600 to-blue-600 rounded-xl">
              <svg className="w-6 h-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
              </svg>
            </div>
            <div>
              <h2 className="text-2xl font-bold text-white">New Drug Analysis</h2>
              <p className="text-gray-400 text-sm">Comprehensive safety assessment</p>
            </div>
          </div>

          {error && (
            <div className="mb-6 p-4 rounded-xl bg-red-500/10 border border-red-500/50 backdrop-blur-sm animate-pulse">
              <p className="text-red-400 text-sm flex items-center">
                <svg className="w-5 h-5 mr-2" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                </svg>
                {error}
              </p>
            </div>
          )}

          {success && (
            <div className="mb-6 p-4 rounded-xl bg-green-500/10 border border-green-500/50 backdrop-blur-sm animate-pulse">
              <p className="text-green-400 text-sm flex items-center">
                <svg className="w-5 h-5 mr-2" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                </svg>
                {success}
              </p>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <label className="block text-sm font-semibold text-gray-300 mb-3">
                Drug Name
              </label>
              <input
                type="text"
                value={drugName}
                onChange={(e) => setDrugName(e.target.value)}
                placeholder="e.g., Aspirin"
                className="input-field text-lg"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-300 mb-3">
                SMILES Notation
              </label>
              <textarea
                value={smiles}
                onChange={(e) => setSmiles(e.target.value)}
                placeholder="e.g., CC(=O)Oc1ccccc1C(=O)O"
                className="input-field text-lg min-h-[100px] font-mono"
                required
              />
              <p className="text-gray-500 text-xs mt-2 flex items-center">
                <svg className="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                Enter the SMILES chemical structure notation
              </p>
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-300 mb-4">
                Analysis Types
              </label>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <label className="glass-card-hover p-4 cursor-pointer">
                  <div className="flex items-center space-x-3">
                    <input
                      type="checkbox"
                      checked={analysisTypes.toxicity}
                      onChange={(e) =>
                        setAnalysisTypes({ ...analysisTypes, toxicity: e.target.checked })
                      }
                      className="w-5 h-5 rounded border-gray-600 text-purple-600 focus:ring-purple-500"
                    />
                    <div>
                      <p className="text-white font-semibold">🧪 Toxicity</p>
                      <p className="text-gray-400 text-xs">Organ toxicity prediction</p>
                    </div>
                  </div>
                </label>
                <label className="glass-card-hover p-4 cursor-pointer">
                  <div className="flex items-center space-x-3">
                    <input
                      type="checkbox"
                      checked={analysisTypes.adr}
                      onChange={(e) =>
                        setAnalysisTypes({ ...analysisTypes, adr: e.target.checked })
                      }
                      className="w-5 h-5 rounded border-gray-600 text-purple-600 focus:ring-purple-500"
                    />
                    <div>
                      <p className="text-white font-semibold">⚠️ ADR</p>
                      <p className="text-gray-400 text-xs">Adverse reactions</p>
                    </div>
                  </div>
                </label>
                <label className="glass-card-hover p-4 cursor-pointer">
                  <div className="flex items-center space-x-3">
                    <input
                      type="checkbox"
                      checked={analysisTypes.ddi}
                      onChange={(e) =>
                        setAnalysisTypes({ ...analysisTypes, ddi: e.target.checked })
                      }
                      className="w-5 h-5 rounded border-gray-600 text-purple-600 focus:ring-purple-500"
                    />
                    <div>
                      <p className="text-white font-semibold">💊 DDI</p>
                      <p className="text-gray-400 text-xs">Drug interactions</p>
                    </div>
                  </div>
                </label>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="btn-primary w-full text-lg py-4"
            >
              {loading ? (
                <span className="flex items-center justify-center">
                  <svg className="animate-spin -ml-1 mr-3 h-6 w-6 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  Analyzing Drug...
                </span>
              ) : (
                <span className="flex items-center justify-center">
                  <svg className="w-6 h-6 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                  Start Analysis
                </span>
              )}
            </button>
          </form>
        </div>
      </div>

      {/* Sidebar */}
      <div className="space-y-6">
        {/* Example Drugs */}
        <div className="glass-card p-6">
          <h3 className="text-lg font-bold text-white mb-4 flex items-center">
            <svg className="w-5 h-5 mr-2 text-purple-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
            Quick Examples
          </h3>
          <div className="space-y-3">
            {exampleDrugs.map((drug) => (
              <button
                key={drug.name}
                onClick={() => loadExample(drug)}
                className="w-full glass-card-hover p-4 text-left"
              >
                <div className="flex items-center space-x-3">
                  <span className="text-2xl">{drug.icon}</span>
                  <div className="flex-1">
                    <p className="text-white font-semibold">{drug.name}</p>
                    <p className="text-gray-400 text-xs font-mono truncate">{drug.smiles}</p>
                  </div>
                  <svg className="w-5 h-5 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                  </svg>
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Info Card */}
        <div className="glass-card p-6">
          <h3 className="text-lg font-bold text-white mb-4 flex items-center">
            <svg className="w-5 h-5 mr-2 text-blue-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            Analysis Info
          </h3>
          <div className="space-y-3 text-sm text-gray-300">
            <div className="flex items-start space-x-2">
              <svg className="w-5 h-5 text-green-400 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
              </svg>
              <p>AI-powered predictions using advanced ML models</p>
            </div>
            <div className="flex items-start space-x-2">
              <svg className="w-5 h-5 text-green-400 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
              </svg>
              <p>Comprehensive safety assessment in ~25 seconds</p>
            </div>
            <div className="flex items-start space-x-2">
              <svg className="w-5 h-5 text-green-400 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
              </svg>
              <p>Detailed reports with actionable insights</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// Made with Bob
