const STYLES = {
  approve: 'bg-signal-approveBg text-signal-approve border-signal-approve/30',
  reject: 'bg-signal-rejectBg text-signal-reject border-signal-reject/30',
  escalate: 'bg-signal-escalateBg text-signal-escalate border-signal-escalate/30',
  needs_review: 'bg-signal-reviewBg text-signal-review border-signal-review/30',
  pending: 'bg-slate-100 text-slate-500 border-slate-200',
}

const LABELS = {
  approve: 'Approved',
  reject: 'Rejected',
  escalate: 'Escalated',
  needs_review: 'Needs review',
  pending: 'Not yet run',
}

export default function StatusBadge({ status, className = '' }) {
  const s = STYLES[status] || STYLES.pending
  const label = LABELS[status] || status
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium font-body ${s} ${className}`}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {label}
    </span>
  )
}
