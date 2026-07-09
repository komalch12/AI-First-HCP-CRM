import axiosClient from './axiosClient';

const agentService = {
  chatWithAgent: async (payload) => {
    const response = await axiosClient.post('/agent/chat', payload);
    return response.data;
  },

  chatWithAgentStream: async (payload) => {
    const token = localStorage.getItem('crm_token');
    const apiURL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';
    const response = await fetch(`${apiURL}/agent/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': token ? `Bearer ${token}` : '',
      },
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    return response.body;
  },

  getAgentSettings: async () => {
    const response = await axiosClient.get('/agent/settings');
    return response.data;
  },

  updateAgentSettings: async (payload) => {
    const response = await axiosClient.post('/agent/settings', payload);
    return response.data;
  },
};

export default agentService;
