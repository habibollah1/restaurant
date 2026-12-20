/**
 * Shows a real photo when one exists.
 * Food records have no image field, so the fallback is an empty ivory surface.
 */
function FoodMedia({
  src = null,
  alt = '',
  className = '',
  imgClassName = 'h-full w-full object-cover',
  imagePosition = 'center',
  emptyLabel = 'تصویر ثبت نشده',
  emptyClassName = 'px-4',
}) {
  if (src) {
    return (
      <div className={['overflow-hidden bg-surface-elevated', className].filter(Boolean).join(' ')}>
        <img
          src={src}
          alt={alt}
          className={imgClassName}
          style={{ objectPosition: imagePosition }}
          loading="lazy"
          decoding="async"
        />
      </div>
    )
  }

  return (
    <div
      className={[
        'flex h-full min-h-[9rem] items-center justify-center bg-surface-elevated text-center',
        emptyClassName,
        className,
      ]
        .filter(Boolean)
        .join(' ')}
      role="img"
      aria-label={alt ? `${alt}، ${emptyLabel}` : emptyLabel}
    >
      <p className="text-sm font-medium text-muted">{emptyLabel}</p>
    </div>
  )
}

export default FoodMedia
