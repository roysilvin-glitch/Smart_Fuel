import { useEffect, useState } from 'react';
import { Activity, AlertTriangle, MapPin, TrendingDown, LayoutDashboard } from 'lucide-react';
import { api } from '../api/client';
import { useApi } from '../hooks/useApi';

import StatsCard from '../components/common/StatsCard';
import FilterBar from '../components/common/FilterBar';
import LoadingSpinner from '../components/common/LoadingSpinner';
import EmptyState from '../components/common/EmptyState';
import PriceTrendChart from '../components/charts/PriceTrendChart';
import FuelComparisonChart from '../components/charts/FuelComparisonChart';

export default function Dashboard() {
  const [fuelType, setFuelType] = useState('petrol');
  
  const { data: trends, loading: trendsLoading, execute: fetchTrends } = useApi(api.getTrends);
  const { data: comparison, loading: compLoading, execute: fetchComparison } = useApi(api.getCityComparison);
  const { data: anomalies, execute: fetchAnomalies } = useApi(api.getAnomalies);

  useEffect(() => {
    fetchTrends({ fuel_type: fuelType, days: 30 });
    fetchComparison({ fuel_type: fuelType });
    // Fetch anomalies for a major city just for the dashboard summary
    fetchAnomalies({ city: 'Delhi', fuel_type: fuelType, window: 30 });
  }, [fuelType, fetchTrends, fetchComparison, fetchAnomalies]);

  // Calculate summary stats
  const currentAvgPrice = trends && trends.data && trends.data.length > 0 ? trends.data[trends.data.length - 1].avg_price : 0;
  const oldAvgPrice = trends && trends.data && trends.data.length > 7 ? trends.data[trends.data.length - 8].avg_price : currentAvgPrice;
  const priceChange = currentAvgPrice && oldAvgPrice ? ((currentAvgPrice - oldAvgPrice) / oldAvgPrice * 100).toFixed(2) : 0;
  
  const lowestCity = comparison && comparison.length > 0 ? comparison[0] : null;
  const recentAnomaliesCount = anomalies ? anomalies.filter(a => new Date(a.date) > new Date(Date.now() - 7 * 24 * 60 * 60 * 1000)).length : 0;

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-end gap-4">
        <div>
          <h2 className="text-3xl font-bold text-slate-900 dark:text-white mb-2">Dashboard Overview</h2>
          <p className="text-slate-500 dark:text-slate-400">Track national fuel prices and detect market anomalies.</p>
        </div>
        <FilterBar filters={fuelType} onFilterChange={setFuelType} />
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 md:gap-6">
        <StatsCard 
          title={`National Avg (${fuelType.toUpperCase()})`}
          value={currentAvgPrice.toFixed(2)}
          unit="₹"
          change={priceChange}
          changeType={priceChange > 0 ? 'increase' : priceChange < 0 ? 'decrease' : 'neutral'}
          icon={Activity}
        />
        <StatsCard 
          title="Cheapest City"
          value={lowestCity ? lowestCity.price.toFixed(2) : '0.00'}
          unit="₹"
          icon={MapPin}
        />
        <StatsCard 
          title="Price Drops (30d)"
          value={anomalies ? anomalies.filter(a => a.direction === 'drop').length : 0}
          icon={TrendingDown}
        />
        <StatsCard 
          title="Recent Anomalies (7d)"
          value={recentAnomaliesCount}
          icon={AlertTriangle}
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 h-auto md:h-[400px]">
        {/* Main Trend Chart */}
        <div className="lg:col-span-2 glass-card bg-white dark:bg-navy-800 p-4 md:p-6 flex flex-col rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm">
          <h3 className="text-lg font-bold text-slate-800 dark:text-white mb-6">30-Day Price Trend</h3>
          <div className="flex-1 min-h-[300px] md:min-h-0">
            {trendsLoading ? (
              <LoadingSpinner text="Loading trends..." />
            ) : trends?.data?.length > 0 ? (
              <PriceTrendChart data={trends.data} fuelType={fuelType} />
            ) : (
              <EmptyState icon={LayoutDashboard} title="No Trend Data" message="There is no trend data available for the selected fuel type." />
            )}
          </div>
        </div>

        {/* City Comparison Bar Chart */}
        <div className="glass-card bg-white dark:bg-navy-800 p-4 md:p-6 flex flex-col rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm">
          <h3 className="text-lg font-bold text-slate-800 dark:text-white mb-1">City Comparison</h3>
          <p className="text-sm text-slate-500 dark:text-slate-400 mb-6">Latest prices across major metros</p>
          <div className="flex-1 min-h-[300px] md:min-h-0">
            {compLoading ? (
              <LoadingSpinner text="Comparing cities..." />
            ) : comparison?.length > 0 ? (
              <FuelComparisonChart data={comparison} />
            ) : (
              <EmptyState icon={MapPin} title="No City Data" message="Unable to load city comparisons at this time." />
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
