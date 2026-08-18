import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { Toaster } from 'sonner';
import { ThemeProvider, useTheme } from './hooks/ThemeContext';
import Layout from './components/layout/Layout';
import Dashboard from './pages/Dashboard';
import TripPlanner from './pages/TripPlanner';
import PriceMap from './pages/PriceMap';
import Forecast from './pages/Forecast';

function AppContent() {
  const { theme } = useTheme();
  return (
    <>
      <Toaster position="top-right" richColors theme={theme} />
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<Dashboard />} />
            <Route path="trip-planner" element={<TripPlanner />} />
            <Route path="price-map" element={<PriceMap />} />
            <Route path="forecast" element={<Forecast />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </>
  );
}

function App() {
  return (
    <ThemeProvider>
      <AppContent />
    </ThemeProvider>
  );
}

export default App;
