import { useEffect, useState } from 'react'
import { Cpu, RefreshCw } from 'lucide-react'
import Layout from '../components/Layout'
import { deviceAPI } from '../services/api'

export default function DeviceProfilePage() {
  const [device, setDevice] = useState(null)
  const [detectInfo, setDetectInfo] = useState(null)
  const [selectedEnv, setSelectedEnv] = useState('windows_11')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    deviceAPI.getProfile().then((res) => {
      setDevice(res.data)
      if (res.data?.environment) setSelectedEnv(res.data.environment)
    })
  }, [])

  const runDetection = async (preferred = null) => {
    setLoading(true)
    try {
      const res = await deviceAPI.detect(preferred ? { preferred_environment: preferred, confirm_ambiguous: true } : {})
      setDevice(res.data.device)
      setDetectInfo(res.data)
      setSelectedEnv(res.data.device.environment)
    } finally {
      setLoading(false)
    }
  }

  return (
    <Layout title="Device Profile & Environment" subtitle="Detect Windows 11 vs. Ubuntu (WSL) safely">
      <div className="max-w-3xl space-y-6">
        <div className="rounded-2xl bg-[#0d1527] border border-slate-800 p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Cpu className="w-6 h-6 text-cyan-400" />
              <div>
                <h2 className="text-base font-semibold text-white">{device?.device_name || 'Detecting...'}</h2>
                <p className="text-xs text-slate-400">
                  {device?.operating_system} • {device?.os_version}
                </p>
              </div>
            </div>
            <button
              disabled={loading}
              onClick={() => runDetection()}
              className="px-4 py-2 rounded-xl bg-cyan-500/15 border border-cyan-500/35 text-cyan-300 text-xs font-semibold inline-flex items-center gap-1.5"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} /> Re-detect Environment
            </button>
          </div>

          {detectInfo && (
            <div className="rounded-xl bg-slate-950 border border-slate-800 p-4 text-xs space-y-2">
              <div className="text-slate-200">{detectInfo.message}</div>
              <div className="text-slate-400">
                WSL Available: {detectInfo.wsl_available ? `Yes (${detectInfo.wsl_distros.join(', ')})` : 'No'}
              </div>
            </div>
          )}

          <div className="pt-2 border-t border-slate-800 space-y-3">
            <label className="block text-xs font-medium text-slate-400">
              Confirm Active Troubleshooting Environment (Never mix Windows & Ubuntu commands)
            </label>
            <div className="flex flex-wrap gap-3">
              <select
                value={selectedEnv}
                onChange={(e) => setSelectedEnv(e.target.value)}
                className="rounded-xl bg-slate-950 border border-slate-800 px-3.5 py-2 text-sm text-slate-100"
              >
                <option value="windows_11">Windows 11</option>
                <option value="wsl_ubuntu">Ubuntu (WSL)</option>
              </select>
              <button
                disabled={loading}
                onClick={() => runDetection(selectedEnv)}
                className="px-4 py-2 rounded-xl bg-gradient-to-r from-cyan-400 to-blue-600 text-slate-950 text-xs font-semibold"
              >
                Confirm Environment
              </button>
            </div>
          </div>
        </div>
      </div>
    </Layout>
  )
}
