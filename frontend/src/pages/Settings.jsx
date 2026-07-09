import React, { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { motion } from 'framer-motion';
import { Settings as SettingsIcon, Shield, Cpu, Key, AlertCircle, CheckCircle2 } from 'lucide-react';
import agentService from '../services/agentService';
import authService from '../services/authService';

const Settings = () => {
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState('');
  const [apiSuccess, setApiSuccess] = useState('');

  const { register, handleSubmit, setValue } = useForm();

  const loadSettingsData = async () => {
    try {
      setLoading(true);
      const user = await authService.getMe();
      setProfile(user);

      // Fetch agent configurations
      const agentConfig = await agentService.getAgentSettings();
      if (agentConfig) {
        setValue('llm_model', agentConfig.llm_model || 'gemma2-9b-it');
        setValue('groq_api_key', agentConfig.groq_api_key || '');
        setValue('system_prompt', agentConfig.system_prompt || '');
      }
    } catch (err) {
      console.error("Failed to load settings", err);
      setApiError('Could not load current configurations. Verify backend status.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSettingsData();
  }, []);

  const onSubmit = async (data) => {
    setApiError('');
    setApiSuccess('');
    try {
      await agentService.updateAgentSettings({
        llm_model: data.llm_model,
        groq_api_key: data.groq_api_key,
        system_prompt: data.system_prompt
      });
      setApiSuccess('System and AI Copilot configurations saved successfully!');
    } catch (err) {
      console.error(err);
      setApiError('Failed to update configurations. Ensure values are valid.');
    }
  };

  return (
    <div className="flex-1 overflow-y-auto p-6 space-y-6 h-full max-w-4xl">
      
      {/* Header */}
      <div>
        <h1 className="text-2xl font-extrabold text-white tracking-tight flex items-center space-x-2">
          <SettingsIcon className="h-6 w-6 text-slate-400" />
          <span>System Configurations</span>
        </h1>
        <p className="text-sm text-slate-400">Manage LLM parameters, secure API keys, and liaison profile details.</p>
      </div>

      {/* Alerts */}
      {apiError && (
        <div className="flex items-center space-x-2 text-red-400 bg-red-500/10 border border-red-500/20 p-3.5 rounded-xl text-xs">
          <AlertCircle className="h-4.5 w-4.5 shrink-0" />
          <span>{apiError}</span>
        </div>
      )}
      {apiSuccess && (
        <div className="flex items-center space-x-2 text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 p-3.5 rounded-xl text-xs">
          <CheckCircle2 className="h-4.5 w-4.5 shrink-0" />
          <span>{apiSuccess}</span>
        </div>
      )}

      {loading ? (
        <div className="text-sm text-slate-500">Loading configurations...</div>
      ) : (
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
          
          {/* AI Settings Section */}
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-2xl shadow-md space-y-5">
            <h3 className="text-base font-bold text-white flex items-center space-x-2 border-b border-slate-850 pb-3">
              <Cpu className="h-5 w-5 text-blue-400" />
              <span>AI Coordinator & Copilot (LangGraph)</span>
            </h3>

            <div className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-400 mb-1.5">LLM Provider Model</label>
                  <select 
                    {...register('llm_model')}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2.5 text-xs focus:outline-none focus:border-blue-500 text-slate-350"
                  >
                    <option value="gemma2-9b-it">gemma2-9b-it (Groq Default)</option>
                    <option value="llama-3.1-70b-versatile">llama-3.1-70b-versatile (Llama 3.1)</option>
                    <option value="mixtral-8x7b-32768">mixtral-8x7b-32768 (Mixtral)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-400 mb-1.5 flex items-center space-x-1">
                    <Key className="h-3.5 w-3.5 text-slate-500" />
                    <span>Groq Cloud API Key</span>
                  </label>
                  <input 
                    type="password" 
                    placeholder="gsk_••••••••••••••••••••"
                    {...register('groq_api_key')}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2.5 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-slate-400 mb-1.5">Agent System Prompt / Guidelines</label>
                <textarea 
                  rows={5}
                  placeholder="You are an enterprise Medical Science Liaison (MSL) assistant..."
                  {...register('system_prompt')}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2.5 text-xs focus:outline-none focus:border-blue-500 text-slate-200 font-mono"
                />
                <p className="text-[10px] text-slate-500 mt-1">Custom instructions will drive the conversational personality, safety rails, and response formats of the AI Copilot.</p>
              </div>
            </div>
          </div>

          {/* Liaison Profile Settings Section */}
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-2xl shadow-md space-y-5">
            <h3 className="text-base font-bold text-white flex items-center space-x-2 border-b border-slate-850 pb-3">
              <Shield className="h-5 w-5 text-indigo-400" />
              <span>User Profile & Security Scope</span>
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
              <div className="p-4 bg-slate-950/60 border border-slate-850 rounded-xl space-y-1">
                <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider">Liaison Name</span>
                <p className="text-slate-200 font-semibold">{profile?.full_name || 'CRM User'}</p>
              </div>
              <div className="p-4 bg-slate-950/60 border border-slate-850 rounded-xl space-y-1">
                <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider">Registered Email</span>
                <p className="text-slate-200 font-semibold">{profile?.email || 'N/A'}</p>
              </div>
              <div className="p-4 bg-slate-950/60 border border-slate-855 rounded-xl space-y-1">
                <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider">Assigned Role</span>
                <p className="text-blue-400 font-bold uppercase tracking-wide text-xs">{profile?.role || 'MSL'}</p>
              </div>
              <div className="p-4 bg-slate-950/60 border border-slate-855 rounded-xl space-y-1">
                <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider">Liaison System ID</span>
                <p className="text-slate-450 font-mono text-[11px] truncate">{profile?.id}</p>
              </div>
            </div>
          </div>

          {/* Action buttons */}
          <div className="flex justify-end space-x-2 pt-2">
            <button
              type="submit"
              className="bg-blue-600 hover:bg-blue-500 text-white px-5 py-3 rounded-xl text-xs font-bold shadow-md transition-colors"
            >
              Save Configuration
            </button>
          </div>

        </form>
      )}

    </div>
  );
};

export default Settings;
