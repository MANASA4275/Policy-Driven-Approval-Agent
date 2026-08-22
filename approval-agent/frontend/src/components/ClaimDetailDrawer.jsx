import StatusBadge from './StatusBadge.jsx'

function money(n) {
  if (n === null || n === undefined) return '—'
  return `$${n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

function TraceStep({ index, label, children }) {
  return (
    <div className="flex gap-3">
      <div className="flex flex-col items-center">
        <div className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-ink-600 bg-ink-800 font-mono text-[11px] text-slate-300">
          {index}
        </div>
        <div className="w-px flex-1 bg-ink-700" />
      </div>
      <div className="pb-5">
        <p className="font-mono text-[11px] uppercase tracking-wider text-slate-500">{label}</p>
        <div className="mt-1">{children}</div>
      </div>
    </div>
  )
}

export default function ClaimDetailDrawer({ claim, decision, onClose }) {
  if (!claim) return null

  return (
    <div className="fixed inset-0 z-20 flex justify-end">
      <div className="absolute inset-0 bg-ink-950/70" onClick={onClose} />
      <div className="relative flex h-full w-full max-w-md flex-col border-l border-ink-700 bg-ink-900 shadow-2xl">
        <div className="flex items-start justify-between border-b border-ink-800 px-5 py-4">
          <div>
            <h3 className="font-display text-lg font-semibold text-slate-50">{claim.employee}</h3>
            <p className="text-xs text-slate-400">
              Claim #{claim.id} · {claim.category || 'Uncategorized'}
            </p>
          </div>
          <button
            onClick={onClose}
            aria-label="Close claim detail"
            className="rounded-md px-2 py-1 text-slate-400 hover:bg-ink-800 hover:text-slate-100"
          >
            Close
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-5 py-5">
          {!decision ? (
            <p className="text-sm text-slate-400">
              This claim hasn't been evaluated yet. Run the batch to see its decision trace.
            </p>
          ) : (
            <>
              <div className="mb-6 flex items-center gap-3">
                <StatusBadge status={decision.final_action} className="text-sm px-3 py-1" />
              </div>

              <TraceStep index="1" label="Input received">
                <dl className="grid grid-cols-2 gap-x-3 gap-y-1 font-mono text-xs text-slate-300">
                  <dt className="text-slate-500">amount</dt><dd>{money(claim.amount)}</dd>
                  <dt className="text-slate-500">department</dt><dd>{claim.department ?? 'null'}</dd>
                  <dt className="text-slate-500">receipt_attached</dt><dd>{String(claim.receipt_attached)}</dd>
                  <dt className="text-slate-500">category</dt><dd>{claim.category ?? 'null'}</dd>
                </dl>
              </TraceStep>

              <TraceStep index="2" label={`Rule(s) evaluated (${decision.matched_rules.length} matched)`}>
                {decision.matched_rules.length === 0 ? (
                  <p className="text-sm text-signal-review">No active rule matched this claim.</p>
                ) : (
                  <ul className="space-y-1.5">
                    {decision.matched_rules.map((m) => (
                      <li
                        key={m.rule_id}
                        className={`rounded border px-2.5 py-1.5 text-xs ${
                          m.rule_id === decision.applied_rule_id
                            ? 'border-slate-400/40 bg-ink-800 text-slate-100'
                            : 'border-ink-800 bg-ink-900 text-slate-500'
                        }`}
                      >
                        {m.rule_id === decision.applied_rule_id && (
                          <span className="mr-1.5 font-mono text-[10px] uppercase text-signal-approve">applied</span>
                        )}
                        {m.raw_text} <span className="font-mono text-slate-500">→ {m.action}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </TraceStep>

              <TraceStep index="3" label="Evidence compared">
                <p className="text-sm text-slate-300">
                  Fields checked against rule thresholds: amount, department, and receipt status as shown above.
                </p>
              </TraceStep>

              <TraceStep index="4" label="Decision & rationale">
                <p className="text-sm text-slate-100">{decision.rationale}</p>
              </TraceStep>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
