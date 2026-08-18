import { useState, useEffect } from 'react';
import { api } from '../api/client';
import { useApi } from '../hooks/useApi';
import FilterBar from '../components/common/FilterBar';
import PriceHeatmap from '../components/maps/PriceHeatmap';
import LoadingSpinner from '../components/common/LoadingSpinner';
import EmptyState from '../components/common/EmptyState';
import { Map as MapIcon } from 'lucide-react';

export default function PriceMap() {
  const [fuelType, setFuelType] = useState('petrol');
  
  const { data: cities, execute: fetchCities } = useApi(api.getCities);
  const { data: comparison, loading, execute: fetchComparison } = useApi(api.getCityComparison);

  useEffect(() => {
    fetchCities();
  }, [fetchCities]);

  useEffect(() => {
    fetchComparison({ fuel_type: fuelType });
  }, [fuelType, fetchComparison]);

  // Merge city coordinates with current prices
  const getMapData = () => {
    if (!cities || !comparison) return [];
    
    return comparison.map(comp => {
      const cityData = cities.find(c => c.city === comp.city);
      if (!cityData) return null;
      
      return {
        ...comp,
        latitude: cityData.latitude,
        longitude: cityData.longitude
      };
    }).filter(Boolean); // Remove nulls
  };

  const mapData = getMapData();

  return (
    <div className="h-full flex flex-col max-w-7xl mx-auto pb-6">
      <div className="mb-6 flex flex-col md:flex-row justify-between items-start md:items-end gap-4">
        <div>
          <h2 className="text-3xl font-bold text-slate-900 dark:text-white mb-2">Live Price Map</h2>
          <p className="text-slate-500 dark:text-slate-400">Geographic distribution of fuel prices across India.</p>
        </div>
        <FilterBar filters={fuelType} onFilterChange={setFuelType} />
      </div>

      <div className="flex-1 relative min-h-[500px] glass-card bg-white dark:bg-navy-800 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden flex flex-col">
        {loading && (
          <div className="absolute inset-0 z-50 bg-white/50 dark:bg-navy-900/50 backdrop-blur-sm flex items-center justify-center">
            <LoadingSpinner text="Loading map data..." />
          </div>
        )}
        {!loading && mapData.length === 0 ? (
          <EmptyState icon={MapIcon} title="Map Data Unavailable" message="We couldn't load price data for the map." />
        ) : (
          <PriceHeatmap data={mapData} fuelType={fuelType} />
        )}
      </div>
    </div>
  );
}
