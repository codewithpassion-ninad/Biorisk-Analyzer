import { useEffect, useState } from 'react';
import { mlAPI } from '../services/api';

interface AnalysisResultsProps {
  token: string;
  refresh: number;
}

interface Analysis {
  analysis_id: string;
  status: string;
  compound_name: string;
  created_at: string;
}

export default function AnalysisResults({ token, refresh }: AnalysisResultsProps) {
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [selectedAnalysis, setSelectedAnalysis] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchResults();
  }, [refresh]);

  const fetchResults = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await mlAPI.getAnalysisHistory(token);
      setAnalyses(data.analyses || []);
    } catch (err: any) {
      setError(err.response?.data?.message || 'Failed to fetch results');
    } finally {
      setLoading(false);
    }
  };

  const fetchAnalysisDetails = async (analysisId: string) => {
    try {
      const data = await mlAPI.getAnalysis(analysisId, token);
      setSelectedAnalysis(data);
    } catch (err: any) {
      setError(err.response?.data?.message || 'Failed to fetch analysis details');
    }
  };

  const getRiskColor = (level: string) => {
    switch (level?.toLowerCase()) {
      case 'low':
        return 'from-green-500 to-emerald-500';
      case 'moderate':
        return 'from-yellow-500 to-orange-500';
      case 'high':
        return 'from-orange-500 to-red-500';
      case 'critical':
        return 'from-red-500 to-pink-500';
      default:
        return 'from-gray-500 to-gray-600';
    }
  };

  const getRiskIcon = (level: string) => {
    switch (level?.toLowerCase()) {
      case 'low':
        return '✅';
      case 'moderate':
        return '⚠️';
      case 'high':
        return '🔴';
      case 'critical':
        return '🚨';
      default:
        return '❓';
    }
  };

  if (loading) {
    return (
      <div className="glass-card p-12">
        <div className="flex flex-col items-center justify-center space-y-4">
          <div className="relative">
            <div className="w-16 h-16 border-4 border-purple-500/30 border-t-purple-500 rounded-full animate-spin"></div>
            <div className="absolute inset-0 w-16 h-16 border-4 border-blue-500/30 border-t-blue-500 rounded-full animate-spin" style={{ animationDirection: 'reverse', animationDuration: '1s' }}></div>
          </div>
          <p className="text-gray-400">Loading analysis results...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="glass-card p-8">
        <div className="bg-red-500/10 border border-red-500/50 rounded-xl p-6 text-center">
          <svg className="w-12 h-12 text-red-400 mx-auto mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <p className="text-red-400 font-semibold">{error}</p>
        </div>
      </div>
    );
  }

  if (analyses.length === 0) {
    return (
      <div className="glass-card p-12">
        <div className="text-center">
          <div className="inline-block p-6 glass-card mb-6 animate-float">
            <svg className="w-20 h-20 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          </div>
          <h3 className="text-2xl font-bold text-white mb-2">No Analysis Yet</h3>
          <p className="text-gray-400 mb-6">Start by analyzing your first drug compound</p>
          <button className="btn-primary">
            Start New Analysis
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Analysis History</h2>
          <p className="text-gray-400 text-sm">View and manage your drug safety assessments</p>
        </div>
        <div className="badge-info">
          {analyses.length} {analyses.length === 1 ? 'Analysis' : 'Analyses'}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6">
        {analyses.map((analysis) => (
          <div key={analysis.analysis_id} className="glass-card-hover p-6">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-4">
              <div className="flex items-center space-x-4">
                <div className="p-3 bg-gradient-to-r from-purple-600 to-blue-600 rounded-xl">
                  <svg className="w-6 h-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
                  </svg>
                </div>
                <div>
                  <h3 className="text-xl font-bold text-white">{analysis.compound_name}</h3>
                  <div className="flex items-center space-x-4 mt-1">
                    <p className="text-gray-400 text-sm flex items-center">
                      <svg className="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                      {new Date(analysis.created_at).toLocaleString()}
                    </p>
                    <p className="text-gray-500 text-xs font-mono">
                      ID: {analysis.analysis_id.substring(0, 8)}...
                    </p>
                  </div>
                </div>
              </div>
              <div className="flex items-center space-x-3">
                {analysis.status === 'completed' && (
                  <span className="badge-success">Completed</span>
                )}
                {analysis.status === 'processing' && (
                  <span className="badge-info animate-pulse">Processing</span>
                )}
                {analysis.status === 'failed' && (
                  <span className="badge-danger">Failed</span>
                )}
                {analysis.status === 'pending' && (
                  <span className="badge-warning">Pending</span>
                )}
                {analysis.status === 'completed' && (
                  <button
                    onClick={() => fetchAnalysisDetails(analysis.analysis_id)}
                    className="btn-secondary"
                  >
                    <svg className="w-5 h-5 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                    </svg>
                    View Details
                  </button>
                )}
              </div>
            </div>

            {selectedAnalysis && selectedAnalysis.analysis_id === analysis.analysis_id && (
              <div className="mt-6 pt-6 border-t border-white/10 space-y-6">
                {selectedAnalysis.results && (
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    {/* Toxicity */}
                    {selectedAnalysis.results.toxicity_result && (
                      <div className="stat-card">
                        <div className="flex items-center justify-between mb-4">
                          <h4 className="text-white font-bold flex items-center">
                            <span className="text-2xl mr-2">🧪</span>
                            Toxicity
                          </h4>
                          <span className={`px-3 py-1 rounded-full text-xs font-bold bg-gradient-to-r ${getRiskColor(selectedAnalysis.results.toxicity_result.overall_risk)}`}>
                            {getRiskIcon(selectedAnalysis.results.toxicity_result.overall_risk)} {selectedAnalysis.results.toxicity_result.overall_risk?.toUpperCase()}
                          </span>
                        </div>
                        <div className="space-y-3">
                          {selectedAnalysis.results.toxicity_result.hepatotoxicity && (
                            <div className="flex justify-between items-center">
                              <span className="text-gray-400 text-sm">Hepatotoxicity</span>
                              <span className={`px-2 py-1 rounded text-xs font-semibold bg-gradient-to-r ${getRiskColor(selectedAnalysis.results.toxicity_result.hepatotoxicity.risk_level)}`}>
                                {selectedAnalysis.results.toxicity_result.hepatotoxicity.risk_level}
                              </span>
                            </div>
                          )}
                          {selectedAnalysis.results.toxicity_result.cardiotoxicity && (
                            <div className="flex justify-between items-center">
                              <span className="text-gray-400 text-sm">Cardiotoxicity</span>
                              <span className={`px-2 py-1 rounded text-xs font-semibold bg-gradient-to-r ${getRiskColor(selectedAnalysis.results.toxicity_result.cardiotoxicity.risk_level)}`}>
                                {selectedAnalysis.results.toxicity_result.cardiotoxicity.risk_level}
                              </span>
                            </div>
                          )}
                        </div>
                      </div>
                    )}

                    {/* ADR */}
                    {selectedAnalysis.results.adr_result && (
                      <div className="stat-card">
                        <div className="flex items-center justify-between mb-4">
                          <h4 className="text-white font-bold flex items-center">
                            <span className="text-2xl mr-2">⚠️</span>
                            ADR
                          </h4>
                          <span className={`px-3 py-1 rounded-full text-xs font-bold bg-gradient-to-r ${getRiskColor(selectedAnalysis.results.adr_result.overall_risk)}`}>
                            {getRiskIcon(selectedAnalysis.results.adr_result.overall_risk)} {selectedAnalysis.results.adr_result.overall_risk?.toUpperCase()}
                          </span>
                        </div>
                        <div className="space-y-2">
                          <p className="text-gray-400 text-sm">
                            Top Risks: <span className="text-white font-semibold">{selectedAnalysis.results.adr_result.top_risks?.length || 0}</span>
                          </p>
                          {selectedAnalysis.results.adr_result.top_risks?.slice(0, 3).map((risk: string, idx: number) => (
                            <div key={idx} className="text-gray-300 text-xs flex items-start">
                              <span className="text-purple-400 mr-2">•</span>
                              <span>{risk}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* DDI */}
                    {selectedAnalysis.results.ddi_result && (
                      <div className="stat-card">
                        <div className="flex items-center justify-between mb-4">
                          <h4 className="text-white font-bold flex items-center">
                            <span className="text-2xl mr-2">💊</span>
                            DDI
                          </h4>
                          <span className={`px-3 py-1 rounded-full text-xs font-bold bg-gradient-to-r ${getRiskColor(selectedAnalysis.results.ddi_result.overall_risk)}`}>
                            {getRiskIcon(selectedAnalysis.results.ddi_result.overall_risk)} {selectedAnalysis.results.ddi_result.overall_risk?.toUpperCase()}
                          </span>
                        </div>
                        <div className="space-y-2">
                          <p className="text-gray-400 text-sm">
                            Interactions: <span className="text-white font-semibold">{selectedAnalysis.results.ddi_result.interactions?.length || 0}</span>
                          </p>
                          <p className="text-gray-400 text-sm">
                            High Risk: <span className="text-red-400 font-semibold">{selectedAnalysis.results.ddi_result.high_risk_count || 0}</span>
                          </p>
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {selectedAnalysis.llm_report && (
                  <div className="glass-card p-8 bg-gradient-to-br from-purple-900/20 to-blue-900/20">
                    <div className="flex items-center justify-between mb-6">
                      <h4 className="text-2xl font-bold gradient-text flex items-center">
                        <div className="p-2 bg-gradient-to-r from-purple-600 to-blue-600 rounded-lg mr-3">
                          <svg className="w-6 h-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                          </svg>
                        </div>
                        AI-Generated Safety Report
                      </h4>
                      <span className="badge-info">IBM Watson AI</span>
                    </div>
                    
                    <div className="bg-white/5 rounded-xl p-6 border border-white/10">
                      <div className="prose prose-lg max-w-none">
                        {selectedAnalysis.llm_report.split('\n\n').map((paragraph: string, idx: number) => {
                          // Check if it's a heading (starts with ##)
                          if (paragraph.startsWith('##')) {
                            return (
                              <h3 key={idx} className="text-xl font-bold text-white mt-6 mb-3 flex items-center">
                                <span className="w-2 h-2 bg-gradient-to-r from-purple-500 to-blue-500 rounded-full mr-3"></span>
                                {paragraph.replace('##', '').trim()}
                              </h3>
                            );
                          }
                          // Check if it's a bullet point
                          else if (paragraph.trim().startsWith('-') || paragraph.trim().startsWith('•')) {
                            return (
                              <div key={idx} className="ml-4 my-2">
                                {paragraph.split('\n').map((line: string, lineIdx: number) => (
                                  <div key={lineIdx} className="flex items-start mb-2">
                                    <svg className="w-4 h-4 text-purple-400 mr-3 mt-1 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                                      <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                                    </svg>
                                    <span className="text-gray-200 text-base leading-relaxed">
                                      {line.replace(/^[-•]\s*/, '')}
                                    </span>
                                  </div>
                                ))}
                              </div>
                            );
                          }
                          // Check if it's a section with bold text (contains **)
                          else if (paragraph.includes('**')) {
                            const parts = paragraph.split('**');
                            return (
                              <p key={idx} className="text-gray-200 text-base leading-relaxed mb-4">
                                {parts.map((part: string, partIdx: number) =>
                                  partIdx % 2 === 1 ? (
                                    <strong key={partIdx} className="text-white font-bold">{part}</strong>
                                  ) : (
                                    <span key={partIdx}>{part}</span>
                                  )
                                )}
                              </p>
                            );
                          }
                          // Regular paragraph
                          else if (paragraph.trim()) {
                            return (
                              <p key={idx} className="text-gray-200 text-base leading-relaxed mb-4">
                                {paragraph}
                              </p>
                            );
                          }
                          return null;
                        })}
                      </div>
                    </div>
                    
                    <div className="mt-6 flex items-center justify-between text-sm">
                      <div className="flex items-center text-gray-400">
                        <svg className="w-4 h-4 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                        </svg>
                        Generated by IBM Watson AI
                      </div>
                      <div className="flex items-center text-gray-400">
                        <svg className="w-4 h-4 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                        </svg>
                        {new Date(selectedAnalysis.created_at).toLocaleString()}
                      </div>
                    </div>
                  </div>
                )}

                {selectedAnalysis.recommendations && selectedAnalysis.recommendations.length > 0 && (
                  <div className="glass-card p-6">
                    <h4 className="text-white font-bold mb-4 flex items-center">
                      <svg className="w-6 h-6 mr-2 text-blue-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
                      </svg>
                      Clinical Recommendations
                    </h4>
                    <ul className="space-y-2">
                      {selectedAnalysis.recommendations.map((rec: string, idx: number) => (
                        <li key={idx} className="flex items-start text-gray-300 text-sm">
                          <svg className="w-5 h-5 text-green-400 mr-2 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                          </svg>
                          <span>{rec}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

// Made with Bob
