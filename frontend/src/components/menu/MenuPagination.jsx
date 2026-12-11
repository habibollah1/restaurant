import Button from '../ui/Button'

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
      <p className="text-xs text-text-muted">
        {count > 0 ? `${count.toLocaleString('fa-IR')} مورد` : null}
      </p>
      <div className="flex items-center gap-2">
        <Button
          type="button"
          variant="outline"
          disabled={disabled || !previousUrl}
          onClick={() => {
            if (!previousUrl || disabled) return
            onPrevious?.(previousUrl)
          }}
        >
          قبلی
        </Button>
        <Button
          type="button"
          disabled={disabled || !nextUrl}
          onClick={() => {
            if (!nextUrl || disabled) return
            onNext?.(nextUrl)
          }}
        >
          بعدی
        </Button>
      </div>
    </div>
  )
}

export default MenuPagination
