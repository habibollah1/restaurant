const tones = {
  info: 'border-border bg-surface text-text',
  success: 'border-success/30 bg-success-surface text-success',
  warning: 'border-warning/40 bg-warning-surface text-warning',
  error: 'border-error/40 bg-error-surface text-error',
}

function Alert({ tone = 'info', children, className = '' }) {
  const isError = tone === 'error'

  return (
    <div
      role={isError ? 'alert' : 'status'}
      className={['rounded-card border px-4 py-3 text-sm leading-7', tones[tone] || tones.info, className]
        .filter(Boolean)
        .join(' ')}
    >
      {children}
    </div>
  )
}

export default Alert
