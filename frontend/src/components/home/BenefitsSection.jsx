import { benefits } from '../../data/homeSampleData'

function BenefitIcon({ type }) {
  const common = {
    width: 20,
    height: 20,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: '1.7',
    'aria-hidden': true,
  }

  if (type === 'pay') {
    return (
      <svg {...common}>
        <rect x="3" y="6" width="18" height="12" rx="2" />
        <path d="M3 10h18" />
      </svg>
    )
  }
  if (type === 'delivery') {
    return (
      <svg {...common}>
        <path d="M3 7h11v10H3zM14 10h4l3 3v4h-7" />
        <circle cx="7" cy="18" r="1.5" />
        <circle cx="17" cy="18" r="1.5" />
      </svg>
    )
  }
  if (type === 'support') {
    return (
      <svg {...common}>
        <path d="M12 3a7 7 0 0 0-7 7v2a3 3 0 0 0 3 3h1v-5H6a6 6 0 0 1 12 0h-3v5h1a3 3 0 0 0 3-3v-2a7 7 0 0 0-7-7Z" />
      </svg>
    )
  }
  return (
    <svg {...common}>
      <path d="m12 3 2.2 4.5L19 8.2l-3.5 3.4.8 4.9L12 14.8 7.7 16.5l.8-4.9L5 8.2l4.8-.7L12 3Z" />
    </svg>
  )
}

function BenefitsSection() {
  return (
    <section className="mx-auto max-w-6xl px-4 py-8 md:px-6 md:py-10">
      <div className="rounded-[1.5rem] border border-forest/8 bg-ivory px-2 py-2 shadow-[0_6px_20px_rgba(36,53,43,0.04)] md:px-3">
        <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
          {benefits.map((item) => (
            <li
              key={item.id}
              className="flex items-start gap-3 rounded-[1.15rem] bg-cream/50 px-4 py-4"
            >
              <span className="inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-sage text-forest">
                <BenefitIcon type={item.icon} />
              </span>
              <div className="min-w-0 space-y-1">
                <p className="text-sm font-bold text-ink">{item.title}</p>
                <p className="text-xs leading-6 text-muted">{item.description}</p>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </section>
  )
}

export default BenefitsSection
