import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Loader2 } from 'lucide-react';
import AnalysisStepper from '../components/analysis/AnalysisStepper';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';
import { useAnalysis } from '../context/AnalysisContext';

export const StructuralFeatures = () => {
  const navigate = useNavigate();
  const { paperA, isLoadingPaper } = useAnalysis();

  if (isLoadingPaper) {
    return (
      <div className="p-12 flex items-center justify-center text-xs text-slate-500 gap-2">
        <Loader2 className="w-4 h-4 animate-spin" />
        <span>Loading structural features...</span>
      </div>
    );
  }

  if (!paperA || !paperA.features) {
    return (
      <div className="space-y-6">
        <AnalysisStepper currentStep={3} />
        <Card bodyClassName="p-8 text-center space-y-3">
          <h2 className="text-base font-bold text-slate-900">No active algorithm paper</h2>
          <p className="text-xs text-slate-500">
            Upload or enter an algorithm first to inspect its extracted structural features.
          </p>
          <Button variant="primary" size="sm" onClick={() => navigate('/algorithms/new')}>
            Go to Add algorithm
          </Button>
        </Card>
      </div>
    );
  }

  const feat = paperA.features;
  const searchStrategy = [
    feat.workflow_type,
    feat.selection_strategy,
    `Initialization: ${feat.population_initialization}`,
    `Fitness: ${feat.fitness_evaluation}`,
  ].filter(Boolean);

  const explorationMechanism = feat.exploration_mechanisms || [];
  const exploitationMechanism = feat.exploitation_mechanisms || [];
  const featureVector = feat.feature_vector || [];

  return (
    <div className="space-y-6">
      <AnalysisStepper currentStep={3} />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-slate-900">
            Structural features of {paperA.short_code}
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Features extracted from SymPy-parsed equations and document structure.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <Button
            variant="outline"
            size="sm"
            onClick={() => navigate('/analysis/equations')}
          >
            Back
          </Button>
          <Button
            variant="primary"
            size="sm"
            onClick={() => navigate('/compare')}
          >
            Run comparison
          </Button>
        </div>
      </div>

      {/* 3 Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <Card title="Search strategy" bodyClassName="p-4">
          <ul className="space-y-2 text-xs text-slate-700">
            {searchStrategy.map((item, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <span className="w-1.5 h-1.5 rounded-full bg-slate-400 mt-1.5 shrink-0" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </Card>

        <Card title="Exploration mechanism" bodyClassName="p-4">
          <ul className="space-y-2 text-xs text-slate-700">
            {explorationMechanism.map((item, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <span className="w-1.5 h-1.5 rounded-full bg-slate-400 mt-1.5 shrink-0" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </Card>

        <Card title="Exploitation mechanism" bodyClassName="p-4">
          <ul className="space-y-2 text-xs text-slate-700">
            {exploitationMechanism.map((item, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <span className="w-1.5 h-1.5 rounded-full bg-slate-400 mt-1.5 shrink-0" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      {/* Feature Vector Table */}
      <Card
        title="Feature vector"
        action={
          <span className="text-[11px] text-slate-400">
            Extracted for structural matching
          </span>
        }
        bodyClassName="p-0 overflow-x-auto"
      >
        <table className="w-full text-left text-xs border-collapse">
          <thead>
            <tr className="border-b border-slate-200/80 bg-slate-50 text-slate-500 font-semibold">
              <th className="px-4 py-2.5">Feature</th>
              <th className="px-4 py-2.5">Value</th>
              <th className="px-4 py-2.5">Evidence in equations</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {featureVector.map((row, idx) => (
              <tr key={idx} className="hover:bg-slate-50/60">
                <td className="px-4 py-3 font-semibold text-slate-900 whitespace-nowrap">
                  {row.feature}
                </td>
                <td className="px-4 py-3 text-slate-700 font-medium">{row.value}</td>
                <td className="px-4 py-3 font-mono text-[11px] text-slate-500">{row.evidence}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
};

export default StructuralFeatures;
