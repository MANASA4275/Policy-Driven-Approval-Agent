import StatusBadge from './StatusBadge.jsx'

function money(n) {
  if (n === null || n === undefined) return '—'
  return `$${n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

export default function ClaimsTable({ rows, onSelect, selectedId }) {
  if (rows.length === 0) {
    return (
      <div className="flex h-64 flex-col items-center justify-center rounded-lg border border-dashed border-ink-700 text-center">
        <p className="text-slate-300 font-medium">No claims loaded</p>
        <p className="mt-1 text-sm text-slate-500">Synthetic claims load automatically on first run.</p>
      </div>
    )
  }

  return (
    <div className="overflow-hidden rounded-lg border border-ink-800">
      <table className="w-full text-left text-sm">
        <thead className="bg-ink-900 text-xs uppercase tracking-wide text-slate-400">
          <tr>
            <th className="px-4 py-3 font-medium">Employee</th>
            <th className="px-4 py-3 font-medium">Department</th>
            <th className="px-4 py-3 font-medium">Category</th>
            <th className="px-4 py-3 font-medium text-right">Amount</th>
            <th className="px-4 py-3 font-medium">Receipt</th>
            <th className="px-4 py-3 font-medium">Decision</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-ink-800">
          {rows.map(({ claim, decision }) => (
            <tr
              key={claim.id}
              onClick={() => onSelect(claim.id)}
              className={`cursor-pointer transition-colors hover:bg-ink-800/60 ${
                selectedId === claim.id ? 'bg-ink-800' : 'bg-ink-950'
              }`}
            >
              <td className="px-4 py-3 text-slate-100">{claim.employee}</td>
              <td className="px-4 py-3 text-slate-300">{claim.department || <span className="text-signal-review">missing</span>}</td>
              <td className="px-4 py-3 text-slate-300">{claim.category || '—'}</td>
              <td className="px-4 py-3 text-right font-mono text-slate-100">{money(claim.amount)}</td>
              <td className="px-4 py-3 text-slate-300">
                {claim.receipt_attached === null ? '—' : claim.receipt_attached ? 'Yes' : 'No'}
              </td>
              <td className="px-4 py-3">
                <StatusBadge status={decision ? decision.final_action : 'pending'} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
