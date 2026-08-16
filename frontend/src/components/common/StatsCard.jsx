import { TrendingUp, TrendingDown, Minus } from 'lucide-react';

export default function StatsCard({ title, value, unit = '', change, changeType, icon: Icon }) {
  const getChangeColor = () => {
    if (changeType === 'increase') return 'text-amber-500'; // Increase in price is bad
    if (changeType === 'decrease') return 'text-emerald-400';
    return 'text-slate-400';
  };

  const getChangeIcon = () => {
    if (changeType === 'increase') return <TrendingUp className="w-4 h-4" />;
    if (changeType === 'decrease') return <TrendingDown className="w-4 h-4" />;
    return <Minus className="w-4 h-4" />;
  };

  return (
    <div className="glass-card p-6 flex flex-col justify-between">
      <div className="flex justify-between items-start mb-4">
        <h3 className="text-slate-400 font-medium text-sm">{title}</h3>
        {Icon && (
          <div className="p-2 bg-navy-800 rounded-lg">
            <Icon className="w-5 h-5 text-cyan-400" />
          </div>
        )}
      </div>
      
      <div>
        <div className="text-3xl font-mono font-bold text-white mb-2">
          {unit}{value}
        </div>
        
        {change !== undefined && (
          <div className={`flex items-center gap-1 text-sm font-medium ${getChangeColor()}`}>
            {getChangeIcon()}
            <span>{Math.abs(change)}% from last week</span>
          </div>
        )}
      </div>
    </div>
  );
}
