import { createApi, fetchBaseQuery } from '@reduxjs/toolkit/query/react';

export const crmApi = createApi({
  reducerPath: 'crmApi',
  baseQuery: fetchBaseQuery({
    baseUrl: import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1',
    prepareHeaders: (headers, { getState }) => {
      const token = getState().auth.token;
      if (token) {
        headers.set('authorization', `Bearer ${token}`);
      }
      return headers;
    },
  }),
  tagTypes: ['HCP', 'Interaction', 'Task', 'User'],
  endpoints: (builder) => ({
    login: builder.mutation({
      query: (credentials) => {
        const params = new URLSearchParams();
        params.append('username', credentials.email);
        params.append('password', credentials.password);
        return {
          url: '/auth/login',
          method: 'POST',
          body: params,
          headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
          },
        };
      },
      invalidatesTags: ['User'],
    }),
    signup: builder.mutation({
      query: (userData) => ({
        url: '/auth/signup',
        method: 'POST',
        body: userData,
      }),
    }),
    getMe: builder.query({
      query: () => '/auth/me',
      providesTags: ['User'],
    }),
    
    // HCPs Endpoints
    getHcps: builder.query({
      query: ({ q, specialty, state, status, sortBy, sortOrder, skip, limit } = {}) => {
        const params = {};
        if (specialty) params.specialty = specialty;
        if (state) params.state = state;
        if (status) params.status = status;
        if (sortBy) params.sort_by = sortBy;
        if (sortOrder) params.sort_order = sortOrder;
        if (skip !== undefined) params.skip = skip;
        if (limit !== undefined) params.limit = limit;

        if (q && q.trim()) {
          params.q = q;
          return {
            url: '/hcps/search',
            params,
          };
        }
        return {
          url: '/hcps',
          params,
        };
      },
      providesTags: ['HCP'],
    }),
    createHcp: builder.mutation({
      query: (hcp) => ({
        url: '/hcps',
        method: 'POST',
        body: hcp,
      }),
      invalidatesTags: ['HCP'],
    }),
    
    // Interactions Endpoints
    getInteractions: builder.query({
      query: (hcpId) => ({
        url: '/interactions',
        params: hcpId ? { hcp_id: hcpId } : {},
      }),
      providesTags: ['Interaction'],
    }),
    logInteraction: builder.mutation({
      query: (interaction) => ({
        url: '/interactions',
        method: 'POST',
        body: interaction,
      }),
      invalidatesTags: ['Interaction'],
    }),
    
    // Tasks Endpoints
    getTasks: builder.query({
      query: () => '/tasks',
      providesTags: ['Task'],
    }),
    createTask: builder.mutation({
      query: (task) => ({
        url: '/tasks',
        method: 'POST',
        body: task,
      }),
      invalidatesTags: ['Task'],
    }),
    updateTask: builder.mutation({
      query: ({ id, ...task }) => ({
        url: `/tasks/${id}`,
        method: 'PUT',
        body: task,
      }),
      invalidatesTags: ['Task'],
    }),
    deleteTask: builder.mutation({
      query: (id) => ({
        url: `/tasks/${id}`,
        method: 'DELETE',
      }),
      invalidatesTags: ['Task'],
    }),

    // AI Agent Endpoint
    chatWithAgent: builder.mutation({
      query: (payload) => ({
        url: '/agent/chat',
        method: 'POST',
        body: payload,
      }),
    }),
    getAgentSettings: builder.query({
      query: () => '/agent/settings',
      providesTags: ['AgentSettings'],
    }),
    updateAgentSettings: builder.mutation({
      query: (payload) => ({
        url: '/agent/settings',
        method: 'POST',
        body: payload,
      }),
      invalidatesTags: ['AgentSettings'],
    }),
  }),
});

export const {
  useLoginMutation,
  useSignupMutation,
  useGetMeQuery,
  useGetHcpsQuery,
  useCreateHcpMutation,
  useGetInteractionsQuery,
  useLogInteractionMutation,
  useGetTasksQuery,
  useCreateTaskMutation,
  useUpdateTaskMutation,
  useDeleteTaskMutation,
  useChatWithAgentMutation,
  useGetAgentSettingsQuery,
  useUpdateAgentSettingsMutation,
} = crmApi;
