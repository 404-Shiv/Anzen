/**
 * ANZEN App
 * =========
 * Root application component with routing and clean layout.
 */

import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import LiveMonitor from './pages/LiveMonitor';
import Analytics from './pages/Analytics';
import Violations from './pages/Violations';
import SettingsPage from './pages/Settings';
import { getStatus } from './api/client';

export default function App() {
  const [systemStatus, setSystemStatus] = useState({
    camera_active: false,
    model_loaded: false,
  });

  useEffect(() => {
    let active = true;

    const poll = async () => {
      try {
        const status = await getStatus();
        if (active) setSystemStatus(status);
      } catch {
        // Backend might not be running yet
      }
    };

    poll();
    const interval = setInterval(poll, 2000);
    return () => { active = false; clearInterval(interval); };
  }, []);

  return (
    <BrowserRouter>
      <div className="min-h-screen flex flex-col bg-slate-50 text-slate-900">
        <Navbar systemStatus={systemStatus} />

        <main className="flex-1 w-full max-w-6xl mx-auto px-4 sm:px-6 py-6">
          <Routes>
            <Route path="/" element={<LiveMonitor />} />
            <Route path="/analytics" element={<Analytics />} />
            <Route path="/violations" element={<Violations />} />
            <Route path="/settings" element={<SettingsPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
