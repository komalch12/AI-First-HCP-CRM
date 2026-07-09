import axiosClient from './axiosClient';

const taskService = {
  getTasks: async (params = {}) => {
    const response = await axiosClient.get('/tasks/', { params });
    return response.data;
  },

  createTask: async (taskData) => {
    const response = await axiosClient.post('/tasks/', taskData);
    return response.data;
  },

  updateTask: async (taskId, taskData) => {
    const response = await axiosClient.put(`/tasks/${taskId}`, taskData);
    return response.data;
  },

  deleteTask: async (taskId) => {
    const response = await axiosClient.delete(`/tasks/${taskId}`);
    return response.data;
  },
};

export default taskService;
