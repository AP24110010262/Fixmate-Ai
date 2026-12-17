import { useEffect, useState } from 'react'
import { Activity, Cpu, HardDrive, Play, Thermometer } from 'lucide-react'
import Layout from '../components/Layout'
import { diagnosticsAPI } from '../services/api'

export default function DiagnosticsPage() {
  const [sysInfo, setSysInfo] = useState(null)
  const [results, setResults] = useState([])
  const [runningId, setRunningId] = useState(null)
  const [loading, setLoading] = useState(true)

  const loadInfo = () => {
    setLoading(true)
    diagnosticsAPI
      .systemInfo()
      .then((res) => setSysInfo(res.data))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadInfo()
  }, [])

  const runAction = async (actionId, environment) => {
    setRunningId(actionId)
    try {
      const res = await diagnosticsAPI.run({ action_id: actionId, environment })
      setResults((prev) => [{ ...res.data, ran_at: new Date().toLocaleTimeString() }, ...prev])
    } catch (err) {
      setResults((prev) => [
        {
          action_id: actionId,
          success: false,
          summary: err.response?.data?.detail || 'Diagnostic failed.',
          ran_at: new Date().toLocaleTimeString(),
        },
        ...prev,
      ])
    } finally {
      setRunningId(null)
    }
  }

  const hw = sysInfo?.hardware
  const actions = sysInfo?.allowlisted_actions || []

  return (
    <Layout
      title="Diagnostic Results & Safe Telemetry"
      subtitle="Read-only Windows 11, Ubuntu/WSL, and hardware diagnostics via allowlisted execution"
    >
      <div className="space-y-6">
        {loading ? (
          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-8 text-center text-slate-400">
            Collecting real system telemetry...
          </div>
        ) : (
          hw && (
            <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-5">
                <div className="flex items-center justify-between text-xs text-slate-400">
                  <span>CPU Load</span>
                  <Cpu className="w-4 h-4 text-cyan-400" />
                </div>
                <div className="mt-2 text-2xl font-bold text-white">{hw.cpu?.usage_percent}%</div>
                <div className="text-xs text-slate-500 mt-1">
                  {hw.cpu?.physical_cores} physical / {hw.cpu?.logical_cores} logical cores
                </div>
              </div>

              <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-5">
                <div className="flex items-center justify-between text-xs text-slate-400">
                  <span>RAM Usage</span>
                  <Activity className="w-4 h-4 text-blue-400" />
                </div>
                <div className="mt-2 text-2xl font-bold text-white">{hw.memory?.percent_used}%</div>
                <div className="text-xs text-slate-500 mt-1">
                  {hw.memory?.used_gb} / {hw.memory?.total_gb} GB
                </div>
              </div>

              <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-5">
                <div className="flex items-center justify-between text-xs text-slate-400">
                  <span>Primary Disk</span>
                  <HardDrive className="w-4 h-4 text-emerald-400" />
                </div>
                <div className="mt-2 text-2xl font-bold text-white">
                  {hw.disks?.[0] ? `${hw.disks[0].percent_used}%` : 'N/A'}
                </div>
                <div className="text-xs text-slate-500 mt-1">
                  {hw.disks?.[0] ? `${hw.disks[0].free_gb} GB free (${hw.disks[0].mountpoint})` : 'No disks'}
                </div>
              </div>

              <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-5">
                <div className="flex items-center justify-between text-xs text-slate-400">
                  <span>Thermal & Battery</span>
                  <Thermometer className="w-4 h-4 text-amber-400" />
                </div>
                <div className="mt-2 text-sm font-medium text-slate-200">
                  {typeof hw.battery === 'object' ? `Battery: ${hw.battery.percent}%` : 'Battery: unavailable'}
                </div>
                <div className="text-xs text-slate-500 mt-1 truncate">
                  Temp: {typeof hw.temperatures === 'string' ? hw.temperatures : 'Exposed'}
                </div>
              </div>
            </div>
          )
        )}

        <div className="grid lg:grid-cols-2 gap-6">
          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-6 space-y-3">
            <h2 className="text-base font-semibold text-white">Allowlisted Read-Only Diagnostics</h2>
            <p className="text-xs text-slate-400">
              Only strictly read-only commands below are permitted to run automatically. Destructive or arbitrary commands
              are blocked.
            </p>
            <div className="space-y-2.5 pt-2">
              {actions.map((act) => (
                <div
                  key={act.action_id}
                  className="rounded-xl bg-slate-950/70 border border-slate-800 p-3.5 flex items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs text-cyan-300">{act.action_id}</span>
                      <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                        {act.environment}
                      </span>
                    </div>
                    <div className="text-xs text-slate-400 mt-1">{act.description}</div>
                  </div>
                  <button
                    disabled={runningId === act.action_id}
                    onClick={() => runAction(act.action_id, act.environment)}
                    className="px-3 py-1.5 rounded-lg bg-cyan-500/15 border border-cyan-500/30 text-cyan-300 hover:bg-cyan-500/25 text-xs font-semibold inline-flex items-center gap-1 shrink-0"
                  >
                    <Play className="w-3 h-3" /> {runningId === act.action_id ? 'Running...' : 'Run'}
                  </button>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-6 space-y-3">
            <h2 className="text-base font-semibold text-white">Live Execution Results</h2>
            {results.length === 0 ? (
              <div className="rounded-xl bg-slate-950/60 border border-slate-800 p-8 text-center text-sm text-slate-400">
                Run any allowlisted diagnostic check on the left to inspect sanitized output.
              </div>
            ) : (
              <div className="space-y-3 max-h-[520px] overflow-y-auto">
                {results.map((r, i) => (
                  <div key={i} className="rounded-xl bg-slate-950 border border-slate-800 p-4 text-xs">
                    <div className="flex items-center justify-between mb-2">
                      <span className="font-mono text-cyan-300">{r.action_id}</span>
                      <span className={r.success ? 'text-emerald-400' : 'text-rose-400'}>
                        {r.success ? 'SUCCESS' : 'FAILED'} • {r.ran_at}
                      </span>
                    </div>
                    <pre className="whitespace-pre-wrap text-slate-300 font-mono overflow-x-auto">{r.summary}</pre>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </Layout>
  )
}
