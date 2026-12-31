import React, { useEffect, useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Plus, Loader2 } from 'lucide-react';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
import { algorithmService } from '../services/algorithmService';

export const History = () => {
  const navigate = useNavigate();
  const [categoryFilter, setCategoryFilter] = useState('All categories');
  const [referenceFilter, setReferenceFilter] = useState('All references');
  const [analyses, setAnalyses] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    algorithmService
      .getAnalysisHistory({ category: categoryFilter, reference: referenceFilter })
      .then((res) => {
        if (active) setAnalyses(res.analyses || []);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [categoryFilter, referenceFilter]);

  const handleExportCsv = () => {
    const header = 'Report ID,Algorithm,Compared With,Classification,Similarity,Confidence,Date\n';
    const rows = analyses
      .map(
        (a) =>
          `"${a.report_code}","${a.paper_a?.title || ''}","${(a.compared_references || []).join('; ')}","${a.novelty_classification}",${a.overall_similarity},${a.confidence_score},"${a.created_at || ''}"`
      )
      .join('\n');
    const blob = new Blob([header + rows], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'metaequiv_analysis_history.csv';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-slate-900">
            Previous analyses
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Every saved analysis persisted in MySQL with its verdict and report.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <Button variant="outline" size="sm" onClick={handleExportCsv} disabled={analyses.length === 0}>
            Export CSV
          </Button>
          <Link to="/algorithms/new">
            <Button variant="primary" size="sm" icon={Plus}>
              New analysis
            </Button>
          </Link>
        </div>
      </div>

      {/* Filter Strip */}
      <div className="flex flex-wrap items-center gap-3">
        <select
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="px-3 py-1.5 text-xs text-slate-700 bg-white border border-slate-300 rounded-md focus:outline-none focus:border-blue-500 shadow-2xs"
        >
          <option value="All categories">All categories</option>
          <option value="Potentially Equivalent">Potentially Equivalent</option>
          <option value="Highly Similar">Highly Similar</option>
          <option value="Structurally Similar">Structurally Similar</option>
          <option value="Partially Novel">Partially Novel</option>
          <option value="Potentially Novel">Potentially Novel</option>
          <option value="Insufficient Evidence">Insufficient Evidence</option>
        </select>

        <select
          value={referenceFilter}
          onChange={(e) => setReferenceFilter(e.target.value)}
          className="px-3 py-1.5 text-xs text-slate-700 bg-white border border-slate-300 rounded-md focus:outline-none focus:border-blue-500 shadow-2xs"
        >
          <option value="All references">All references</option>
          <option value="PSO">PSO</option>
          <option value="GWO">GWO</option>
          <option value="WOA">WOA</option>
          <option value="DE">DE</option>
          <option value="ABC">ABC</option>
          <option value="FA">FA</option>
          <option value="SCA">SCA</option>
        </select>
      </div>

      {/* Analyses Table */}
      <Card bodyClassName="p-0 overflow-x-auto">
        {loading ? (
          <div className="p-8 flex items-center justify-center text-xs text-slate-400 gap-2">
            <Loader2 className="w-4 h-4 animate-spin" />
            <span>Loading analysis history...</span>
          </div>
        ) : analyses.length === 0 ? (
          <div className="p-8 text-center text-xs text-slate-500">
            No saved analyses match the current filters.
          </div>
        ) : (
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-200/80 bg-slate-50 text-slate-500 font-semibold">
                <th className="px-4 py-2.5">ID</th>
                <th className="px-4 py-2.5">Algorithm</th>
                <th className="px-4 py-2.5">Compared with</th>
                <th className="px-4 py-2.5">Category</th>
                <th className="px-4 py-2.5">Similarity</th>
                <th className="px-4 py-2.5">Analysed</th>
                <th className="px-4 py-2.5 text-right">Report</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {analyses.map((item) => (
                <tr key={item.report_code} className="hover:bg-slate-50/60">
                  <td className="px-4 py-3 font-mono font-semibold text-slate-500 text-[11px]">
                    {item.report_code}
                  </td>
                  <td className="px-4 py-3">
                    <span className="font-semibold text-slate-900 block">
                      {item.paper_a?.title || 'Uploaded Paper'}
                    </span>
                    <span className="text-[11px] text-slate-400 block mt-0.5">
                      {item.paper_a?.equations_count ?? 0} equation(s)
                    </span>
                  </td>
                  <td className="px-4 py-3 text-slate-600 font-mono text-[11px]">
                    {(item.compared_references || []).join(', ')}
                  </td>
                  <td className="px-4 py-3">
                    <Badge variant={item.novelty_classification}>{item.novelty_classification}</Badge>
                  </td>
                  <td className="px-4 py-3 font-mono font-semibold text-slate-700">
                    {(item.overall_similarity || 0).toFixed(2)}
                  </td>
                  <td className="px-4 py-3 text-slate-500 whitespace-nowrap">
                    {item.created_at
                      ? new Date(item.created_at).toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })
                      : ''}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Button
                      variant="outline"
                      size="xs"
                      onClick={() => navigate(`/results/${item.report_code}`)}
                    >
                      Open
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
};

export default History;
