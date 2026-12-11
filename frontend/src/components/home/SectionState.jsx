import Button from '../ui/Button'

function SectionState({
  status,
  errorMessage,
  emptyMessage,
  onRetry,
  children,
}) {
  if (status === 'loading') {
    return (
      <p className="rounded-card border border-border bg-surface px-4 py-6 text-sm text-text-muted">
        در حال بارگذاری…
      </p>
    )
  }

  if (status === 'error') {
    return (
      <div
        role="alert"
        className="rounded-card border border-error/40 bg-error-surface px-4 py-6 text-sm text-error"
      >
        <p>{errorMessage || 'دریافت اطلاعات با خطا مواجه شد. لطفاً دوباره تلاش کنید.'}</p>
        {typeof onRetry === 'function' ? (
          <Button type="button" onClick={onRetry} className="mt-3">
            تلاش مجدد
          </Button>
        ) : null}
      </div>
    )
  }

  if (status === 'empty') {
    return (
      <p className="rounded-card border border-border bg-surface px-4 py-6 text-sm text-text-muted">
        {emptyMessage || 'موردی برای نمایش وجود ندارد.'}
      </p>
    )
  }

  return children
}

export default SectionState
