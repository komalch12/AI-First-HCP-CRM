import axiosClient from './axiosClient';

const hcpService = {
  getHcps: async (params = {}) => {
    const response = await axiosClient.get('/hcps/', { params });
    return response.data;
  },

  searchHcps: async (params = {}) => {
    const response = await axiosClient.get('/hcps/search', { params });
    return response.data;
  },

  createHcp: async (hcpData) => {
    const response = await axiosClient.post('/hcps/', hcpData);
    return response.data;
  },

  getHcp: async (hcpId) => {
    const response = await axiosClient.get(`/hcps/${hcpId}`);
    return response.data;
  },

  updateHcp: async (hcpId, hcpData) => {
    const response = await axiosClient.put(`/hcps/${hcpId}`, hcpData);
    return response.data;
  },

  deleteHcp: async (hcpId) => {
    const response = await axiosClient.delete(`/hcps/${hcpId}`);
    return response.data;
  },
};

export default hcpService;
