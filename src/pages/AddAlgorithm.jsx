import React, { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload, FileText, X, Check, AlertCircle, CheckCircle2, Loader2, ArrowRight } from 'lucide-react';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';
import { algorithmService } from '../services/algorithmService';
import { useAnalysis } from '../context/AnalysisContext';

const formatFileSize = (bytes) => {
  if (!bytes || bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(2))} ${sizes[i]}`;
};

export const AddAlgorithm = () => {
  const navigate = useNavigate();
  const { setPaperA, setPaperB, targetRefs, setTargetRefs } = useAnalysis();
  const fileInputRef = useRef(null);
  const fileBInputRef = useRef(null);

  const [form, setForm] = useState({
    name: '',
    shortCode: '',
    category: 'Swarm-based',
    description: '',
    equations: '',
    iterationScheme: 'Iterative',
  });

  const [comparedRefs, setComparedRefs] = useState(targetRefs || ['PSO', 'GWO', 'WOA']);
  const [newRefInput, setNewRefInput] = useState('');

  // Paper A upload & validation state
  const [selectedFile, setSelectedFile] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isValidating, setIsValidating] = useState(false);
  const [validationResult, setValidationResult] = useState(null);

  // Optional Paper B upload state (for Paper A vs Paper B direct comparison)
  const [selectedFileB, setSelectedFileB] = useState(null);

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState('');

  const handleFileSelect = (file) => {
    if (!file) return;
    setSelectedFile(file);
    setValidationResult(null);
    setSubmitError('');
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileSelect(e.dataTransfer.files[0]);
    }
  };

  const handleRemoveFile = () => {
    setSelectedFile(null);
    setValidationResult(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const handleValidate = async () => {
    if (!selectedFile || isValidating) return;
    setIsValidating(true);
    try {
      const result = await algorithmService.validateFile(selectedFile);
      setValidationResult(result);
      if (result.accepted && result.detected_algorithms?.length > 0) {
        const detected = result.detected_algorithms[0];
        if (detected && detected !== 'Nature-Inspired Metaheuristic Optimizer' && !form.name) {
          setForm((prev) => ({
            ...prev,
            name: detected,
            shortCode:
              prev.shortCode ||
              detected
                .split(/\s+/)
                .map((w) => w[0])
                .join('')
                .toUpperCase()
                .slice(0, 8),
          }));
        }
      }
    } catch (err) {
      setValidationResult({
        accepted: false,
        filename: selectedFile.name,
        detected_algorithms: [],
        reason: err.message || 'An unexpected error occurred during validation.',
        evidence: [],
        extracted_text_length: 0,
      });
    } finally {
      setIsValidating(false);
    }
  };

  const handleRemoveRef = (refCode) => {
    const next = comparedRefs.filter((r) => r !== refCode);
    setComparedRefs(next);
    setTargetRefs(next);
  };

  const handleAddRef = (e) => {
    if (e.key === 'Enter' && newRefInput.trim()) {
      e.preventDefault();
      const code = newRefInput.trim().toUpperCase();
      if (!comparedRefs.includes(code)) {
        const next = [...comparedRefs, code];
        setComparedRefs(next);
        setTargetRefs(next);
      }
      setNewRefInput('');
    }
  };

  const handleAnalyze = async () => {
    setSubmitError('');
    const eqLines = form.equations
      .split('\n')
      .map((l) => l.trim())
      .filter(Boolean);

    if (!selectedFile && eqLines.length === 0) {
      setSubmitError('Please upload a research paper (PDF, DOCX, TXT) or enter at least one update equation.');
      return;
    }

    setIsSubmitting(true);
    try {
      let resA;
      if (selectedFile) {
        resA = await algorithmService.uploadPaper(selectedFile, {
          title: form.name.trim() || undefined,
          shortCode: form.shortCode.trim() || undefined,
          category: form.category,
          description: form.description.trim() || undefined,
          manualEquations: form.equations.trim() || undefined,
        });
      } else {
        const title = form.name.trim() || 'Submitted Algorithm';
        const code =
          form.shortCode.trim() ||
          title
            .split(/\s+/)
            .map((w) => w[0])
            .join('')
            .toUpperCase()
            .slice(0, 8) ||
          'ALG';
        resA = await algorithmService.createManualPaper({
          title,
          short_code: code,
          category: form.category,
          description: form.description.trim() || undefined,
          equations: eqLines,
        });
      }

      setPaperA(resA.paper);
      setTargetRefs(comparedRefs);

      if (selectedFileB) {
        const resB = await algorithmService.uploadPaper(selectedFileB, {
          category: form.category,
        });
        setPaperB(resB.paper);
      } else {
        setPaperB(null);
      }

      navigate('/analysis/equations');
    } catch (err) {
      setSubmitError(err.message || 'Failed to process algorithm document.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-slate-900">
            Add an algorithm
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Upload a research paper (PDF, DOCX, TXT) or paste update equations. Equations and structural features are extracted on the backend.
          </p>
        </div>
      </div>

      {submitError && (
        <div className="flex items-start gap-2 p-3 rounded-md bg-rose-50 border border-rose-200 text-xs text-rose-800">
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-rose-600" />
          <span>{submitError}</span>
        </div>
      )}

      {/* Two Column Form */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Algorithm Specs */}
        <div className="lg:col-span-7 space-y-4">
          <Card bodyClassName="p-5 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Algorithm name
              </label>
              <input
                type="text"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="e.g., Modified Particle Swarm Optimization"
                className="w-full px-3 py-2 text-xs sm:text-sm text-slate-800 bg-white border border-slate-300 rounded-md focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Short code
                </label>
                <input
                  type="text"
                  value={form.shortCode}
                  onChange={(e) => setForm({ ...form, shortCode: e.target.value })}
                  placeholder="e.g., MPSO"
                  className="w-full px-3 py-2 text-xs sm:text-sm font-mono text-slate-800 bg-white border border-slate-300 rounded-md focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Inspiration category
                </label>
                <select
                  value={form.category}
                  onChange={(e) => setForm({ ...form, category: e.target.value })}
                  className="w-full px-3 py-2 text-xs sm:text-sm text-slate-800 bg-white border border-slate-300 rounded-md focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                >
                  <option value="Swarm-based">Swarm-based</option>
                  <option value="Bio-inspired">Bio-inspired</option>
                  <option value="Evolutionary">Evolutionary</option>
                  <option value="Physics-inspired">Physics-inspired</option>
                  <option value="Math-inspired">Math-inspired</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Description
              </label>
              <textarea
                rows={3}
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                placeholder="Optional plain-language summary of the algorithm..."
                className="w-full px-3 py-2 text-xs sm:text-sm text-slate-800 bg-white border border-slate-300 rounded-md focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 leading-relaxed"
              />
              <p className="text-[11px] text-slate-400 mt-1">
                Plain-language summary. Used only for the report header, not for equivalence detection.
              </p>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Mathematical update equations (optional if uploading PDF)
              </label>
              <textarea
                rows={4}
                value={form.equations}
                onChange={(e) => setForm({ ...form, equations: e.target.value })}
                placeholder={"v_i(t+1) = w*v_i(t) + c_1*r_1*(p_i - x_i(t)) + c_2*r_2*(g - x_i(t))\nx_i(t+1) = x_i(t) + v_i(t+1)"}
                className="w-full px-3 py-2.5 font-mono text-xs text-slate-800 bg-slate-50 border border-slate-300 rounded-md focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 leading-relaxed"
              />
              <p className="text-[11px] text-slate-400 mt-1">
                One equation per line. LaTeX is accepted. SymPy parses and normalizes variables in the next step.
              </p>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-2">
                Iteration scheme
              </label>
              <div className="flex flex-wrap items-center gap-2 text-xs">
                {['Iterative', 'Population-based', 'Single-objective'].map((scheme) => (
                  <button
                    key={scheme}
                    type="button"
                    onClick={() => setForm({ ...form, iterationScheme: scheme })}
                    className={`px-3 py-1.5 rounded-md border text-xs font-medium transition-colors ${
                      form.iterationScheme === scheme
                        ? 'bg-blue-50 border-blue-300 text-blue-700 font-semibold'
                        : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
                    }`}
                  >
                    {scheme}
                  </button>
                ))}
              </div>
            </div>
          </Card>
        </div>

        {/* Right Column: Source Paper & Comparison Targets */}
        <div className="lg:col-span-5 space-y-5">
          <Card bodyClassName="p-4 sm:p-5 space-y-4">
            <div>
              <h2 className="text-sm font-bold tracking-tight text-slate-900">
                Upload Algorithm Document (Paper A)
              </h2>
              <p className="text-xs text-slate-500 mt-0.5 leading-relaxed">
                Upload a research paper containing a nature-inspired metaheuristic optimization algorithm.
              </p>
            </div>

            <div
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
              className={`border-2 border-dashed rounded-lg p-5 sm:p-6 text-center cursor-pointer transition-all select-none ${
                isDragging
                  ? 'border-blue-500 bg-blue-50/80 ring-2 ring-blue-500/20'
                  : 'border-slate-300 hover:border-blue-400 bg-slate-50/60 hover:bg-blue-50/30'
              }`}
            >
              <input
                type="file"
                ref={fileInputRef}
                onChange={(e) => {
                  if (e.target.files && e.target.files[0]) handleFileSelect(e.target.files[0]);
                }}
                accept=".pdf,.docx,.txt"
                className="hidden"
              />
              <Upload
                className={`w-7 h-7 mx-auto mb-2 transition-transform ${
                  isDragging ? 'text-blue-600 scale-110' : 'text-slate-400'
                }`}
              />
              <p className="text-xs font-semibold text-slate-800">
                Drag and drop your document here, or{' '}
                <span className="text-blue-600 hover:text-blue-800 underline underline-offset-2">
                  Browse files
                </span>
              </p>
              <p className="text-[11px] text-slate-400 mt-1">
                Supported formats: PDF, DOCX, TXT · Maximum size: 10 MB
              </p>
            </div>

            {selectedFile && (
              <div className="space-y-3">
                <div className="flex items-center justify-between p-3 rounded-lg bg-slate-50 border border-slate-200">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <div className="p-2 rounded bg-blue-100 text-blue-700 shrink-0">
                      <FileText className="w-4 h-4" />
                    </div>
                    <div className="min-w-0">
                      <span className="text-xs font-semibold text-slate-900 block truncate" title={selectedFile.name}>
                        {selectedFile.name}
                      </span>
                      <span className="text-[11px] text-slate-500 block">
                        {formatFileSize(selectedFile.size)} · {selectedFile.name.split('.').pop()?.toUpperCase()}
                      </span>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleRemoveFile();
                    }}
                    disabled={isValidating || isSubmitting}
                    className="p-1.5 rounded-md text-slate-400 hover:text-rose-600 hover:bg-slate-200/60 transition-colors"
                    title="Remove selected file"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>

                {!validationResult && (
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={handleValidate}
                    disabled={isValidating}
                    className="w-full flex items-center justify-center gap-2 font-semibold"
                  >
                    {isValidating ? (
                      <>
                        <Loader2 className="w-4 h-4 animate-spin" />
                        <span>Validating algorithm content...</span>
                      </>
                    ) : (
                      <>
                        <CheckCircle2 className="w-4 h-4" />
                        <span>Validate File</span>
                      </>
                    )}
                  </Button>
                )}
              </div>
            )}

            {validationResult && (
              <div className="space-y-3">
                {validationResult.accepted ? (
                  <div className="rounded-lg border border-emerald-200 bg-emerald-50/70 p-4 space-y-3">
                    <div className="flex items-start gap-2.5">
                      <div className="p-1 rounded-full bg-emerald-100 text-emerald-700 mt-0.5 shrink-0">
                        <Check className="w-4 h-4 stroke-[2.5]" />
                      </div>
                      <div className="space-y-1 min-w-0">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="text-xs font-bold text-emerald-950">File Accepted</span>
                          <span className="px-2 py-0.5 text-[10px] font-semibold bg-emerald-200/80 text-emerald-800 rounded">
                            Verified Metaheuristic
                          </span>
                        </div>
                        <p className="text-xs text-emerald-800 leading-relaxed">
                          {validationResult.reason}
                        </p>
                      </div>
                    </div>

                    <div className="text-[11px] text-slate-700 space-y-1.5 pt-2 border-t border-emerald-200/70">
                      {validationResult.detected_algorithms?.length > 0 && (
                        <div>
                          <span className="font-semibold text-slate-900">Detected algorithm: </span>
                          <span className="font-medium text-emerald-900">
                            {validationResult.detected_algorithms.join(', ')}
                          </span>
                        </div>
                      )}
                      <div>
                        <span className="font-semibold text-slate-900">Extracted text length: </span>
                        <span>{validationResult.extracted_text_length.toLocaleString()} characters</span>
                      </div>
                    </div>

                    <Button
                      type="button"
                      variant="primary"
                      size="sm"
                      disabled={isSubmitting}
                      onClick={handleAnalyze}
                      className="w-full flex items-center justify-center gap-1.5 font-semibold"
                    >
                      {isSubmitting ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
                      <span>Continue to Algorithm Analysis</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </Button>
                  </div>
                ) : (
                  <div className="rounded-lg border border-rose-200 bg-rose-50/70 p-4 space-y-3">
                    <div className="flex items-start gap-2.5">
                      <div className="p-1 rounded-full bg-rose-100 text-rose-700 mt-0.5 shrink-0">
                        <AlertCircle className="w-4 h-4 stroke-[2.5]" />
                      </div>
                      <div className="space-y-1 min-w-0">
                        <span className="text-xs font-bold text-rose-950 block">File Rejected</span>
                        <p className="text-xs text-rose-800 leading-relaxed font-medium">
                          {validationResult.reason}
                        </p>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}
          </Card>

          {/* Compare Against Card (References OR Optional Paper B) */}
          <Card title="Compare against" bodyClassName="p-4 space-y-3">
            <div className="flex flex-wrap items-center gap-1.5">
              {comparedRefs.map((refCode) => (
                <span
                  key={refCode}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-slate-100 border border-slate-200 text-xs font-semibold text-slate-700"
                >
                  <span>{refCode}</span>
                  <button
                    type="button"
                    onClick={() => handleRemoveRef(refCode)}
                    className="text-slate-400 hover:text-rose-600"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              ))}
            </div>

            <div>
              <input
                type="text"
                value={newRefInput}
                onChange={(e) => setNewRefInput(e.target.value)}
                onKeyDown={handleAddRef}
                placeholder="Add reference code (e.g. DE, FA, SCA) and press Enter..."
                className="w-full px-3 py-1.5 text-xs text-slate-800 bg-white border border-slate-200 rounded-md focus:border-blue-500 focus:outline-none"
              />
            </div>

            <div className="pt-2 border-t border-slate-100">
              <label className="block text-[11px] font-semibold text-slate-600 mb-1.5">
                Or upload Paper B for direct Paper A vs Paper B comparison (optional)
              </label>
              <input
                type="file"
                ref={fileBInputRef}
                onChange={(e) => setSelectedFileB(e.target.files?.[0] || null)}
                accept=".pdf,.docx,.txt"
                className="hidden"
              />
              {selectedFileB ? (
                <div className="flex items-center justify-between p-2 rounded bg-slate-50 border border-slate-200 text-xs">
                  <span className="truncate font-medium text-slate-800">{selectedFileB.name}</span>
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedFileB(null);
                      if (fileBInputRef.current) fileBInputRef.current.value = '';
                    }}
                    className="text-slate-400 hover:text-rose-600 ml-2"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                </div>
              ) : (
                <Button
                  type="button"
                  variant="outline"
                  size="xs"
                  onClick={() => fileBInputRef.current?.click()}
                >
                  Select Paper B (PDF / DOCX / TXT)
                </Button>
              )}
            </div>
          </Card>

          <div className="pt-2">
            <Button
              variant="primary"
              size="lg"
              disabled={isSubmitting}
              onClick={handleAnalyze}
              className="w-full font-semibold flex items-center justify-center gap-2"
            >
              {isSubmitting && <Loader2 className="w-4 h-4 animate-spin" />}
              <span>{isSubmitting ? 'Extracting & Normalizing...' : 'Analyze algorithm'}</span>
            </Button>
            <p className="text-[11px] text-slate-400 text-center mt-2 leading-tight">
              Analysis extracts equations, normalizes symbols with SymPy, extracts 12 structural features, and persists results in MySQL.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AddAlgorithm;
