function SectionState({ status, errorMessage, emptyMessage, children }) {
  if (status === 'loading') {
    return (
      <p className="rounded-2xl border border-forest/8 bg-ivory px-4 py-6 text-sm text-muted">
        در حال بارگذاری…
      </p>
    )
  }

  if (status === 'error') {
    return (
      <p
        role="alert"
        className="rounded-2xl border border-accent/30 bg-ivory px-4 py-6 text-sm text-forest"
      >
        {errorMessage || 'دریافت اطلاعات با خطا مواجه شد. لطفاً دوباره تلاش کنید.'}
      </p>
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
