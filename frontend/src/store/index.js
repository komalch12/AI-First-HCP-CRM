import { configureStore } from '@reduxjs/toolkit';
import authReducer from './slices/authSlice';
import interactionReducer from './slices/interactionSlice';
import { crmApi } from '../services/api';

export const store = configureStore({
  reducer: {
    auth: authReducer,
    interactions: interactionReducer,
    [crmApi.reducerPath]: crmApi.reducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: false,
    }).concat(crmApi.middleware),
});
