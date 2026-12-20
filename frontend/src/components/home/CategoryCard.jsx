function CategoryIcon({ type }) {
  const common = {
    width: 22,
    height: 22,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: '1.7',
    'aria-hidden': true,
  }

  switch (type) {
    case 'kebab':
      return (
        <svg {...common}>
          <path d="M7 4v16M12 4v16M17 4v16" />
          <path d="M5 8h4M10 12h4M15 9h4" />
        </svg>
      )
    case 'stew':
      return (
        <svg {...common}>
          <path d="M4 11h16v2a6 6 0 0 1-6 6H10a6 6 0 0 1-6-6v-2Z" />
          <path d="M8 11V8a4 4 0 0 1 8 0v3" />
        </svg>
      )
    case 'pizza':
      return (
        <svg {...common}>
          <path d="m12 3 9 16H3L12 3Z" />
          <circle cx="12" cy="12" r="1" fill="currentColor" />
          <circle cx="9.5" cy="14.5" r="1" fill="currentColor" />
        </svg>
      )
    case 'burger':
      return (
        <svg {...common}>
          <path d="M5 11h14v2H5zM6 9a6 6 0 0 1 12 0H6ZM6 15h12v1a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2v-1Z" />
        </svg>
      )
    case 'starter':
      return (
        <svg {...common}>
          <path d="M12 4v16M8 8c0-2 2-4 4-4s4 2 4 4" />
          <path d="M7 20h10" />
        </svg>
      )
    case 'drink':
      return (
        <svg {...common}>
          <path d="m8 3 1 5h6l1-5M9 8v9a3 3 0 0 0 6 0V8" />
        </svg>
      )
    case 'dessert':
      return (
        <svg {...common}>
          <path d="M6 14c0 3.3 2.7 6 6 6s6-2.7 6-6H6Z" />
          <path d="M7 11c1.5-3 3-5 5-7 2 2 3.5 4 5 7" />
        </svg>
      )
    default:
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="7" />
          <path d="M8 12h8M12 8v8" />
        </svg>
      )
  }
}

function CategoryCard({ category, active, onSelect, interactive = true }) {
  const className = [
    'inline-flex min-h-11 shrink-0 items-center gap-2 rounded-full border px-3 py-1.5 transition-colors',
    active
      ? 'border-forest bg-forest text-ivory shadow-[0_8px_18px_rgba(31,77,58,0.16)]'
      : 'border-forest/10 bg-ivory text-forest shadow-card',
    interactive ? 'hover:border-forest/25' : 'cursor-default',
  ].join(' ')

  const mark = category.image ? (
    <img
      src={category.image}
      alt=""
      className="h-9 w-9 shrink-0 object-contain"
    />
  ) : (
    <span
      className={[
        'inline-flex h-8 w-8 items-center justify-center',
        active ? 'text-ivory' : 'text-forest',
      ].join(' ')}
    >
      <CategoryIcon type={category.icon} />
    </span>
  )

  const label = (
    <span className="text-sm font-semibold whitespace-nowrap">{category.name}</span>
  )

  if (!interactive) {
    return (
      <div className={className} title="فعلاً غذایی در این دسته ثبت نشده است">
        {mark}
        {label}
      </div>
    )
  }

  return (
    <button
      type="button"
      onClick={() => onSelect?.(category.id)}
      className={className}
      aria-pressed={active}
    >
      {mark}
      {label}
    </button>
  )
}

export default CategoryCard
