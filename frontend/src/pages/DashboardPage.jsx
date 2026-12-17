import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertCircle, ArrowRight, Brain, CheckCircle2, Clock, Cpu, MessageSquarePlus } from 'lucide-react'
import Layout from '../components/Layout'
import { useAuth } from '../hooks/useAuth'
import { deviceAPI, incidentsAPI, memoryAPI } from '../services/api'

export default function DashboardPage() {
  const { user } = useAuth()
  const [device, setDevice] = useState(null)
  const [incidentData, setIncidentData] = useState(null)
  const [memorySummary, setMemorySummary] = useState(null)
  const [loading, setLoading] = useState(true)
  const [seeding, setSeeding] = useState(false)

  const loadDashboard = () => {
    setLoading(true)
    deviceAPI.getProfile().then((res) => setDevice(res.data)).catch(() => {})
    incidentsAPI
      .list()
      .then((res) => setIncidentData(res.data))
      .catch(() => {})
      .finally(() => setLoading(false))
    memoryAPI.summary().then((res) => setMemorySummary(res.data)).catch(() => {})
  }

  useEffect(() => {
    loadDashboard()
  }, [])

  const handleQuickSeed = async () => {
    setSeeding(true)
    try {
      await memoryAPI.seedStarter()
      loadDashboard()
    } finally {
      setSeeding(false)
    }
  }

  const stats = incidentData?.stats || {
    total_incidents: 0,
    resolved_incidents: 0,
    pending_incidents: 0,
    frequent_categories: [],
  }
  const recentIncidents = (incidentData?.incidents || []).slice(0, 5)
  const memItems = memorySummary?.memories?.data?.items || []
  const memStatus = memorySummary?.hindsight_health?.status || 'unknown'

  return (
    <Layout
      title={`Welcome back, ${user?.username || 'Engineer'}`}
      subtitle="Personalized diagnostics, real incident telemetry, and isolated Hindsight memory"
    >
      <div className="space-y-6">
        {/* Top Action Banner */}
        <div className="rounded-2xl bg-gradient-to-r from-[#0d192f] to-[#0a1324] border border-cyan-500/20 p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="text-xs font-semibold uppercase tracking-wider text-cyan-400">Active Environment</div>
            <div className="mt-1 text-lg font-semibold text-white flex items-center gap-2">
              <Cpu className="w-5 h-5 text-cyan-400" />
              {device ? `${device.device_name} — ${device.operating_system} (${device.environment})` : 'Detecting device...'}
            </div>
            {device && <div className="text-xs text-slate-400 mt-1">OS Build: {device.os_version}</div>}
          </div>
          <Link
            to="/chat"
            className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-gradient-to-r from-cyan-400 to-blue-600 text-slate-950 font-semibold text-sm shadow-lg shadow-cyan-500/15 shrink-0"
          >
            <MessageSquarePlus className="w-4 h-4" /> Quick Diagnosis
          </Link>
        </div>

        {/* Stat Cards (100% Real SQLite Records) */}
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-5">
            <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
              <span>Total Incidents</span>
              <AlertCircle className="w-4 h-4 text-cyan-400" />
            </div>
            <div className="mt-3 text-3xl font-bold text-white">{loading ? '—' : stats.total_incidents}</div>
            <div className="mt-1 text-xs text-slate-500">Recorded in SQLite</div>
          </div>

          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-5">
            <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
              <span>Resolved Incidents</span>
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            </div>
            <div className="mt-3 text-3xl font-bold text-emerald-400">{loading ? '—' : stats.resolved_incidents}</div>
            <div className="mt-1 text-xs text-slate-500">Verified working fixes</div>
          </div>

          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-5">
            <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
              <span>Pending Incidents</span>
              <Clock className="w-4 h-4 text-amber-400" />
            </div>
            <div className="mt-3 text-3xl font-bold text-amber-400">{loading ? '—' : stats.pending_incidents}</div>
            <div className="mt-1 text-xs text-slate-500">Open or awaiting verification</div>
          </div>

          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-5">
            <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
              <span>Hindsight Memories</span>
              <Brain className="w-4 h-4 text-blue-400" />
            </div>
            <div className="mt-3 text-3xl font-bold text-white">
              {loading ? '—' : memStatus === 'connected' ? memItems.length : '0'}
            </div>
            <div className="mt-1 text-xs text-slate-500">Status: {memStatus}</div>
          </div>
        </div>

        <div className="grid lg:grid-cols-3 gap-6">
          {/* Recent History */}
          <div className="lg:col-span-2 rounded-2xl bg-[#0d1527] border border-slate-800 p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-base font-semibold text-white">Recent Troubleshooting History</h2>
              <Link to="/incidents" className="text-xs text-cyan-400 hover:text-cyan-300 flex items-center gap-1">
                View all <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
            {recentIncidents.length === 0 ? (
              <div className="rounded-xl bg-slate-950/60 border border-slate-800/80 p-6 text-center text-sm text-slate-400 space-y-3">
                <div>No incidents recorded yet. Start your first diagnosis or initialize starter experiences.</div>
                <button
                  disabled={seeding}
                  onClick={handleQuickSeed}
                  className="px-4 py-2 rounded-xl bg-cyan-500/15 border border-cyan-500/35 text-cyan-300 text-xs font-semibold hover:bg-cyan-500/25 disabled:opacity-50"
                >
                  {seeding ? 'Seeding SQLite & Hindsight...' : 'Initialize Starter Errors into Hindsight'}
                </button>
              </div>
            ) : (
              <div className="space-y-3">
                {recentIncidents.map((inc) => (
                  <Link
                    key={inc.id}
                    to={`/incidents/${inc.id}`}
                    className="block rounded-xl bg-slate-900/70 border border-slate-800 hover:border-cyan-500/40 p-4 transition-colors"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-medium text-white truncate">{inc.title}</span>
                      <span
                        className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${
                          inc.status === 'resolved'
                            ? 'bg-emerald-500/15 text-emerald-300'
                            : 'bg-amber-500/15 text-amber-300'
                        }`}
                      >
                        {inc.status}
                      </span>
                    </div>
                    <div className="mt-1 text-xs text-slate-400 flex items-center gap-3">
                      <span>Category: {inc.category}</span>
                      <span>•</span>
                      <span>{new Date(inc.created_at).toLocaleString()}</span>
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </div>

          {/* Categories & Memory Activity */}
          <div className="space-y-6">
            <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-6">
              <h2 className="text-base font-semibold text-white mb-4">Frequent Problem Categories</h2>
              {stats.frequent_categories.length === 0 ? (
                <p className="text-sm text-slate-400">No categories recorded yet.</p>
              ) : (
                <div className="space-y-2.5">
                  {stats.frequent_categories.map((cat) => (
                    <div key={cat.category} className="flex items-center justify-between text-sm">
                      <span className="text-slate-300">{cat.category}</span>
                      <span className="px-2.5 py-0.5 rounded-lg bg-slate-800 text-cyan-300 font-mono text-xs">
                        {cat.count}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-6">
              <div className="flex items-center justify-between mb-3">
                <h2 className="text-base font-semibold text-white">Hindsight Memory Activity</h2>
                <Link to="/memory" className="text-xs text-cyan-400 hover:text-cyan-300">
                  Inspect
                </Link>
              </div>
              <p className="text-xs text-slate-400 leading-relaxed">
                Bank: <span className="font-mono text-cyan-300">{user?.hindsight_bank_id}</span>
              </p>
              <div className="mt-3 rounded-xl bg-slate-950/70 border border-slate-800 p-3 text-xs text-slate-300">
                {memorySummary?.reflection?.status === 'ok'
                  ? memorySummary.reflection.data?.text || 'Reflection active.'
                  : memorySummary?.hindsight_health?.detail || 'Connect Hindsight server or Cloud key to view live reflections.'}
              </div>
            </div>
          </div>
        </div>
      </div>
    </Layout>
  )
}
