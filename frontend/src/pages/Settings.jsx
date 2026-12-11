/**
 * ANZEN Settings Page
 * ===================
 * Clean configuration form for detection and compliance rules.
 */

import { useState, useEffect } from 'react';
import { getConfig, updateConfig } from '../api/client';

const DEFAULT_CONFIG = {
  confidence_threshold: 0.5,
  temporal_window: 5,
  temporal_threshold: 0.6,
  required_ppe: ['helmet', 'vest', 'mask'],
};

export default function SettingsPage() {
  const [config, setConfig] = useState(DEFAULT_CONFIG);
  const [saved, setSaved] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchConfig = async () => {
      try {
        const data = await getConfig();
        setConfig(data);
      } catch {
        // Use defaults
      } finally {
        setLoading(false);
      }
    };
    fetchConfig();
  }, []);

  const handleSave = async () => {
    try {
      const result = await updateConfig(config);
      setConfig(result);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch (err) {
      console.error('Failed to save settings:', err);
    }
  };

  const handleReset = () => {
    setConfig(DEFAULT_CONFIG);
  };

  const togglePPE = (item) => {
    setConfig((prev) => ({
      ...prev,
      required_ppe: prev.required_ppe.includes(item)
        ? prev.required_ppe.filter((p) => p !== item)
        : [...prev.required_ppe, item],
    }));
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64 text-sm text-slate-500">
        Loading settings...
      </div>
    );
  }

  return (
    <div className="max-w-2xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Settings</h1>
          <p className="text-sm text-slate-500">Detection and compliance parameters</p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handleReset}
            className="px-3 py-1.5 rounded-md border border-slate-200 bg-white text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
          >
            Reset
          </button>
          <button
            onClick={handleSave}
            className={`px-4 py-1.5 rounded-md text-xs font-medium text-white cursor-pointer transition-colors ${
              saved ? 'bg-emerald-600' : 'bg-slate-900 hover:bg-slate-800'
            }`}
          >
            {saved ? 'Saved' : 'Save Changes'}
          </button>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-lg divide-y divide-slate-200">
        {/* Confidence Threshold */}
        <div className="p-5 space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-medium text-slate-900">Confidence Threshold</h2>
              <p className="text-xs text-slate-500">
                Minimum detection confidence required for PPE items.
              </p>
            </div>
            <span className="text-sm font-semibold text-slate-900 tabular-nums">
              {(config.confidence_threshold * 100).toFixed(0)}%
            </span>
          </div>
          <input
            id="confidence-threshold-slider"
            type="range"
            min="0.05"
            max="1.0"
            step="0.05"
            value={config.confidence_threshold}
            onChange={(e) =>
              setConfig((prev) => ({
                ...prev,
                confidence_threshold: parseFloat(e.target.value),
              }))
            }
            className="w-full accent-slate-900 cursor-pointer"
          />
        </div>

        {/* Required PPE */}
        <div className="p-5 space-y-3">
          <div>
            <h2 className="text-sm font-medium text-slate-900">Required PPE</h2>
            <p className="text-xs text-slate-500">
              Select which items are mandatory for a worker to pass inspection.
            </p>
          </div>
          <div className="grid grid-cols-3 gap-2.5">
            {['helmet', 'vest', 'mask'].map((item) => {
              const isActive = config.required_ppe.includes(item);
              return (
                <button
                  key={item}
                  id={`toggle-ppe-${item}`}
                  onClick={() => togglePPE(item)}
                  className={`py-2 px-3 rounded-md border text-xs font-medium capitalize cursor-pointer transition-colors ${
                    isActive
                      ? 'bg-slate-900 border-slate-900 text-white'
                      : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  {item}
                </button>
              );
            })}
          </div>
        </div>

        {/* Temporal Validation */}
        <div className="p-5 space-y-3">
          <div>
            <h2 className="text-sm font-medium text-slate-900">Temporal Validation</h2>
            <p className="text-xs text-slate-500">
              Rolling frame window and pass ratio used before finalizing a decision.
            </p>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">
                Window Size (frames)
              </label>
              <input
                id="temporal-window-input"
                type="number"
                min="1"
                max="30"
                value={config.temporal_window}
                onChange={(e) =>
                  setConfig((prev) => ({
                    ...prev,
                    temporal_window: parseInt(e.target.value, 10) || 5,
                  }))
                }
                className="w-full px-3 py-1.5 rounded-md border border-slate-200 text-sm text-slate-900 focus:outline-none focus:border-slate-400"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">
                Detection Threshold (0–1)
              </label>
              <input
                id="temporal-threshold-input"
                type="number"
                min="0"
                max="1"
                step="0.1"
                value={config.temporal_threshold}
                onChange={(e) =>
                  setConfig((prev) => ({
                    ...prev,
                    temporal_threshold: parseFloat(e.target.value) || 0.6,
                  }))
                }
                className="w-full px-3 py-1.5 rounded-md border border-slate-200 text-sm text-slate-900 focus:outline-none focus:border-slate-400"
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
