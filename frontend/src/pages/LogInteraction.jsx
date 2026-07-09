import React, { useState, useEffect, useRef } from 'react';
import { useForm } from 'react-hook-form';
import { useSelector, useDispatch } from 'react-redux';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  MessageSquare, Plus, Search, Calendar, Tag, FileText, Trash, X, AlertCircle, 
  Send, Cpu, User, MapPin, Award, CheckCircle2, ChevronRight, Paperclip, Sliders, Box
} from 'lucide-react';
import interactionService from '../services/interactionService';
import hcpService from '../services/hcpService';
import taskService from '../services/taskService';
import agentService from '../services/agentService';
import { setInteractions, addInteraction, setLoading, setError } from '../store/slices/interactionSlice';

const LogInteraction = () => {
  const dispatch = useDispatch();
  const interactions = useSelector((state) => state.interactions.list);
  const isListLoading = useSelector((state) => state.interactions.loading);
  const [activeTab, setActiveTab] = useState('form'); // 'form' or 'chat'
  
  // Master lists
  const [hcps, setHcps] = useState([]);
  
  // Search
  const [searchQuery, setSearchQuery] = useState('');
  
  // Selected HCP for details prefill
  const [selectedHcp, setSelectedHcp] = useState(null);

  // Form State
  const { register, handleSubmit, formState: { errors }, watch, reset, setValue } = useForm({
    defaultValues: {
      type: 'Scientific Exchange',
      status: 'Completed',
      date: new Date().toISOString().substring(0, 16),
      summary: '',
      discussion: '',
      hospital: '',
      samples: '',
      competitor: '',
      has_followup: false,
      followup_title: '',
      followup_due: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString().substring(0, 10),
      followup_priority: 'Medium'
    }
  });

  // Watch for selected doctor to prefill hospital
  const watchedDoctorId = watch('hcp_id');
  const watchedHasFollowup = watch('has_followup');
  const [attachedFile, setAttachedFile] = useState(null);

  // AI Chat State
  const [chatInput, setChatInput] = useState('');
  const [chatHistory, setChatHistory] = useState([]);
  const [chatLoading, setChatLoading] = useState(false);
  const chatEndRef = useRef(null);

  // Status Alerts
  const [formSuccess, setFormSuccess] = useState('');
  const [formError, setFormError] = useState('');

  const loadData = async () => {
    try {
      dispatch(setLoading(true));
      const doctorsList = await hcpService.getHcps({ limit: 100 });
      setHcps(doctorsList.items || []);

      let data;
      if (searchQuery.trim()) {
        data = await interactionService.searchInteractions({ q: searchQuery });
      } else {
        data = await interactionService.getInteractions();
      }
      dispatch(setInteractions(data));
    } catch (err) {
      console.error(err);
      dispatch(setError('Failed to fetch interactions.'));
    } finally {
      dispatch(setLoading(false));
    }
  };

  useEffect(() => {
    loadData();
  }, [searchQuery]);

  // Handle prefilling hospital/institution based on selected doctor
  useEffect(() => {
    if (watchedDoctorId) {
      const doctor = hcps.find(h => h.id === watchedDoctorId);
      if (doctor) {
        setSelectedHcp(doctor);
        setValue('hospital', doctor.institution || '');
      }
    } else {
      setSelectedHcp(null);
      setValue('hospital', '');
    }
  }, [watchedDoctorId, hcps]);

  useEffect(() => {
    if (activeTab === 'chat' && chatEndRef.current) {
      chatEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [chatHistory, activeTab, chatLoading]);

  const handleFileUpload = (e) => {
    const file = e.target.files[0];
    if (file) {
      setAttachedFile(file.name);
    }
  };

  const onFormSubmit = async (data) => {
    setFormSuccess('');
    setFormError('');
    try {
      // 1. Construct details block containing structured metadata
      const detailsMetadata = {
        hospital: data.hospital,
        products: data.product_discussed ? [data.product_discussed] : [],
        samples: data.samples || 'None',
        competitor: data.competitor || 'None',
        discussion: data.discussion,
        attachment_name: attachedFile || 'None'
      };

      const payload = {
        hcp_id: data.hcp_id,
        type: data.type,
        status: data.status,
        date: new Date(data.date).toISOString(),
        summary: data.summary,
        details: JSON.stringify(detailsMetadata) // Store structured data as string
      };

      // 2. Submit interaction
      const newLog = await interactionService.logInteraction(payload);
      dispatch(addInteraction(newLog));

      // 3. Submit follow-up task if checked
      if (data.has_followup && data.followup_title.trim()) {
        await taskService.createTask({
          title: data.followup_title,
          due_date: new Date(data.followup_due).toISOString(),
          priority: data.followup_priority,
          hcp_id: data.hcp_id,
          status: 'Pending'
        });
      }

      setFormSuccess('Interaction log successfully recorded and synchronized!');
      setAttachedFile(null);
      reset({
        type: 'Scientific Exchange',
        status: 'Completed',
        date: new Date().toISOString().substring(0, 16),
        summary: '',
        discussion: '',
        hospital: '',
        samples: '',
        competitor: '',
        has_followup: false,
        followup_title: '',
        followup_due: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString().substring(0, 10),
        followup_priority: 'Medium'
      });
      loadData();
    } catch (err) {
      console.error(err);
      setFormError(err.response?.data?.detail || 'Failed to submit interaction log.');
    }
  };

  const handleDeleteInteraction = async (id) => {
    if (!window.confirm("Are you sure you want to delete this interaction log?")) return;
    try {
      await interactionService.deleteInteraction(id);
      loadData();
    } catch (err) {
      alert("Error: " + (err.response?.data?.detail || "Only the creator or admin can delete this log."));
    }
  };

  const handleSendChatMessage = async (e) => {
    e.preventDefault();
    if (!chatInput.trim() || chatLoading) return;

    const userMsg = { role: 'user', content: chatInput };
    const apiHistory = chatHistory.map(m => ({ role: m.role, content: m.content }));

    setChatHistory(prev => [...prev, userMsg]);
    setChatInput('');
    setChatLoading(true);

    const assistantMsgPlaceholder = { role: 'assistant', content: '' };
    setChatHistory(prev => [...prev, assistantMsgPlaceholder]);

    try {
      const stream = await agentService.chatWithAgentStream({
        message: userMsg.content,
        history: apiHistory
      });

      const reader = stream.getReader();
      const decoder = new TextDecoder('utf-8');
      let done = false;
      let assistantReply = '';

      while (!done) {
        const { value, done: readerDone } = await reader.read();
        done = readerDone;
        if (value) {
          const chunk = decoder.decode(value, { stream: true });
          const lines = chunk.split('\n');
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const data = JSON.parse(line.substring(6));
                if (data.token) {
                  assistantReply += data.token;
                  setChatHistory(prev => {
                    const nextHistory = [...prev];
                    if (nextHistory.length > 0) {
                      nextHistory[nextHistory.length - 1] = {
                        role: 'assistant',
                        content: assistantReply
                      };
                    }
                    return nextHistory;
                  });
                } else if (data.done) {
                  setChatHistory(data.history);
                }
              } catch (parseErr) {
                // Ignore incomplete JSON chunks
              }
            }
          }
        }
      }
    } catch (err) {
      console.error(err);
      setChatHistory(prev => {
        const cleanHistory = prev.slice(0, -1);
        return [
          ...cleanHistory,
          { role: 'assistant', content: "Failed to communicate with AI Coordinator. Check API key in settings." }
        ];
      });
    } finally {
      setChatLoading(false);
      // Automatically refresh interactions feed if user logged or updated anything
      const actionWords = ['log', 'record', 'add', 'create', 'task', 'delete', 'update', 'edit'];
      if (actionWords.some(word => userMsg.content.toLowerCase().includes(word))) {
        loadData();
      }
    }
  };

  // Helper to parse the JSON details structure
  const parseDetails = (detailsStr) => {
    if (!detailsStr) {
      return { discussion: '' };
    }
    try {
      const parsed = JSON.parse(detailsStr);
      return parsed || { discussion: '' };
    } catch (e) {
      return { discussion: detailsStr }; // Fallback for raw text
    }
  };

  const mockProducts = [
    "Keytruda (Pembrolizumab)",
    "Humira (Adalimumab)",
    "Opdivo (Nivolumab)",
    "Revlimid (Lenalidomide)",
    "Imbruvica (Ibrutinib)",
    "Biktarvy (BIC/FTC/TAF)"
  ];

  return (
    <div className="flex-1 flex flex-col overflow-hidden h-full">
      
      {/* Upper Navigation Tabs */}
      <div className="bg-slate-900 border-b border-slate-800 px-6 py-4 flex items-center justify-between shrink-0">
        <div>
          <h1 className="text-xl font-extrabold text-white tracking-tight">Log Interactions Feed</h1>
          <p className="text-xs text-slate-400">Record scientific exchanges or coordinate with the AI Copilot.</p>
        </div>
        
        {/* Tab Selector */}
        <div className="flex p-0.5 bg-slate-950 rounded-xl border border-slate-850">
          <button
            onClick={() => setActiveTab('form')}
            className={`px-4 py-2 text-xs font-bold rounded-lg flex items-center space-x-1.5 transition-all ${
              activeTab === 'form' 
                ? 'bg-slate-900 text-blue-400 border border-slate-800' 
                : 'text-slate-500 hover:text-slate-350'
            }`}
          >
            <Sliders className="h-4 w-4" />
            <span>Structured Form</span>
          </button>
          <button
            onClick={() => setActiveTab('chat')}
            className={`px-4 py-2 text-xs font-bold rounded-lg flex items-center space-x-1.5 transition-all ${
              activeTab === 'chat' 
                ? 'bg-slate-900 text-blue-400 border border-slate-800' 
                : 'text-slate-500 hover:text-slate-350'
            }`}
          >
            <Cpu className="h-4 w-4" />
            <span>AI Copilot Chat</span>
          </button>
        </div>
      </div>

      {/* Screen Views Wrapper */}
      <div className="flex-1 overflow-hidden relative">
        <AnimatePresence mode="wait">
          
          {/* TAB 1: Structured Form + Timeline split layout */}
          {activeTab === 'form' && (
            <motion.div
              key="form-tab"
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -10 }}
              className="grid grid-cols-1 lg:grid-cols-12 h-full overflow-hidden"
            >
              
              {/* Form Input Area (Lg: col-span-7) */}
              <div className="lg:col-span-7 p-6 overflow-y-auto border-r border-slate-850 h-full space-y-6">
                
                <div className="space-y-1">
                  <h2 className="text-base font-bold text-white">Record Interaction Session</h2>
                  <p className="text-xs text-slate-500">Provide details on the scientific exchange, discussed products, and competitor reports.</p>
                </div>

                {/* Alerts */}
                {formSuccess && (
                  <div className="flex items-center space-x-2 text-emerald-450 bg-emerald-950/20 border border-emerald-500/30 p-3.5 rounded-xl text-xs">
                    <CheckCircle2 className="h-4.5 w-4.5 shrink-0 text-emerald-400" />
                    <span>{formSuccess}</span>
                  </div>
                )}
                {formError && (
                  <div className="flex items-center space-x-2 text-red-400 bg-red-500/10 border border-red-500/20 p-3.5 rounded-xl text-xs">
                    <AlertCircle className="h-4.5 w-4.5 shrink-0" />
                    <span>{formError}</span>
                  </div>
                )}

                <form onSubmit={handleSubmit(onFormSubmit)} className="space-y-4 text-left">
                  
                  {/* Doctor & Hospital Row */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1.5">Doctor (HCP)</label>
                      <select
                        {...register('hcp_id', { required: 'Please select a doctor' })}
                        className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2.5 text-xs focus:outline-none focus:border-blue-500 text-slate-350"
                      >
                        <option value="">-- Select HCP Profile --</option>
                        {hcps.map(h => (
                          <option key={h.id} value={h.id}>Dr. {h.first_name} {h.last_name} ({h.specialty})</option>
                        ))}
                      </select>
                      {errors.hcp_id && <span className="text-[9px] text-red-450 mt-1">{errors.hcp_id.message}</span>}
                    </div>

                    <div>
                      <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1.5">Hospital / Institution</label>
                      <input 
                        type="text" 
                        placeholder="Automatically populated"
                        {...register('hospital', { required: 'Hospital/Institution is required' })}
                        className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2.5 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                      />
                      {errors.hospital && <span className="text-[9px] text-red-450 mt-1">{errors.hospital.message}</span>}
                    </div>
                  </div>

                  {/* Products & Samples Row */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1.5">Product Discussed</label>
                      <select 
                        {...register('product_discussed')}
                        className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2.5 text-xs focus:outline-none focus:border-blue-500 text-slate-350"
                      >
                        <option value="">-- Select Drug --</option>
                        {mockProducts.map(p => (
                          <option key={p} value={p}>{p}</option>
                        ))}
                      </select>
                    </div>

                    <div>
                      <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1.5">Samples Distributed</label>
                      <input 
                        type="text" 
                        placeholder="e.g. 5 kits, none"
                        {...register('samples')}
                        className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2.5 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                      />
                    </div>
                  </div>

                  {/* Type, Status & Date Row */}
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div>
                      <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1.5">Exchange Type</label>
                      <select 
                        {...register('type', { required: 'Required' })}
                        className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2.5 text-xs focus:outline-none focus:border-blue-500 text-slate-350"
                      >
                        <option value="Scientific Exchange">Scientific Exchange</option>
                        <option value="Call">Call</option>
                        <option value="Email">Email</option>
                        <option value="In-Person">In-Person</option>
                        <option value="Virtual">Virtual</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1.5">Status</label>
                      <select 
                        {...register('status', { required: 'Required' })}
                        className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2.5 text-xs focus:outline-none focus:border-blue-500 text-slate-350"
                      >
                        <option value="Completed">Completed</option>
                        <option value="Planned">Planned</option>
                        <option value="Cancelled">Cancelled</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1.5">Date & Time</label>
                      <input 
                        type="datetime-local" 
                        {...register('date', { required: 'Required' })}
                        className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2.5 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                      />
                    </div>
                  </div>

                  {/* Summary */}
                  <div>
                    <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1.5">Brief Summary</label>
                    <input 
                      type="text" 
                      placeholder="e.g. Discussed drug efficacy trials and side effects"
                      {...register('summary', { required: 'Required' })}
                      className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2.5 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                    />
                    {errors.summary && <span className="text-[9px] text-red-450 mt-1">{errors.summary.message}</span>}
                  </div>

                  {/* Discussion Area */}
                  <div>
                    <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1.5">Scientific / Clinical Notes</label>
                    <textarea 
                      rows={4}
                      placeholder="Enter detailed feedback from HCP, questions asked, or drug efficacy clinical trial discussions..."
                      {...register('discussion', { required: 'Required' })}
                      className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2.5 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                    />
                    {errors.discussion && <span className="text-[9px] text-red-450 mt-1">{errors.discussion.message}</span>}
                  </div>

                  {/* Competitor Activity */}
                  <div>
                    <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1.5">Competitor Activity / Mentions</label>
                    <input 
                      type="text" 
                      placeholder="e.g. Doctor mentioned prescribing competitor drug Opdivo due to better pricing..."
                      {...register('competitor')}
                      className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2.5 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                    />
                  </div>

                  {/* Attachment selector */}
                  <div className="space-y-1.5">
                    <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400">Meeting Attachments</label>
                    <div className="flex items-center space-x-2">
                      <label className="flex items-center space-x-1.5 bg-slate-900 border border-slate-800 hover:border-slate-700 text-slate-350 hover:text-white px-3 py-2 rounded-lg cursor-pointer text-xs font-semibold transition-colors">
                        <Paperclip className="h-4 w-4" />
                        <span>Attach Document</span>
                        <input type="file" onChange={handleFileUpload} className="hidden" />
                      </label>
                      {attachedFile && (
                        <div className="flex items-center space-x-1 bg-blue-500/10 border border-blue-500/20 text-blue-400 text-xs px-2.5 py-1.5 rounded-lg">
                          <FileText className="h-3.5 w-3.5" />
                          <span className="max-w-[150px] truncate font-medium">{attachedFile}</span>
                          <button type="button" onClick={() => setAttachedFile(null)} className="text-blue-500 hover:text-blue-300">
                            <X className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Task Follow-up Section */}
                  <div className="border-t border-slate-850 pt-4 space-y-4">
                    <label className="flex items-center space-x-2.5 cursor-pointer">
                      <input 
                        type="checkbox"
                        {...register('has_followup')}
                        className="rounded border-slate-800 bg-slate-950 text-blue-500 focus:ring-0 focus:ring-offset-0 h-4.5 w-4.5"
                      />
                      <span className="text-xs font-bold text-slate-300">Schedule follow-up action task</span>
                    </label>

                    {watchedHasFollowup && (
                      <motion.div 
                        initial={{ opacity: 0, height: 0 }}
                        animate={{ opacity: 1, height: 'auto' }}
                        className="p-4 bg-slate-950/65 border border-slate-850 rounded-xl space-y-4 overflow-hidden"
                      >
                        <div>
                          <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">Follow-up Action Title</label>
                          <input 
                            type="text" 
                            placeholder="e.g. Email oncology phase III study results"
                            {...register('followup_title', { required: watchedHasFollowup })}
                            className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                          />
                        </div>

                        <div className="grid grid-cols-2 gap-3">
                          <div>
                            <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">Due Date</label>
                            <input 
                              type="date"
                              {...register('followup_due')}
                              className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
                            />
                          </div>

                          <div>
                            <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">Priority</label>
                            <select
                              {...register('followup_priority')}
                              className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-xs focus:outline-none focus:border-blue-500 text-slate-350"
                            >
                              <option value="Low">Low</option>
                              <option value="Medium">Medium</option>
                              <option value="High">High</option>
                            </select>
                          </div>
                        </div>
                      </motion.div>
                    )}
                  </div>

                  <div className="border-t border-slate-850 pt-4 flex justify-end">
                    <button
                      type="submit"
                      className="bg-indigo-600 hover:bg-indigo-700 text-white font-bold px-5 py-3 rounded-xl text-xs transition-colors shadow-md"
                    >
                      Save Interaction Log
                    </button>
                  </div>

                </form>
              </div>

              {/* Timeline feed right panel (Lg: col-span-5) */}
              <div className="lg:col-span-5 p-6 flex flex-col h-full space-y-4">
                
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-bold text-white flex items-center space-x-2">
                    <MessageSquare className="h-5 w-5 text-indigo-400" />
                    <span>Scientific Exchange Logs</span>
                  </h2>
                  <span className="text-[10px] bg-slate-900 border border-slate-800 px-2 py-1 rounded text-slate-450 font-bold uppercase">
                    Total: {interactions.length}
                  </span>
                </div>

                {/* Local search box */}
                <div className="relative">
                  <Search className="absolute left-3 top-3 h-4 w-4 text-slate-500" />
                  <input 
                    type="text" 
                    placeholder="Search logs summary, notes..." 
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-850 rounded-lg pl-10 pr-4 py-2 text-xs focus:outline-none focus:border-blue-500 text-slate-200 placeholder-slate-500"
                  />
                </div>

                {/* Timeline items list */}
                <div className="flex-1 space-y-3 overflow-y-auto pr-1">
                  {isListLoading ? (
                    <div className="text-center py-10 text-xs text-slate-500">Loading timeline...</div>
                  ) : interactions.length === 0 ? (
                    <div className="text-center py-12 text-xs text-slate-500 border border-dashed border-slate-800 rounded-xl">
                      No logs found.
                    </div>
                  ) : (
                    interactions.map((log) => {
                      const details = parseDetails(log.details);
                      const docName = hcps.find(h => h.id === log.hcp_id);
                      return (
                        <div key={log.id} className="p-4 bg-slate-900/40 border border-slate-800 rounded-xl space-y-2.5 relative group">
                          <div className="flex items-center justify-between">
                            <span className="px-2 py-0.5 rounded bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 text-[9px] font-bold uppercase tracking-wider">
                              {log.type}
                            </span>
                            <div className="flex items-center space-x-2">
                              <span className="text-[9px] text-slate-500">
                                {new Date(log.date).toLocaleDateString()}
                              </span>
                              <button
                                onClick={() => handleDeleteInteraction(log.id)}
                                className="text-slate-500 hover:text-red-400 transition-colors opacity-0 group-hover:opacity-100"
                              >
                                <Trash className="h-3.5 w-3.5" />
                              </button>
                            </div>
                          </div>

                          <div className="space-y-1">
                            <h4 className="text-xs font-bold text-white">{log.summary}</h4>
                            <p className="text-[11px] text-slate-400 leading-relaxed line-clamp-3">
                              {details.discussion || log.details}
                            </p>
                          </div>

                          {/* Extra Metadata Badges */}
                          {(details.products?.length > 0 || details.samples || details.competitor || details.attachment_name !== 'None') && (
                            <div className="flex flex-wrap gap-1 pt-1.5 border-t border-slate-850/40 mt-2">
                              {details.products?.map(p => (
                                <span key={p} className="flex items-center space-x-0.5 px-1.5 py-0.5 rounded bg-blue-500/5 text-blue-400 border border-blue-500/10 text-[9px] font-medium">
                                  <Box className="h-2.5 w-2.5" />
                                  <span>{p.split(' ')[0]}</span>
                                </span>
                              ))}
                              {details.samples && details.samples !== 'None' && (
                                <span className="px-1.5 py-0.5 rounded bg-amber-500/5 text-amber-400 border border-amber-500/10 text-[9px] font-medium">
                                  Samples: {details.samples}
                                </span>
                              )}
                              {details.competitor && details.competitor !== 'None' && (
                                <span className="px-1.5 py-0.5 rounded bg-red-500/5 text-red-400 border border-red-500/10 text-[9px] font-medium">
                                  Competitor: {details.competitor.split(' ')[0]}
                                </span>
                              )}
                              {details.attachment_name && details.attachment_name !== 'None' && (
                                <span className="flex items-center space-x-0.5 px-1.5 py-0.5 rounded bg-slate-800 text-slate-350 text-[9px] font-medium">
                                  <Paperclip className="h-2.5 w-2.5" />
                                  <span className="max-w-[70px] truncate">{details.attachment_name}</span>
                                </span>
                              )}
                            </div>
                          )}

                          {docName && (
                            <div className="flex items-center space-x-1.5 text-[9px] text-slate-500 pt-1">
                              <User className="h-3 w-3" />
                              <span className="font-semibold">Dr. {docName.first_name} {docName.last_name}</span>
                              {details.hospital && (
                                <>
                                  <span>•</span>
                                  <span className="truncate">{details.hospital}</span>
                                </>
                              )}
                            </div>
                          )}

                        </div>
                      );
                    })
                  )}
                </div>

              </div>

            </motion.div>
          )}

          {/* TAB 2: AI ChatGPT-like Interface */}
          {activeTab === 'chat' && (
            <motion.div
              key="chat-tab"
              initial={{ opacity: 0, x: 10 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 10 }}
              className="flex flex-col h-full bg-slate-950/20"
            >
              
              {/* ChatGPT-like Messages Feed */}
              <div className="flex-1 overflow-y-auto p-6 space-y-4 max-w-3xl mx-auto w-full">
                {chatHistory.length === 0 && (
                  <div className="h-full flex flex-col items-center justify-center text-center space-y-4 py-16">
                    <div className="p-4 bg-blue-500/10 rounded-full border border-blue-500/20 text-blue-400">
                      <Cpu className="h-10 w-10 animate-pulse" />
                    </div>
                    <div>
                      <h3 className="text-lg font-bold text-white">Pharmalink MSL AI Coordinator</h3>
                      <p className="text-xs text-slate-400 max-w-[340px] mt-1">
                        Interact with your LangGraph coordinator. You can request doctor summaries, check details of logged exchanges, search competitor reports, or write follow-up tasks.
                      </p>
                    </div>
                  </div>
                )}

                {chatHistory.map((msg, idx) => {
                  const isUser = msg.role === 'user';
                  return (
                    <div 
                      key={idx} 
                      className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}
                    >
                      <div className="flex items-start space-x-3 max-w-[85%]">
                        {!isUser && (
                          <div className="h-8 w-8 rounded-full bg-blue-500/10 border border-blue-500/25 flex items-center justify-center text-blue-400 shrink-0 text-xs">
                            <Cpu className="h-4 w-4" />
                          </div>
                        )}
                        <div className={`
                          p-4 rounded-2xl text-xs leading-relaxed
                          ${isUser 
                            ? 'bg-blue-600 text-white rounded-br-none shadow-md font-medium' 
                            : 'bg-slate-900 text-slate-200 border border-slate-800 rounded-bl-none'}
                        `}>
                          {msg.content}
                        </div>
                      </div>
                    </div>
                  );
                })}

                {chatLoading && (
                  <div className="flex justify-start">
                    <div className="flex items-start space-x-3">
                      <div className="h-8 w-8 rounded-full bg-blue-500/10 border border-blue-500/25 flex items-center justify-center text-blue-400 shrink-0">
                        <Cpu className="h-4 w-4" />
                      </div>
                      <div className="bg-slate-900 border border-slate-800 p-4 rounded-2xl rounded-bl-none text-xs flex items-center space-x-1.5">
                        <span className="h-1.5 w-1.5 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                        <span className="h-1.5 w-1.5 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                        <span className="h-1.5 w-1.5 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                      </div>
                    </div>
                  </div>
                )}

                <div ref={chatEndRef} />
              </div>

              {/* Floating Input Box */}
              <div className="p-4 border-t border-slate-850 shrink-0 bg-slate-900/40">
                <form onSubmit={handleSendChatMessage} className="max-w-3xl mx-auto flex gap-2 relative">
                  <input
                    type="text"
                    placeholder="Ask MSL copilot (e.g. Find interactions with Dr. Aomal)..."
                    value={chatInput}
                    onChange={(e) => setChatInput(e.target.value)}
                    className="flex-1 bg-slate-950 border border-slate-800 rounded-2xl px-5 py-3 text-xs focus:outline-none focus:border-blue-500 text-slate-200 placeholder-slate-650"
                  />
                  <button
                    type="submit"
                    disabled={!chatInput.trim() || chatLoading}
                    className="p-3 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white rounded-2xl flex items-center justify-center transition-colors shadow-md"
                  >
                    <Send className="h-4.5 w-4.5" />
                  </button>
                </form>
              </div>

            </motion.div>
          )}

        </AnimatePresence>
      </div>

    </div>
  );
};

export default LogInteraction;
