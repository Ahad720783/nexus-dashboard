import { API_BASE_URL, apiClient } from './api';

const MAX_CLIENT_FILE_SIZE = 10 * 1024 * 1024; // 10 MB
const ALLOWED_EXTENSIONS = ['pdf', 'docx', 'txt'];

export const algorithmService = {
  async validateFile(file) {
    if (!file) {
      return {
        accepted: false,
        filename: '',
        detected_algorithms: [],
        reason: 'No file was provided for validation.',
        evidence: [],
        extracted_text_length: 0,
      };
    }

    const ext = file.name.split('.').pop()?.toLowerCase() || '';
    if (!ALLOWED_EXTENSIONS.includes(ext)) {
      return {
        accepted: false,
        filename: file.name,
        detected_algorithms: [],
        reason: `Unsupported file format (.${ext}). Please upload a PDF, DOCX, or TXT document.`,
        evidence: [],
        extracted_text_length: 0,
      };
    }

    if (file.size > MAX_CLIENT_FILE_SIZE) {
      const sizeMb = (file.size / (1024 * 1024)).toFixed(2);
      return {
        accepted: false,
        filename: file.name,
        detected_algorithms: [],
        reason: `File size exceeds the 10 MB limit (${sizeMb} MB). Please upload a smaller document.`,
        evidence: [],
        extracted_text_length: 0,
      };
    }

    const formData = new FormData();
    formData.append('file', file);

    const baseUrl = API_BASE_URL || '';
    const endpoint = `${baseUrl}/api/algorithms/validate-file`;

    try {
      const response = await fetch(endpoint, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        let errMessage = `Server error (${response.status})`;
        try {
          const errData = await response.json();
          if (errData && errData.detail) {
            errMessage = errData.detail;
          }
        } catch (_) {
          // ignore
        }
        return {
          accepted: false,
          filename: file.name,
          detected_algorithms: [],
          reason: errMessage,
          evidence: [],
          extracted_text_length: 0,
        };
      }

      return await response.json();
    } catch (networkError) {
      return {
        accepted: false,
        filename: file.name,
        detected_algorithms: [],
        reason: `Connection error: Unable to reach validation service. Ensure backend is running. (${networkError.message})`,
        evidence: [],
        extracted_text_length: 0,
      };
    }
  },

  async uploadPaper(file, metadata = {}) {
    const formData = new FormData();
    formData.append('file', file);
    if (metadata.title) formData.append('title', metadata.title);
    if (metadata.shortCode) formData.append('short_code', metadata.shortCode);
    if (metadata.category) formData.append('category', metadata.category);
    if (metadata.description) formData.append('description', metadata.description);
    if (metadata.manualEquations) formData.append('manual_equations', metadata.manualEquations);
    return apiClient.upload('/api/papers/upload', formData);
  },

  async createManualPaper(payload) {
    return apiClient.post('/api/papers/manual', payload);
  },

  async getPaper(paperId) {
    return apiClient.get(`/api/papers/${paperId}`);
  },

  async listPapers() {
    return apiClient.get('/api/papers');
  },

  async updatePaperEquations(paperId, equations) {
    return apiClient.put(`/api/papers/${paperId}/equations`, equations);
  },

  async getReferenceAlgorithms() {
    return apiClient.get('/api/papers/references');
  },

  async comparePapers(payload) {
    return apiClient.post('/api/analysis/compare', payload);
  },

  async getAnalysisResult(reportId) {
    return apiClient.get(`/api/analysis/results/${reportId}`);
  },

  async updateAnalysisResult(reportId, payload) {
    return apiClient.patch(`/api/analysis/results/${reportId}`, payload);
  },

  async getAnalysisHistory(params = {}) {
    const query = new URLSearchParams();
    if (params.category) query.set('category', params.category);
    if (params.reference) query.set('reference', params.reference);
    const qs = query.toString();
    return apiClient.get(`/api/analysis/history${qs ? `?${qs}` : ''}`);
  },
};

export default algorithmService;
