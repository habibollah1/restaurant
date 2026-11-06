function MenuPagination({
  count = 0,
  nextUrl = null,
  previousUrl = null,
  onNext,
  onPrevious,
  disabled = false,
}) {
  const hasPager = Boolean(nextUrl || previousUrl) || count > 0

  if (!hasPager) return null

  return (
    <div className="mt-6 flex flex-col items-center justify-between gap-3 sm:flex-row">
      <p className="text-xs text-muted">
        {count > 0 ? `${count.toLocaleString('fa-IR')} مورد` : null}
      </p>
      <div className="flex items-center gap-2">
        <button
          type="button"
          disabled={disabled || !previousUrl}
          onClick={() => {
            if (!previousUrl || disabled) return
            onPrevious?.(previousUrl)
          }}
          className="inline-flex min-h-10 items-center justify-center rounded-full border border-forest/15 bg-ivory px-4 text-xs font-semibold text-forest transition-colors hover:bg-sage/50 disabled:cursor-not-allowed disabled:opacity-40"
        >
          قبلی
        </button>
        <button
          type="button"
          disabled={disabled || !nextUrl}
          onClick={() => {
            if (!nextUrl || disabled) return
            onNext?.(nextUrl)
          }}
          className="inline-flex min-h-10 items-center justify-center rounded-full bg-forest px-4 text-xs font-semibold text-ivory transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
        >
          بعدی
        </button>
      </div>
    </div>
  )
}

export default MenuPagination
