import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Loader2, AlertCircle, SlidersHorizontal } from 'lucide-react';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
import AnalysisStepper from '../components/analysis/AnalysisStepper';
import { useAnalysis } from '../context/AnalysisContext';
import { algorithmService } from '../services/algorithmService';

export const Comparison = () => {
  const navigate = useNavigate();
  const { paperA, paperB, targetRefs, latestAnalysis, setLatestAnalysis } = useAnalysis();

  const [analysis, setAnalysis] = useState(latestAnalysis);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [showWeights, setShowWeights] = useState(false);
  const [weights, setWeights] = useState({
    equation_similarity: 0.30,
    update_rule_similarity: 0.25,
    search_mechanism_similarity: 0.20,
    operator_similarity: 0.10,
    parameter_strategy_similarity: 0.10,
    workflow_similarity: 0.05,
  });

  const runComparison = async (customWeights = weights) => {
    if (!paperA) return;
    setLoading(true);
    setError('');
    try {
      const payload = {
        paper_a_id: paperA.id,
        paper_b_id: paperB ? paperB.id : null,
        reference_codes: paperB ? [] : targetRefs,
        weights: customWeights,
      };
      const res = await algorithmService.comparePapers(payload);
      setAnalysis(res);
      setLatestAnalysis(res);
    } catch (err) {
      setError(err.message || 'Comparison failed.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (paperA && (!analysis || analysis.paper_a_id !== paperA.id)) {
      runComparison();
    }
  }, [paperA?.id, paperB?.id]);

  if (!paperA) {
    return (
      <div className="space-y-6">
        <AnalysisStepper currentStep={4} />
        <Card bodyClassName="p-8 text-center space-y-3">
          <h2 className="text-base font-bold text-slate-900">No algorithm selected for comparison</h2>
          <p className="text-xs text-slate-500">
            Upload a research paper or enter update equations first to run symbolic and structural comparison.
          </p>
          <Button variant="primary" size="sm" onClick={() => navigate('/algorithms/new')}>
            Go to Add algorithm
          </Button>
        </Card>
      </div>
    );
  }

  const otherRefs = analysis?.other_references_checked || [];
  const dimensions12 = analysis?.dimensions_12 || [];

  return (
    <div className="space-y-6">
      <AnalysisStepper currentStep={4} />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-slate-900">
            {paperA.short_code} compared with{' '}
            {paperB ? paperB.short_code : (analysis?.compared_references || targetRefs).join(', ')}
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            12-dimension structural and SymPy symbolic comparison
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <Button
            variant="outline"
            size="sm"
            icon={SlidersHorizontal}
            onClick={() => setShowWeights((s) => !s)}
          >
            Weights
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => navigate('/algorithms/new')}
          >
            Change inputs
          </Button>
          {analysis && (
            <Button
              variant="primary"
              size="sm"
              onClick={() => navigate(`/results/${analysis.report_code}`)}
            >
              View equivalence result
            </Button>
          )}
        </div>
      </div>

      {showWeights && (
        <Card title="Configurable similarity weights" bodyClassName="p-4 space-y-3">
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 text-xs">
            {[
              ['equation_similarity', 'Equations'],
              ['update_rule_similarity', 'Update rule'],
              ['search_mechanism_similarity', 'Search mech.'],
              ['operator_similarity', 'Operators'],
              ['parameter_strategy_similarity', 'Parameters'],
              ['workflow_similarity', 'Workflow'],
            ].map(([key, label]) => (
              <div key={key}>
                <label className="block text-[11px] font-semibold text-slate-600 mb-1">{label}</label>
                <input
                  type="number"
                  step="0.05"
                  min="0"
                  max="1"
                  value={weights[key]}
                  onChange={(e) =>
                    setWeights({ ...weights, [key]: parseFloat(e.target.value) || 0 })
                  }
                  className="w-full px-2.5 py-1.5 border border-slate-300 rounded font-mono text-xs"
                />
              </div>
            ))}
          </div>
          <div className="flex justify-end">
            <Button variant="primary" size="xs" disabled={loading} onClick={() => runComparison(weights)}>
              Recalculate similarity
            </Button>
          </div>
        </Card>
      )}

      {error && (
        <div className="flex items-center gap-2 p-3 rounded-md bg-rose-50 border border-rose-200 text-xs text-rose-800">
          <AlertCircle className="w-4 h-4 shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <Card bodyClassName="p-12 flex items-center justify-center text-xs text-slate-500 gap-2">
          <Loader2 className="w-5 h-5 animate-spin text-blue-600" />
          <span>Running SymPy symbolic normalization and 12-dimension structural comparison...</span>
        </Card>
      ) : analysis ? (
        <>
          {/* Summary Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card bodyClassName="p-3.5 bg-blue-50/40 border-blue-200">
              <span className="text-[11px] font-semibold text-blue-800 uppercase tracking-wider block">
                Input algorithm
              </span>
              <div className="text-lg font-bold text-slate-900 mt-1">{paperA.short_code}</div>
              <span className="text-xs text-slate-500 mt-0.5 block">
                {(paperA.equations || []).length} equation(s) · {paperA.category}
              </span>
            </Card>

            {otherRefs.slice(0, 3).map((ref, idx) => (
              <Card key={ref.algorithm} bodyClassName="p-3.5">
                <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider block">
                  Target {idx + 1} · {ref.similarity.toFixed(2)}
                </span>
                <div className="text-lg font-bold text-slate-900 mt-1">{ref.algorithm}</div>
                <div className="mt-1">
                  <Badge variant={ref.category} size="xs">{ref.category}</Badge>
                </div>
              </Card>
            ))}
          </div>

          {/* 12-Dimension Comparison Matrix */}
          <Card
            title={`Comparison matrix · ${paperA.short_code} vs ${analysis.paper_b?.short_code || 'Primary Match'}`}
            action={
              <span className="text-xs text-slate-500">
                <span className="text-emerald-700 font-semibold">≥ 0.75 match</span> ·{' '}
                <span className="text-amber-700 font-semibold">0.45–0.74 partial</span> ·{' '}
                <span className="text-rose-600 font-semibold">&lt; 0.45 different</span>
              </span>
            }
            bodyClassName="p-0 overflow-x-auto"
          >
            <table className="w-full text-left text-xs border-collapse min-w-[640px]">
              <thead>
                <tr className="border-b border-slate-200/80 bg-slate-50 text-slate-500 font-semibold">
                  <th className="px-4 py-2.5 w-1/4">Dimension</th>
                  <th className="px-4 py-2.5 w-1/6">Score</th>
                  <th className="px-4 py-2.5">Comparison Evidence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {dimensions12.map((row, idx) => (
                  <tr key={idx} className="hover:bg-slate-50/60">
                    <td className="px-4 py-3 font-semibold text-slate-900">{row.dimension}</td>
                    <td className="px-4 py-3 font-mono font-semibold">
                      <span
                        className={
                          row.score >= 0.75
                            ? 'text-emerald-700'
                            : row.score >= 0.45
                            ? 'text-amber-700'
                            : 'text-rose-600'
                        }
                      >
                        {row.score.toFixed(2)}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{row.detail}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>

          {/* Equation Alignment */}
          <Card
            title={`Equation alignment · ${paperA.short_code} vs ${analysis.paper_b?.short_code || ''}`}
            bodyClassName="p-4 space-y-3"
          >
            {[...(analysis.matching_equations || []), ...(analysis.different_equations || [])].length === 0 ? (
              <p className="text-xs text-slate-500">No comparable equations available.</p>
            ) : (
              [...(analysis.matching_equations || []), ...(analysis.different_equations || [])].map((pair, idx) => (
                <div key={idx} className="p-3 rounded-md border border-slate-200 bg-slate-50/70 space-y-2 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <Badge variant={pair.algebraically_equivalent ? 'very high' : pair.similarity >= 0.7 ? 'moderate' : 'low'} size="xs">
                      {pair.algebraically_equivalent ? 'Algebraically Equivalent' : `Similarity ${pair.similarity.toFixed(2)}`}
                    </Badge>
                    <span className="text-[11px] text-slate-500">{pair.reason}</span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 font-mono text-[11px]">
                    <div className="p-2 bg-white rounded border border-slate-200">
                      <span className="text-slate-400 block mb-0.5">{paperA.short_code}:</span>
                      <span className="text-slate-900 break-all">{pair.equation_a}</span>
                    </div>
                    <div className="p-2 bg-white rounded border border-slate-200">
                      <span className="text-slate-400 block mb-0.5">{analysis.paper_b?.short_code || 'Target'}:</span>
                      <span className="text-slate-900 break-all">{pair.equation_b || 'No matching equation'}</span>
                    </div>
                  </div>
                </div>
              ))
            )}
          </Card>
        </>
      ) : null}
    </div>
  );
};

export default Comparison;
