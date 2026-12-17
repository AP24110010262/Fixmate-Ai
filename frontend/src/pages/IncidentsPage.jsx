import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Search } from 'lucide-react'
import Layout from '../components/Layout'
import { incidentsAPI } from '../services/api'

export default function IncidentsPage() {
  const [incidents, setIncidents] = useState([])
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    incidentsAPI
      .list()
      .then((res) => setIncidents(res.data.incidents || []))
      .finally(() => setLoading(false))
  }, [])

  const filtered = incidents.filter(
    (i) =>
      i.title.toLowerCase().includes(query.toLowerCase()) ||
      i.category.toLowerCase().includes(query.toLowerCase()) ||
      i.status.toLowerCase().includes(query.toLowerCase())
  )

  return (
    <Layout title="Troubleshooting History" subtitle="All recorded incidents for your account in SQLite">
      <div className="space-y-5">
        <div className="relative max-w-md">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter by title, category, or status..."
            className="w-full rounded-xl bg-[#0d1527] border border-slate-800 pl-10 pr-4 py-2.5 text-sm text-slate-100 focus:outline-none focus:border-cyan-500"
          />
        </div>

        {loading ? (
          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-8 text-center text-slate-400">
            Loading incidents...
          </div>
        ) : filtered.length === 0 ? (
          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-8 text-center text-slate-400">
            No matching incidents found.
          </div>
        ) : (
          <div className="grid gap-3">
            {filtered.map((inc) => (
              <Link
                key={inc.id}
                to={`/incidents/${inc.id}`}
                className="rounded-2xl bg-[#0d1527] border border-slate-800 hover:border-cyan-500/40 p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-colors"
              >
                <div className="min-w-0">
                  <div className="font-semibold text-white">
                    #{inc.id} — {inc.title}
                  </div>
                  <p className="text-xs text-slate-400 mt-1 line-clamp-2">{inc.description}</p>
                  <div className="mt-2 flex flex-wrap items-center gap-3 text-xs text-slate-500">
                    <span>Category: {inc.category}</span>
                    <span>•</span>
                    <span>{new Date(inc.created_at).toLocaleString()}</span>
                  </div>
                </div>
                <span
                  className={`px-3 py-1 rounded-full text-xs font-medium self-start sm:self-center shrink-0 ${
                    inc.status === 'resolved'
                      ? 'bg-emerald-500/15 text-emerald-300'
                      : 'bg-amber-500/15 text-amber-300'
                  }`}
                >
                  {inc.status}
                </span>
              </Link>
            ))}
          </div>
        )}
      </div>
    </Layout>
  )
}
