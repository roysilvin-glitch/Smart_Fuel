import { useEffect, useState } from 'react';
import { api } from '../api/client';
import { useApi } from '../hooks/useApi';
import FilterBar from '../components/common/FilterBar';
import LoadingSpinner from '../components/common/LoadingSpinner';
import EmptyState from '../components/common/EmptyState';
import { TrendingUp, AlertCircle, LineChart as LineChartIcon } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts';
import { format, parseISO } from 'date-fns';

export default function Forecast() {
  const [city, setCity] = useState('Delhi');
  const [fuelType, setFuelType] = useState('petrol');
  
  const { data: cities } = useApi(api.getCities);
  const { data: forecast, loading, error, execute: fetchForecast } = useApi(api.getForecast);
  const { data: history, execute: fetchHistory } = useApi(api.getPriceHistory);

  useEffect(() => {
    // Initial fetch to populate dropdowns
    api.getCities();
  }, []);

  useEffect(() => {
    if (city && fuelType) {
      fetchForecast({ city, fuel_type: fuelType, days: 7 });
      
      // Get last 14 days of history for context
      const endDate = new Date();
      const startDate = new Date();
      startDate.setDate(startDate.getDate() - 14);
      
      fetchHistory({ 
        city, 
        fuel_type: fuelType, 
        limit: 14 
      });
    }
  }, [city, fuelType, fetchForecast, fetchHistory]);

  // Combine history and forecast for the chart
  const getChartData = () => {
    const data = [];
    
    if (history) {
      // History comes sorted by date descending, so reverse it
      [...history].reverse().forEach(h => {
        data.push({
          date: h.recorded_date,
          historical: parseFloat(h.price),
          forecast: null,
          isPrediction: false
        });
      });
    }
    
    if (forecast && forecast.predictions) {
      // Connect the lines by adding the last historical point to forecast
      if (data.length > 0) {
        data[data.length - 1].forecast = data[data.length - 1].historical;
      }
      
      forecast.predictions.forEach(p => {
        data.push({
          date: p.date,
          historical: null,
          forecast: parseFloat(p.predicted_price),
          isPrediction: true
        });
      });
    }
    
    return data;
  };

  const chartData = getChartData();
  const todayStr = new Date().toISOString().split('T')[0];

  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      return (
        <div className="bg-white dark:bg-navy-800 border border-slate-200 dark:border-slate-700 p-3 rounded-lg shadow-xl">
          <p className="text-slate-500 dark:text-slate-300 text-sm mb-1">{format(parseISO(label), 'MMM dd, yyyy')}</p>
          {data.historical !== null && (
            <p className="text-slate-800 dark:text-slate-200 font-mono">Actual: ₹{data.historical.toFixed(2)}</p>
          )}
          {data.forecast !== null && data.isPrediction && (
            <p className="text-cyan-600 dark:text-cyan-400 font-mono font-bold">Predicted: ₹{data.forecast.toFixed(2)}</p>
          )}
        </div>
      );
    }
    return null;
  };

  return (
    <div className="max-w-6xl mx-auto pb-12">
      <div className="mb-8">
        <h2 className="text-3xl font-bold text-slate-900 dark:text-white mb-2">Price Forecast</h2>
        <p className="text-slate-500 dark:text-slate-400">7-day price predictions powered by ML models (ARIMA/XGBoost).</p>
      </div>

      <div className="flex flex-col md:flex-row justify-between items-start md:items-end mb-6 gap-4">
        <div className="flex gap-4">
          <div>
            <label className="label-text">Select City</label>
            <select 
              className="input-field w-64 bg-white dark:bg-navy-800" 
              value={city} 
              onChange={(e) => setCity(e.target.value)}
            >
              {cities?.map(c => <option key={c.city} value={c.city}>{c.city}, {c.state}</option>)}
            </select>
          </div>
        </div>
        <FilterBar filters={fuelType} onFilterChange={setFuelType} />
      </div>

      {error ? (
        <div className="bg-red-50 dark:bg-red-500/10 border border-red-200 dark:border-red-500/50 text-red-600 dark:text-red-400 p-6 rounded-xl flex items-center gap-4 shadow-sm">
          <AlertCircle className="w-8 h-8" />
          <div>
            <h3 className="font-bold">Prediction Failed</h3>
            <p>{error}</p>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          <div className="lg:col-span-3 glass-card bg-white dark:bg-navy-800 p-4 md:p-6 h-auto md:h-[500px] flex flex-col rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm">
            <h3 className="text-lg font-bold text-slate-800 dark:text-white mb-6 flex items-center gap-2">
              <TrendingUp className="w-5 h-5 text-cyan-500 dark:text-cyan-400" />
              14-Day History & 7-Day Forecast
            </h3>
            
            <div className="flex-1 min-h-[300px] md:min-h-0">
              {loading ? <LoadingSpinner text="Generating forecast..." /> : chartData.length > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData} margin={{ top: 20, right: 30, left: -20, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" dark:stroke="#334155" vertical={false} />
                    <XAxis 
                      dataKey="date" 
                      tickFormatter={(val) => format(parseISO(val), 'MMM dd')} 
                      stroke="#64748b" 
                      tick={{ fill: '#64748b', fontSize: 12 }}
                      tickLine={false}
                      axisLine={false}
                      dy={10}
                    />
                    <YAxis 
                      stroke="#64748b" 
                      tick={{ fill: '#64748b', fontSize: 12 }}
                      tickLine={false}
                      axisLine={false}
                      tickFormatter={(val) => `₹${val}`}
                      domain={['dataMin - 1', 'dataMax + 1']}
                    />
                    <Tooltip content={<CustomTooltip />} />
                    <ReferenceLine x={todayStr} stroke="#f59e0b" strokeDasharray="3 3" label={{ position: 'top', value: 'Today', fill: '#f59e0b', fontSize: 12 }} />
                    <Line 
                      type="monotone" 
                      dataKey="historical" 
                      stroke="#94a3b8" 
                      strokeWidth={3}
                      dot={false}
                      activeDot={{ r: 6, fill: '#94a3b8' }}
                    />
                    <Line 
                      type="monotone" 
                      dataKey="forecast" 
                      stroke="#06b6d4" 
                      strokeWidth={3}
                      strokeDasharray="5 5"
                      dot={{ r: 4, fill: '#06b6d4', strokeWidth: 0 }}
                      activeDot={{ r: 6, fill: '#06b6d4' }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              ) : (
                <EmptyState icon={LineChartIcon} title="No Forecast Data" message="There is no historical data to generate a forecast." />
              )}
            </div>
          </div>

          <div className="space-y-6">
            <div className="glass-card bg-white dark:bg-navy-800 p-6 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm">
              <h4 className="text-slate-500 dark:text-slate-400 text-sm font-medium mb-4 uppercase tracking-wider">Model Details</h4>
              {loading ? <LoadingSpinner text="Evaluating..." /> : forecast ? (
                <div className="space-y-4">
                  <div>
                    <p className="text-xs text-slate-500 mb-1">Selected Model</p>
                    <p className="font-mono text-cyan-700 dark:text-cyan-400 bg-cyan-50 dark:bg-cyan-900/30 px-3 py-1 rounded w-max border border-cyan-200 dark:border-cyan-800">
                      {forecast.model_used}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-slate-500 mb-1">Mean Absolute Error (MAE)</p>
                    <p className="font-mono text-slate-800 dark:text-white text-lg">₹{forecast.mae?.toFixed(3) || '0.000'}</p>
                  </div>
                  <div>
                    <p className="text-xs text-slate-500 mb-1">Root Mean Sq Error (RMSE)</p>
                    <p className="font-mono text-slate-800 dark:text-white text-lg">₹{forecast.rmse?.toFixed(3) || '0.000'}</p>
                  </div>
                  
                  <div className="pt-4 border-t border-slate-200 dark:border-slate-700/50 mt-4">
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      The ML engine automatically evaluated ARIMA and XGBoost on a 14-day holdout set and selected the most accurate model.
                    </p>
                  </div>
                </div>
              ) : (
                <EmptyState icon={AlertCircle} title="No Details" message="Metrics unavailable." />
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
