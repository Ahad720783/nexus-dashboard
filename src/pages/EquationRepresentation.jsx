import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, Loader2 } from 'lucide-react';
import AnalysisStepper from '../components/analysis/AnalysisStepper';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
import CalloutBox from '../components/ui/CalloutBox';
import { useAnalysis } from '../context/AnalysisContext';
import { algorithmService } from '../services/algorithmService';

export const EquationRepresentation = () => {
  const navigate = useNavigate();
  const { paperA, setPaperA, isLoadingPaper } = useAnalysis();
  const [editing, setEditing] = useState(false);
  const [draftEquations, setDraftEquations] = useState('');
  const [saving, setSaving] = useState(false);

  if (isLoadingPaper) {
    return (
      <div className="p-12 flex items-center justify-center text-xs text-slate-500 gap-2">
        <Loader2 className="w-4 h-4 animate-spin" />
        <span>Loading extracted equations...</span>
      </div>
    );
  }

  if (!paperA) {
    return (
      <div className="space-y-6">
        <AnalysisStepper currentStep={2} />
        <Card bodyClassName="p-8 text-center space-y-3">
          <h2 className="text-base font-bold text-slate-900">No active algorithm paper</h2>
          <p className="text-xs text-slate-500">
            Upload a research paper or enter update equations first to inspect SymPy normalization.
          </p>
          <Button variant="primary" size="sm" onClick={() => navigate('/algorithms/new')}>
            Go to Add algorithm
          </Button>
        </Card>
      </div>
    );
  }

  const equations = paperA.equations || [];
  const allSymbols = [];
  const seenSyms = new Set();
  equations.forEach((eq) => {
    (eq.symbols || []).forEach((s) => {
      if (!seenSyms.has(s.symbol)) {
        seenSyms.add(s.symbol);
        allSymbols.push(s);
      }
    });
  });

  const allOperators = Array.from(
    new Set(equations.flatMap((eq) => eq.operators || []))
  );

  const handleStartEdit = () => {
    setDraftEquations(equations.map((e) => e.raw_text).join('\n'));
    setEditing(true);
  };

  const handleSaveEquations = async () => {
    setSaving(true);
    try {
      const lines = draftEquations
        .split('\n')
        .map((l) => l.trim())
        .filter(Boolean);
      const res = await algorithmService.updatePaperEquations(paperA.id, lines);
      setPaperA(res.paper);
      setEditing(false);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <AnalysisStepper currentStep={2} />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-slate-900">
            Equation representation · {paperA.short_code}
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Extracted from {paperA.filename || paperA.title}. Edit equations to re-parse with SymPy immediately.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          {!editing ? (
            <Button variant="outline" size="sm" onClick={handleStartEdit}>
              Edit equations
            </Button>
          ) : (
            <Button variant="outline" size="sm" disabled={saving} onClick={handleSaveEquations}>
              {saving ? 'Re-parsing...' : 'Save & Re-parse'}
            </Button>
          )}
          <Button
            variant="primary"
            size="sm"
            onClick={() => navigate('/analysis/structure')}
          >
            Continue to structure
          </Button>
        </div>
      </div>

      {paperA.extraction_warnings?.length > 0 && (
        <div className="flex items-start gap-2.5 p-3.5 rounded-md bg-amber-50 border border-amber-200 text-xs text-amber-900">
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-600" />
          <div className="space-y-1">
            <span className="font-semibold block">Extraction notice ({paperA.extraction_status})</span>
            {paperA.extraction_warnings.map((w, i) => (
              <p key={i}>{w}</p>
            ))}
          </div>
        </div>
      )}

      {/* Two-Column Card: Extracted Raw vs SymPy Canonical Form */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <Card
          title="Extracted / Entered"
          action={<Badge size="xs">{equations.length} equation(s)</Badge>}
          bodyClassName="p-4"
        >
          {editing ? (
            <textarea
              rows={6}
              value={draftEquations}
              onChange={(e) => setDraftEquations(e.target.value)}
              className="w-full p-3 font-mono text-xs text-slate-800 bg-slate-50 border border-slate-300 rounded-md focus:border-blue-500 focus:outline-none"
            />
          ) : equations.length === 0 ? (
            <div className="text-xs text-slate-500 p-4 bg-slate-50 rounded border border-slate-200">
              No equations were extracted. Click &quot;Edit equations&quot; to supply them manually.
            </div>
          ) : (
            <div className="font-mono text-xs text-slate-800 bg-slate-50 rounded-md p-4 border border-slate-200/80 space-y-3 leading-relaxed">
              {equations.map((eq) => (
                <div key={eq.id} className="py-1 border-b border-slate-200/60 last:border-0">
                  <div className="flex items-center justify-between gap-2">
                    <span className="break-all">{eq.raw_text}</span>
                    {eq.equation_number && (
                      <span className="text-[11px] text-slate-400 shrink-0">{eq.equation_number}</span>
                    )}
                  </div>
                  {eq.context_text && (
                    <p className="text-[11px] text-slate-400 font-sans mt-1 line-clamp-2">
                      Context: {eq.context_text}
                    </p>
                  )}
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card
          title="SymPy Canonical Form"
          action={<Badge size="xs">Normalized symbols</Badge>}
          bodyClassName="p-4 space-y-4"
        >
          <div className="bg-slate-50/70 rounded-md p-4 border border-slate-200/80 space-y-3 font-mono text-xs text-slate-900">
            {equations.length === 0 ? (
              <span className="text-slate-400">No canonical forms available.</span>
            ) : (
              equations.map((eq) => (
                <div key={eq.id} className="py-1 flex items-center justify-between gap-2">
                  <span className="break-all font-medium">{eq.canonical_text || eq.raw_text}</span>
                  <Badge variant={eq.is_valid_sympy ? 'parsed' : 'low'} size="xs">
                    {eq.is_valid_sympy ? 'SymPy OK' : 'Unparsed'}
                  </Badge>
                </div>
              ))
            )}
          </div>

          <CalloutBox variant="blue" className="text-xs">
            SymPy normalizes state variables, parameters, and algebraic expressions so equivalent update rules with different variable names are detected accurately.
          </CalloutBox>
        </Card>
      </div>

      {/* Bottom Grid: Symbol Table & Operator Inventory */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <Card
          title="Symbol table"
          action={<Badge size="xs">{allSymbols.length} symbols resolved</Badge>}
          bodyClassName="p-0 overflow-x-auto"
        >
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-200/80 bg-slate-50 text-slate-500 font-semibold">
                <th className="px-4 py-2.5">Symbol</th>
                <th className="px-4 py-2.5">Role</th>
                <th className="px-4 py-2.5">Interpretation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {allSymbols.length === 0 ? (
                <tr>
                  <td colSpan={3} className="px-4 py-4 text-slate-400 text-center">
                    No symbols resolved yet.
                  </td>
                </tr>
              ) : (
                allSymbols.map((item, idx) => (
                  <tr key={idx} className="hover:bg-slate-50/60">
                    <td className="px-4 py-2.5 font-mono font-bold text-slate-900 whitespace-nowrap">
                      {item.symbol}
                    </td>
                    <td className="px-4 py-2.5 text-slate-600 font-medium">{item.role}</td>
                    <td className="px-4 py-2.5 text-slate-500">{item.interpretation}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </Card>

        <Card
          title="Operator inventory"
          action={<Badge size="xs">{allOperators.length} detected</Badge>}
          bodyClassName="p-4 space-y-4"
        >
          {allOperators.length === 0 ? (
            <p className="text-xs text-slate-400">No mathematical operators detected.</p>
          ) : (
            <ul className="space-y-2 text-xs text-slate-700">
              {allOperators.map((op, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="w-1.5 h-1.5 rounded-full bg-slate-400 mt-1.5 shrink-0" />
                  <span className="font-mono">{op}</span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
};

export default EquationRepresentation;
