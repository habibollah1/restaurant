export function inputClassName(className = '') {
  return [
    'min-h-11 w-full rounded-control border border-border-strong bg-surface px-3.5 text-base text-text',
    'placeholder:text-text-muted',
    'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary',
    'aria-invalid:border-error',
    'disabled:cursor-not-allowed disabled:bg-disabled disabled:text-disabled-text',
    'read-only:bg-secondary/60',
    className,
  ]
    .filter(Boolean)
    .join(' ')
}

function Input({ invalid = false, className = '', ...props }) {
  const ariaInvalid = invalid || props['aria-invalid'] ? true : undefined

  return (
    <input
      {...props}
      aria-invalid={ariaInvalid}
      className={inputClassName(className)}
    />
  )
}

export default Input
