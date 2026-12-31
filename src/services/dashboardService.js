import { apiClient } from './api';

export const dashboardService = {
  async getOverviewData() {
    return apiClient.get('/api/dashboard/overview');
  },
};
