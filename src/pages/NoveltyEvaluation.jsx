import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Loader2 } from 'lucide-react';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
import CalloutBox from '../components/ui/CalloutBox';
import AnalysisStepper from '../components/analysis/AnalysisStepper';
import { algorithmService } from '../services/algorithmService';

const NOVELTY_CATEGORIES = [
  {
    name: 'Potentially Equivalent',
    desc: 'Equations reduce to the same algebraic form after variable and parameter normalization.',
  },
  {
    name: 'Highly Similar',
    desc: 'Core update rule and operators preserved; differences limited to parameter schedules.',
  },
  {
    name: 'Structurally Similar',
    desc: 'Comparable search dynamics and workflow, though exact update equations differ.',
  },
  {
    name: 'Partially Novel',
    desc: 'Meaningful operator or update modifications with some shared foundational patterns.',
  },
  {
    name: 'Potentially Novel',
    desc: 'Distinct equations and operators relative to compared papers/library.',
  },
  {
    name: 'Insufficient Evidence',
    desc: 'Extraction incomplete or too few valid SymPy equations to classify reliably.',
  },
];

export const NoveltyEvaluation = () => {
  const navigate = useNavigate();
  const { id } = useParams();
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [note, setNote] = useState('');
  const [savingNote, setSavingNote] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    algorithmService
      .getAnalysisResult(id)
      .then((res) => {
        if (active) {
          setAnalysis(res);
          setNote(res.researcher_note || '');
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [id]);

  const handleSaveNote = async () => {
    if (!analysis) return;
    setSavingNote(true);
    try {
      const updated = await algorithmService.updateAnalysisResult(analysis.report_code, {
        researcher_note: note,
      });
      setAnalysis(updated);
    } finally {
      setSavingNote(false);
    }
  };

  if (loading) {
    return (
      <div className="p-12 flex items-center justify-center text-xs text-slate-500 gap-2">
        <Loader2 className="w-4 h-4 animate-spin" />
        <span>Loading novelty evaluation...</span>
      </div>
    );
  }

  if (!analysis) {
    return (
      <div className="space-y-6">
        <AnalysisStepper currentStep={6} />
        <Card bodyClassName="p-8 text-center space-y-3">
          <p className="text-xs text-slate-500">Analysis not found.</p>
          <Button variant="primary" size="sm" onClick={() => navigate('/history')}>
            Open history
          </Button>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <AnalysisStepper currentStep={6} />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-slate-900">
            Novelty evaluation · {analysis.report_code}
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Evidence-based classification distinguishing mathematical equivalence, structural similarity, and research novelty.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <Button
            variant="primary"
            size="sm"
            onClick={() => navigate(`/reports/${analysis.report_code}`)}
          >
            Open detailed report
          </Button>
        </div>
      </div>

      {/* Category Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {NOVELTY_CATEGORIES.map((cat) => {
          const assigned = cat.name === analysis.novelty_classification;
          return (
            <div
              key={cat.name}
              className={`p-4 rounded-lg border text-xs transition-all ${
                assigned
                  ? 'bg-amber-50/70 border-amber-300 ring-2 ring-amber-400/20 shadow-xs'
                  : 'bg-white border-slate-200 opacity-80'
              }`}
            >
              <span
                className={`font-bold block text-xs ${
                  assigned ? 'text-amber-900' : 'text-slate-700'
                }`}
              >
                {cat.name} {assigned ? '— Assigned' : ''}
              </span>
              <p className="text-slate-500 mt-1 leading-relaxed">{cat.desc}</p>
            </div>
          );
        })}
      </div>

      {/* Two Columns */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7">
          <Card
            title="Novelty criteria"
            action={<Badge size="xs">{(analysis.novelty_criteria || []).length} checks</Badge>}
            bodyClassName="p-0 overflow-x-auto"
          >
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-200/80 bg-slate-50 text-slate-500 font-semibold">
                  <th className="px-4 py-2.5">Criterion</th>
                  <th className="px-4 py-2.5">Outcome</th>
                  <th className="px-4 py-2.5">Basis</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(analysis.novelty_criteria || []).map((item, idx) => (
                  <tr key={idx} className="hover:bg-slate-50/60">
                    <td className="px-4 py-3 font-semibold text-slate-800">
                      {item.criterion}
                    </td>
                    <td className="px-4 py-3">
                      <Badge variant={item.isYes ? 'yes' : 'no'}>{item.outcome}</Badge>
                    </td>
                    <td className="px-4 py-3 text-slate-500">{item.basis}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </div>

        <div className="lg:col-span-5">
          <Card
            title="Evidence & Researcher Notes"
            bodyClassName="p-5 space-y-4 flex flex-col justify-between h-full"
          >
            <div className="space-y-3 text-xs text-slate-600 leading-relaxed">
              <p>{analysis.novelty_explanation}</p>

              <CalloutBox variant="blue" className="text-xs">
                Structural distinction from the compared papers does not by itself prove global research novelty across all published literature.
              </CalloutBox>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Researcher note (persisted in MySQL)
                </label>
                <textarea
                  rows={3}
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  placeholder="Add expert review notes..."
                  className="w-full px-3 py-2 text-xs text-slate-800 bg-white border border-slate-300 rounded-md focus:border-blue-500 focus:outline-none"
                />
              </div>
            </div>

            <div className="flex items-center justify-end gap-2.5 pt-2 border-t border-slate-100">
              <Button variant="outline" size="sm" disabled={savingNote} onClick={handleSaveNote}>
                {savingNote ? 'Saving...' : 'Save researcher note'}
              </Button>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default NoveltyEvaluation;
