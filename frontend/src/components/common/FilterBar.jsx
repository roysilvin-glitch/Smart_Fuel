export default function FilterBar({ filters, onFilterChange }) {
  const fuels = [
    { value: 'petrol', label: 'Petrol' },
    { value: 'diesel', label: 'Diesel' },
    { value: 'cng', label: 'CNG' },
  ];

  return (
    <div className="flex items-center gap-4 bg-navy-800/50 p-2 rounded-xl border border-slate-700/50 mb-6 w-max">
      {fuels.map((fuel) => (
        <button
          key={fuel.value}
          onClick={() => onFilterChange(fuel.value)}
          className={`px-6 py-2 rounded-lg text-sm font-medium transition-all ${
            filters === fuel.value
              ? 'bg-cyan-600 text-white shadow-lg shadow-cyan-900/20'
              : 'text-slate-400 hover:text-slate-200 hover:bg-slate-700/50'
          }`}
        >
          {fuel.label}
        </button>
      ))}
    </div>
  );
}
