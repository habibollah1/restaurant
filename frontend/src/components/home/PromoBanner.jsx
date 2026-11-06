import { Link } from 'react-router-dom'
import { promoBanner } from '../../data/homeSampleData'

function PromoBanner() {
  const promo = promoBanner

  return (
    <section className="mx-auto max-w-6xl px-4 pb-2 md:px-6">
      <div className="relative overflow-hidden rounded-[1.75rem] bg-forest px-5 py-8 text-ivory shadow-[0_14px_36px_rgba(31,77,58,0.22)] sm:px-8 sm:py-10 md:px-10">
        <div
          aria-hidden="true"
          className="persian-motif pointer-events-none absolute inset-0 opacity-20"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -left-10 -top-10 h-40 w-40 rounded-full bg-sage/25 blur-2xl"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-8 bottom-0 h-36 w-36 rounded-full bg-accent/25 blur-2xl"
        />

        <div className="relative grid items-center gap-8 md:grid-cols-[1.2fr_0.8fr]">
          <div className="space-y-4">
            <p className="text-xs font-semibold tracking-wide text-sage">
              {promo.eyebrow}
            </p>
            <h2 className="text-2xl font-extrabold leading-9 sm:text-3xl">
              {promo.title}
            </h2>
            <p className="max-w-lg text-sm leading-7 text-sage">
              {promo.description}
            </p>
            <Link
              to={promo.ctaTo}
              className="inline-flex min-h-11 items-center justify-center rounded-full bg-accent px-5 py-3 text-sm font-bold text-ink transition-opacity hover:opacity-90"
            >
              {promo.ctaLabel}
            </Link>
          </div>

          <div className="flex justify-center md:justify-end">
            <div className="relative flex h-36 w-36 items-center justify-center rounded-full border border-ivory/15 bg-ivory/10 sm:h-44 sm:w-44">
              <div
                aria-hidden="true"
                className="absolute inset-3 rounded-full border border-dashed border-accent/50"
              />
              <div className="text-center">
                <p className="text-xs font-medium text-sage">تخفیف تا</p>
                <p className="mt-1 text-4xl font-extrabold text-accent sm:text-5xl">
                  {promo.discountLabel}
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}

export default PromoBanner
