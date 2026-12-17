import { useState } from 'react'
import { AlertTriangle, Check, Copy, ShieldAlert, Terminal, X } from 'lucide-react'

export default function CommandApprovalModal({ commandObj, onApprove, onReject, onClose }) {
  const [rejectReason, setRejectReason] = useState('')
  const [copied, setCopied] = useState(false)
  const [submitting, setSubmitting] = useState(false)

  if (!commandObj) return null

  const copyCommand = async () => {
    await navigator.clipboard.writeText(commandObj.command || '')
    setCopied(true)
    setTimeout(() => setCopied(false), 1800)
  }

  const handleApprove = async () => {
    setSubmitting(true)
    try {
      await onApprove(commandObj)
    } finally {
      setSubmitting(false)
    }
  }

  const handleReject = async () => {
    setSubmitting(true)
    try {
      await onReject(commandObj, rejectReason || 'User declined system modification.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="max-w-xl w-full rounded-2xl bg-[#0e172a] border border-slate-700 shadow-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <Terminal className="w-5 h-5 text-cyan-400" />
            <h2 className="text-base font-semibold text-white">Command Approval Dialog</h2>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-white">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 space-y-4">
          {commandObj.is_destructive_blocked && (
            <div className="rounded-xl bg-rose-500/10 border border-rose-500/30 p-3.5 flex items-start gap-3 text-rose-300 text-sm">
              <ShieldAlert className="w-5 h-5 shrink-0 mt-0.5" />
              <div>
                <div className="font-semibold">Destructive Command Blocked</div>
                <div className="text-xs text-rose-200/80 mt-0.5">{commandObj.safety_reason}</div>
              </div>
            </div>
          )}

          <div>
            <div className="flex items-center justify-between mb-1.5">
              <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
                Proposed Command ({commandObj.environment})
              </span>
              <button
                onClick={copyCommand}
                className="inline-flex items-center gap-1 text-xs text-cyan-400 hover:text-cyan-300"
              >
                {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
                {copied ? 'Copied' : 'Copy'}
              </button>
            </div>
            <pre className="rounded-xl bg-slate-950 border border-slate-800 p-3.5 text-sm font-mono text-cyan-300 overflow-x-auto">
              {commandObj.command}
            </pre>
          </div>

          <div className="grid gap-3 text-sm">
            <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-3.5">
              <div className="text-xs font-semibold text-slate-400 uppercase">What it does</div>
              <p className="mt-1 text-slate-200">{commandObj.what_it_does}</p>
            </div>
            <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-3.5">
              <div className="text-xs font-semibold text-slate-400 uppercase">Why recommended</div>
              <p className="mt-1 text-slate-200">{commandObj.why_recommended}</p>
            </div>
            <div className="rounded-xl bg-amber-500/5 border border-amber-500/20 p-3.5 flex items-start gap-2.5">
              <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
              <div>
                <div className="text-xs font-semibold text-amber-300 uppercase">Possible Risks</div>
                <p className="mt-1 text-amber-100/80">{commandObj.possible_risks}</p>
              </div>
            </div>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Optional rejection reason (if declining)</label>
            <input
              type="text"
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
              placeholder="e.g., Prefer not to modify packages right now"
              className="w-full rounded-xl bg-slate-950 border border-slate-800 px-3.5 py-2 text-sm text-slate-100 focus:outline-none focus:border-cyan-500"
            />
          </div>
        </div>

        <div className="px-6 py-4 border-t border-slate-800 bg-slate-900/50 flex items-center justify-end gap-3">
          <button
            disabled={submitting}
            onClick={handleReject}
            className="px-4 py-2 rounded-xl border border-rose-500/30 bg-rose-500/10 text-rose-300 hover:bg-rose-500/20 text-sm font-medium disabled:opacity-50"
          >
            Reject Command
          </button>
          <button
            disabled={submitting || commandObj.is_destructive_blocked}
            onClick={handleApprove}
            className="px-4 py-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 text-slate-950 font-semibold text-sm hover:opacity-95 disabled:opacity-40"
          >
            {commandObj.is_read_only ? 'Approve & Run Safe Check' : 'Approve for Manual Execution'}
          </button>
        </div>
      </div>
    </div>
  )
}
