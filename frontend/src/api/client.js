import axios from 'axios';

// Create axios instance with base URL from environment
const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

export const api = {
  // Prices
  getCurrentPrices: (params) => apiClient.get('/prices/current', { params }),
  getPriceHistory: (params) => apiClient.get('/prices/history', { params }),
  getForecast: (params) => apiClient.get('/prices/forecast', { params }),
  getAnomalies: (params) => apiClient.get('/prices/anomalies', { params }),
  
  // Trips
  estimateTrip: (data) => apiClient.post('/trip/estimate', data),
  compareTrip: (data) => apiClient.post('/trip/compare', data),
  
  // Analytics
  getTrends: (params) => apiClient.get('/analytics/trends', { params }),
  getCityComparison: (params) => apiClient.get('/analytics/comparison', { params }),
  getVehicles: () => apiClient.get('/analytics/vehicles'),
  getCities: () => apiClient.get('/analytics/cities'),
};

export default api;
