import { useState } from 'react'
import StatusBadge from './StatusBadge.jsx'

const CONDITION_LABEL = { '<': 'under', '<=': 'at or under', '>': 'over', '>=': 'at or over', '==': 'is', '!=': 'is not', contains: 'contains' }

function ConditionChip({ c }) {
  const label = CONDITION_LABEL[c.operator] || c.operator
  const value = typeof c.value === 'number' && c.field === 'amount' ? `$${c.value}` : String(c.value)
  return (
    <span className="inline-flex items-center rounded bg-ink-800 px-2 py-0.5 font-mono text-[11px] text-slate-200 border border-ink-700">
      {c.field} {label} {value}
    </span>
  )
}

export default function RulesPanel({ rules, onAddRule, onDeleteRule, adding, addError }) {
  const [draft, setDraft] = useState('')

  const submit = (e) => {
    e.preventDefault()
    if (!draft.trim()) return
    onAddRule(draft.trim())
    setDraft('')
  }

  return (
    <aside className="flex h-full w-full flex-col border-r border-ink-800 bg-ink-900">
      <div className="border-b border-ink-800 px-5 py-4">
        <h2 className="font-display text-lg font-semibold text-slate-50">Policy rules</h2>
        <p className="mt-0.5 text-xs text-slate-400">
          Plain-English, editable at runtime. Parsed by the AI layer, enforced deterministically.
        </p>
      </div>

      <div className="flex-1 overflow-y-auto px-5 py-4">
        {rules.length === 0 && (
          <p className="text-sm text-slate-400">No rules yet. Add one below to get started.</p>
        )}
        <ul className="space-y-3">
          {rules.map((r) => (
            <li key={r.id} className="rounded-lg border border-ink-700 bg-ink-800/60 p-3">
              <div className="flex items-start justify-between gap-2">
                <p className="text-sm text-slate-100 leading-snug">{r.raw_text}</p>
                <button
                  onClick={() => onDeleteRule(r.id)}
                  aria-label={`Delete rule: ${r.raw_text}`}
                  className="shrink-0 text-slate-500 hover:text-signal-reject transition-colors text-xs"
                >
                  Remove
                </button>
              </div>

              <div className="mt-2 flex flex-wrap items-center gap-1.5">
                <StatusBadge status={r.status === 'active' ? 'approve' : 'needs_review'} />
                {r.status === 'active' && (
                  <span className="rounded bg-ink-700 px-2 py-0.5 font-mono text-[11px] text-slate-200 capitalize">
                    → {r.action}
                  </span>
                )}
              </div>

              {r.status === 'active' ? (
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {r.conditions.map((c, i) => (
                    <ConditionChip key={i} c={c} />
                  ))}
                </div>
              ) : (
                <p className="mt-2 text-xs text-signal-review">
                  Not applied to claims: {r.unparsed_reason}
                </p>
              )}
            </li>
          ))}
        </ul>
      </div>

      <form onSubmit={submit} className="border-t border-ink-800 p-4 space-y-2">
        <label htmlFor="new-rule" className="block text-xs font-medium text-slate-300">
          Add a rule
        </label>
        <textarea
          id="new-rule"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder='e.g. "Escalate travel expenses over $1,500 for Marketing"'
          rows={2}
          className="w-full resize-none rounded-md border border-ink-700 bg-ink-800 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:border-signal-approve/60"
        />
        {addError && <p className="text-xs text-signal-reject">{addError}</p>}
        <button
          type="submit"
          disabled={adding || !draft.trim()}
          className="w-full rounded-md bg-slate-50 px-3 py-2 text-sm font-medium text-ink-950 transition-opacity hover:opacity-90 disabled:opacity-40"
        >
          {adding ? 'Parsing rule…' : 'Add rule'}
        </button>
      </form>
    </aside>
  )
}
