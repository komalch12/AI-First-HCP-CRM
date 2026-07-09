import React, { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Users, MessageSquare, CheckSquare, Clock, Cpu, Send, Plus, Trash, 
  AlertCircle, ChevronRight, Sparkles, X, CheckCircle 
} from 'lucide-react';
import hcpService from '../services/hcpService';
import interactionService from '../services/interactionService';
import taskService from '../services/taskService';
import agentService from '../services/agentService';

const parseDetails = (detailsStr) => {
  if (!detailsStr) {
    return { discussion: '' };
  }
  try {
    const parsed = JSON.parse(detailsStr);
    return parsed || { discussion: '' };
  } catch (e) {
    return { discussion: detailsStr };
  }
};

const Dashboard = () => {
  const [stats, setStats] = useState({ hcps: 0, interactions: 0, tasks: 0, pendingTasks: 0 });
  const [recentInteractions, setRecentInteractions] = useState([]);
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);

  // Task creation state
  const [newTaskTitle, setNewTaskTitle] = useState('');
  const [newTaskDue, setNewTaskDue] = useState(new Date().toISOString().substring(0, 10));
  const [newTaskPriority, setNewTaskPriority] = useState('Medium');

  // AI chat states
  const [isChatOpen, setIsChatOpen] = useState(false);
  const [chatInput, setChatInput] = useState('');
  const [chatHistory, setChatHistory] = useState([]);
  const [chatLoading, setChatLoading] = useState(false);
  const chatEndRef = useRef(null);

  const fetchDashboardData = async () => {
    try {
      setLoading(true);
      const hcpData = await hcpService.getHcps({ limit: 1 });
      const interactionData = await interactionService.getInteractions({ limit: 4 });
      const taskList = await taskService.getTasks();

      const totalHcps = hcpData.meta?.total || 0;
      const totalInteractions = interactionData.length || 0; // or we could fetch total count if available
      const totalTasks = taskList.length;
      const pendingTasksCount = taskList.filter(t => t.status !== 'Completed').length;

      setStats({
        hcps: totalHcps,
        interactions: totalInteractions,
        tasks: totalTasks,
        pendingTasks: pendingTasksCount,
      });
      setRecentInteractions(interactionData.slice(0, 4));
      setTasks(taskList);
    } catch (err) {
      console.error("Error loading dashboard data:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  useEffect(() => {
    if (isChatOpen && chatEndRef.current) {
      chatEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [chatHistory, isChatOpen]);

  const handleToggleTask = async (task) => {
    try {
      const newStatus = task.status === 'Completed' ? 'Pending' : 'Completed';
      await taskService.updateTask(task.id, { status: newStatus });
      fetchDashboardData();
    } catch (err) {
      console.error("Failed to toggle task", err);
    }
  };

  const handleDeleteTask = async (id) => {
    try {
      await taskService.deleteTask(id);
      fetchDashboardData();
    } catch (err) {
      console.error("Failed to delete task", err);
    }
  };

  const handleAddTask = async (e) => {
    e.preventDefault();
    if (!newTaskTitle.trim()) return;
    try {
      await taskService.createTask({
        title: newTaskTitle,
        due_date: new Date(newTaskDue).toISOString(),
        priority: newTaskPriority,
        status: 'Pending'
      });
      setNewTaskTitle('');
      fetchDashboardData();
    } catch (err) {
      console.error("Failed to add task", err);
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

    // Create a temporary message holder for the streaming response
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
                // Ignore parsing errors for partial json chunks
              }
            }
          }
        }
      }
    } catch (err) {
      console.error("AI Chat error", err);
      setChatHistory(prev => {
        const cleanHistory = prev.slice(0, -1);
        return [
          ...cleanHistory,
          { role: 'assistant', content: "Sorry, I encountered an error communicating with the agent server. Verify backend configurations." }
        ];
      });
    } finally {
      setChatLoading(false);
      // Automatically refresh dashboard statistics if user request changes tasks or interactions
      const actionWords = ['log', 'record', 'add', 'create', 'task', 'delete', 'update', 'edit'];
      if (actionWords.some(word => userMsg.content.toLowerCase().includes(word))) {
        fetchDashboardData();
      }
    }
  };

  const kpis = [
    { name: 'HCP Profiles', value: stats.hcps, icon: Users, color: 'text-blue-400', bg: 'bg-blue-500/10 border-blue-500/20' },
    { name: 'Logged Interactions', value: stats.interactions, icon: MessageSquare, color: 'text-indigo-400', bg: 'bg-indigo-500/10 border-indigo-500/20' },
    { name: 'Open Action Items', value: stats.pendingTasks, icon: CheckSquare, color: 'text-emerald-400', bg: 'bg-emerald-500/10 border-emerald-500/20' },
    { name: 'Total Tasks Assigned', value: stats.tasks, icon: Clock, color: 'text-amber-400', bg: 'bg-amber-500/10 border-amber-500/20' },
  ];

  return (
    <div className="flex-1 overflow-y-auto p-6 space-y-6 relative h-full">
      
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-extrabold text-white tracking-tight">Overview Dashboard</h1>
          <p className="text-sm text-slate-400">Monitor liaison activities, recent interactions, and task queues.</p>
        </div>
        <button
          onClick={() => setIsChatOpen(true)}
          className="flex items-center space-x-2 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white px-4 py-2.5 rounded-xl font-semibold shadow-lg text-sm transition-all duration-200"
        >
          <Cpu className="h-4.5 w-4.5" />
          <span>AI Copilot</span>
        </button>
      </div>

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {kpis.map((kpi, idx) => {
          const Icon = kpi.icon;
          return (
            <motion.div
              key={kpi.name}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: idx * 0.05 }}
              className={`p-5 rounded-2xl border flex items-center justify-between ${kpi.bg} shadow-md`}
            >
              <div className="space-y-1">
                <span className="text-xs text-slate-400 font-bold uppercase tracking-wider">{kpi.name}</span>
                <p className="text-3xl font-extrabold text-white">{loading ? '...' : kpi.value}</p>
              </div>
              <div className={`p-3 rounded-full bg-slate-950/40 border border-slate-800 ${kpi.color}`}>
                <Icon className="h-6 w-6" />
              </div>
            </motion.div>
          );
        })}
      </div>

      {/* Main Grid Content */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* Left Column: Recent Interactions Timeline (Lg: col-span-7) */}
        <div className="lg:col-span-7 bg-slate-900/40 border border-slate-800 rounded-2xl p-5 shadow-sm space-y-4">
          <h2 className="text-lg font-bold text-white flex items-center space-x-2">
            <MessageSquare className="h-5 w-5 text-indigo-400" />
            <span>Recent Scientific Interactions</span>
          </h2>
          
          <div className="space-y-4 min-h-[200px]">
            {loading ? (
              <div className="text-center py-10 text-sm text-slate-500">Loading interactions...</div>
            ) : recentInteractions.length === 0 ? (
              <div className="text-center py-12 text-sm text-slate-500 border border-dashed border-slate-800 rounded-xl">
                No interaction logs recorded.
              </div>
            ) : (
              recentInteractions.map((log) => {
                const details = parseDetails(log.details);
                return (
                  <div key={log.id} className="p-4 bg-slate-900/60 border border-slate-800/80 rounded-xl relative flex flex-col gap-2">
                    <div className="flex items-center justify-between">
                      <span className="px-2 py-0.5 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 text-[10px] font-bold uppercase tracking-wider">
                        {log.type}
                      </span>
                      <span className="text-[10px] text-slate-500 font-semibold uppercase">
                        {new Date(log.date).toLocaleString([], { dateStyle: 'short', timeStyle: 'short' })}
                      </span>
                    </div>
                    <p className="text-sm font-bold text-white">{log.summary}</p>
                    {log.details && <p className="text-xs text-slate-400 line-clamp-2">{details.discussion || log.details}</p>}
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Right Column: Task List (Lg: col-span-5) */}
        <div className="lg:col-span-5 bg-slate-900/40 border border-slate-800 rounded-2xl p-5 shadow-sm space-y-4 flex flex-col">
          <h2 className="text-lg font-bold text-white flex items-center space-x-2">
            <CheckSquare className="h-5 w-5 text-emerald-400" />
            <span>My Task Queue</span>
          </h2>

          {/* Quick Task form */}
          <form onSubmit={handleAddTask} className="flex gap-2">
            <input
              type="text"
              placeholder="Add quick follow-up task..."
              value={newTaskTitle}
              onChange={(e) => setNewTaskTitle(e.target.value)}
              className="flex-1 bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs focus:outline-none focus:border-blue-500 text-slate-200"
            />
            <button
              type="submit"
              className="p-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg flex items-center justify-center transition-colors"
            >
              <Plus className="h-4 w-4" />
            </button>
          </form>

          {/* Task list container */}
          <div className="flex-1 space-y-2 overflow-y-auto max-h-[300px] min-h-[200px]">
            {loading ? (
              <div className="text-center py-10 text-sm text-slate-500">Loading tasks...</div>
            ) : tasks.length === 0 ? (
              <div className="text-center py-12 text-sm text-slate-500 border border-dashed border-slate-800 rounded-xl">
                No tasks in queue.
              </div>
            ) : (
              tasks.map((task) => {
                const isCompleted = task.status === 'Completed';
                return (
                  <div 
                    key={task.id} 
                    className={`flex items-center justify-between p-3 rounded-xl border transition-colors ${
                      isCompleted 
                        ? 'bg-slate-900/20 border-slate-800/40 opacity-55' 
                        : 'bg-slate-900/60 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-center space-x-3 min-w-0">
                      <button 
                        type="button" 
                        onClick={() => handleToggleTask(task)}
                        className={`p-0.5 rounded transition-colors ${
                          isCompleted ? 'text-emerald-400 hover:text-emerald-500' : 'text-slate-500 hover:text-slate-300'
                        }`}
                      >
                        {isCompleted ? <CheckCircle className="h-4.5 w-4.5" /> : <Clock className="h-4.5 w-4.5" />}
                      </button>
                      <div className="min-w-0">
                        <p className={`text-xs font-semibold text-slate-250 truncate ${isCompleted ? 'line-through text-slate-500' : ''}`}>
                          {task.title}
                        </p>
                        {task.due_date && (
                          <span className="text-[10px] text-slate-500">
                            Due: {new Date(task.due_date).toLocaleDateString([], { month: 'short', day: 'numeric' })}
                          </span>
                        )}
                      </div>
                    </div>
                    <button
                      onClick={() => handleDeleteTask(task.id)}
                      className="p-1 text-slate-500 hover:text-red-400 transition-colors"
                    >
                      <Trash className="h-3.5 w-3.5" />
                    </button>
                  </div>
                );
              })
            )}
          </div>
        </div>

      </div>

      {/* AI Slide-over Copilot Panel */}
      <AnimatePresence>
        {isChatOpen && (
          <>
            {/* Backdrop */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 0.4 }}
              exit={{ opacity: 0 }}
              onClick={() => setIsChatOpen(false)}
              className="fixed inset-0 z-40 bg-black"
            />

            {/* Slide-over panel */}
            <motion.div
              initial={{ translateX: '100%' }}
              animate={{ translateX: 0 }}
              exit={{ translateX: '100%' }}
              transition={{ type: 'spring', damping: 25, stiffness: 200 }}
              className="fixed right-0 top-0 bottom-0 z-50 w-full sm:w-[450px] bg-slate-900 border-l border-slate-800 shadow-2xl flex flex-col"
            >
              
              {/* Chat Header */}
              <div className="p-4 border-b border-slate-850 flex items-center justify-between bg-slate-950/20">
                <div className="flex items-center space-x-2">
                  <Sparkles className="h-5 w-5 text-blue-400" />
                  <span className="font-extrabold text-white text-base">MSL AI Copilot</span>
                </div>
                <button
                  onClick={() => setIsChatOpen(false)}
                  className="p-1 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white transition-colors"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>

              {/* Message List */}
              <div className="flex-1 p-4 overflow-y-auto space-y-4">
                {chatHistory.length === 0 && (
                  <div className="h-full flex flex-col items-center justify-center text-center space-y-3 p-4">
                    <div className="p-4 bg-blue-500/10 rounded-full border border-blue-500/20 text-blue-400">
                      <Cpu className="h-8 w-8" />
                    </div>
                    <p className="text-sm font-bold text-white">Ask your Medical Coordinator</p>
                    <p className="text-xs text-slate-400 max-w-[280px]">
                      Ask for doctor histories, search profiles, draft call notes, or schedule follow-up actions.
                    </p>
                  </div>
                )}
                
                {chatHistory.map((msg, idx) => {
                  const isUser = msg.role === 'user';
                  return (
                    <div key={idx} className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
                      <div className={`
                        max-w-[85%] p-3.5 rounded-2xl text-xs leading-relaxed
                        ${isUser 
                          ? 'bg-blue-600 text-white rounded-br-none shadow-md font-medium' 
                          : 'bg-slate-950 text-slate-200 border border-slate-850 rounded-bl-none'}
                      `}>
                        {msg.content}
                      </div>
                    </div>
                  );
                })}

                {chatLoading && (
                  <div className="flex justify-start">
                    <div className="bg-slate-950 text-slate-400 border border-slate-850 p-3.5 rounded-2xl rounded-bl-none text-xs flex items-center space-x-1.5">
                      <span className="h-1.5 w-1.5 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                      <span className="h-1.5 w-1.5 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                      <span className="h-1.5 w-1.5 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                    </div>
                  </div>
                )}
                
                <div ref={chatEndRef} />
              </div>

              {/* Chat Input form */}
              <form onSubmit={handleSendChatMessage} className="p-4 border-t border-slate-850 bg-slate-950/20 flex gap-2">
                <input
                  type="text"
                  placeholder="Ask MSL copilot..."
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  className="flex-1 bg-slate-950 border border-slate-850 rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-blue-500 text-slate-200 placeholder-slate-600"
                />
                <button
                  type="submit"
                  disabled={!chatInput.trim() || chatLoading}
                  className="p-2.5 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white rounded-xl flex items-center justify-center transition-colors"
                >
                  <Send className="h-4.5 w-4.5" />
                </button>
              </form>

            </motion.div>
          </>
        )}
      </AnimatePresence>

    </div>
  );
};

export default Dashboard;
