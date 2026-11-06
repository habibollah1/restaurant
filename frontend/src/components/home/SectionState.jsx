function SectionState({
  status,
  errorMessage,
  emptyMessage,
  onRetry,
  children,
}) {
  if (status === 'loading') {
    return (
      <p className="rounded-2xl border border-forest/8 bg-ivory px-4 py-6 text-sm text-muted">
        در حال بارگذاری…
      </p>
    )
  }

  if (status === 'error') {
    return (
      <div
        role="alert"
        className="rounded-2xl border border-accent/30 bg-ivory px-4 py-6 text-sm text-forest"
      >
        <p>{errorMessage || 'دریافت اطلاعات با خطا مواجه شد. لطفاً دوباره تلاش کنید.'}</p>
        {typeof onRetry === 'function' ? (
          <button
            type="button"
            onClick={onRetry}
            className="mt-3 inline-flex min-h-10 items-center justify-center rounded-full bg-forest px-4 text-xs font-semibold text-ivory transition-opacity hover:opacity-90"
          >
            تلاش مجدد
          </button>
        ) : null}
      </div>
    )
  }

  if (status === 'empty') {
    return (
      <p className="rounded-2xl border border-forest/8 bg-ivory px-4 py-6 text-sm text-muted">
        {emptyMessage || 'موردی برای نمایش وجود ندارد.'}
      </p>
    )
  }

  return children
}

export default SectionState
