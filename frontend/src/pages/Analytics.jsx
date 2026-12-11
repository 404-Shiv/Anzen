/**
 * ANZEN Analytics Page
 * ====================
 * Clean summary metrics and compliance charts.
 */

import { useState, useEffect } from 'react';
import {
  BarChart, Bar, PieChart, Pie, Cell, LineChart, Line,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend,
} from 'recharts';
import { Users } from 'lucide-react';
import { getAnalytics } from '../api/client';

const COLORS = {
  compliant: '#16a34a',
  nonCompliant: '#dc2626',
  helmet: '#2563eb',
  vest: '#d97706',
  mask: '#475569',
};

const TOOLTIP_STYLE = {
  backgroundColor: '#ffffff',
  border: '1px solid #e2e8f0',
  borderRadius: '6px',
  color: '#0f172a',
  fontSize: '12px',
};

export default function Analytics() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    const fetchData = async () => {
      try {
        const analytics = await getAnalytics();
        if (active) setData(analytics);
      } catch {
        // Backend may not be running
      } finally {
        if (active) setLoading(false);
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 10000);
    return () => { active = false; clearInterval(interval); };
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64 text-sm text-slate-500">
        Loading analytics...
      </div>
    );
  }

  const isEmpty = !data || data.total_inspections === 0;

  const violationBreakdown = data ? [
    { name: 'Helmet', count: data.helmet_violations, fill: COLORS.helmet },
    { name: 'Vest', count: data.vest_violations, fill: COLORS.vest },
    { name: 'Mask', count: data.mask_violations, fill: COLORS.mask },
  ] : [];

  const compliancePie = data ? [
    { name: 'Compliant', value: data.compliant, fill: COLORS.compliant },
    { name: 'Non-Compliant', value: data.non_compliant, fill: COLORS.nonCompliant },
  ] : [];

  const trendData = data?.recent_trend?.map((item) => ({
    name: `#${item.id}`,
    compliant: item.status === 'COMPLIANT' ? 1 : 0,
    nonCompliant: item.status === 'NON_COMPLIANT' ? 1 : 0,
  })) || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Analytics</h1>
        <p className="text-sm text-slate-500">Inspection statistics and compliance score</p>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total Inspections" value={data?.total_inspections ?? 0} />
        <StatCard label="Compliant" value={data?.compliant ?? 0} tone="emerald" />
        <StatCard label="Non-Compliant" value={data?.non_compliant ?? 0} tone="red" />
        <StatCard
          label="Compliance Score"
          value={`${data?.compliance_rate?.toFixed(1) ?? '0.0'}%`}
        />
      </div>

      {isEmpty ? (
        <div className="bg-white border border-slate-200 rounded-lg p-12 text-center">
          <Users size={32} className="mx-auto mb-3 text-slate-400" />
          <h3 className="text-sm font-semibold text-slate-800 mb-1">No Inspection Data Yet</h3>
          <p className="text-xs text-slate-500">
            Completed inspections from the Live Monitor will appear here.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <ChartCard title="Violations by PPE Type" subtitle="Missing equipment count">
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={violationBreakdown} barSize={36}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="name" tick={{ fill: '#64748b', fontSize: 12 }} axisLine={false} tickLine={false} />
                <YAxis allowDecimals={false} tick={{ fill: '#64748b', fontSize: 12 }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Bar dataKey="count" name="Violations" radius={[4, 4, 0, 0]}>
                  {violationBreakdown.map((entry, index) => (
                    <Cell key={index} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard title="Compliance Split" subtitle="Compliant vs Non-Compliant">
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie
                  data={compliancePie}
                  cx="50%"
                  cy="50%"
                  innerRadius={62}
                  outerRadius={92}
                  paddingAngle={3}
                  dataKey="value"
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                >
                  {compliancePie.map((entry, index) => (
                    <Cell key={index} fill={entry.fill} />
                  ))}
                </Pie>
                <Tooltip contentStyle={TOOLTIP_STYLE} />
              </PieChart>
            </ResponsiveContainer>
          </ChartCard>

          {trendData.length > 0 && (
            <div className="lg:col-span-2">
              <ChartCard title="Recent Inspection Trend" subtitle="Last 10 inspections">
                <ResponsiveContainer width="100%" height={230}>
                  <LineChart data={trendData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                    <XAxis dataKey="name" tick={{ fill: '#64748b', fontSize: 12 }} axisLine={false} tickLine={false} />
                    <YAxis allowDecimals={false} tick={{ fill: '#64748b', fontSize: 12 }} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={TOOLTIP_STYLE} />
                    <Legend wrapperStyle={{ fontSize: '12px' }} />
                    <Line
                      type="monotone"
                      dataKey="compliant"
                      name="Compliant"
                      stroke={COLORS.compliant}
                      strokeWidth={2}
                      dot={{ r: 3 }}
                    />
                    <Line
                      type="monotone"
                      dataKey="nonCompliant"
                      name="Non-Compliant"
                      stroke={COLORS.nonCompliant}
                      strokeWidth={2}
                      dot={{ r: 3 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </ChartCard>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function StatCard({ label, value, tone = 'slate' }) {
  const valueColor =
    tone === 'emerald'
      ? 'text-emerald-700'
      : tone === 'red'
        ? 'text-red-700'
        : 'text-slate-900';

  return (
    <div className="bg-white border border-slate-200 rounded-lg p-4">
      <div className="text-xs font-medium text-slate-500 mb-1">{label}</div>
      <div className={`text-2xl font-semibold tabular-nums ${valueColor}`}>{value}</div>
    </div>
  );
}

function ChartCard({ title, subtitle, children }) {
  return (
    <div className="bg-white border border-slate-200 rounded-lg p-5">
      <div className="mb-4">
        <h2 className="text-sm font-semibold text-slate-900">{title}</h2>
        <p className="text-xs text-slate-500">{subtitle}</p>
      </div>
      {children}
    </div>
  );
}
