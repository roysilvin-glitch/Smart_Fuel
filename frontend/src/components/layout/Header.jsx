import { Bell, Search, User } from 'lucide-react';

export default function Header() {
  return (
    <header className="h-16 border-b border-slate-800 bg-navy-900/80 backdrop-blur-md flex items-center justify-between px-8 sticky top-0 z-10">
      <div className="flex items-center bg-navy-800 border border-slate-700 rounded-lg px-3 py-1.5 w-96 focus-within:border-cyan-500 transition-colors">
        <Search className="w-4 h-4 text-slate-400 mr-2" />
        <input 
          type="text" 
          placeholder="Search cities, vehicles..." 
          className="bg-transparent border-none text-sm text-white focus:outline-none w-full"
        />
      </div>
      
      <div className="flex items-center gap-4">
        <button className="p-2 text-slate-400 hover:text-cyan-400 transition-colors relative">
          <Bell className="w-5 h-5" />
          <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-amber-500 rounded-full"></span>
        </button>
        <div className="w-8 h-8 rounded-full bg-cyan-900 border border-cyan-700 flex items-center justify-center text-cyan-400">
          <User className="w-4 h-4" />
        </div>
      </div>
    </header>
  );
}
