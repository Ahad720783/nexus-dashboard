import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Loader2, AlertCircle, AlertTriangle } from 'lucide-react';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
import CalloutBox from '../components/ui/CalloutBox';
import AnalysisStepper from '../components/analysis/AnalysisStepper';
import { algorithmService } from '../services/algorithmService';

export const Result = () => {
  const navigate = useNavigate();
  const { id } = useParams();
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    algorithmService
      .getAnalysisResult(id)
      .then((res) => {
        if (active) {
          setAnalysis(res);
          setError('');
        }
      })
      .catch((err) => {
        if (active) setError(err.message || 'Analysis result not found.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [id]);

  if (loading) {
    return (
      <div className="p-12 flex items-center justify-center text-xs text-slate-500 gap-2">
        <Loader2 className="w-4 h-4 animate-spin" />
        <span>Loading analysis result...</span>
      </div>
    );
  }

  if (error || !analysis) {
    return (
      <div className="space-y-6">
        <AnalysisStepper currentStep={5} />
        <Card bodyClassName="p-8 text-center space-y-3">
          <AlertCircle className="w-6 h-6 text-rose-500 mx-auto" />
          <h2 className="text-base font-bold text-slate-900">Analysis result unavailable</h2>
          <p className="text-xs text-slate-500">{error || 'Run a comparison first or select one from History.'}</p>
          <div className="flex justify-center gap-2">
            <Button variant="outline" size="sm" onClick={() => navigate('/history')}>
              View history
            </Button>
            <Button variant="primary" size="sm" onClick={() => navigate('/algorithms/new')}>
              New analysis
            </Button>
          </div>
        </Card>
      </div>
    );
  }

  const paperACode = analysis.paper_a?.short_code || 'Paper A';
  const paperBCode = analysis.paper_b?.short_code || 'Paper B';

  return (
    <div className="space-y-6">
      <AnalysisStepper currentStep={5} />

      {/* Top Verdict Banner Card */}
      <Card bodyClassName="p-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2 max-w-2xl">
            <div className="flex items-center gap-2 flex-wrap">
              <Badge variant={analysis.novelty_classification}>
                {analysis.novelty_classification}
              </Badge>
              <span className="text-xs text-slate-400">
                Report {analysis.report_code} · Confidence {(analysis.confidence_score * 100).toFixed(0)}%
              </span>
            </div>

            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              {paperACode} vs {paperBCode}: {analysis.novelty_classification}
            </h1>

            <p className="text-xs text-slate-600 leading-relaxed">
              {analysis.novelty_explanation}
            </p>
          </div>

          <div className="text-right border-t md:border-t-0 md:border-l border-slate-200 pt-4 md:pt-0 md:pl-8 shrink-0">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 block">
              Overall similarity
            </span>
            <div className="text-4xl font-extrabold tracking-tight text-slate-900 my-0.5">
              {analysis.overall_similarity.toFixed(2)}
            </div>
            <span className="text-xs text-slate-400 block">
              against {paperBCode}
            </span>
          </div>
        </div>
      </Card>

      {analysis.warnings?.length > 0 && (
        <div className="flex items-start gap-2.5 p-3.5 rounded-md bg-amber-50 border border-amber-200 text-xs text-amber-900">
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-600" />
          <div className="space-y-1">
            <span className="font-semibold block">Confidence &amp; Extraction Warnings</span>
            {analysis.warnings.map((w, i) => (
              <p key={i}>{w}</p>
            ))}
          </div>
        </div>
      )}

      {/* Middle Row: Similarity by Dimension vs Matching / Differences */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <Card
          title="Similarity by dimension"
          action={
            <span className="text-[11px] text-slate-400">
              {paperACode} vs {paperBCode}
            </span>
          }
          bodyClassName="p-5 space-y-3"
        >
          {(analysis.dimension_scores || []).map((item) => {
            const pct = Math.round((item.score || 0) * 100);
            return (
              <div key={item.dimension} className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-slate-700 font-medium">{item.dimension}</span>
                  <span className="font-mono text-slate-900 font-semibold">
                    {(item.score || 0).toFixed(2)}
                  </span>
                </div>
                <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                  <div
                    style={{ width: `${pct}%` }}
                    className={`h-full rounded-full ${
                      item.isAmber ? 'bg-amber-600' : 'bg-blue-600'
                    }`}
                  />
                </div>
              </div>
            );
          })}
        </Card>

        <div className="space-y-5">
          <Card title="Structural & operator matches" bodyClassName="p-4 space-y-3">
            {analysis.matching_operators?.length > 0 && (
              <div className="text-xs">
                <span className="font-semibold text-slate-700 block mb-1">Matching operators:</span>
                <div className="flex flex-wrap gap-1.5">
                  {analysis.matching_operators.map((op) => (
                    <span key={op} className="px-2 py-0.5 rounded bg-emerald-50 border border-emerald-200 text-emerald-800 font-mono text-[11px]">
                      {op}
                    </span>
                  ))}
                </div>
              </div>
            )}
            <ul className="space-y-2 text-xs text-slate-700">
              {(analysis.structural_similarities || []).length === 0 ? (
                <li className="text-slate-400">No high-similarity structural dimensions detected.</li>
              ) : (
                analysis.structural_similarities.map((item, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 mt-1.5 shrink-0" />
                    <span>{item}</span>
                  </li>
                ))
              )}
            </ul>
          </Card>

          <Card title="Important differences" bodyClassName="p-4 space-y-3">
            {analysis.different_operators?.length > 0 && (
              <div className="text-xs">
                <span className="font-semibold text-slate-700 block mb-1">Differing operators:</span>
                <div className="flex flex-wrap gap-1.5">
                  {analysis.different_operators.map((op) => (
                    <span key={op} className="px-2 py-0.5 rounded bg-amber-50 border border-amber-200 text-amber-800 font-mono text-[11px]">
                      {op}
                    </span>
                  ))}
                </div>
              </div>
            )}
            <ul className="space-y-2 text-xs text-slate-700">
              {(analysis.important_differences || []).length === 0 ? (
                <li className="text-slate-400">No major structural differences detected.</li>
              ) : (
                analysis.important_differences.map((item, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="w-1.5 h-1.5 rounded-full bg-amber-500 mt-1.5 shrink-0" />
                    <span>{item}</span>
                  </li>
                ))
              )}
            </ul>
          </Card>
        </div>
      </div>

      {/* Bottom Section: Other References Checked */}
      {(analysis.other_references_checked || []).length > 0 && (
        <Card title="Targets & references checked" bodyClassName="p-0 overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-200/80 bg-slate-50 text-slate-500 font-semibold">
                <th className="px-4 py-2.5">Algorithm</th>
                <th className="px-4 py-2.5">Category</th>
                <th className="px-4 py-2.5">Similarity</th>
                <th className="px-4 py-2.5">Deciding factor</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {analysis.other_references_checked.map((row) => (
                <tr key={row.algorithm} className="hover:bg-slate-50/60">
                  <td className="px-4 py-3 font-semibold font-mono text-slate-900">
                    {row.algorithm}
                  </td>
                  <td className="px-4 py-3">
                    <Badge variant={row.category}>{row.category}</Badge>
                  </td>
                  <td className="px-4 py-3 font-mono font-semibold text-slate-700">
                    {(row.similarity || 0).toFixed(2)}
                  </td>
                  <td className="px-4 py-3 text-slate-600">{row.decidingFactor}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      {/* Actions Bottom Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pt-4 border-t border-slate-200">
        <Button variant="outline" size="sm" onClick={() => navigate('/compare')}>
          Back to comparison
        </Button>

        <div className="flex items-center gap-2.5">
          <Button
            variant="outline"
            size="sm"
            onClick={() => navigate(`/results/${analysis.report_code}/novelty`)}
          >
            Run novelty evaluation
          </Button>
          <Button
            variant="primary"
            size="sm"
            onClick={() => navigate(`/reports/${analysis.report_code}`)}
          >
            Open detailed report
          </Button>
        </div>
      </div>
    </div>
  );
};

export default Result;
