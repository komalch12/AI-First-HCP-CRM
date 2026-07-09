import axiosClient from './axiosClient';

const interactionService = {
  getInteractions: async (params = {}) => {
    const response = await axiosClient.get('/interactions/', { params });
    return response.data;
  },

  logInteraction: async (interactionData) => {
    const response = await axiosClient.post('/interactions/', interactionData);
    return response.data;
  },

  searchInteractions: async (params = {}) => {
    const response = await axiosClient.get('/interactions/search', { params });
    return response.data;
  },

  updateInteraction: async (interactionId, interactionData) => {
    const response = await axiosClient.put(`/interactions/${interactionId}`, interactionData);
    return response.data;
  },

  deleteInteraction: async (interactionId) => {
    const response = await axiosClient.delete(`/interactions/${interactionId}`);
    return response.data;
  },
};

export default interactionService;
