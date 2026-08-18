import { Bell, Search, User, Moon, Sun, Menu } from 'lucide-react';
import { useTheme } from '../../hooks/ThemeContext';

export default function Header({ onMenuClick }) {
  const { theme, toggleTheme } = useTheme();

  return (
    <header className="h-16 border-b border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-navy-900/80 backdrop-blur-md flex items-center justify-between px-4 md:px-8 sticky top-0 z-20">
      <div className="flex items-center gap-4">
        <button 
          onClick={onMenuClick}
          className="md:hidden p-2 text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200 transition-colors"
        >
          <Menu className="w-5 h-5" />
        </button>
        <div className="hidden md:flex items-center bg-slate-100 dark:bg-navy-800 border border-slate-200 dark:border-slate-700 rounded-lg px-3 py-1.5 w-64 lg:w-96 focus-within:border-cyan-500 transition-colors">
          <Search className="w-4 h-4 text-slate-400 mr-2" />
          <input 
            type="text" 
            placeholder="Search cities, vehicles..." 
            className="bg-transparent border-none text-sm text-slate-800 dark:text-white focus:outline-none w-full"
          />
        </div>
      </div>
      
      <div className="flex items-center gap-2 md:gap-4">
        <button 
          onClick={toggleTheme}
          className="p-2 text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-cyan-400 transition-colors"
        >
          {theme === 'dark' ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
        </button>
        <button className="p-2 text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-cyan-400 transition-colors relative">
          <Bell className="w-5 h-5" />
          <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-amber-500 rounded-full border-2 border-white dark:border-navy-900"></span>
        </button>
        <div className="w-8 h-8 rounded-full bg-cyan-100 dark:bg-cyan-900 border border-cyan-200 dark:border-cyan-700 flex items-center justify-center text-cyan-600 dark:text-cyan-400 ml-2">
          <User className="w-4 h-4" />
        </div>
      </div>
    </header>
  );
}
