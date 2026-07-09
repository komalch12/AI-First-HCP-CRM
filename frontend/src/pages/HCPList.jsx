import React, { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Users, Search, Plus, MapPin, SlidersHorizontal, ChevronLeft, ChevronRight, 
  Trash, X, ShieldAlert, Phone, Mail, FileText, CheckCircle, MessageSquare 
} from 'lucide-react';
import hcpService from '../services/hcpService';
import interactionService from '../services/interactionService';
import taskService from '../services/taskService';

const HCPList = () => {
  // Directory state
  const [hcps, setHcps] = useState([]);
  const [meta, setMeta] = useState({ total: 0, page: 1, size: 5, pages: 1 });
  const [loading, setLoading] = useState(true);
  const [selectedHcpId, setSelectedHcpId] = useState(null);
  const [selectedHcp, setSelectedHcp] = useState(null);
  const [selectedHcpInteractions, setSelectedHcpInteractions] = useState([]);
  const [selectedHcpTasks, setSelectedHcpTasks] = useState([]);

  // Filters & State
  const [specialtyFilter, setSpecialtyFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [stateFilter, setStateFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [sortBy, setSortBy] = useState('created_at');
  const [sortOrder, setSortOrder] = useState('desc');
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(5);
  const [showAdvancedFilters, setShowAdvancedFilters] = useState(false);

  // Modal State
  const [showRegisterModal, setShowRegisterModal] = useState(false);
  const [registerError, setRegisterError] = useState('');
  const { register, handleSubmit, formState: { errors }, reset } = useForm();

  const fetchHcps = async () => {
    try {
      setLoading(true);
      const params = {
        specialty: specialtyFilter || undefined,
        state: stateFilter || undefined,
        status: statusFilter || undefined,
        sort_by: sortBy,
        sort_order: sortOrder,
        skip: (page - 1) * pageSize,
        limit: pageSize
      };

      let response;
      if (searchQuery.trim()) {
        response = await hcpService.searchHcps({ ...params, q: searchQuery });
      } else {
        response = await hcpService.getHcps(params);
      }

      setHcps(response.items);
      setMeta(response.meta);
    } catch (err) {
      console.error("Error retrieving HCPs", err);
    } finally {
      setLoading(false);
    }
  };

  const fetchSelectedHcpDetails = async (id) => {
    try {
      const hcp = await hcpService.getHcp(id);
      const interactions = await interactionService.getInteractions({ hcp_id: id });
      const tasks = await taskService.getTasks({ hcp_id: id });

      setSelectedHcp(hcp);
      setSelectedHcpInteractions(interactions);
      setSelectedHcpTasks(tasks);
    } catch (err) {
      console.error("Error fetching HCP details", err);
    }
  };

  useEffect(() => {
    fetchHcps();
  }, [searchQuery, specialtyFilter, stateFilter, statusFilter, sortBy, sortOrder, page, pageSize]);

  useEffect(() => {
    setPage(1);
  }, [searchQuery, specialtyFilter, stateFilter, statusFilter, sortBy, sortOrder, pageSize]);

  useEffect(() => {
    if (selectedHcpId) {
      fetchSelectedHcpDetails(selectedHcpId);
    } else {
      setSelectedHcp(null);
      setSelectedHcpInteractions([]);
      setSelectedHcpTasks([]);
    }
  }, [selectedHcpId]);

  const handleRegisterHcp = async (data) => {
    setRegisterError('');
    try {
      const newHcp = await hcpService.createHcp(data);
      setShowRegisterModal(false);
      reset();
      fetchHcps();
      setSelectedHcpId(newHcp.id);
    } catch (err) {
      console.error(err);
      setRegisterError(err.response?.data?.detail || "Registration failed. Ensure NPI (10-digits) is unique.");
    }
  };

  const handleDeleteHcp = async (id) => {
    if (!window.confirm("Are you sure you want to remove this doctor profile?")) return;
    try {
      await hcpService.deleteHcp(id);
      if (selectedHcpId === id) setSelectedHcpId(null);
      fetchHcps();
    } catch (err) {
      alert("Error deleting HCP: " + (err.response?.data?.detail || "Insufficient permissions. Admin/MSL role required."));
    }
  };

  return (
    <div className="flex-1 grid grid-cols-1 lg:grid-cols-12 overflow-hidden h-full">
      
      {/* LEFT COLUMN: Directory List (Lg: col-span-5) */}
      <section className="lg:col-span-5 border-r border-slate-800 flex flex-col p-4 space-y-4 overflow-y-auto h-full bg-slate-950/20">
        
        {/* Header */}
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-white flex items-center space-x-2">
            <Users className="h-5 w-5 text-blue-400" />
            <span>Doctor Directory</span>
          </h2>
          <button 
            onClick={() => setShowRegisterModal(true)}
            className="flex items-center space-x-1.5 bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold px-3 py-2 rounded-lg transition-colors"
          >
            <Plus className="h-4 w-4" />
            <span>Register Doctor</span>
          </button>
        </div>

        {/* Search & Filters */}
        <div className="space-y-2">
          <div className="flex gap-2">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-3 h-4 w-4 text-slate-500" />
              <input 
                type="text" 
                placeholder="Search name, NPI, state..." 
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-slate-900 border border-slate-850 rounded-lg pl-10 pr-4 py-2 text-sm focus:outline-none focus:border-blue-500 text-slate-200 placeholder-slate-500"
              />
            </div>
            <button 
              onClick={() => setShowAdvancedFilters(!showAdvancedFilters)}
              className={`p-2.5 rounded-lg border transition-colors flex items-center justify-center ${
                showAdvancedFilters || specialtyFilter || stateFilter || statusFilter
                  ? 'bg-blue-600/10 border-blue-500/50 text-blue-400' 
                  : 'bg-slate-900 border-slate-850 text-slate-400 hover:text-slate-200'
              }`}
            >
              <SlidersHorizontal className="h-4 w-4" />
            </button>
          </div>

          {/* Advanced Filters Drawer */}
          {(showAdvancedFilters || specialtyFilter || stateFilter || statusFilter) && (
            <div className="p-3 bg-slate-900/60 border border-slate-850 rounded-xl space-y-3 mt-2">
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="text-[9px] text-slate-500 font-bold uppercase tracking-wider">Specialty</label>
                  <input 
                    type="text" 
                    placeholder="e.g. Oncology" 
                    value={specialtyFilter}
                    onChange={(e) => setSpecialtyFilter(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg px-2 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-blue-500"
                  />
                </div>
                <div>
                  <label className="text-[9px] text-slate-500 font-bold uppercase tracking-wider">State</label>
                  <input 
                    type="text" 
                    placeholder="e.g. CA" 
                    value={stateFilter}
                    onChange={(e) => setStateFilter(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg px-2 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-blue-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="text-[9px] text-slate-500 font-bold uppercase tracking-wider">Status</label>
                  <select
                    value={statusFilter}
                    onChange={(e) => setStatusFilter(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg px-2 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-blue-500"
                  >
                    <option value="">All Statuses</option>
                    <option value="active">Active</option>
                    <option value="inactive">Inactive</option>
                  </select>
                </div>
                <div>
                  <label className="text-[9px] text-slate-500 font-bold uppercase tracking-wider">Sort By</label>
                  <select
                    value={`${sortBy}:${sortOrder}`}
                    onChange={(e) => {
                      const [field, order] = e.target.value.split(':');
                      setSortBy(field);
                      setSortOrder(order);
                    }}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg px-2 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-blue-500"
                  >
                    <option value="created_at:desc">Newest First</option>
                    <option value="created_at:asc">Oldest First</option>
                    <option value="last_name:asc">Name (A-Z)</option>
                    <option value="last_name:desc">Name (Z-A)</option>
                    <option value="specialty:asc">Specialty (A-Z)</option>
                  </select>
                </div>
              </div>

              {(specialtyFilter || stateFilter || statusFilter || searchQuery) && (
                <div className="flex justify-end pt-1">
                  <button
                    onClick={() => {
                      setSpecialtyFilter('');
                      setSearchQuery('');
                      setStateFilter('');
                      setStatusFilter('');
                    }}
                    className="text-[9px] text-blue-400 hover:text-blue-300 font-bold uppercase tracking-wider"
                  >
                    Clear Filters
                  </button>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Directory List Container */}
        <div className="flex-1 space-y-3 overflow-y-auto pr-1">
          {loading ? (
            <div className="text-center py-12 text-sm text-slate-500">Loading Directory...</div>
          ) : hcps.length === 0 ? (
            <div className="text-center py-12 text-sm text-slate-500 border border-dashed border-slate-800 rounded-xl">
              No profiles found matching search filters.
            </div>
          ) : (
            hcps.map((hcp) => (
              <div 
                key={hcp.id}
                onClick={() => setSelectedHcpId(hcp.id)}
                className={`p-4 rounded-xl border text-left cursor-pointer transition-all ${
                  selectedHcpId === hcp.id 
                    ? 'bg-blue-500/10 border-blue-500/50 shadow-[0_0_15px_rgba(59,130,246,0.1)]' 
                    : 'bg-slate-900/40 border-slate-850 hover:border-slate-800'
                }`}
              >
                <div className="flex items-start justify-between">
                  <p className="font-bold text-white text-base">Dr. {hcp.first_name} {hcp.last_name}</p>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDeleteHcp(hcp.id);
                    }}
                    className="text-slate-500 hover:text-red-400 transition-colors"
                  >
                    <Trash className="h-3.5 w-3.5" />
                  </button>
                </div>
                <div className="flex items-center justify-between mt-2.5 text-xs">
                  <span className="px-2 py-0.5 rounded-full bg-blue-500/10 border border-blue-500/20 text-blue-400 font-semibold">{hcp.specialty}</span>
                  <span className="text-slate-400 flex items-center"><MapPin className="h-3.5 w-3.5 mr-0.5" />{hcp.state || 'N/A'}</span>
                </div>
                <p className="text-xs text-slate-500 mt-2 truncate font-medium">{hcp.institution}</p>
                <div className="flex items-center justify-between border-t border-slate-850/50 mt-3 pt-2 text-[10px] text-slate-500 font-semibold uppercase tracking-wider">
                  <span>NPI: {hcp.npi}</span>
                  <span className={hcp.status === 'active' ? 'text-emerald-400' : 'text-slate-500'}>{hcp.status}</span>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Pagination Bar */}
        {meta && (
          <div className="flex items-center justify-between border-t border-slate-850/80 pt-3 mt-1 text-xs">
            <div className="flex items-center space-x-2">
              <span className="text-slate-500">Show:</span>
              <select
                value={pageSize}
                onChange={(e) => setPageSize(Number(e.target.value))}
                className="bg-slate-950 border border-slate-800 rounded px-1.5 py-0.5 text-slate-350 text-xs focus:outline-none"
              >
                <option value={5}>5</option>
                <option value={10}>10</option>
                <option value={20}>20</option>
              </select>
              <span className="text-slate-400">Total: {meta.total}</span>
            </div>
            {meta.pages > 1 && (
              <div className="flex items-center space-x-2">
                <span className="text-slate-400">{meta.page} / {meta.pages}</span>
                <div className="flex items-center space-x-1">
                  <button
                    disabled={page <= 1}
                    onClick={() => setPage(p => Math.max(1, p - 1))}
                    className="p-1.5 rounded-lg border border-slate-800 bg-slate-900 text-slate-400 hover:text-white disabled:opacity-30 disabled:hover:text-slate-400 transition-colors"
                  >
                    <ChevronLeft className="h-3.5 w-3.5" />
                  </button>
                  <button
                    disabled={page >= meta.pages}
                    onClick={() => setPage(p => Math.min(meta.pages, p + 1))}
                    className="p-1.5 rounded-lg border border-slate-800 bg-slate-900 text-slate-400 hover:text-white disabled:opacity-30 disabled:hover:text-slate-400 transition-colors"
                  >
                    <ChevronRight className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            )}
          </div>
        )}
      </section>

      {/* RIGHT COLUMN: Profile details, Interactions feed, Tasks queue (Lg: col-span-7) */}
      <section className="lg:col-span-7 p-6 overflow-y-auto space-y-6 bg-slate-950/40">
        {selectedHcp ? (
          <div className="space-y-6">
            
            {/* HCP Profile Card */}
            <div className="bg-slate-900/40 border border-slate-800 p-5 rounded-2xl relative shadow-md">
              <div className="flex items-start justify-between">
                <div className="space-y-1">
                  <h3 className="text-xl font-bold text-white">Dr. {selectedHcp.first_name} {selectedHcp.last_name}</h3>
                  <p className="text-sm text-blue-400 font-semibold">{selectedHcp.specialty}</p>
                </div>
                <span className={`px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider border ${
                  selectedHcp.status === 'active' 
                    ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-400' 
                    : 'bg-slate-800 border-slate-700 text-slate-400'
                }`}>
                  {selectedHcp.status}
                </span>
              </div>

              {/* Attributes Grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-5 border-t border-slate-800/80 pt-4">
                <div className="flex items-center space-x-3 text-sm">
                  <Mail className="h-4.5 w-4.5 text-slate-500 shrink-0" />
                  <span className="text-slate-200 truncate">{selectedHcp.email}</span>
                </div>
                <div className="flex items-center space-x-3 text-sm">
                  <Phone className="h-4.5 w-4.5 text-slate-500 shrink-0" />
                  <span className="text-slate-200 truncate">{selectedHcp.phone || 'N/A'}</span>
                </div>
                <div className="flex items-center space-x-3 text-sm">
                  <MapPin className="h-4.5 w-4.5 text-slate-500 shrink-0" />
                  <span className="text-slate-200 truncate">
                    {selectedHcp.state ? `${selectedHcp.state} Office` : 'State N/A'}
                  </span>
                </div>
                <div className="flex items-center space-x-3 text-sm">
                  <FileText className="h-4.5 w-4.5 text-slate-500 shrink-0" />
                  <span className="text-slate-200">License: {selectedHcp.license_number || 'N/A'}</span>
                </div>
              </div>
              <p className="text-xs text-slate-500 mt-4 uppercase tracking-wider font-semibold">
                Institution: <span className="text-slate-350">{selectedHcp.institution || 'N/A'}</span> | NPI: <span className="text-slate-350">{selectedHcp.npi}</span>
              </p>
            </div>

            {/* Sub Grid for Interactions & Tasks */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              
              {/* Interactions Timeline */}
              <div className="space-y-3">
                <h4 className="text-sm font-bold text-white flex items-center space-x-2 border-b border-slate-850 pb-2">
                  <MessageSquare className="h-4 w-4 text-indigo-400" />
                  <span>Logged Interactions ({selectedHcpInteractions.length})</span>
                </h4>
                
                <div className="space-y-3 overflow-y-auto max-h-[300px]">
                  {selectedHcpInteractions.length === 0 ? (
                    <p className="text-xs text-slate-500 py-6 text-center italic">No interactions logged with this doctor.</p>
                  ) : (
                    selectedHcpInteractions.map(log => (
                      <div key={log.id} className="p-3 bg-slate-900/60 border border-slate-850 rounded-xl space-y-1.5">
                        <div className="flex items-center justify-between text-[9px] text-slate-500">
                          <span className="font-bold text-indigo-400">{log.type}</span>
                          <span>{new Date(log.date).toLocaleDateString()}</span>
                        </div>
                        <p className="text-xs font-bold text-white">{log.summary}</p>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* Action Items */}
              <div className="space-y-3">
                <h4 className="text-sm font-bold text-white flex items-center space-x-2 border-b border-slate-850 pb-2">
                  <CheckCircle className="h-4 w-4 text-emerald-400" />
                  <span>Associated Action Items ({selectedHcpTasks.length})</span>
                </h4>
                
                <div className="space-y-2 overflow-y-auto max-h-[300px]">
                  {selectedHcpTasks.length === 0 ? (
                    <p className="text-xs text-slate-500 py-6 text-center italic">No pending tasks for this doctor.</p>
                  ) : (
                    selectedHcpTasks.map(task => (
                      <div key={task.id} className="p-3 bg-slate-900/60 border border-slate-850 rounded-xl flex items-center justify-between">
                        <div className="min-w-0">
                          <p className="text-xs font-semibold text-slate-250 truncate">{task.title}</p>
                          <span className="text-[9px] text-slate-500">Priority: {task.priority}</span>
                        </div>
                        <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold ${
                          task.status === 'Completed' ? 'bg-emerald-500/10 text-emerald-400' : 'bg-slate-850 text-slate-450'
                        }`}>
                          {task.status}
                        </span>
                      </div>
                    ))
                  )}
                </div>
              </div>

            </div>

          </div>
        ) : (
          <div className="h-full flex flex-col items-center justify-center text-center text-slate-500 space-y-3">
            <Users className="h-10 w-10 text-slate-700" />
            <p className="text-sm font-semibold">No Doctor Selected</p>
            <p className="text-xs max-w-[280px]">Select a medical professional from the directory sidebar to review contact data, interactions, and follow-ups.</p>
          </div>
        )}
      </section>

      {/* Register Doctor Modal */}
      <AnimatePresence>
        {showRegisterModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
            <motion.div 
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="bg-slate-900 border border-slate-800 rounded-2xl max-w-lg w-full p-6 shadow-2xl relative"
            >
              <div className="flex items-center justify-between border-b border-slate-850 pb-3 mb-4">
                <h3 className="text-lg font-bold text-white flex items-center space-x-2">
                  <Users className="h-5 w-5 text-blue-400" />
                  <span>Register Doctor Profile</span>
                </h3>
                <button 
                  onClick={() => setShowRegisterModal(false)}
                  className="text-slate-450 hover:text-white"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>

              {registerError && (
                <div className="flex items-center space-x-2 text-red-400 bg-red-500/10 border border-red-500/20 p-3 rounded-lg text-xs mb-4">
                  <ShieldAlert className="h-4.5 w-4.5 shrink-0" />
                  <span>{registerError}</span>
                </div>
              )}

              <form onSubmit={handleSubmit(handleRegisterHcp)} className="space-y-4 text-left">
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">First Name</label>
                    <input 
                      type="text" 
                      placeholder="Jane"
                      {...register('first_name', { required: 'Required' })}
                      className="w-full bg-slate-950 border border-slate-850 rounded-lg px-3 py-2 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                    />
                    {errors.first_name && <span className="text-[9px] text-red-400 mt-1">{errors.first_name.message}</span>}
                  </div>
                  <div>
                    <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">Last Name</label>
                    <input 
                      type="text" 
                      placeholder="Doe"
                      {...register('last_name', { required: 'Required' })}
                      className="w-full bg-slate-950 border border-slate-850 rounded-lg px-3 py-2 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                    />
                    {errors.last_name && <span className="text-[9px] text-red-400 mt-1">{errors.last_name.message}</span>}
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">Email</label>
                    <input 
                      type="email" 
                      placeholder="doctor@hospital.com"
                      {...register('email', { required: 'Required' })}
                      className="w-full bg-slate-950 border border-slate-850 rounded-lg px-3 py-2 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                    />
                    {errors.email && <span className="text-[9px] text-red-400 mt-1">{errors.email.message}</span>}
                  </div>
                  <div>
                    <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">Phone</label>
                    <input 
                      type="text" 
                      placeholder="+1 555-0199"
                      {...register('phone')}
                      className="w-full bg-slate-950 border border-slate-850 rounded-lg px-3 py-2 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">Specialty</label>
                    <input 
                      type="text" 
                      placeholder="Cardiology"
                      {...register('specialty', { required: 'Required' })}
                      className="w-full bg-slate-950 border border-slate-850 rounded-lg px-3 py-2 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                    />
                    {errors.specialty && <span className="text-[9px] text-red-400 mt-1">{errors.specialty.message}</span>}
                  </div>
                  <div>
                    <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">NPI (10 Digits)</label>
                    <input 
                      type="text" 
                      placeholder="1234567890"
                      {...register('npi', { 
                        required: 'Required',
                        pattern: { value: /^\d{10}$/, message: 'Must be 10 digits' }
                      })}
                      className="w-full bg-slate-950 border border-slate-850 rounded-lg px-3 py-2 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                    />
                    {errors.npi && <span className="text-[9px] text-red-400 mt-1">{errors.npi.message}</span>}
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">License Number</label>
                    <input 
                      type="text" 
                      placeholder="LIC-998877"
                      {...register('license_number')}
                      className="w-full bg-slate-950 border border-slate-850 rounded-lg px-3 py-2 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                    />
                  </div>
                  <div>
                    <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">State</label>
                    <input 
                      type="text" 
                      placeholder="NY"
                      {...register('state')}
                      className="w-full bg-slate-950 border border-slate-850 rounded-lg px-3 py-2 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">Hospital / Institution</label>
                  <input 
                    type="text" 
                    placeholder="Mount Sinai Hospital"
                    {...register('institution')}
                    className="w-full bg-slate-950 border border-slate-850 rounded-lg px-3 py-2 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                  />
                </div>

                <div className="border-t border-slate-850 pt-4 flex justify-end space-x-2 mt-4">
                  <button 
                    type="button"
                    onClick={() => setShowRegisterModal(false)}
                    className="px-4 py-2 border border-slate-800 rounded-lg text-xs font-semibold hover:bg-slate-850 transition-colors"
                  >
                    Cancel
                  </button>
                  <button 
                    type="submit"
                    className="px-4 py-2 bg-blue-600 hover:bg-blue-500 rounded-lg text-xs font-bold text-white transition-colors"
                  >
                    Register
                  </button>
                </div>
              </form>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

    </div>
  );
};

export default HCPList;
