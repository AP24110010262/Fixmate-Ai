import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, CheckCircle2, MessageSquare } from 'lucide-react'
import Layout from '../components/Layout'
import VerificationModal from '../components/VerificationModal'
import { incidentsAPI, solutionsAPI } from '../services/api'

export default function IncidentDetailPage() {
  const { id } = useParams()
  const [detail, setDetail] = useState(null)
  const [verifyOpen, setVerifyOpen] = useState(false)
  const [loading, setLoading] = useState(true)

  const loadDetail = () => {
    setLoading(true)
    incidentsAPI
      .get(id)
      .then((res) => setDetail(res.data))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadDetail()
  }, [id])

  const handleVerify = async (payload) => {
    await solutionsAPI.verify(payload)
    setVerifyOpen(false)
    loadDetail()
  }

  if (loading) {
    return (
      <Layout title="Incident Details" subtitle="Loading...">
        <div className="text-slate-400">Loading incident details...</div>
      </Layout>
    )
  }

  if (!detail) {
    return (
      <Layout title="Incident Not Found" subtitle="">
        <div className="text-rose-400">Incident not found or unauthorized.</div>
      </Layout>
    )
  }

  const { incident, attempts, messages } = detail

  return (
    <Layout title={`Incident #${incident.id}: ${incident.title}`} subtitle={`Category: ${incident.category}`}>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Link to="/incidents" className="inline-flex items-center gap-1.5 text-sm text-cyan-400 hover:text-cyan-300">
            <ArrowLeft className="w-4 h-4" /> Back to History
          </Link>
          <div className="flex items-center gap-3">
            <Link
              to={`/chat/${incident.id}`}
              className="px-4 py-2 rounded-xl bg-slate-900 border border-slate-700 text-slate-200 text-xs font-semibold inline-flex items-center gap-1.5"
            >
              <MessageSquare className="w-4 h-4" /> Continue in Chat
            </Link>
            <button
              onClick={() => setVerifyOpen(true)}
              className="px-4 py-2 rounded-xl bg-emerald-500/15 border border-emerald-500/35 text-emerald-300 text-xs font-semibold inline-flex items-center gap-1.5"
            >
              <CheckCircle2 className="w-4 h-4" /> Verify Outcome
            </button>
          </div>
        </div>

        <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-6 space-y-3 text-sm">
          <div className="flex items-center justify-between">
            <span className="font-semibold text-white">Summary</span>
            <span className="px-3 py-1 rounded-full text-xs bg-cyan-500/15 text-cyan-300">{incident.status}</span>
          </div>
          <p className="text-slate-300">{incident.description}</p>
          {incident.error_message && (
            <pre className="rounded-xl bg-slate-950 border border-slate-800 p-3 text-xs font-mono text-rose-300 overflow-x-auto">
              {incident.error_message}
            </pre>
          )}
          {incident.root_cause && (
            <div className="text-xs text-slate-300 pt-2">
              <strong className="text-white">Root Cause:</strong> {incident.root_cause} (confidence{' '}
              {Math.round((incident.root_cause_confidence || 0) * 100)}%)
            </div>
          )}
        </div>

        <div className="grid lg:grid-cols-2 gap-6">
          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-6 space-y-3">
            <h2 className="text-base font-semibold text-white">Diagnostic & Solution Attempts</h2>
            {attempts.length === 0 ? (
              <p className="text-sm text-slate-400">No diagnostic attempts recorded yet.</p>
            ) : (
              attempts.map((a) => (
                <div key={a.id} className="rounded-xl bg-slate-950/70 border border-slate-800 p-3.5 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-cyan-300">{a.diagnostic_action}</span>
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300">{a.attempt_status}</span>
                  </div>
                  <div className="text-slate-400 mt-1">{a.command_description}</div>
                  {a.output_summary && (
                    <pre className="mt-2 whitespace-pre-wrap text-slate-300 font-mono">{a.output_summary}</pre>
                  )}
                </div>
              ))
            )}
          </div>

          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-6 space-y-3">
            <h2 className="text-base font-semibold text-white">Conversation Transcript</h2>
            <div className="space-y-3 max-h-[420px] overflow-y-auto">
              {messages.map((m) => (
                <div key={m.id} className="rounded-xl bg-slate-950/70 border border-slate-800 p-3 text-xs">
                  <div className="font-semibold uppercase text-slate-400 mb-1">{m.sender}</div>
                  <div className="text-slate-200 whitespace-pre-wrap">{m.content}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {verifyOpen && (
        <VerificationModal
          incidentId={incident.id}
          defaultSolution=""
          onSubmit={handleVerify}
          onClose={() => setVerifyOpen(false)}
        />
      )}
    </Layout>
  )
}
