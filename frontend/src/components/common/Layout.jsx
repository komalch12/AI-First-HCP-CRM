import React, { useState, useEffect } from 'react';
import { Outlet, Link, useLocation, useNavigate } from 'react-router-dom';
import { useSelector, useDispatch } from 'react-redux';
import { 
  Activity, Users, MessageSquare, LogOut, Settings, Menu, X, Cpu 
} from 'lucide-react';
import { logout as logoutAction } from '../../store/slices/authSlice';
import authService from '../../services/authService';

const Layout = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const dispatch = useDispatch();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [profile, setProfile] = useState(null);

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const data = await authService.getMe();
        setProfile(data);
      } catch (err) {
        console.error("Failed to load profile", err);
      }
    };
    fetchProfile();
  }, []);

  const handleLogout = () => {
    dispatch(logoutAction());
    navigate('/login');
  };

  const navLinks = [
    { name: 'Dashboard', path: '/', icon: Activity },
    { name: 'HCP Directory', path: '/hcps', icon: Users },
    { name: 'Interactions', path: '/interactions', icon: MessageSquare },
    { name: 'Settings', path: '/settings', icon: Settings },
  ];

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans flex flex-col md:flex-row h-screen overflow-hidden">
      
      {/* Mobile Header */}
      <header className="flex md:hidden items-center justify-between px-4 py-3 bg-slate-900 border-b border-slate-800 shrink-0">
        <div className="flex items-center space-x-2">
          <Activity className="h-6 w-6 text-blue-500" />
          <span className="font-extrabold text-white tracking-tight text-lg">Pharmalink</span>
        </div>
        <button 
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          className="p-1.5 rounded-lg border border-slate-800 text-slate-400 hover:text-white"
        >
          {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </header>

      {/* Sidebar - Desktop & Mobile */}
      <aside className={`
        fixed inset-0 z-50 md:static flex flex-col bg-slate-900 border-r border-slate-800 w-64 shrink-0 transition-transform duration-300 md:translate-x-0
        ${mobileMenuOpen ? 'translate-x-0' : '-translate-x-full'}
      `}>
        
        {/* Sidebar Header */}
        <div className="hidden md:flex items-center space-x-2.5 px-6 py-5 border-b border-slate-800/80">
          <Activity className="h-6 w-6 text-blue-500 animate-pulse" />
          <span className="font-extrabold text-white tracking-tight text-xl">Pharmalink</span>
        </div>

        {/* User Card */}
        <div className="px-6 py-5 border-b border-slate-800/80 flex items-center space-x-3">
          <div className="h-10 w-10 rounded-full bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-400 font-bold uppercase">
            {profile?.full_name ? profile.full_name[0] : 'U'}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-bold text-white truncate">{profile?.full_name || 'CRM User'}</p>
            <p className="text-[10px] text-slate-500 uppercase tracking-wider font-semibold">{profile?.role || 'Liaison'}</p>
          </div>
          <button 
            onClick={() => setMobileMenuOpen(false)}
            className="md:hidden p-1 rounded-lg hover:bg-slate-800 text-slate-400"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Nav Links */}
        <nav className="flex-1 px-4 py-6 space-y-1.5 overflow-y-auto">
          {navLinks.map((link) => {
            const Icon = link.icon;
            const isActive = location.pathname === link.path;
            return (
              <Link
                key={link.path}
                to={link.path}
                onClick={() => setMobileMenuOpen(false)}
                className={`
                  flex items-center space-x-3 px-4 py-3 rounded-xl text-sm font-medium transition-all duration-200
                  ${isActive 
                    ? 'bg-blue-600/15 border border-blue-500/30 text-blue-400 font-semibold' 
                    : 'text-slate-400 hover:bg-slate-800/50 hover:text-slate-200 border border-transparent'}
                `}
              >
                <Icon className={`h-5 w-5 ${isActive ? 'text-blue-400' : 'text-slate-500'}`} />
                <span>{link.name}</span>
              </Link>
            );
          })}
        </nav>

        {/* Sidebar Footer / Sign Out */}
        <div className="p-4 border-t border-slate-800/80">
          <button
            onClick={handleLogout}
            className="w-full flex items-center space-x-3 px-4 py-3 rounded-xl text-sm font-medium text-red-400 hover:bg-red-950/15 border border-transparent hover:border-red-500/20 transition-all duration-200"
          >
            <LogOut className="h-5 w-5 text-red-500" />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col h-full overflow-hidden bg-slate-950">
        <Outlet />
      </main>

    </div>
  );
};

export default Layout;
