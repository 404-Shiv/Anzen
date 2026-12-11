/**
 * ANZEN Sidebar Navigation
 * ========================
 * Dark-themed sidebar with navigation links and system status indicator.
 */

import { NavLink } from 'react-router-dom';
import {
  Monitor,
  BarChart3,
  AlertTriangle,
  Settings,
  Shield,
  Activity,
} from 'lucide-react';

const navItems = [
  { path: '/', label: 'Live Monitor', icon: Monitor },
  { path: '/analytics', label: 'Analytics', icon: BarChart3 },
  { path: '/violations', label: 'Violations', icon: AlertTriangle },
  { path: '/settings', label: 'Settings', icon: Settings },
];

export default function Sidebar({ systemStatus }) {
  const isOnline = systemStatus?.camera_active && systemStatus?.model_loaded;

  return (
    <aside className="fixed left-0 top-0 h-screen w-64 flex flex-col"
      style={{
        backgroundColor: 'var(--color-surface-100)',
        borderRight: '1px solid var(--color-surface-300)',
      }}>

      {/* Logo / Brand */}
      <div className="p-6 flex items-center gap-3"
        style={{ borderBottom: '1px solid var(--color-surface-300)' }}>
        <div className="w-10 h-10 rounded-lg flex items-center justify-center"
          style={{
            background: 'linear-gradient(135deg, #00e5ff, #00e676)',
          }}>
          <Shield size={22} color="#0a0e17" strokeWidth={2.5} />
        </div>
        <div>
          <h1 className="text-lg font-bold tracking-wider"
            style={{ color: 'var(--color-accent-cyan)' }}>
            ANZEN
          </h1>
          <p className="text-xs" style={{ color: 'var(--color-text-muted)' }}>
            PPE Compliance
          </p>
        </div>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 py-4 px-3 flex flex-col gap-1">
        {navItems.map(({ path, label, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            className={({ isActive }) =>
              `flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all duration-200 ${isActive ? '' : 'hover:translate-x-0.5'}`
            }
            style={({ isActive }) => ({
              backgroundColor: isActive ? 'var(--color-surface-300)' : 'transparent',
              color: isActive ? 'var(--color-accent-cyan)' : 'var(--color-text-secondary)',
              borderLeft: isActive ? '3px solid var(--color-accent-cyan)' : '3px solid transparent',
            })}
          >
            <Icon size={18} />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      {/* System Status Indicator */}
      <div className="p-4 mx-3 mb-4 rounded-lg"
        style={{
          backgroundColor: 'var(--color-surface-200)',
          border: '1px solid var(--color-surface-300)',
        }}>
        <div className="flex items-center gap-2 mb-3">
          <Activity size={14} style={{ color: 'var(--color-text-muted)' }} />
          <span className="text-xs font-semibold uppercase tracking-wider"
            style={{ color: 'var(--color-text-muted)' }}>
            System Status
          </span>
        </div>

        <div className="flex flex-col gap-2">
          <StatusRow
            label="Camera"
            active={systemStatus?.camera_active}
          />
          <StatusRow
            label="AI Model"
            active={systemStatus?.model_loaded}
          />
          <StatusRow
            label="System"
            active={isOnline}
          />
        </div>
      </div>
    </aside>
  );
}

function StatusRow({ label, active }) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-xs" style={{ color: 'var(--color-text-secondary)' }}>
        {label}
      </span>
      <div className="flex items-center gap-1.5">
        <div className="w-2 h-2 rounded-full"
          style={{
            backgroundColor: active ? 'var(--color-accent-green)' : 'var(--color-accent-red)',
            boxShadow: active
              ? '0 0 6px rgba(0, 230, 118, 0.5)'
              : '0 0 6px rgba(255, 23, 68, 0.5)',
          }}
        />
        <span className="text-xs font-mono"
          style={{
            color: active ? 'var(--color-accent-green)' : 'var(--color-accent-red)',
          }}>
          {active ? 'Online' : 'Offline'}
        </span>
      </div>
    </div>
  );
}
