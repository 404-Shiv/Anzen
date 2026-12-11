/**
 * ANZEN Violations Page
 * =====================
 * Clean table of non-compliant inspection records with filtering.
 */

import { useState, useEffect } from 'react';
import { Check, X, RefreshCw } from 'lucide-react';
import { getViolations } from '../api/client';

const FILTER_OPTIONS = [
  { key: null, label: 'All' },
  { key: 'helmet', label: 'Helmet' },
  { key: 'vest', label: 'Vest' },
  { key: 'mask', label: 'Mask' },
];

export default function Violations() {
  const [violations, setViolations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState(null);

  const fetchData = async () => {
    setLoading(true);
    try {
      const data = await getViolations(100, 0, filter);
      setViolations(data.violations || []);
    } catch {
      setViolations([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [filter]);

  const formatTime = (iso) => {
    try {
      return new Date(iso).toLocaleString();
    } catch {
      return iso;
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Violation History</h1>
          <p className="text-sm text-slate-500">Recorded non-compliant inspections</p>
        </div>

        <div className="flex items-center gap-2">
          <div className="inline-flex rounded-md border border-slate-200 bg-white p-0.5">
            {FILTER_OPTIONS.map(({ key, label }) => (
              <button
                key={label}
                onClick={() => setFilter(key)}
                className={`px-3 py-1 rounded text-xs font-medium cursor-pointer transition-colors ${
                  filter === key
                    ? 'bg-slate-900 text-white'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <button
            onClick={fetchData}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border border-slate-200 bg-white text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
          >
            <RefreshCw size={13} />
            Refresh
          </button>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading violations...</div>
        ) : violations.length === 0 ? (
          <div className="p-12 text-center">
            <h3 className="text-sm font-semibold text-slate-800 mb-1">No Violations Found</h3>
            <p className="text-xs text-slate-500">
              {filter
                ? `No ${filter} violations recorded.`
                : 'No violations have been recorded yet.'}
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-xs font-medium text-slate-500 uppercase tracking-wider">
                  <th className="text-left px-4 py-2.5">ID</th>
                  <th className="text-left px-4 py-2.5">Timestamp</th>
                  <th className="text-center px-4 py-2.5">Helmet</th>
                  <th className="text-center px-4 py-2.5">Vest</th>
                  <th className="text-center px-4 py-2.5">Mask</th>
                  <th className="text-left px-4 py-2.5">Missing PPE</th>
                  <th className="text-right px-4 py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {violations.map((v) => (
                  <tr key={v.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-2.5 text-xs text-slate-500 tabular-nums">#{v.id}</td>
                    <td className="px-4 py-2.5 text-xs text-slate-700">{formatTime(v.timestamp)}</td>
                    <td className="px-4 py-2.5 text-center">
                      <PPEIcon detected={v.helmet_detected} />
                    </td>
                    <td className="px-4 py-2.5 text-center">
                      <PPEIcon detected={v.vest_detected} />
                    </td>
                    <td className="px-4 py-2.5 text-center">
                      <PPEIcon detected={v.mask_detected} />
                    </td>
                    <td className="px-4 py-2.5">
                      <div className="flex flex-wrap gap-1">
                        {v.missing_ppe?.map((ppe) => (
                          <span
                            key={ppe}
                            className="px-2 py-0.5 rounded bg-red-50 text-red-700 text-xs font-medium capitalize"
                          >
                            {ppe}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <span className="px-2 py-0.5 rounded bg-red-50 text-red-700 text-xs font-medium">
                        Denied
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

function PPEIcon({ detected }) {
  return detected ? (
    <Check size={15} className="inline text-emerald-600" />
  ) : (
    <X size={15} className="inline text-red-500" />
  );
}
