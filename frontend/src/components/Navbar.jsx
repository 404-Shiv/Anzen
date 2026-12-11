/**
 * ANZEN Top Navigation Bar
 * ========================
 * Clean, minimal header with navigation links and system status.
 */

import { NavLink } from 'react-router-dom';
import { ShieldCheck } from 'lucide-react';

const navItems = [
  { path: '/', label: 'Live Monitor' },
  { path: '/analytics', label: 'Analytics' },
  { path: '/violations', label: 'Violations' },
  { path: '/settings', label: 'Settings' },
];

export default function Navbar({ systemStatus }) {
  const cameraOnline = Boolean(systemStatus?.camera_active);
  const modelOnline = Boolean(systemStatus?.model_loaded);

  return (
    <header className="sticky top-0 z-30 bg-white border-b border-slate-200">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between gap-4">
        {/* Brand + Nav */}
        <div className="flex items-center gap-8">
          <NavLink to="/" className="flex items-center gap-2.5 text-slate-900 no-underline">
            <div className="w-8 h-8 rounded-md bg-slate-900 text-white flex items-center justify-center">
              <ShieldCheck size={18} />
            </div>
            <div className="leading-tight">
              <span className="font-semibold text-sm tracking-tight block">ANZEN</span>
              <span className="text-[11px] text-slate-500 block">PPE Monitor</span>
            </div>
          </NavLink>

          <nav className="hidden sm:flex items-center gap-1">
            {navItems.map(({ path, label }) => (
              <NavLink
                key={path}
                to={path}
                end={path === '/'}
                className={({ isActive }) =>
                  `px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-slate-100 text-slate-900'
                      : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
                  }`
                }
              >
                {label}
              </NavLink>
            ))}
          </nav>
        </div>

        {/* Compact System Status */}
        <div className="flex items-center gap-4 text-xs text-slate-600">
          <StatusDot label="Camera" active={cameraOnline} />
          <StatusDot label="Model" active={modelOnline} />
        </div>
      </div>

      {/* Mobile Nav */}
      <nav className="sm:hidden flex border-t border-slate-100 px-2 py-1.5 gap-1 overflow-x-auto">
        {navItems.map(({ path, label }) => (
          <NavLink
            key={path}
            to={path}
            end={path === '/'}
            className={({ isActive }) =>
              `px-3 py-1.5 rounded-md text-xs font-medium whitespace-nowrap ${
                isActive
                  ? 'bg-slate-100 text-slate-900'
                  : 'text-slate-600 hover:text-slate-900'
              }`
            }
          >
            {label}
          </NavLink>
        ))}
      </nav>
    </header>
  );
}

function StatusDot({ label, active }) {
  return (
    <div className="flex items-center gap-1.5">
      <span
        className={`w-2 h-2 rounded-full ${
          active ? 'bg-emerald-500' : 'bg-red-500'
        }`}
      />
      <span className="font-medium">{label}</span>
    </div>
  );
}
