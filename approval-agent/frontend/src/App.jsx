import { useEffect, useState, useCallback } from 'react'
import { api } from './api.js'
import RulesPanel from './components/RulesPanel.jsx'
import ClaimsTable from './components/ClaimsTable.jsx'
import ClaimDetailDrawer from './components/ClaimDetailDrawer.jsx'

export default function App() {
  const [rules, setRules] = useState([])
  const [rows, setRows] = useState([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState(null)
  const [running, setRunning] = useState(false)
  const [runError, setRunError] = useState(null)
  const [addingRule, setAddingRule] = useState(false)
  const [addRuleError, setAddRuleError] = useState(null)
  const [selectedId, setSelectedId] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setLoadError(null)
    try {
      const [rulesData, claimsData] = await Promise.all([api.listRules(), api.listClaims()])
      setRules(rulesData)
      setRows(claimsData)
    } catch (e) {
      setLoadError(e.message || 'Failed to load data. Is the backend running on :8000?')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const handleAddRule = async (text) => {
    setAddingRule(true)
    setAddRuleError(null)
    try {
      await api.createRule(text)
      await load()
    } catch (e) {
      setAddRuleError(e.message || 'Could not parse this rule. Try rephrasing it.')
    } finally {
      setAddingRule(false)
    }
  }

  const handleDeleteRule = async (id) => {
    await api.deleteRule(id)
    load()
  }

  const handleRun = async () => {
    setRunning(true)
    setRunError(null)
    try {
      const results = await api.runBatch()
      setRows(results)
    } catch (e) {
      setRunError(e.message || 'Batch run failed.')
    } finally {
      setRunning(false)
    }
  }

  const selected = rows.find((r) => r.claim.id === selectedId)

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-ink-950 text-slate-100 font-body">
      <div className="w-80 shrink-0">
        <RulesPanel
          rules={rules}
          onAddRule={handleAddRule}
          onDeleteRule={handleDeleteRule}
          adding={addingRule}
          addError={addRuleError}
        />
      </div>

      <main className="flex-1 overflow-y-auto">
        <header className="sticky top-0 z-10 flex items-center justify-between border-b border-ink-800 bg-ink-950/95 px-6 py-4 backdrop-blur">
          <div>
            <h1 className="font-display text-xl font-semibold text-slate-50">Approvals Console</h1>
            <p className="text-xs text-slate-400">Policy-Driven Approval Agent — synthetic demo data</p>
          </div>
          <button
            onClick={handleRun}
            disabled={running || loading}
            className="rounded-md bg-signal-approve px-4 py-2 text-sm font-medium text-white transition-opacity hover:opacity-90 disabled:opacity-40"
          >
            {running ? 'Running batch…' : 'Run batch against active rules'}
          </button>
        </header>

        <div className="px-6 py-6">
          {runError && (
            <div className="mb-4 rounded-md border border-signal-reject/30 bg-signal-rejectBg px-4 py-3 text-sm text-signal-reject">
              {runError}
            </div>
          )}

          {loading ? (
            <div className="space-y-2">
              {[...Array(5)].map((_, i) => (
                <div key={i} className="h-11 animate-pulse rounded-md bg-ink-800" />
              ))}
            </div>
          ) : loadError ? (
            <div className="rounded-md border border-signal-reject/30 bg-signal-rejectBg px-4 py-3 text-sm text-signal-reject">
              {loadError}
            </div>
          ) : (
            <ClaimsTable rows={rows} onSelect={setSelectedId} selectedId={selectedId} />
          )}
        </div>
      </main>

      {selected && (
        <ClaimDetailDrawer
          claim={selected.claim}
          decision={selected.decision}
          onClose={() => setSelectedId(null)}
        />
      )}
    </div>
  )
}
