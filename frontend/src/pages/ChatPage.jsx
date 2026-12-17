import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import {
  AlertCircle,
  Brain,
  CheckCircle2,
  FileUp,
  Send,
  ShieldAlert,
  Sparkles,
  Terminal,
} from 'lucide-react'
import CommandApprovalModal from '../components/CommandApprovalModal'
import Layout from '../components/Layout'
import VerificationModal from '../components/VerificationModal'
import { chatAPI, diagnosisAPI, solutionsAPI } from '../services/api'

export default function ChatPage() {
  const { incidentId } = useParams()
  const [activeIncident, setActiveIncident] = useState(null)
  const [messages, setMessages] = useState([])
  const [attempts, setAttempts] = useState([])
  const [structured, setStructured] = useState(null)
  const [proposedCommands, setProposedCommands] = useState([])
  const [hindsightActivity, setHindsightActivity] = useState(null)
  const [aiStatus, setAiStatus] = useState(null)

  const [prompt, setPrompt] = useState('')
  const [errorMsg, setErrorMsg] = useState('')
  const [terminalOutput, setTerminalOutput] = useState('')
  const [environment, setEnvironment] = useState('windows_11')
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [sending, setSending] = useState(false)
  const [toast, setToast] = useState('')

  const [approvalTarget, setApprovalTarget] = useState(null)
  const [verifyOpen, setVerifyOpen] = useState(false)

  useEffect(() => {
    if (!incidentId) return
    diagnosisAPI
      .get(incidentId)
      .then((res) => {
        setActiveIncident(res.data.incident)
        setMessages(res.data.messages || [])
        setAttempts(res.data.attempts || [])
      })
      .catch(() => {})
  }, [incidentId])

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    try {
      const res = await chatAPI.uploadFile(file)
      setTerminalOutput((prev) => (prev ? `${prev}\n\n${res.data.extracted_text}` : res.data.extracted_text))
      setShowAdvanced(true)
      setToast(`Loaded ${res.data.filename} safely.`)
    } catch (err) {
      setToast(err.response?.data?.detail || 'File upload failed.')
    }
  }

  const handleSend = async (e) => {
    e.preventDefault()
    if (!prompt.trim() || sending) return
    setSending(true)
    setToast('')

    try {
      let res
      if (!activeIncident) {
        res = await diagnosisAPI.start({
          problem_description: prompt,
          error_message: errorMsg || null,
          terminal_output: terminalOutput || null,
          environment,
          run_auto_readonly_diagnostics: true,
        })
      } else {
        res = await diagnosisAPI.followUp({
          incident_id: activeIncident.id,
          message: prompt,
          error_message: errorMsg || null,
          terminal_output: terminalOutput || null,
          environment,
        })
      }

      const d = res.data
      setActiveIncident(d.incident)
      setMessages(d.messages || [])
      setAttempts(d.attempts || [])
      setStructured(d.structured_diagnosis)
      setProposedCommands(d.proposed_commands || [])
      setHindsightActivity(d.hindsight_activity)
      setAiStatus({ status: d.ai_status, model: d.ai_model, detail: d.ai_detail })
      setPrompt('')
      setErrorMsg('')
      setTerminalOutput('')
    } catch (err) {
      setToast(err.response?.data?.detail || 'Diagnosis request failed.')
    } finally {
      setSending(false)
    }
  }

  const handleApproveCommand = async (cmdObj) => {
    if (!activeIncident) return
    const res = await solutionsAPI.approve({
      incident_id: activeIncident.id,
      command: cmdObj.command,
      command_description: cmdObj.what_it_does,
      environment: cmdObj.environment === 'wsl_ubuntu' ? 'wsl_ubuntu' : 'windows_11',
      execute_if_allowlisted: Boolean(cmdObj.is_read_only && cmdObj.action_id),
    })
    setAttempts((prev) => [...prev, res.data.attempt])
    setApprovalTarget(null)
    setToast(res.data.execution?.reason || 'Command approved. Please verify outcome after running.')
  }

  const handleRejectCommand = async (cmdObj, reason) => {
    if (!activeIncident) return
    const res = await solutionsAPI.reject({
      incident_id: activeIncident.id,
      command: cmdObj.command,
      reason,
    })
    setAttempts((prev) => [...prev, res.data.attempt])
    setApprovalTarget(null)
    setToast('Proposed command rejected and recorded in Hindsight.')
  }

  const handleVerifySubmit = async (payload) => {
    const res = await solutionsAPI.verify(payload)
    setActiveIncident((prev) => (prev ? { ...prev, status: res.data.incident_status } : prev))
    setAttempts((prev) => [...prev, res.data.attempt])
    setVerifyOpen(false)
    setToast(`Verification saved (${res.data.verification_level}) and retained in Hindsight.`)
  }

  return (
    <Layout
      title={activeIncident ? `Incident #${activeIncident.id}: ${activeIncident.title}` : 'AI Troubleshooting Chat'}
      subtitle="Describe your laptop issue, attach error logs, inspect Hindsight recalls, and approve fixes safely"
    >
      <div className="grid lg:grid-cols-3 gap-6">
        {/* Left/Center Conversation Column */}
        <div className="lg:col-span-2 flex flex-col space-y-4">
          {toast && (
            <div className="rounded-xl bg-cyan-500/10 border border-cyan-500/30 px-4 py-2.5 text-xs text-cyan-200">
              {toast}
            </div>
          )}

          {/* Hindsight Live Activity Strip */}
          {hindsightActivity && (
            <div className="rounded-2xl bg-[#0d182d] border border-cyan-500/25 p-4 text-xs space-y-2">
              <div className="flex items-center gap-2 font-semibold text-cyan-300">
                <Brain className="w-4 h-4" />
                Live Hindsight Memory Activity (Bank: {hindsightActivity.bank_id})
              </div>
              <div className="grid sm:grid-cols-2 gap-2">
                <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-2.5">
                  <span className="font-semibold text-slate-300">RECALL:</span>{' '}
                  <span className={hindsightActivity.recall?.status === 'ok' ? 'text-emerald-400' : 'text-amber-400'}>
                    {hindsightActivity.recall?.detail || hindsightActivity.recall?.status}
                  </span>
                </div>
                <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-2.5">
                  <span className="font-semibold text-slate-300">RETAIN:</span>{' '}
                  <span className={hindsightActivity.retain?.status === 'ok' ? 'text-emerald-400' : 'text-amber-400'}>
                    {hindsightActivity.retain?.detail || hindsightActivity.retain?.status}
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Messages */}
          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-5 min-h-[380px] max-h-[540px] overflow-y-auto space-y-4">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center py-12 text-slate-400">
                <Sparkles className="w-10 h-10 text-cyan-400/80 mb-3" />
                <div className="font-medium text-white">Start a Personalized Diagnosis</div>
                <p className="mt-1 text-xs max-w-md">
                  Describe what went wrong on Windows 11 or Ubuntu/WSL. FixMate AI checks your Hindsight memory bank for
                  matching history before recommending steps.
                </p>
              </div>
            ) : (
              messages.map((m) => (
                <div
                  key={m.id}
                  className={`rounded-2xl p-4 text-sm whitespace-pre-wrap leading-relaxed ${
                    m.sender === 'user'
                      ? 'bg-cyan-500/10 border border-cyan-500/25 text-slate-100 ml-8'
                      : 'bg-slate-900/90 border border-slate-800 text-slate-200 mr-8'
                  }`}
                >
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1">
                    {m.sender === 'user' ? 'You' : 'FixMate AI'}
                  </div>
                  {m.content}
                </div>
              ))
            )}
          </div>

          {/* Proposed Commands Approval Cards */}
          {proposedCommands.length > 0 && (
            <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-5 space-y-3">
              <div className="text-sm font-semibold text-white flex items-center gap-2">
                <Terminal className="w-4 h-4 text-cyan-400" />
                Proposed Troubleshooting Steps (Approval Required)
              </div>
              {proposedCommands.map((cmd, idx) => (
                <div
                  key={idx}
                  className="rounded-xl bg-slate-950/70 border border-slate-800 p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <div className="font-mono text-xs text-cyan-300 truncate">{cmd.command}</div>
                    <div className="text-xs text-slate-400 mt-1">{cmd.what_it_does}</div>
                  </div>
                  <button
                    onClick={() => setApprovalTarget(cmd)}
                    className="px-3.5 py-2 rounded-xl bg-cyan-500/15 border border-cyan-500/30 text-cyan-300 hover:bg-cyan-500/25 text-xs font-semibold shrink-0"
                  >
                    Review & Approve/Reject
                  </button>
                </div>
              ))}
            </div>
          )}

          {/* Input Form */}
          <form onSubmit={handleSend} className="rounded-2xl bg-[#0d1527] border border-slate-800 p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2 text-xs">
                <span className="text-slate-400">Environment:</span>
                <select
                  value={environment}
                  onChange={(e) => setEnvironment(e.target.value)}
                  className="rounded-lg bg-slate-950 border border-slate-800 px-2.5 py-1 text-slate-200"
                >
                  <option value="windows_11">Windows 11</option>
                  <option value="wsl_ubuntu">Ubuntu (WSL)</option>
                </select>
              </div>
              <div className="flex items-center gap-2">
                <label className="cursor-pointer inline-flex items-center gap-1.5 text-xs text-slate-300 hover:text-cyan-300 px-2.5 py-1 rounded-lg bg-slate-900 border border-slate-800">
                  <FileUp className="w-3.5 h-3.5" /> Upload Log/Screenshot
                  <input type="file" className="hidden" onChange={handleFileUpload} />
                </label>
                <button
                  type="button"
                  onClick={() => setShowAdvanced((v) => !v)}
                  className="text-xs text-cyan-400 hover:text-cyan-300"
                >
                  {showAdvanced ? 'Hide Error/Terminal Boxes' : '+ Paste Error / Terminal'}
                </button>
              </div>
            </div>

            {showAdvanced && (
              <div className="grid sm:grid-cols-2 gap-3">
                <textarea
                  rows={3}
                  value={errorMsg}
                  onChange={(e) => setErrorMsg(e.target.value)}
                  placeholder="Paste exact error message..."
                  className="w-full rounded-xl bg-slate-950 border border-slate-800 p-3 text-xs font-mono text-slate-200 focus:outline-none focus:border-cyan-500"
                />
                <textarea
                  rows={3}
                  value={terminalOutput}
                  onChange={(e) => setTerminalOutput(e.target.value)}
                  placeholder="Paste terminal output..."
                  className="w-full rounded-xl bg-slate-950 border border-slate-800 p-3 text-xs font-mono text-slate-200 focus:outline-none focus:border-cyan-500"
                />
              </div>
            )}

            <div className="flex gap-2">
              <input
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Describe your laptop issue or reply to FixMate AI..."
                className="flex-1 rounded-xl bg-slate-950 border border-slate-800 px-4 py-2.5 text-sm text-slate-100 focus:outline-none focus:border-cyan-500"
              />
              <button
                disabled={sending}
                type="submit"
                className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-cyan-400 to-blue-600 text-slate-950 font-semibold text-sm inline-flex items-center gap-1.5 disabled:opacity-50"
              >
                <Send className="w-4 h-4" /> {sending ? 'Analyzing...' : 'Send'}
              </button>
            </div>
          </form>
        </div>

        {/* Right Column: Evidence, Confidence, Verification */}
        <div className="space-y-4">
          {activeIncident && (
            <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-5 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase text-slate-400">Incident Status</span>
                <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-cyan-500/15 text-cyan-300">
                  {activeIncident.status}
                </span>
              </div>
              <div className="text-xs text-slate-400">
                Category: <span className="text-slate-200 font-medium">{activeIncident.category}</span>
              </div>
              {activeIncident.root_cause && (
                <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-3 text-xs">
                  <div className="font-semibold text-slate-300">Possible Root Cause</div>
                  <div className="text-slate-400 mt-1">{activeIncident.root_cause}</div>
                  {activeIncident.root_cause_confidence != null && (
                    <div className="mt-2 text-cyan-400 font-mono">
                      Confidence: {Math.round(activeIncident.root_cause_confidence * 100)}%
                    </div>
                  )}
                </div>
              )}
              <button
                onClick={() => setVerifyOpen(true)}
                className="w-full py-2.5 rounded-xl bg-emerald-500/15 border border-emerald-500/35 text-emerald-300 hover:bg-emerald-500/25 text-xs font-semibold inline-flex items-center justify-center gap-1.5"
              >
                <CheckCircle2 className="w-4 h-4" /> Report Solution Outcome
              </button>
            </div>
          )}

          {structured && (
            <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-5 space-y-3 text-xs">
              <div className="font-semibold text-white">Evidence vs. Assumptions</div>
              {structured.environment_change_detected && (
                <div className="rounded-lg bg-amber-500/10 border border-amber-500/30 p-2.5 text-amber-300 flex items-start gap-2">
                  <ShieldAlert className="w-4 h-4 shrink-0" />
                  <span>Environment change detected compared to past memories.</span>
                </div>
              )}
              <div>
                <div className="text-emerald-400 font-medium mb-1">Observed Evidence</div>
                <ul className="list-disc pl-4 space-y-1 text-slate-300">
                  {(structured.evidence_observed || []).map((ev, i) => (
                    <li key={i}>{ev}</li>
                  ))}
                </ul>
              </div>
              <div>
                <div className="text-amber-400 font-medium mb-1">Assumptions (Not Yet Proven)</div>
                <ul className="list-disc pl-4 space-y-1 text-slate-400">
                  {(structured.assumptions_made || []).map((a, i) => (
                    <li key={i}>{a}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          {aiStatus && aiStatus.status !== 'ok' && (
            <div className="rounded-2xl bg-amber-500/10 border border-amber-500/30 p-4 text-xs text-amber-200 flex items-start gap-2">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <div>
                <div className="font-semibold">Groq AI Notice ({aiStatus.status})</div>
                <div className="mt-1">{aiStatus.detail}</div>
              </div>
            </div>
          )}

          {attempts.length > 0 && (
            <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-5 space-y-2.5 text-xs">
              <div className="font-semibold text-white">Diagnostic & Solution Log</div>
              {attempts.map((a) => (
                <div key={a.id} className="rounded-xl bg-slate-950/70 border border-slate-800 p-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-cyan-300 truncate">{a.diagnostic_action}</span>
                    <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                      {a.attempt_status}
                    </span>
                  </div>
                  {a.output_summary && <p className="mt-1 text-slate-400 line-clamp-3">{a.output_summary}</p>}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <CommandApprovalModal
        commandObj={approvalTarget}
        onApprove={handleApproveCommand}
        onReject={handleRejectCommand}
        onClose={() => setApprovalTarget(null)}
      />

      {verifyOpen && activeIncident && (
        <VerificationModal
          incidentId={activeIncident.id}
          defaultSolution={proposedCommands[0]?.command || ''}
          onSubmit={handleVerifySubmit}
          onClose={() => setVerifyOpen(false)}
        />
      )}
    </Layout>
  )
}
