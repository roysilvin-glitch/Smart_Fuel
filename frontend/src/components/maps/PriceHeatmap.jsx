import { MapContainer, TileLayer, CircleMarker, Popup } from 'react-leaflet';

export default function PriceHeatmap({ data, fuelType }) {
  if (!data || data.length === 0) {
    return <div className="h-full flex items-center justify-center text-slate-500 bg-navy-800 rounded-xl">Map data unavailable</div>;
  }

  // Calculate min/max for color scaling
  const prices = data.map(d => d.price);
  const min = Math.min(...prices);
  const max = Math.max(...prices);
  const range = max - min;

  // Function to get color based on relative price (green -> yellow -> red)
  const getColor = (price) => {
    // Prevent division by zero if all prices are identical
    if (range === 0) return '#06b6d4';
    
    const normalized = (price - min) / range;
    
    if (normalized < 0.33) return '#10b981'; // Green (cheap)
    if (normalized < 0.66) return '#f59e0b'; // Amber (average)
    return '#ef4444'; // Red (expensive)
  };

  return (
    <div className="w-full h-full rounded-xl overflow-hidden border border-slate-700/50 shadow-xl z-0 relative">
      <MapContainer 
        center={[22.5937, 78.9629]} 
        zoom={5} 
        style={{ height: '100%', width: '100%', backgroundColor: '#0f172a' }}
        zoomControl={false}
      >
        {/* Dark theme map tiles (CartoDB Dark Matter) */}
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
        />
        
        {data.map((cityData) => (
          <CircleMarker
            key={cityData.city}
            center={[cityData.latitude, cityData.longitude]}
            radius={8 + ((cityData.price - min) / (range || 1)) * 10}
            pathOptions={{ 
              fillColor: getColor(cityData.price),
              color: getColor(cityData.price),
              weight: 2,
              fillOpacity: 0.6
            }}
          >
            <Popup className="custom-popup">
              <div className="text-navy-900 font-sans p-1">
                <h3 className="font-bold text-base mb-1 border-b border-slate-200 pb-1">
                  {cityData.city}, {cityData.state}
                </h3>
                <div className="flex justify-between items-center gap-4">
                  <span className="text-sm font-medium capitalize text-slate-500">{fuelType}</span>
                  <span className="font-mono font-bold text-lg text-slate-800">₹{cityData.price.toFixed(2)}</span>
                </div>
              </div>
            </Popup>
          </CircleMarker>
        ))}
      </MapContainer>
      
      {/* Legend overlaid on map */}
      <div className="absolute bottom-6 right-6 bg-navy-800/90 backdrop-blur border border-slate-700 p-4 rounded-xl z-[400] shadow-xl">
        <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-3">Price Scale</h4>
        <div className="flex items-center gap-2 mb-2">
          <div className="w-3 h-3 rounded-full bg-emerald-500"></div>
          <span className="text-sm text-slate-300">Cheaper (≈ ₹{min.toFixed(0)})</span>
        </div>
        <div className="flex items-center gap-2 mb-2">
          <div className="w-3 h-3 rounded-full bg-amber-500"></div>
          <span className="text-sm text-slate-300">Average</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded-full bg-red-500"></div>
          <span className="text-sm text-slate-300">Costlier (≈ ₹{max.toFixed(0)})</span>
        </div>
      </div>
    </div>
  );
}
