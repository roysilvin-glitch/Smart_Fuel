import { useState, useEffect } from 'react';
import { api } from '../api/client';
import { useApi } from '../hooks/useApi';
import { MapPin, Info } from 'lucide-react';
import LoadingSpinner from '../components/common/LoadingSpinner';
import FilterBar from '../components/common/FilterBar';

export default function TripPlanner() {
  const [origin, setOrigin] = useState('');
  const [destination, setDestination] = useState('');
  const [vehicleId, setVehicleId] = useState('');
  const [fuelType, setFuelType] = useState('petrol');
  
  const { data: cities } = useApi(api.getCities);
  const { data: vehicles } = useApi(api.getVehicles);
  
  const { data: estimate, loading: estLoading, error: estError, execute: fetchEstimate } = useApi(api.estimateTrip);
  const { data: comparison, loading: compLoading, execute: fetchComparison } = useApi(api.compareTrip);

  useEffect(() => {
    // Initial fetch to populate dropdowns
    api.getCities();
    api.getVehicles();
  }, []);

  const handleCalculate = (e) => {
    e.preventDefault();
    if (!origin || !destination) return;
    
    fetchEstimate({ 
      origin, 
      destination, 
      vehicle_id: vehicleId ? parseInt(vehicleId) : null,
      fuel_type: fuelType 
    });
    
    fetchComparison({ origin, destination });
  };

  return (
    <div className="max-w-5xl mx-auto pb-12">
      <div className="mb-8">
        <h2 className="text-3xl font-bold text-white mb-2">Trip Cost Calculator</h2>
        <p className="text-slate-400">Estimate fuel expenses and compare costs across different fuel types.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Input Form */}
        <div className="glass-card p-6 h-fit">
          <form onSubmit={handleCalculate} className="space-y-5">
            <div>
              <label className="label-text">Origin City</label>
              <select 
                className="input-field" 
                value={origin} 
                onChange={(e) => setOrigin(e.target.value)}
                required
              >
                <option value="">Select origin...</option>
                {cities?.map(c => <option key={`orig-${c.city}`} value={c.city}>{c.city}, {c.state}</option>)}
              </select>
            </div>
            
            <div>
              <label className="label-text">Destination City</label>
              <select 
                className="input-field" 
                value={destination} 
                onChange={(e) => setDestination(e.target.value)}
                required
              >
                <option value="">Select destination...</option>
                {cities?.map(c => <option key={`dest-${c.city}`} value={c.city}>{c.city}, {c.state}</option>)}
              </select>
            </div>
            
            <div className="pt-4 border-t border-slate-700/50">
              <label className="label-text">Vehicle (Optional)</label>
              <select 
                className="input-field" 
                value={vehicleId} 
                onChange={(e) => {
                  setVehicleId(e.target.value);
                  if (e.target.value && vehicles) {
                    const v = vehicles.find(v => v.id.toString() === e.target.value);
                    if (v) setFuelType(v.fuel_type);
                  }
                }}
              >
                <option value="">I don't know my vehicle (use generic)</option>
                {vehicles?.map(v => <option key={v.id} value={v.id}>{v.name} ({v.avg_mileage_kmpl} km/l)</option>)}
              </select>
            </div>
            
            {!vehicleId && (
              <div>
                <label className="label-text">Fuel Type</label>
                <div className="flex gap-2">
                  {['petrol', 'diesel', 'cng'].map(f => (
                    <button
                      key={f}
                      type="button"
                      onClick={() => setFuelType(f)}
                      className={`flex-1 py-2 rounded-lg text-sm font-medium capitalize ${
                        fuelType === f 
                          ? 'bg-cyan-600 text-white' 
                          : 'bg-navy-700 text-slate-300 hover:bg-slate-700'
                      }`}
                    >
                      {f}
                    </button>
                  ))}
                </div>
              </div>
            )}

            <button 
              type="submit" 
              className="btn-primary w-full mt-4 flex justify-center items-center gap-2"
              disabled={estLoading || compLoading}
            >
              {estLoading ? <span className="animate-pulse">Calculating...</span> : <span>Calculate Cost</span>}
            </button>
          </form>
        </div>

        {/* Results Area */}
        <div className="lg:col-span-2 space-y-6">
          {estError && (
            <div className="bg-red-500/10 border border-red-500/50 text-red-400 p-4 rounded-xl flex items-start gap-3">
              <Info className="w-5 h-5 shrink-0 mt-0.5" />
              <p>{estError}</p>
            </div>
          )}

          {!estimate && !estLoading && !estError && (
            <div className="glass-card p-12 flex flex-col items-center justify-center text-slate-500 border-dashed">
              <MapPin className="w-12 h-12 mb-4 opacity-50" />
              <p>Enter your route to see cost estimates</p>
            </div>
          )}

          {estimate && (
            <div className="glass-card p-6 border-cyan-500/30 bg-cyan-900/10">
              <div className="flex justify-between items-start mb-6">
                <div>
                  <h3 className="text-xl font-bold text-white mb-1">Estimated Trip Cost</h3>
                  <p className="text-slate-400 flex items-center gap-2">
                    {estimate.origin} <span className="text-cyan-500">→</span> {estimate.destination}
                  </p>
                </div>
                <div className="text-right">
                  <div className="text-4xl font-mono font-bold text-cyan-400">
                    ₹{estimate.estimated_cost.toFixed(0)}
                  </div>
                  <p className="text-sm text-slate-400">Total Fuel Cost</p>
                </div>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 pt-6 border-t border-slate-700/50">
                <div>
                  <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Distance</p>
                  <p className="font-mono text-white text-lg">{estimate.distance_km} km</p>
                </div>
                <div>
                  <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Vehicle</p>
                  <p className="text-white text-sm truncate" title={estimate.vehicle_name}>{estimate.vehicle_name}</p>
                </div>
                <div>
                  <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Fuel Needed</p>
                  <p className="font-mono text-white text-lg">{estimate.fuel_required_litres} L</p>
                </div>
                <div>
                  <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Price Rate</p>
                  <p className="font-mono text-white text-lg">₹{estimate.price_per_litre}/L</p>
                </div>
              </div>
            </div>
          )}

          {comparison && (
            <div className="glass-card p-6">
              <h3 className="text-lg font-bold text-white mb-4">Cross-Fuel Comparison</h3>
              <p className="text-sm text-slate-400 mb-6">Comparing costs for this route using generic vehicles.</p>
              
              <div className="space-y-4">
                {comparison.comparisons.map((c, i) => (
                  <div key={c.fuel_type} className="flex items-center gap-4">
                    <div className="w-16 text-sm font-medium text-slate-300 capitalize">{c.fuel_type}</div>
                    <div className="flex-1 bg-navy-800 rounded-full h-4 overflow-hidden relative">
                      <div 
                        className={`h-full rounded-full ${c.fuel_type === comparison.cheapest_fuel ? 'bg-emerald-500' : 'bg-slate-500'}`}
                        style={{ 
                          width: `${(c.estimated_cost / comparison.comparisons[comparison.comparisons.length - 1].estimated_cost) * 100}%` 
                        }}
                      ></div>
                    </div>
                    <div className="w-20 text-right font-mono text-white">₹{c.estimated_cost.toFixed(0)}</div>
                  </div>
                ))}
              </div>
              
              <div className="mt-6 pt-4 border-t border-slate-700/50 text-sm text-amber-400 bg-amber-900/10 p-3 rounded-lg flex items-start gap-2">
                <Info className="w-4 h-4 shrink-0 mt-0.5" />
                <p>
                  Using {comparison.cheapest_fuel} instead of the most expensive option could save you 
                  <span className="font-bold"> ₹{comparison.savings_vs_most_expensive.toFixed(0)}</span> on this trip.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
