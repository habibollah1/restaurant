import { useLayoutEffect, useRef, useState } from 'react'
import './benefits-section.css'

const benefitItems = [
  {
    id: 'quality',
    title: 'کیفیت تضمینی',
    description: 'و طعم بی‌نظیر',
    icon: 'quality',
  },
  {
    id: 'pay',
    title: 'پرداخت امن',
    description: 'و مطمئن',
    icon: 'pay',
  },
  {
    id: 'delivery',
    title: 'ارسال سریع',
    description: 'به سراسر شهر',
    icon: 'delivery',
  },
  {
    id: 'support',
    title: 'پشتیبانی سریع',
    description: 'در تمام ساعات',
    icon: 'support',
  },
]

function BenefitIcon({ type }) {
  const common = {
    width: 36,
    height: 36,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: '1.55',
    strokeLinecap: 'round',
    strokeLinejoin: 'round',
    'aria-hidden': true,
  }

  if (type === 'pay') {
    return (
      <svg {...common}>
        <path d="M12 3.2 19.4 6.1v5.2c0 4.4-3 7.5-7.4 9.1-4.4-1.6-7.4-4.7-7.4-9.1V6.1L12 3.2Z" />
        <path d="m8.7 12.1 2.2 2.2 4.5-4.6" />
      </svg>
    )
  }

  if (type === 'delivery') {
    return (
      <svg {...common}>
        <circle cx="6.6" cy="16.6" r="1.85" />
        <circle cx="17.2" cy="16.6" r="1.85" />
        <path d="M8.5 16.6h6.8" />
        <path d="M4.4 16.6 6.1 11.4h4.6l1.8 3.4h3.4" />
        <path d="M14.6 11.6h2.2l1.7 2.3v2.7" />
        <path d="M10.2 11.4V9.2h3.1" />
        <path d="M15.6 8.2h2.4" />
      </svg>
    )
  }

  if (type === 'support') {
    return (
      <svg {...common}>
        <path d="M5 12.1a7 7 0 0 1 14 0" />
        <path d="M5 12.1v2.6A1.9 1.9 0 0 0 6.9 16.6H7.6v-4.6H6.9A1.9 1.9 0 0 0 5 13.9Z" />
        <path d="M19 12.1v2.6a1.9 1.9 0 0 1-1.9 1.9h-.7v-4.6h.7A1.9 1.9 0 0 1 19 13.9Z" />
        <path d="M12.2 18.7h2.1a1.7 1.7 0 0 0 1.7-1.7v-.5" />
      </svg>
    )
  }

  return (
    <svg {...common}>
      <path d="M8 10.2c0-2.6 1.8-4.6 4-4.6s4 2 4 4.6" />
      <path d="M6.2 10.2h11.6c1 0 1.7.8 1.7 1.8v.8c0 .8-.6 1.4-1.3 1.5L17.4 18H6.6l-.8-3.7c-.7-.1-1.3-.7-1.3-1.5v-.8c0-1 .7-1.8 1.7-1.8Z" />
      <path d="M9 18h6" />
    </svg>
  )
}

function LeafMark({ side }) {
  return (
    <svg
      className={`benefits__leaf benefits__leaf--${side}`}
      viewBox="0 0 42 64"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M28 8c-12 8-18 20-16 36 8-6 14-14 20-28"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinecap="round"
      />
      <path
        d="M20 16c-8 8-10 18-7 30"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinecap="round"
      />
    </svg>
  )
}

function curveMetrics(width, height) {
  const narrow = width < 720
  const topScoop = Math.min(width * (narrow ? 0.055 : 0.034), narrow ? 26 : 46)
  const topRun = Math.min(width * (narrow ? 0.16 : 0.078), narrow ? 62 : 118)
  const bottomRise = Math.min(width * (narrow ? 0.04 : 0.022), narrow ? 20 : 34)
  const bottomRun = Math.min(width * (narrow ? 0.2 : 0.125), narrow ? 78 : 196)
  const safeTop = Math.min(topScoop, height * 0.42)
  const safeBottom = Math.min(bottomRise, height * 0.38)
  return { topScoop: safeTop, topRun, bottomRise: safeBottom, bottomRun }
}

function buildClipPath(width, height) {
  const { topScoop, topRun, bottomRise, bottomRun } = curveMetrics(width, height)
  const w = width
  const h = height
  return [
    `M 0 ${topScoop}`,
    `C 0 ${topScoop * 0.28}, ${topRun * 0.42} 0, ${topRun} 0`,
    `L ${w - topRun} 0`,
    `C ${w - topRun * 0.42} 0, ${w} ${topScoop * 0.28}, ${w} ${topScoop}`,
    `L ${w} ${h - bottomRise}`,
    `C ${w} ${h - bottomRise * 0.22}, ${w - bottomRun * 0.38} ${h}, ${w - bottomRun} ${h}`,
    `L ${bottomRun} ${h}`,
    `C ${bottomRun * 0.38} ${h}, 0 ${h - bottomRise * 0.22}, 0 ${h - bottomRise}`,
    'Z',
  ].join(' ')
}

function BenefitsSection({ meetFooter = false }) {
  const sectionRef = useRef(null)
  const [clipPath, setClipPath] = useState('')

  useLayoutEffect(() => {
    const node = sectionRef.current
    if (!node) return undefined

    const update = () => {
      const width = node.offsetWidth
      const height = node.offsetHeight
      if (width < 2 || height < 2) return
      setClipPath(buildClipPath(width, height))
    }

    update()
    const observer = new ResizeObserver(update)
    observer.observe(node)
    return () => observer.disconnect()
  }, [])

  return (
    <div className={meetFooter ? 'benefits-shell benefits-shell--meet-footer' : 'benefits-shell'}>
      {meetFooter ? <div className="benefits-shell__footer-bed" aria-hidden="true" /> : null}
      <section
        ref={sectionRef}
        className={meetFooter ? 'benefits benefits--footer-curve' : 'benefits'}
        aria-label="مزایای رستوران پارسیان"
        style={clipPath ? { clipPath: `path('${clipPath}')` } : undefined}
      >
        <LeafMark side="start" />
        <ul className="benefits__list">
          {benefitItems.map((item) => (
            <li key={item.id} className="benefits__item">
              <span className="benefits__icon">
                <BenefitIcon type={item.icon} />
              </span>
              <div className="benefits__copy">
                <p className="benefits__title">{item.title}</p>
                <p className="benefits__desc">{item.description}</p>
              </div>
            </li>
          ))}
        </ul>
        <LeafMark side="end" />
      </section>
    </div>
  )
}

export default BenefitsSection
