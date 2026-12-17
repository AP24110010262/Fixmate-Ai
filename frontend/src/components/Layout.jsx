import { useEffect, useState } from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import {
  Activity,
  Brain,
  Cpu,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquarePlus,
  Settings,
  ShieldCheck,
  X,
} from 'lucide-react'
import { useAuth } from '../hooks/useAuth'
import { healthAPI } from '../services/api'

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/chat', label: 'New Diagnosis', icon: MessageSquarePlus },
  { to: '/diagnostics', label: 'Diagnostic Results', icon: Activity },
  { to: '/incidents', label: 'Troubleshooting History', icon: History },
  { to: '/memory', label: 'Memory Insights', icon: Brain },
  { to: '/device', label: 'Device Information', icon: Cpu },
  { to: '/settings', label: 'Settings', icon: Settings },
]

export default function Layout({ title, subtitle, children }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [health, setHealth] = useState(null)

  useEffect(() => {
    healthAPI
      .check()
      .then((res) => setHealth(res.data))
      .catch(() => setHealth(null))
  }, [])

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const hindsightConnected = health?.hindsight?.status === 'connected'
  const groqReady = health?.groq_configured === true

  return (
    <div className="min-h-screen bg-[#070d19] text-slate-100 flex">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/60 z-30 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed lg:static inset-y-0 left-0 z-40 w-68 bg-[#0b1324] border-r border-slate-800/80 flex flex-col transition-transform duration-200 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="p-5 border-b border-slate-800/80 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-cyan-400 to-blue-600 flex items-center justify-center shadow-lg shadow-cyan-500/20">
              <ShieldCheck className="w-5 h-5 text-slate-950" />
            </div>
            <div>
              <div className="font-bold text-white tracking-tight">FixMate AI</div>
              <div className="text-[11px] text-cyan-400/90 font-medium">Hindsight + Groq Agent</div>
            </div>
          </div>
          <button className="lg:hidden text-slate-400 hover:text-white" onClick={() => setSidebarOpen(false)}>
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-gradient-to-r from-cyan-500/15 to-blue-500/10 text-cyan-300 border border-cyan-500/30 shadow-sm'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-slate-800/50 border border-transparent'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-4 border-t border-slate-800/80 space-y-3">
          <div className="rounded-xl bg-slate-900/90 border border-slate-800 p-3 text-xs space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-slate-400">Hindsight Memory</span>
              <span className={`font-medium ${hindsightConnected ? 'text-emerald-400' : 'text-amber-400'}`}>
                {health ? health.hindsight?.status : 'checking...'}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-400">Groq Engine</span>
              <span className={`font-medium ${groqReady ? 'text-emerald-400' : 'text-amber-400'}`}>
                {health ? (groqReady ? 'configured' : 'needs key') : 'checking...'}
              </span>
            </div>
            {user?.hindsight_bank_id && (
              <div className="pt-1 border-t border-slate-800 text-[11px] text-slate-500 truncate">
                Bank: <span className="text-cyan-400/80 font-mono">{user.hindsight_bank_id}</span>
              </div>
            )}
          </div>

          <div className="flex items-center justify-between px-1">
            <div className="min-w-0">
              <div className="text-sm font-medium text-white truncate">{user?.username}</div>
              <div className="text-xs text-slate-500 truncate">{user?.email}</div>
            </div>
            <button
              onClick={handleLogout}
              title="Log out"
              className="p-2 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 transition-colors"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 bg-[#070d19]/85 backdrop-blur-md border-b border-slate-800/80 px-5 lg:px-8 py-4 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg bg-slate-900 border border-slate-800 text-slate-300"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="min-w-0">
              <h1 className="text-lg lg:text-xl font-semibold text-white truncate">{title}</h1>
              {subtitle && <p className="text-xs lg:text-sm text-slate-400 truncate">{subtitle}</p>}
            </div>
          </div>
        </header>

        <main className="flex-1 p-5 lg:p-8 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  )
}
