import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Download, Printer, ArrowLeft, Loader2, AlertCircle } from 'lucide-react';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
import Card from '../components/ui/Card';
import { algorithmService } from '../services/algorithmService';

export const DetailedReport = () => {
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
        if (active) setError(err.message || 'Report not found.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [id]);

  const handlePrint = () => window.print();

  const handleDownload = () => {
    if (!analysis) return;
    const blob = new Blob([JSON.stringify(analysis, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `MetaEquiv_Report_${analysis.report_code}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  if (loading) {
    return (
      <div className="p-12 flex items-center justify-center text-xs text-slate-500 gap-2">
        <Loader2 className="w-4 h-4 animate-spin" />
        <span>Generating report from persisted MySQL analysis...</span>
      </div>
    );
  }

  if (error || !analysis) {
    return (
      <Card bodyClassName="p-8 text-center space-y-3 max-w-xl mx-auto">
        <AlertCircle className="w-6 h-6 text-rose-500 mx-auto" />
        <h2 className="text-base font-bold text-slate-900">Report unavailable</h2>
        <p className="text-xs text-slate-500">{error || 'Select a completed analysis from History.'}</p>
        <Button variant="primary" size="sm" onClick={() => navigate('/history')}>
          Open history
        </Button>
      </Card>
    );
  }

  const paperA = analysis.paper_a || {};
  const paperB = analysis.paper_b || {};
  const generatedDate = analysis.created_at
    ? new Date(analysis.created_at).toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })
    : '';

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Top Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 print:hidden">
        <div>
          <span className="text-xs text-slate-500 font-medium">
            Results / Detailed report
          </span>
          <p className="text-xs text-slate-400 mt-0.5">
            Evidence-based mathematical &amp; structural comparison report.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <Button variant="outline" size="sm" icon={Printer} onClick={handlePrint}>
            Print
          </Button>
          <Button variant="primary" size="sm" icon={Download} onClick={handleDownload}>
            Download JSON report
          </Button>
        </div>
      </div>

      {/* Main Document Container */}
      <div className="bg-white rounded-lg border border-slate-200 p-6 sm:p-10 shadow-xs space-y-8 text-xs text-slate-800 leading-relaxed font-sans">
        <div className="border-b border-slate-200 pb-6 flex flex-col sm:flex-row sm:items-start justify-between gap-4">
          <div className="space-y-1.5">
            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900">
              Equivalence and Novelty Analysis Report
            </h1>
            <p className="text-slate-500 font-mono text-[11px]">
              Report {analysis.report_code} · Generated {generatedDate} · Confidence {(analysis.confidence_score * 100).toFixed(0)}%
            </p>
          </div>

          <div className="shrink-0">
            <Badge variant={analysis.novelty_classification} size="md">
              {analysis.novelty_classification}
            </Badge>
          </div>
        </div>

        {/* Section 1: Algorithm information */}
        <div className="space-y-3">
          <h2 className="text-sm font-bold text-slate-900 tracking-tight">
            1 Algorithm information
          </h2>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 p-4 rounded-md bg-slate-50 border border-slate-100">
            <div>
              <span className="text-[11px] text-slate-400 uppercase font-semibold block">Name</span>
              <span className="font-semibold text-slate-800 text-xs block mt-0.5">{paperA.title}</span>
            </div>
            <div>
              <span className="text-[11px] text-slate-400 uppercase font-semibold block">Short code</span>
              <span className="font-mono font-bold text-slate-800 text-xs block mt-0.5">{paperA.short_code}</span>
            </div>
            <div>
              <span className="text-[11px] text-slate-400 uppercase font-semibold block">Category</span>
              <span className="text-slate-700 text-xs block mt-0.5">{paperA.category}</span>
            </div>
            <div>
              <span className="text-[11px] text-slate-400 uppercase font-semibold block">Equations extracted</span>
              <span className="font-bold text-slate-800 text-xs block mt-0.5">{paperA.equations_count ?? 0}</span>
            </div>
          </div>

          {paperA.description && (
            <p className="text-slate-600 leading-relaxed px-1">{paperA.description}</p>
          )}
        </div>

        {/* Section 2: Comparison summary */}
        <div className="space-y-3">
          <h2 className="text-sm font-bold text-slate-900 tracking-tight">
            2 Comparison summary
          </h2>
          <div className="overflow-x-auto rounded border border-slate-200">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-slate-500 font-semibold">
                  <th className="px-4 py-2">Target</th>
                  <th className="px-4 py-2">Similarity</th>
                  <th className="px-4 py-2">Classification</th>
                  <th className="px-4 py-2">Deciding factor</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(analysis.other_references_checked || []).map((ref) => (
                  <tr key={ref.algorithm}>
                    <td className="px-4 py-2.5 font-bold font-mono text-slate-900">{ref.algorithm}</td>
                    <td className="px-4 py-2.5 font-mono font-semibold">{(ref.similarity || 0).toFixed(2)}</td>
                    <td className="px-4 py-2.5">
                      <Badge variant={ref.category}>{ref.category}</Badge>
                    </td>
                    <td className="px-4 py-2.5 text-slate-600">{ref.decidingFactor}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Section 3: Equation comparison */}
        <div className="space-y-3">
          <h2 className="text-sm font-bold text-slate-900 tracking-tight">
            3 Equation comparison ({paperA.short_code} vs {paperB.short_code})
          </h2>
          <div className="space-y-2">
            {[...(analysis.matching_equations || []), ...(analysis.different_equations || [])].map((eq, idx) => (
              <div key={idx} className="p-3 rounded border border-slate-200 bg-slate-50/50 space-y-1">
                <div className="flex items-center justify-between">
                  <Badge variant={eq.algebraically_equivalent ? 'very high' : 'moderate'} size="xs">
                    {eq.algebraically_equivalent ? 'Algebraically Equivalent' : `Similarity ${eq.similarity.toFixed(2)}`}
                  </Badge>
                  <span className="text-[11px] text-slate-500">{eq.reason}</span>
                </div>
                <div className="font-mono text-[11px] text-slate-800">
                  <div>A: {eq.equation_a}</div>
                  <div>B: {eq.equation_b || 'None'}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Section 4: 12-Dimension Structural comparison */}
        <div className="space-y-3">
          <h2 className="text-sm font-bold text-slate-900 tracking-tight">
            4 Structural comparison (12 dimensions)
          </h2>
          <div className="overflow-x-auto rounded border border-slate-200">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-slate-500 font-semibold">
                  <th className="px-4 py-2 w-1/4">Dimension</th>
                  <th className="px-4 py-2 w-1/6">Score</th>
                  <th className="px-4 py-2">Comparison Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(analysis.dimensions_12 || []).map((d, idx) => (
                  <tr key={idx}>
                    <td className="px-4 py-2.5 font-semibold text-slate-900">{d.dimension}</td>
                    <td className="px-4 py-2.5 font-mono">{d.score.toFixed(2)}</td>
                    <td className="px-4 py-2.5 text-slate-600">{d.detail}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Section 5: Similarity & Novelty Verdict */}
        <div className="space-y-2">
          <h2 className="text-sm font-bold text-slate-900 tracking-tight">
            5 Similarity &amp; Novelty Verdict
          </h2>
          <p className="text-slate-600 px-1">
            Weighted overall similarity: <span className="font-bold text-slate-900">{analysis.overall_similarity.toFixed(2)}</span> ·
            Classification: <span className="font-bold text-slate-900">{analysis.novelty_classification}</span>.
          </p>
          <p className="text-slate-600 px-1">{analysis.novelty_explanation}</p>
          {analysis.researcher_note && (
            <div className="p-3 rounded bg-slate-50 border border-slate-200 text-slate-700 mt-2">
              <span className="font-semibold">Researcher note: </span>
              {analysis.researcher_note}
            </div>
          )}
        </div>
      </div>

      {/* Bottom Actions */}
      <div className="flex flex-wrap items-center justify-between gap-3 pt-2 print:hidden">
        <Button
          variant="outline"
          size="sm"
          icon={ArrowLeft}
          onClick={() => navigate(`/results/${analysis.report_code}`)}
        >
          Back to result
        </Button>
      </div>
    </div>
  );
};

export default DetailedReport;
