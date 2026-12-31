import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { algorithmService } from '../services/algorithmService';

const AnalysisContext = createContext(null);

const STORAGE_KEYS = {
  PAPER_A_ID: 'metaequiv_paper_a_id',
  PAPER_B_ID: 'metaequiv_paper_b_id',
  TARGET_REFS: 'metaequiv_target_refs',
  LATEST_REPORT: 'metaequiv_latest_report_code',
};

export const AnalysisProvider = ({ children }) => {
  const [paperA, setPaperAState] = useState(null);
  const [paperB, setPaperBState] = useState(null);
  const [targetRefs, setTargetRefsState] = useState(() => {
    try {
      const saved = sessionStorage.getItem(STORAGE_KEYS.TARGET_REFS);
      return saved ? JSON.parse(saved) : ['PSO', 'GWO', 'WOA'];
    } catch {
      return ['PSO', 'GWO', 'WOA'];
    }
  });
  const [latestAnalysis, setLatestAnalysisState] = useState(null);
  const [isLoadingPaper, setIsLoadingPaper] = useState(false);

  const setPaperA = useCallback((paper) => {
    setPaperAState(paper);
    if (paper?.id) {
      sessionStorage.setItem(STORAGE_KEYS.PAPER_A_ID, String(paper.id));
    } else {
      sessionStorage.removeItem(STORAGE_KEYS.PAPER_A_ID);
    }
  }, []);

  const setPaperB = useCallback((paper) => {
    setPaperBState(paper);
    if (paper?.id) {
      sessionStorage.setItem(STORAGE_KEYS.PAPER_B_ID, String(paper.id));
    } else {
      sessionStorage.removeItem(STORAGE_KEYS.PAPER_B_ID);
    }
  }, []);

  const setTargetRefs = useCallback((refs) => {
    setTargetRefsState(refs);
    sessionStorage.setItem(STORAGE_KEYS.TARGET_REFS, JSON.stringify(refs));
  }, []);

  const setLatestAnalysis = useCallback((analysis) => {
    setLatestAnalysisState(analysis);
    if (analysis?.report_code) {
      sessionStorage.setItem(STORAGE_KEYS.LATEST_REPORT, analysis.report_code);
    }
  }, []);

  // Restore paperA / paperB from backend on page refresh
  useEffect(() => {
    const idA = sessionStorage.getItem(STORAGE_KEYS.PAPER_A_ID);
    const idB = sessionStorage.getItem(STORAGE_KEYS.PAPER_B_ID);
    if (idA && !paperA) {
      setIsLoadingPaper(true);
      algorithmService
        .getPaper(idA)
        .then((res) => setPaperAState(res.paper))
        .catch(() => sessionStorage.removeItem(STORAGE_KEYS.PAPER_A_ID))
        .finally(() => setIsLoadingPaper(false));
    }
    if (idB && !paperB) {
      algorithmService
        .getPaper(idB)
        .then((res) => setPaperBState(res.paper))
        .catch(() => sessionStorage.removeItem(STORAGE_KEYS.PAPER_B_ID));
    }
  }, []);

  return (
    <AnalysisContext.Provider
      value={{
        paperA,
        setPaperA,
        paperB,
        setPaperB,
        targetRefs,
        setTargetRefs,
        latestAnalysis,
        setLatestAnalysis,
        isLoadingPaper,
      }}
    >
      {children}
    </AnalysisContext.Provider>
  );
};

export const useAnalysis = () => {
  const ctx = useContext(AnalysisContext);
  if (!ctx) throw new Error('useAnalysis must be used within an AnalysisProvider');
  return ctx;
};
