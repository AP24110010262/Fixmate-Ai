import { Link } from 'react-router-dom'
import { ArrowRight, Brain, Cpu, Lock, ShieldCheck, Terminal, Zap } from 'lucide-react'

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#060b16] text-slate-100">
      <nav className="max-w-7xl mx-auto px-6 py-5 flex items-center justify-between border-b border-slate-800/70">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-cyan-400 to-blue-600 flex items-center justify-center">
            <ShieldCheck className="w-5 h-5 text-slate-950" />
          </div>
          <span className="text-lg font-bold tracking-tight text-white">FixMate AI</span>
        </div>
        <div className="flex items-center gap-3">
          <Link to="/login" className="px-4 py-2 text-sm text-slate-300 hover:text-white">
            Sign In
          </Link>
          <Link
            to="/register"
            className="px-4 py-2 rounded-xl bg-gradient-to-r from-cyan-400 to-blue-600 text-slate-950 text-sm font-semibold hover:opacity-95"
          >
            Get Started
          </Link>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto px-6 py-16 lg:py-24">
        <div className="max-w-3xl">
          <span className="inline-flex items-center gap-2 rounded-full bg-cyan-500/10 border border-cyan-500/25 px-3.5 py-1 text-xs font-medium text-cyan-300">
            Microsoft Hack With Hyderabad 4.0 • Powered by Hindsight & Groq
          </span>
          <h1 className="mt-6 text-4xl lg:text-6xl font-bold tracking-tight text-white leading-tight">
            The laptop troubleshooting agent that{' '}
            <span className="bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text text-transparent">
              actually remembers
            </span>
            .
          </h1>
          <p className="mt-5 text-lg text-slate-400 leading-relaxed">
            Stop repeating the same Windows 11 and Ubuntu/WSL errors from scratch. FixMate AI recalls your past
            diagnostics, avoids previously failed fixes, adapts when your environment changes, and retains every
            verified solution in your isolated Hindsight memory bank.
          </p>
          <div className="mt-8 flex flex-wrap gap-4">
            <Link
              to="/register"
              className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-gradient-to-r from-cyan-400 to-blue-600 text-slate-950 font-semibold shadow-lg shadow-cyan-500/20"
            >
              Create Your Isolated Bank <ArrowRight className="w-4 h-4" />
            </Link>
            <Link
              to="/login"
              className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-slate-900 border border-slate-700 text-slate-200 hover:bg-slate-800 font-medium"
            >
              Sign In to Dashboard
            </Link>
          </div>
        </div>

        <div className="mt-20 grid md:grid-cols-3 gap-6">
          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-6">
            <Brain className="w-8 h-8 text-cyan-400" />
            <h3 className="mt-4 text-lg font-semibold text-white">Hindsight Retain, Recall & Reflect</h3>
            <p className="mt-2 text-sm text-slate-400">
              Every user receives a dedicated Hindsight memory bank. Past solutions, failed attempts, and recurring
              patterns are retrieved and synthesized automatically.
            </p>
          </div>
          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-6">
            <Cpu className="w-8 h-8 text-blue-400" />
            <h3 className="mt-4 text-lg font-semibold text-white">Windows 11 + Ubuntu/WSL Aware</h3>
            <p className="mt-2 text-sm text-slate-400">
              Detects host Windows vs. WSL Ubuntu environments, collects real psutil hardware telemetry, and never mixes
              up terminal commands.
            </p>
          </div>
          <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-6">
            <Lock className="w-8 h-8 text-emerald-400" />
            <h3 className="mt-4 text-lg font-semibold text-white">Allowlisted Safe Execution</h3>
            <p className="mt-2 text-sm text-slate-400">
              Blocks destructive commands, strips sensitive credentials before storage, and requires your explicit
              approval before any system modification.
            </p>
          </div>
        </div>

        <div className="mt-12 rounded-2xl bg-gradient-to-r from-slate-900 to-[#0d182e] border border-slate-800 p-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <Terminal className="w-7 h-7 text-cyan-400 shrink-0" />
            <div>
              <div className="font-semibold text-white">Evidence-First Groq LLM Diagnostics</div>
              <div className="text-sm text-slate-400">
                Separates observed diagnostic evidence from assumptions and asks targeted follow-ups before concluding.
              </div>
            </div>
          </div>
          <Zap className="w-6 h-6 text-cyan-400 hidden sm:block shrink-0" />
        </div>
      </main>
    </div>
  )
}
