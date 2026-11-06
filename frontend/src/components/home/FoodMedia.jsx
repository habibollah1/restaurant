const TONE_STYLES = {
  kebab: {
    from: '#1F4D3A',
    to: '#3A6B52',
    accent: '#D99A45',
    label: 'کباب',
  },
  chicken: {
    from: '#2A5C45',
    to: '#D99A45',
    accent: '#FFFEFA',
    label: 'جوجه',
  },
  stew: {
    from: '#24352B',
    to: '#1F4D3A',
    accent: '#DDE8D8',
    label: 'خورشت',
  },
  pizza: {
    from: '#6B7C6A',
    to: '#D99A45',
    accent: '#FFFEFA',
    label: 'پیتزا',
  },
  hero: {
    from: '#1F4D3A',
    to: '#D99A45',
    accent: '#FFFEFA',
    label: 'سفره ایرانی',
  },
  default: {
    from: '#1F4D3A',
    to: '#6B7C6A',
    accent: '#DDE8D8',
    label: 'غذا',
  },
}

/**
 * Local media renderer: real image if provided, otherwise brand-safe placeholder.
 * Never falls back to remote CDNs.
 */
function FoodMedia({
  src = null,
  tone = 'default',
  alt = '',
  className = '',
  imgClassName = 'h-full w-full object-cover',
}) {
  if (src) {
    return (
      <div className={['overflow-hidden', className].filter(Boolean).join(' ')}>
        <img
          src={src}
          alt={alt}
          className={imgClassName}
          loading="lazy"
          decoding="async"
        />
      </div>
    )
  }

  const palette = TONE_STYLES[tone] ?? TONE_STYLES.default

  return (
    <div
      className={[
        'relative overflow-hidden',
        className,
      ]
        .filter(Boolean)
        .join(' ')}
      style={{
        background: `linear-gradient(145deg, ${palette.from} 0%, ${palette.to} 100%)`,
      }}
      role="img"
      aria-label={alt || palette.label}
    >
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 opacity-30"
        style={{
          backgroundImage:
            'radial-gradient(circle at 20% 25%, #fffefa 1.1px, transparent 1.2px), radial-gradient(circle at 80% 70%, #dde8d8 0.9px, transparent 1px)',
          backgroundSize: '22px 22px, 30px 30px',
        }}
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -left-6 top-6 h-24 w-24 rounded-full blur-2xl"
        style={{ backgroundColor: palette.accent, opacity: 0.35 }}
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -right-4 bottom-4 h-20 w-20 rounded-full bg-cream/20 blur-xl"
      />
      <div className="relative flex h-full min-h-[10rem] flex-col items-center justify-center gap-2 px-4 text-center">
        <span
          className="inline-flex h-12 w-12 items-center justify-center rounded-full border border-ivory/30 bg-ivory/15 text-ivory backdrop-blur-sm"
          aria-hidden="true"
        >
          <PlateIcon />
        </span>
        <p className="text-sm font-semibold text-ivory/95">{palette.label}</p>
        <p className="text-[11px] text-ivory/70">تصویر محلی به‌زودی</p>
      </div>
    </div>
  )
}

function PlateIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="7.5" stroke="currentColor" strokeWidth="1.6" />
      <circle cx="12" cy="12" r="3.2" stroke="currentColor" strokeWidth="1.4" />
    </svg>
  )
}

export default FoodMedia
