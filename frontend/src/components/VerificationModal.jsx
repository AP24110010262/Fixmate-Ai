import { useState } from 'react'
import { CheckCircle2, X } from 'lucide-react'

export default function VerificationModal({ incidentId, defaultSolution, onSubmit, onClose }) {
  const [solutionSummary, setSolutionSummary] = useState(defaultSolution || '')
  const [worked, setWorked] = useState(true)
  const [appOpensNow, setAppOpensNow] = useState(true)
  const [errorStillAppearing, setErrorStillAppearing] = useState(false)
  const [systemNormal, setSystemNormal] = useState(true)
  const [verificationLevel, setVerificationLevel] = useState('user_confirmed_success')
  const [evidence, setEvidence] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      await onSubmit({
        incident_id: incidentId,
        solution_summary: solutionSummary,
        worked,
        app_opens_now: appOpensNow,
        original_error_still_appearing: errorStillAppearing,
        system_behaving_normally: systemNormal,
        verification_level: worked ? verificationLevel : 'failed',
        verification_evidence: evidence,
      })
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="max-w-lg w-full rounded-2xl bg-[#0e172a] border border-slate-700 shadow-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <CheckCircle2 className="w-5 h-5 text-emerald-400" />
            <h2 className="text-base font-semibold text-white">Verify Solution Outcome</h2>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-white">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4 text-sm">
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Attempted Solution</label>
            <input
              required
              value={solutionSummary}
              onChange={(e) => setSolutionSummary(e.target.value)}
              placeholder="Describe the fix you applied"
              className="w-full rounded-xl bg-slate-950 border border-slate-800 px-3.5 py-2 text-slate-100 focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <button
              type="button"
              onClick={() => setWorked(true)}
              className={`py-2.5 rounded-xl border font-medium ${
                worked
                  ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300'
                  : 'bg-slate-900 border-slate-800 text-slate-400'
              }`}
            >
              Yes, it worked
            </button>
            <button
              type="button"
              onClick={() => setWorked(false)}
              className={`py-2.5 rounded-xl border font-medium ${
                !worked
                  ? 'bg-rose-500/15 border-rose-500/40 text-rose-300'
                  : 'bg-slate-900 border-slate-800 text-slate-400'
              }`}
            >
              No, it failed
            </button>
          </div>

          <div className="space-y-2 rounded-xl bg-slate-900/70 border border-slate-800 p-3.5">
            <label className="flex items-center justify-between cursor-pointer">
              <span className="text-slate-300">Is the application opening / running now?</span>
              <input type="checkbox" checked={appOpensNow} onChange={(e) => setAppOpensNow(e.target.checked)} />
            </label>
            <label className="flex items-center justify-between cursor-pointer">
              <span className="text-slate-300">Is the original error still appearing?</span>
              <input
                type="checkbox"
                checked={errorStillAppearing}
                onChange={(e) => setErrorStillAppearing(e.target.checked)}
              />
            </label>
            <label className="flex items-center justify-between cursor-pointer">
              <span className="text-slate-300">Is the system behaving normally?</span>
              <input type="checkbox" checked={systemNormal} onChange={(e) => setSystemNormal(e.target.checked)} />
            </label>
          </div>

          {worked && (
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1">Verification Classification</label>
              <select
                value={verificationLevel}
                onChange={(e) => setVerificationLevel(e.target.value)}
                className="w-full rounded-xl bg-slate-950 border border-slate-800 px-3.5 py-2 text-slate-100"
              >
                <option value="user_confirmed_success">User-confirmed successful (marks incident resolved)</option>
                <option value="independently_verified">Independently verified with terminal output</option>
                <option value="unverified_success">Successful but not yet independently verified</option>
              </select>
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Verification Evidence / Notes</label>
            <textarea
              rows={2}
              value={evidence}
              onChange={(e) => setEvidence(e.target.value)}
              placeholder="Paste final terminal confirmation or behavior observed..."
              className="w-full rounded-xl bg-slate-950 border border-slate-800 px-3.5 py-2 text-slate-100 focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <button type="button" onClick={onClose} className="px-4 py-2 rounded-xl border border-slate-700 text-slate-300">
              Cancel
            </button>
            <button
              disabled={submitting}
              type="submit"
              className="px-5 py-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 text-slate-950 font-semibold disabled:opacity-50"
            >
              {submitting ? 'Saving to Hindsight...' : 'Save & Update Hindsight'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
