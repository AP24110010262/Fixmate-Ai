import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Shield, Trash2 } from 'lucide-react'
import Layout from '../components/Layout'
import { useAuth } from '../hooks/useAuth'
import { authAPI } from '../services/api'

export default function SettingsPage() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [statusMsg, setStatusMsg] = useState('')
  const [busy, setBusy] = useState(false)

  const handleDeleteHistory = async (deleteAccount) => {
    const label = deleteAccount
      ? 'permanently delete your account, incidents, and Hindsight memory bank'
      : 'wipe your troubleshooting history and Hindsight memory bank while keeping your login'
    if (!window.confirm(`Are you sure you want to ${label}?`)) return

    setBusy(true)
    try {
      await authAPI.deleteData(deleteAccount)
      if (deleteAccount) {
        await logout()
        navigate('/')
      } else {
        setStatusMsg('All troubleshooting history and Hindsight memories have been cleared.')
      }
    } catch (err) {
      setStatusMsg(err.response?.data?.detail || 'Data deletion failed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <Layout title="Settings & Privacy" subtitle="Data transparency, Hindsight memory isolation, and deletion controls">
      <div className="max-w-3xl space-y-6">
        {statusMsg && (
          <div className="rounded-xl bg-cyan-500/10 border border-cyan-500/30 px-4 py-3 text-sm text-cyan-200">
            {statusMsg}
          </div>
        )}

        <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-6 space-y-3 text-sm">
          <div className="flex items-center gap-2 font-semibold text-white">
            <Shield className="w-5 h-5 text-cyan-400" /> What FixMate AI Collects & Why
          </div>
          <ul className="list-disc pl-5 space-y-2 text-xs text-slate-300 leading-relaxed">
            <li>
              <strong>Account & Bank Mapping:</strong> Username, email, bcrypt-hashed password, and your unique{' '}
              <span className="font-mono text-cyan-300">{user?.hindsight_bank_id}</span> bank ID to isolate your memories
              from all other users.
            </li>
            <li>
              <strong>Device & OS Metadata:</strong> OS name, build version, and Windows 11 vs. Ubuntu/WSL environment so
              commands match your terminal.
            </li>
            <li>
              <strong>Sanitized Troubleshooting Memories:</strong> Problem descriptions, diagnostic summaries, and verified
              fix outcomes. Passwords, API keys, tokens, and private keys are automatically redacted before storage.
            </li>
          </ul>
        </div>

        <div className="rounded-2xl bg-[#0d1527] border border-rose-500/25 p-6 space-y-4">
          <div className="flex items-center gap-2 font-semibold text-rose-300 text-sm">
            <Trash2 className="w-5 h-5" /> User-Controlled Data Deletion
          </div>
          <p className="text-xs text-slate-400">
            You control your data. You can erase your Hindsight memory bank and SQLite incident logs at any time.
          </p>
          <div className="flex flex-wrap gap-3">
            <button
              disabled={busy}
              onClick={() => handleDeleteHistory(false)}
              className="px-4 py-2.5 rounded-xl bg-amber-500/15 border border-amber-500/35 text-amber-300 text-xs font-semibold"
            >
              Clear History & Reset Memory Bank
            </button>
            <button
              disabled={busy}
              onClick={() => handleDeleteHistory(true)}
              className="px-4 py-2.5 rounded-xl bg-rose-500/15 border border-rose-500/35 text-rose-300 text-xs font-semibold"
            >
              Delete Account & All Data
            </button>
          </div>
        </div>
      </div>
    </Layout>
  )
}
