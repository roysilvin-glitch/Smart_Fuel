import { NavLink } from 'react-router-dom';
import { LayoutDashboard, Map, Route, TrendingUp, Droplets, X } from 'lucide-react';
import { cn } from '../../utils/cn';

const navItems = [
  { path: '/', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/trip-planner', label: 'Trip Planner', icon: Route },
  { path: '/price-map', label: 'Price Map', icon: Map },
  { path: '/forecast', label: 'Forecast', icon: TrendingUp },
];

export default function Sidebar({ isOpen, onClose }) {
  return (
    <aside 
      className={cn(
        "w-64 bg-white dark:bg-navy-900 border-r border-slate-200 dark:border-slate-800 flex flex-col h-screen fixed left-0 top-0 z-30 transition-transform duration-300",
        isOpen ? "translate-x-0" : "-translate-x-full md:translate-x-0"
      )}
    >
      <div className="p-6 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="bg-cyan-500/10 dark:bg-cyan-500/20 p-2 rounded-lg">
            <Droplets className="w-6 h-6 text-cyan-600 dark:text-cyan-400" />
          </div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">SmartFuel</h1>
        </div>
        <button 
          onClick={onClose}
          className="md:hidden p-1 text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-white"
        >
          <X className="w-5 h-5" />
        </button>
      </div>
      
      <nav className="flex-1 px-4 space-y-2 mt-4">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              onClick={() => {
                if (window.innerWidth < 768) {
                  onClose();
                }
              }}
              className={({ isActive }) =>
                `flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200 ${
                  isActive
                    ? 'bg-cyan-50 dark:bg-cyan-500/10 text-cyan-700 dark:text-cyan-400 font-medium'
                    : 'text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/50 hover:text-slate-900 dark:hover:text-slate-200'
                }`
              }
            >
              <Icon className="w-5 h-5" />
              {item.label}
            </NavLink>
          );
        })}
      </nav>
      
      <div className="p-4 m-4 bg-slate-50 dark:bg-slate-800/50 rounded-xl border border-slate-200 dark:border-slate-700/50">
        <p className="text-xs text-slate-500 dark:text-slate-400 text-center">
          Real-time insights &<br /> ML forecasting engine
        </p>
      </div>
    </aside>
  );
}
