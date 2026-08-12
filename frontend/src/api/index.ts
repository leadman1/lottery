import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 10000,
  headers: { 'Content-Type': 'application/json' },
})

// 球队相关接口
export const teamApi = {
  getAll: () => api.get('/teams'),
  getById: (id: number) => api.get(`/teams/${id}`),
  create: (data: unknown) => api.post('/teams', data),
  update: (id: number, data: unknown) => api.put(`/teams/${id}`, data),
}

// 比赛相关接口
export const matchApi = {
  getAll: (params?: { league?: string; status?: string }) => api.get('/matches', { params }),
  getById: (id: number) => api.get(`/matches/${id}`),
  create: (data: unknown) => api.post('/matches', data),
  updateResult: (id: number, data: unknown) => api.put(`/matches/${id}/result`, data),
}

// 赔率相关接口
export const oddsApi = {
  getByMatch: (matchId: number) => api.get(`/odds/match/${matchId}`),
  getHistory: (matchId: number) => api.get(`/odds/match/${matchId}/history`),
}

// 预测相关接口
export const predictionApi = {
  predict: (matchId: number) => api.post(`/predictions/predict/${matchId}`),
  getHistory: (params?: { page?: number; size?: number }) => api.get('/predictions', { params }),
  getAccuracy: () => api.get('/predictions/accuracy'),
}

export default api
