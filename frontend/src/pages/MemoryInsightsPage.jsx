import { useEffect, useState } from 'react'
import { Brain, Database, RefreshCw, Search, Sparkles } from 'lucide-react'
import Layout from '../components/Layout'
import { incidentsAPI, memoryAPI } from '../services/api'

export default function MemoryInsightsPage() {
  const [summary, setSummary] = useState(null)
  const [sqliteStats, setSqliteStats] = useState(null)
  const [recallQuery, setRecallQuery] = useState('')
  const [recallRes, setRecallRes] = useState(null)
  const [reflectQuery, setReflectQuery] = useState('What recurring errors or failed vs successful fixes stand out?')
  const [reflectRes, setReflectRes] = useState(null)
  const [retainText, setRetainText] = useState('')
  const [retainRes, setRetainRes] = useState(null)
  const [seeding, setSeeding] = useState(false)
  const [seedMessage, setSeedMessage] = useState('')
  const [loading, setLoading] = useState(true)

  const loadAll = () => {
    setLoading(true)
    Promise.allSettled([memoryAPI.summary(), incidentsAPI.list()])
      .then(([mem, inc]) => {
        if (mem.status === 'fulfilled') setSummary(mem.value.data)
        if (inc.status === 'fulfilled') setSqliteStats(inc.value.data.stats)
      })
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadAll()
  }, [])

  const runRecall = async (e) => {
    e.preventDefault()
    if (!recallQuery.trim()) return
    const res = await memoryAPI.recall({ query: recallQuery })
    setRecallRes(res.data)
  }

  const runReflect = async (e) => {
    e.preventDefault()
    if (!reflectQuery.trim()) return
    const res = await memoryAPI.reflect({ query: reflectQuery })
    setReflectRes(res.data)
  }

  const runRetain = async (e) => {
    e.preventDefault()
    if (!retainText.trim()) return
    const res = await memoryAPI.retain({ content: retainText, context: 'manual_memory_insights_retain' })
    setRetainRes(res.data)
    setRetainText('')
    loadAll()
  }

  const runSeedStarter = async () => {
    setSeeding(true)
    setSeedMessage('')
    try {
      const res = await memoryAPI.seedStarter()
      const okCount = (res.data.hindsight_retained || []).filter((x) => x.retain?.status === 'ok').length
      setSeedMessage(`Initialized ${res.data.incidents_created} starter incident(s) and retained ${okCount}/4 experiences in Hindsight.`)
      loadAll()
    } catch (err) {
      setSeedMessage(err.response?.data?.detail || 'Failed to seed starter experiences.')
    } finally {
      setSeeding(false)
    }
  }

  const health = summary?.hindsight_health
  const items = summary?.memories?.data?.items || []
  const autoReflection = summary?.reflection

  return (
    <Layout
      title="Hindsight Memory Insights"
      subtitle="Genuine Retain, Recall, and Reflect activity from your isolated Hindsight memory bank"
    >
      <div className="space-y-6">
        {/* Clear Separation Banner: Hindsight vs SQLite */}
        <div className="grid md:grid-cols-2 gap-4">
          <div className="rounded-2xl bg-[#0d182d] border border-cyan-500/30 p-5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-cyan-300 font-semibold text-sm">
                <Brain className="w-4 h-4" /> Hindsight Persistent AI Memory
              </div>
              <button onClick={loadAll} className="text-xs text-cyan-400 hover:text-cyan-300 inline-flex items-center gap-1">
                <RefreshCw className="w-3.5 h-3.5" /> Refresh
              </button>
            </div>
            <div className="mt-2 text-xs text-slate-300">
              Bank ID: <span className="font-mono text-cyan-300">{summary?.bank_id || '—'}</span>
            </div>
            <div className="mt-1 text-xs text-slate-400">
              Connection: <span className="font-medium text-white">{health?.status || 'checking...'}</span>{' '}
              {health?.detail && `(${health.detail})`}
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <button
                disabled={seeding}
                onClick={runSeedStarter}
                className="px-3 py-1.5 rounded-lg bg-gradient-to-r from-cyan-400 to-blue-600 text-slate-950 text-xs font-semibold disabled:opacity-50"
              >
                {seeding ? 'Retaining Starter Errors...' : 'Initialize Starter Errors (Antigravity, WSL, npm, Thermal)'}
              </button>
            </div>
            {seedMessage && <div className="mt-2 text-xs text-emerald-300">{seedMessage}</div>}
          </div>

          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-5">
            <div className="flex items-center gap-2 text-slate-300 font-semibold text-sm">
              <Database className="w-4 h-4 text-blue-400" /> SQLite Application Records (Separate)
            </div>
            <div className="mt-2 text-xs text-slate-400">
              SQLite stores operational tables only (Users, Devices, Incidents). It never simulates Hindsight AI memory.
            </div>
            <div className="mt-2 text-xs text-slate-200 font-mono">
              Total: {sqliteStats?.total_incidents ?? 0} | Resolved: {sqliteStats?.resolved_incidents ?? 0} | Pending:{' '}
              {sqliteStats?.pending_incidents ?? 0}
            </div>
          </div>
        </div>

        {/* Interactive RECALL + REFLECT */}
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-6 space-y-4">
            <h2 className="text-base font-semibold text-white flex items-center gap-2">
              <Search className="w-4 h-4 text-cyan-400" /> Live Hindsight RECALL
            </h2>
            <form onSubmit={runRecall} className="flex gap-2">
              <input
                value={recallQuery}
                onChange={(e) => setRecallQuery(e.target.value)}
                placeholder="Search past errors, failed fixes, or working solutions..."
                className="flex-1 rounded-xl bg-slate-950 border border-slate-800 px-3.5 py-2 text-sm text-slate-100"
              />
              <button className="px-4 py-2 rounded-xl bg-cyan-500/20 border border-cyan-500/35 text-cyan-300 text-xs font-semibold">
                Recall
              </button>
            </form>
            {recallRes && (
              <div className="rounded-xl bg-slate-950 border border-slate-800 p-4 text-xs space-y-2">
                <div className="text-slate-400">
                  Status: <span className="text-cyan-300 font-semibold">{recallRes.status}</span> — {recallRes.detail}
                </div>
                {(recallRes.data?.results || []).map((r, i) => (
                  <div key={i} className="p-2.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-200">
                    <span className="text-[10px] uppercase text-cyan-400 mr-2">[{r.type}]</span>
                    {r.text}
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-6 space-y-4">
            <h2 className="text-base font-semibold text-white flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-blue-400" /> Live Hindsight REFLECT
            </h2>
            <form onSubmit={runReflect} className="flex gap-2">
              <input
                value={reflectQuery}
                onChange={(e) => setReflectQuery(e.target.value)}
                className="flex-1 rounded-xl bg-slate-950 border border-slate-800 px-3.5 py-2 text-sm text-slate-100"
              />
              <button className="px-4 py-2 rounded-xl bg-blue-500/20 border border-blue-500/35 text-blue-300 text-xs font-semibold">
                Reflect
              </button>
            </form>
            <div className="rounded-xl bg-slate-950 border border-slate-800 p-4 text-xs space-y-2">
              {reflectRes ? (
                <>
                  <div className="text-slate-400">
                    Status: <span className="text-blue-300 font-semibold">{reflectRes.status}</span> — {reflectRes.detail}
                  </div>
                  <p className="text-slate-200 whitespace-pre-wrap">{reflectRes.data?.text || 'No reflection output.'}</p>
                </>
              ) : (
                <>
                  <div className="text-slate-400">
                    Latest Summary Reflection ({autoReflection?.status || (loading ? 'loading' : 'unknown')}):
                  </div>
                  <p className="text-slate-200 whitespace-pre-wrap">
                    {autoReflection?.data?.text || autoReflection?.detail || 'No Hindsight reflection available yet.'}
                  </p>
                </>
              )}
            </div>
          </div>
        </div>

        {/* Manual RETAIN + Retained Memory Units */}
        <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-6 space-y-4">
          <h2 className="text-base font-semibold text-white">Manual RETAIN & Stored Hindsight Memory Units</h2>
          <form onSubmit={runRetain} className="flex flex-col sm:flex-row gap-2">
            <input
              value={retainText}
              onChange={(e) => setRetainText(e.target.value)}
              placeholder="Retain a note in Hindsight (e.g., 'On WSL Ubuntu 24.04, Docker requires iptables-legacy')"
              className="flex-1 rounded-xl bg-slate-950 border border-slate-800 px-3.5 py-2 text-sm text-slate-100"
            />
            <button className="px-4 py-2 rounded-xl bg-gradient-to-r from-cyan-400 to-blue-600 text-slate-950 text-xs font-semibold">
              Retain to Hindsight
            </button>
          </form>
          {retainRes && (
            <div className="text-xs text-cyan-300">
              Retain status: {retainRes.status} — {retainRes.detail}
            </div>
          )}

          {items.length === 0 ? (
            <div className="rounded-xl bg-slate-950/60 border border-slate-800 p-6 text-center text-sm text-slate-400">
              {summary?.memories?.status === 'ok'
                ? 'Your Hindsight bank has 0 memory units yet.'
                : summary?.memories?.detail || 'Hindsight service is not connected.'}
            </div>
          ) : (
            <div className="space-y-2.5 max-h-[360px] overflow-y-auto">
              {items.map((item, idx) => (
                <div key={item.id || idx} className="rounded-xl bg-slate-950 border border-slate-800 p-3.5 text-xs">
                  <div className="flex items-center justify-between text-slate-400 mb-1">
                    <span className="uppercase text-cyan-400 font-semibold">{item.fact_type}</span>
                    <span>{item.created_at || ''}</span>
                  </div>
                  <div className="text-slate-200">{item.text}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </Layout>
  )
}
