import axios from 'axios';
import AsyncStorage from '@react-native-async-storage/async-storage';

const API_BASE_URL = 'http://10.0.2.2:5000';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'multipart/form-data',
  },
});

api.interceptors.request.use(
  async (config) => {
    const token = await AsyncStorage.getItem('userToken');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      await AsyncStorage.removeItem('userToken');
    }
    return Promise.reject(error);
  }
);

export const diagnosisApi = {
  identify: async (imageUri, options = {}) => {
    const formData = new FormData();
    
    const filename = imageUri.split('/').pop();
    const match = /\.(\w+)$/.exec(filename || '');
    const type = match ? `image/${match[1]}` : 'image/jpeg';
    
    formData.append('image', {
      uri: imageUri,
      name: filename || 'image.jpg',
      type: type,
    });
    
    if (options.latitude !== undefined) {
      formData.append('latitude', options.latitude.toString());
    }
    if (options.longitude !== undefined) {
      formData.append('longitude', options.longitude.toString());
    }
    if (options.useEnhancement !== undefined) {
      formData.append('use_enhancement', options.useEnhancement.toString());
    }
    if (options.notes) {
      formData.append('notes', options.notes);
    }
    if (options.userId) {
      formData.append('user_id', options.userId);
    }
    if (options.isOffline !== undefined) {
      formData.append('is_offline', options.isOffline.toString());
    }
    
    return api.post('/api/diagnosis/identify', formData);
  },

  getHistory: async (userId, limit = 20, offset = 0) => {
    const params = { limit, offset };
    if (userId) {
      params.user_id = userId;
    }
    return api.get('/api/diagnosis/history', { params });
  },

  getDiagnosis: async (diagnosisId) => {
    return api.get(`/api/diagnosis/${diagnosisId}`);
  },

  submitReview: async (diagnosisId, status, comment = '') => {
    return api.post(`/api/diagnosis/${diagnosisId}/review`, {
      status,
      comment,
    });
  },

  getStats: async (userId) => {
    const params = {};
    if (userId) {
      params.user_id = userId;
    }
    return api.get('/api/diagnosis/stats', { params });
  },
};

export const gpsApi = {
  getLocationInfo: async (latitude, longitude) => {
    return api.get('/api/gps/location', {
      params: { latitude, longitude },
    });
  },

  getRegion: async (latitude, longitude) => {
    return api.get('/api/gps/region', {
      params: { latitude, longitude },
    });
  },

  getCommonDiseases: async (latitude, longitude) => {
    return api.get('/api/gps/common-diseases', {
      params: { latitude, longitude },
    });
  },

  getNearbyDiagnoses: async (latitude, longitude, radiusKm = 50, limit = 10) => {
    return api.get('/api/gps/nearby-diagnoses', {
      params: { latitude, longitude, radius_km: radiusKm, limit },
    });
  },

  getAllRegions: async () => {
    return api.get('/api/gps/regions');
  },
};

export const modelApi = {
  getModelInfo: async () => {
    return api.get('/api/model/info');
  },

  getLabels: async () => {
    return api.get('/api/model/labels');
  },

  predict: async (imageUri, topK = 5, useEnhancement = false) => {
    const formData = new FormData();
    
    const filename = imageUri.split('/').pop();
    const match = /\.(\w+)$/.exec(filename || '');
    const type = match ? `image/${match[1]}` : 'image/jpeg';
    
    formData.append('image', {
      uri: imageUri,
      name: filename || 'image.jpg',
      type: type,
    });
    formData.append('top_k', topK.toString());
    formData.append('use_enhancement', useEnhancement.toString());
    
    return api.post('/api/model/predict', formData);
  },

  enhanceImage: async (imageUri) => {
    const formData = new FormData();
    
    const filename = imageUri.split('/').pop();
    const match = /\.(\w+)$/.exec(filename || '');
    const type = match ? `image/${match[1]}` : 'image/jpeg';
    
    formData.append('image', {
      uri: imageUri,
      name: filename || 'image.jpg',
      type: type,
    });
    
    return api.post('/api/model/enhance', formData);
  },
};

export const pesticideApi = {
  listAll: async () => {
    return api.get('/api/pesticide/');
  },

  getRecommendation: async (diseaseName, severity, plantType) => {
    const params = { disease_name: diseaseName };
    if (severity !== undefined) {
      params.severity = severity;
    }
    if (plantType) {
      params.plant_type = plantType;
    }
    return api.get('/api/pesticide/recommend', { params });
  },

  getPesticide: async (pesticideId) => {
    return api.get(`/api/pesticide/${pesticideId}`);
  },

  search: async (query, disease, category) => {
    const params = {};
    if (query) params.q = query;
    if (disease) params.disease = disease;
    if (category) params.category = category;
    return api.get('/api/pesticide/search', { params });
  },

  getCategories: async () => {
    return api.get('/api/pesticide/categories');
  },
};

export const syncApi = {
  uploadOfflineDiagnoses: async (diagnoses, userId, deviceId) => {
    return api.post('/api/sync/upload', {
      diagnoses,
      user_id: userId,
      device_id: deviceId,
    });
  },

  getPendingReviews: async (userId, limit = 50, offset = 0) => {
    const params = { limit, offset };
    if (userId) {
      params.user_id = userId;
    }
    return api.get('/api/sync/pending', { params });
  },

  batchReview: async (reviews, reviewerId) => {
    return api.post('/api/sync/review', {
      reviews,
      reviewer_id: reviewerId,
    });
  },

  getSyncStatus: async (userId, lastSyncTime) => {
    const params = {};
    if (userId) params.user_id = userId;
    if (lastSyncTime) params.last_sync_time = lastSyncTime;
    return api.get('/api/sync/sync-status', { params });
  },

  pullUpdates: async (userId, lastSyncTime, limit = 100, offset = 0) => {
    const params = { limit, offset };
    if (userId) params.user_id = userId;
    if (lastSyncTime) params.last_sync_time = lastSyncTime;
    return api.get('/api/sync/pull-updates', { params });
  },
};

export default api;
