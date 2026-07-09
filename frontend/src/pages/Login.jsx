import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { useDispatch } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { Activity, AlertCircle, Eye, EyeOff, Lock, Mail, User } from 'lucide-react';
import { setCredentials } from '../store/slices/authSlice';
import authService from '../services/authService';

const Login = () => {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const [isLoginTab, setIsLoginTab] = useState(true);
  const [showPassword, setShowPassword] = useState(false);
  const [apiError, setApiError] = useState('');
  const [loading, setLoading] = useState(false);

  const { register, handleSubmit, formState: { errors }, reset } = useForm();

  const onSubmit = async (data) => {
    setApiError('');
    setLoading(true);
    try {
      if (isLoginTab) {
        const payload = await authService.login(data.email, data.password);
        dispatch(setCredentials({
          user: { email: data.email },
          token: payload.access_token,
        }));
        navigate('/');
      } else {
        await authService.signup({
          email: data.email,
          password: data.password,
          full_name: data.fullName,
          role: data.role || 'msl',
        });
        reset();
        setIsLoginTab(true);
        // show success alert or login automatically
      }
    } catch (err) {
      console.error(err);
      setApiError(err.response?.data?.detail || 'An error occurred. Check input values.');
    } finally {
      setLoading(false);
    }
  };

  const switchTab = (tab) => {
    setApiError('');
    reset();
    setIsLoginTab(tab);
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-950 text-slate-100 font-sans px-4 relative overflow-hidden">
      {/* Background blur decorators */}
      <div className="absolute top-1/4 left-1/4 h-72 w-72 rounded-full bg-blue-500/10 blur-[100px] pointer-events-none" />
      <div className="absolute bottom-1/4 right-1/4 h-72 w-72 rounded-full bg-indigo-500/10 blur-[100px] pointer-events-none" />

      <motion.div 
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        className="max-w-md w-full p-8 rounded-2xl bg-slate-900/60 border border-slate-800 backdrop-blur-xl shadow-2xl space-y-6"
      >
        {/* Brand Header */}
        <div className="text-center space-y-2">
          <div className="inline-flex p-3 bg-blue-500/10 rounded-full border border-blue-500/20 text-blue-500 mb-2">
            <Activity className="h-8 w-8 animate-pulse" />
          </div>
          <h2 className="text-3xl font-extrabold text-white tracking-tight">Pharmalink CRM</h2>
          <p className="text-sm text-slate-400">AI-First Life Science Coordinator Portal</p>
        </div>

        {/* Tabs Switcher */}
        <div className="flex border-b border-slate-800 p-0.5 bg-slate-950/80 rounded-lg">
          <button
            type="button"
            onClick={() => switchTab(true)}
            className={`flex-1 py-2 text-xs font-semibold rounded-md transition-all duration-200 ${
              isLoginTab 
                ? 'bg-slate-900 text-white shadow-sm border border-slate-800' 
                : 'text-slate-500 hover:text-slate-300'
            }`}
          >
            Log In
          </button>
          <button
            type="button"
            onClick={() => switchTab(false)}
            className={`flex-1 py-2 text-xs font-semibold rounded-md transition-all duration-200 ${
              !isLoginTab 
                ? 'bg-slate-900 text-white shadow-sm border border-slate-800' 
                : 'text-slate-500 hover:text-slate-300'
            }`}
          >
            Create Account
          </button>
        </div>

        {/* API Error Message */}
        {apiError && (
          <div className="flex items-center space-x-2 text-red-450 bg-red-950/20 border border-red-500/35 p-3.5 rounded-xl text-xs">
            <AlertCircle className="h-4.5 w-4.5 shrink-0 text-red-400" />
            <span>{apiError}</span>
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <AnimatePresence mode="wait">
            {!isLoginTab && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: 'auto' }}
                exit={{ opacity: 0, height: 0 }}
                transition={{ duration: 0.2 }}
                className="space-y-4 overflow-hidden"
              >
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-400 mb-1.5">Full Name</label>
                  <div className="relative">
                    <User className="absolute left-3 top-3 h-4 w-4 text-slate-500" />
                    <input
                      type="text"
                      placeholder="Dr. Komal"
                      {...register('fullName', { required: 'Full Name is required' })}
                      className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-10 pr-4 py-2.5 text-sm focus:outline-none focus:border-blue-500 text-slate-200 placeholder-slate-600"
                    />
                  </div>
                  {errors.fullName && <p className="text-[10px] text-red-400 mt-1">{errors.fullName.message}</p>}
                </div>

                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-400 mb-1.5">Account Role</label>
                  <select
                    {...register('role')}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-blue-500 text-slate-400"
                  >
                    <option value="msl">Medical Science Liaison (MSL)</option>
                    <option value="admin">Administrator</option>
                  </select>
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-slate-400 mb-1.5">Email Address</label>
            <div className="relative">
              <Mail className="absolute left-3 top-3 h-4 w-4 text-slate-500" />
              <input
                type="email"
                placeholder="liaison@pharmalink.com"
                {...register('email', { 
                  required: 'Email is required',
                  pattern: {
                    value: /^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$/i,
                    message: 'Invalid email address'
                  }
                })}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-10 pr-4 py-2.5 text-sm focus:outline-none focus:border-blue-500 text-slate-200 placeholder-slate-600"
              />
            </div>
            {errors.email && <p className="text-[10px] text-red-400 mt-1">{errors.email.message}</p>}
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-slate-400 mb-1.5">Password</label>
            <div className="relative">
              <Lock className="absolute left-3 top-3 h-4 w-4 text-slate-500" />
              <input
                type={showPassword ? 'text' : 'password'}
                placeholder="••••••••"
                {...register('password', { 
                  required: 'Password is required',
                  minLength: { value: 5, message: 'Password must be at least 5 characters' }
                })}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-10 pr-10 py-2.5 text-sm focus:outline-none focus:border-blue-500 text-slate-200 placeholder-slate-600"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-3 text-slate-500 hover:text-slate-300"
              >
                {showPassword ? <EyeOff className="h-4.5 w-4.5" /> : <Eye className="h-4.5 w-4.5" />}
              </button>
            </div>
            {errors.password && <p className="text-[10px] text-red-400 mt-1">{errors.password.message}</p>}
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white font-medium py-3 rounded-lg text-sm transition-colors mt-2"
          >
            {loading ? 'Processing...' : isLoginTab ? 'Sign In' : 'Register Account'}
          </button>
        </form>
      </motion.div>
    </div>
  );
};

export default Login;
