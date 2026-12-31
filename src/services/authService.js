import { apiClient } from './api';
import { getStorageItem, setStorageItem, removeStorageItem } from '../utils/storage';

const AUTH_USER_KEY = 'nexus_current_user';
const AUTH_TOKEN_KEY = 'nexus_auth_token';

export const formatNameFromEmail = (email) => {
  if (!email || typeof email !== 'string') return 'Institutional Reviewer';
  const local = email.split('@')[0];
  const parts = local.split(/[._-]+/).filter(Boolean);
  if (parts.length === 0) return 'Institutional Reviewer';
  return parts
    .map((p) => p.charAt(0).toUpperCase() + p.slice(1).toLowerCase())
    .join(' ');
};

export const authService = {
  async login(email, password) {
    if (!email || !password) {
      throw new Error('Please provide both email and password.');
    }
    const data = await apiClient.post('/api/auth/login', {
      email: email.trim(),
      password,
    });
    setStorageItem(AUTH_USER_KEY, data.user);
    localStorage.setItem(AUTH_TOKEN_KEY, data.token);
    return data;
  },

  async register(payload) {
    const data = await apiClient.post('/api/auth/register', {
      name: payload.name,
      email: payload.email,
      password: payload.password,
      role: payload.role || 'Institutional Reviewer',
    });
    setStorageItem(AUTH_USER_KEY, data.user);
    localStorage.setItem(AUTH_TOKEN_KEY, data.token);
    return data;
  },

  async loginGuest() {
    const data = await apiClient.post('/api/auth/guest', {});
    setStorageItem(AUTH_USER_KEY, data.user);
    localStorage.setItem(AUTH_TOKEN_KEY, data.token);
    return data;
  },

  async getCurrentUser() {
    const storedUser = getStorageItem(AUTH_USER_KEY, null);
    const token = localStorage.getItem(AUTH_TOKEN_KEY);
    if (!token || !storedUser) {
      return { user: null, token: null };
    }
    if (storedUser.isGuest) {
      return { user: storedUser, token };
    }
    try {
      const res = await apiClient.get('/api/auth/me');
      setStorageItem(AUTH_USER_KEY, res.user);
      return { user: res.user, token };
    } catch (_) {
      removeStorageItem(AUTH_USER_KEY);
      localStorage.removeItem(AUTH_TOKEN_KEY);
      return { user: null, token: null };
    }
  },

  async updateProfile(profileData) {
    const current = getStorageItem(AUTH_USER_KEY, null) || {};
    const updated = { ...current, ...profileData };
    setStorageItem(AUTH_USER_KEY, updated);
    return updated;
  },

  async logout() {
    removeStorageItem(AUTH_USER_KEY);
    localStorage.removeItem(AUTH_TOKEN_KEY);
    return { success: true };
  },
};
