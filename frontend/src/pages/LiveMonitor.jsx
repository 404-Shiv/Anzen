/**
 * ANZEN Live Monitor Page
 * =======================
 * Clean, straightforward PPE monitoring view with:
 * - Live MJPEG camera feed
 * - Clear compliance status bar
 * - Live PPE Score & checklist (Helmet, Safety Vest, Face Mask)
 */

import { useState, useEffect } from 'react';
import {
  HardHat,
  Shirt,
  Shield,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  User,
  Loader2,
  Camera,
} from 'lucide-react';
import { getStatus, getConfig, VIDEO_FEED_URL } from '../api/client';

const STATUS_CONFIG = {
  WAITING: {
    label: 'Waiting for Worker',
    message: 'No person detected in the inspection area.',
    badgeClass: 'bg-slate-100 text-slate-700 border-slate-200',
    icon: User,
  },
  ANALYZING: {
    label: 'Analyzing',
    message: 'Evaluating PPE compliance...',
    badgeClass: 'bg-amber-50 text-amber-800 border-amber-200',
    icon: Loader2,
  },
  COMPLIANT: {
    label: 'Compliant — Entry Allowed',
    message: 'All required PPE items detected.',
    badgeClass: 'bg-emerald-50 text-emerald-800 border-emerald-200',
    icon: CheckCircle2,
  },
  NON_COMPLIANT: {
    label: 'Non-Compliant — Entry Denied',
    message: 'One or more required PPE items are missing.',
    badgeClass: 'bg-red-50 text-red-800 border-red-200',
    icon: XCircle,
  },
  MULTIPLE_PEOPLE: {
    label: 'Multiple People Detected',
    message: 'Please enter the inspection area one person at a time.',
    badgeClass: 'bg-amber-50 text-amber-800 border-amber-200',
    icon: AlertTriangle,
  },
  OFFLINE: {
    label: 'System Offline',
    message: 'Backend server is not responding.',
    badgeClass: 'bg-slate-100 text-slate-600 border-slate-200',
    icon: Camera,
  },
};

export default function LiveMonitor() {
  const [status, setStatus] = useState(null);
  const [requiredPpe, setRequiredPpe] = useState(['helmet', 'vest', 'mask']);
  const [error, setError] = useState(false);

  useEffect(() => {
    let active = true;

    getConfig()
      .then((cfg) => {
        if (active && Array.isArray(cfg?.required_ppe)) {
          setRequiredPpe(cfg.required_ppe);
        }
      })
      .catch(() => {});

    const poll = async () => {
      try {
        const data = await getStatus();
        if (active) {
          setStatus(data);
          setError(false);
        }
      } catch {
        if (active) setError(true);
      }
    };

    poll();
    const interval = setInterval(poll, 500);
    return () => {
      active = false;
      clearInterval(interval);
    };
  }, []);

  const currentStatus = error ? 'OFFLINE' : (status?.status || 'WAITING');
  const config = STATUS_CONFIG[currentStatus] || STATUS_CONFIG.WAITING;
  const StatusIcon = config.icon;

  const ppeItems = [
    { key: 'helmet', name: 'Helmet', icon: HardHat, state: status?.helmet },
    { key: 'vest', name: 'Safety Vest', icon: Shirt, state: status?.vest },
    { key: 'mask', name: 'Face Mask', icon: Shield, state: status?.mask },
  ];

  const activeRequired = ppeItems.filter((item) => requiredPpe.includes(item.key));
  const detectedRequiredCount = activeRequired.filter((item) => item.state?.detected).length;
  const totalRequiredCount = activeRequired.length;
  const ppeScore = totalRequiredCount > 0
    ? Math.round((detectedRequiredCount / totalRequiredCount) * 100)
    : 100;

  return (
    <div className="space-y-5">
      {/* Page Title */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Live Monitor</h1>
          <p className="text-sm text-slate-500">Real-time PPE checkpoint inspection</p>
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-500">
          <span>Persons in frame:</span>
          <span className="font-semibold text-slate-900 tabular-nums">
            {status?.person_count ?? 0}
          </span>
        </div>
      </div>

      {/* Status Bar */}
      <div className={`rounded-lg border px-4 py-3 flex items-center gap-3 ${config.badgeClass}`}>
        <StatusIcon
          size={20}
          className={`shrink-0 ${currentStatus === 'ANALYZING' ? 'animate-spin' : ''}`}
        />
        <div className="min-w-0">
          <div className="text-sm font-semibold">{config.label}</div>
          <div className="text-xs opacity-90">{status?.message || config.message}</div>
        </div>
      </div>

      {/* Main Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Camera Feed */}
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-lg overflow-hidden">
          <div className="px-4 py-2.5 border-b border-slate-200 flex items-center justify-between">
            <span className="text-sm font-medium text-slate-700">Camera Feed</span>
            <span
              className={`inline-flex items-center gap-1.5 text-xs font-medium ${
                status?.camera_active ? 'text-emerald-700' : 'text-red-600'
              }`}
            >
              <span
                className={`w-1.5 h-1.5 rounded-full ${
                  status?.camera_active ? 'bg-emerald-500' : 'bg-red-500'
                }`}
              />
              {status?.camera_active ? 'Live' : 'Offline'}
            </span>
          </div>

          <div className="relative bg-slate-950 aspect-video flex items-center justify-center">
            <img
              id="live-video-feed"
              src={VIDEO_FEED_URL}
              alt="Live camera feed with PPE detection"
              className="w-full h-full object-contain"
              onError={(e) => {
                e.currentTarget.style.display = 'none';
              }}
            />
            {!status?.camera_active && (
              <div className="absolute inset-0 flex flex-col items-center justify-center text-slate-400 p-4 text-center">
                <Camera size={32} className="mb-2 opacity-70" />
                <p className="text-sm">
                  {status?.model_loaded === false
                    ? 'PPE model not loaded — add weights to models/best.pt'
                    : 'Camera feed unavailable'}
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Right Panel: PPE Score + Checklist */}
        <div className="space-y-4">
          {/* PPE Score Card */}
          <div className="bg-white border border-slate-200 rounded-lg p-4">
            <div className="flex items-baseline justify-between mb-2">
              <span className="text-xs font-medium uppercase tracking-wide text-slate-500">
                PPE Score
              </span>
              <span className="text-xs text-slate-500 tabular-nums">
                {detectedRequiredCount} / {totalRequiredCount} required
              </span>
            </div>

            <div className="flex items-baseline gap-2 mb-3">
              <span className="text-3xl font-semibold text-slate-900 tabular-nums">
                {ppeScore}%
              </span>
              <span className="text-xs text-slate-500">
                {ppeScore === 100
                  ? 'Full compliance'
                  : ppeScore === 0
                    ? 'No required PPE detected'
                    : 'Partial compliance'}
              </span>
            </div>

            <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
              <div
                className={`h-full transition-all duration-300 ${
                  ppeScore === 100
                    ? 'bg-emerald-600'
                    : ppeScore > 0
                      ? 'bg-amber-500'
                      : 'bg-slate-300'
                }`}
                style={{ width: `${ppeScore}%` }}
              />
            </div>
          </div>

          {/* PPE Checklist */}
          <div className="bg-white border border-slate-200 rounded-lg divide-y divide-slate-100">
            <div className="px-4 py-2.5">
              <h2 className="text-sm font-medium text-slate-700">PPE Checklist</h2>
            </div>
            {ppeItems.map(({ key, name, icon: Icon, state }) => {
              const isRequired = requiredPpe.includes(key);
              const detected = Boolean(state?.detected);
              const confidence = state?.confidence ?? 0;

              return (
                <div key={key} className="px-4 py-3 flex items-center justify-between gap-3">
                  <div className="flex items-center gap-3 min-w-0">
                    <div
                      className={`w-8 h-8 rounded-md flex items-center justify-center shrink-0 ${
                        detected
                          ? 'bg-emerald-50 text-emerald-700'
                          : isRequired
                            ? 'bg-slate-100 text-slate-500'
                            : 'bg-slate-50 text-slate-400'
                      }`}
                    >
                      <Icon size={16} />
                    </div>
                    <div className="min-w-0">
                      <div className="text-sm font-medium text-slate-900">{name}</div>
                      <div className="text-xs text-slate-500">
                        {isRequired ? 'Required' : 'Optional'}
                        {detected && confidence > 0
                          ? ` · ${(confidence * 100).toFixed(0)}% conf.`
                          : ''}
                      </div>
                    </div>
                  </div>

                  <span
                    className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium shrink-0 ${
                      detected
                        ? 'bg-emerald-50 text-emerald-700'
                        : isRequired
                          ? 'bg-red-50 text-red-700'
                          : 'bg-slate-100 text-slate-500'
                    }`}
                  >
                    {detected ? 'Detected' : 'Missing'}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
