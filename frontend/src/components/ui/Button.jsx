const variants = {
  primary:
    'border-transparent bg-primary text-surface hover:bg-primary-hover active:bg-primary-active',
  secondary:
    'border-transparent bg-secondary text-text hover:bg-secondary/70 active:bg-secondary',
  outline:
    'border-primary bg-surface text-primary hover:bg-secondary active:bg-secondary/80',
  ghost:
    'border-transparent bg-transparent text-primary hover:bg-secondary active:bg-secondary/80',
  danger:
    'border-error bg-error-surface text-error hover:bg-error/10 active:bg-error/15',
}

export function buttonClassName(variant = 'primary', className = '') {
  return [
    'relative inline-flex min-h-11 items-center justify-center gap-2 rounded-full border px-5 text-sm font-semibold leading-none transition-colors',
    'disabled:cursor-not-allowed disabled:border-transparent disabled:bg-disabled disabled:text-disabled-text',
    variants[variant] || variants.primary,
    className,
  ]
    .filter(Boolean)
    .join(' ')
}

function Button({
  variant = 'primary',
  type = 'button',
  loading = false,
  disabled = false,
  className = '',
  children,
  ...props
}) {
  const inactive = disabled || loading

  return (
    <button
      {...props}
      type={type}
      disabled={inactive}
      aria-busy={loading ? true : undefined}
      className={buttonClassName(variant, className)}
    >
      <span className={loading ? 'invisible' : undefined}>{children}</span>
      {loading ? (
        <span
          className="absolute inset-0 flex items-center justify-center"
          aria-hidden="true"
        >
          <span className="size-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
        </span>
      ) : null}
    </button>
  )
}

export default Button
