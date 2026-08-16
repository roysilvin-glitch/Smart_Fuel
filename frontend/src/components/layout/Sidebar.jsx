import { NavLink } from 'react-router-dom';
import { LayoutDashboard, Map, Route, TrendingUp, Droplets } from 'lucide-react';

const navItems = [
  { path: '/', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/trip-planner', label: 'Trip Planner', icon: Route },
  { path: '/price-map', label: 'Price Map', icon: Map },
  { path: '/forecast', label: 'Forecast', icon: TrendingUp },
];

export default function Sidebar() {
  return (
    <aside className="w-64 bg-navy-900 border-r border-slate-800 flex flex-col h-screen fixed left-0 top-0 z-10">
      <div className="p-6 flex items-center gap-3">
        <div className="bg-cyan-500/20 p-2 rounded-lg">
          <Droplets className="w-6 h-6 text-cyan-400" />
        </div>
        <h1 className="text-xl font-bold text-white tracking-tight">SmartFuel</h1>
      </div>
      
      <nav className="flex-1 px-4 space-y-2 mt-4">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                `flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200 ${
                  isActive
                    ? 'bg-cyan-500/10 text-cyan-400 font-medium'
                    : 'text-slate-400 hover:bg-slate-800/50 hover:text-slate-200'
                }`
              }
            >
              <Icon className="w-5 h-5" />
              {item.label}
            </NavLink>
          );
        })}
      </nav>
      
      <div className="p-4 m-4 bg-slate-800/50 rounded-xl border border-slate-700/50">
        <p className="text-xs text-slate-400 text-center">
          Data powered by synthetic <br /> ML forecasting engine
        </p>
      </div>
    </aside>
  );
}
