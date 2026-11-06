import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  heroSlides,
  restaurantDescription,
  restaurantName,
  restaurantTagline,
} from '../../data/homeSampleData'
import FoodMedia from './FoodMedia'

/**
 * Hero: brand-first composition with a dominant local visual.
 * Slider controls appear only when 2+ local slides exist.
 */
function HeroSection() {
  const hasSlider = heroSlides.length > 1
  const singleSlide = heroSlides.length === 1 ? heroSlides[0] : null

  return (
    <section className="relative overflow-hidden border-b border-forest/8">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[linear-gradient(120deg,#F7F3E8_0%,#FFFEFA_42%,#F3E7C9_100%)]"
      />
      <div
        aria-hidden="true"
        className="persian-motif pointer-events-none absolute inset-0 opacity-40"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -left-24 top-0 h-72 w-72 rounded-full bg-sage/60 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -right-20 bottom-0 h-64 w-64 rounded-full bg-accent/20 blur-3xl"
      />

      <div className="relative mx-auto grid max-w-6xl items-center gap-8 px-4 py-12 sm:py-14 md:grid-cols-2 md:gap-12 md:px-6 md:py-20">
        <div className="order-2 space-y-5 md:order-1 md:space-y-6">
          <h1 className="max-w-xl text-4xl font-extrabold leading-[1.15] text-forest sm:text-5xl lg:text-[3.25rem]">
            {restaurantName}
          </h1>
          <p className="max-w-xl text-lg font-semibold leading-8 text-ink sm:text-xl">
            {restaurantTagline}
          </p>
          <p className="max-w-md text-sm leading-7 text-muted sm:text-base">
            {restaurantDescription}
          </p>
          <div className="flex flex-wrap items-center gap-3 pt-1">
            <Link
              to="/menu"
              className="inline-flex min-h-11 items-center justify-center rounded-full bg-forest px-6 py-3 text-sm font-semibold text-ivory shadow-[0_8px_20px_rgba(31,77,58,0.18)] transition-opacity hover:opacity-90"
            >
              مشاهده منو
            </Link>
            <Link
              to="/about"
              className="inline-flex min-h-11 items-center justify-center rounded-full border border-forest/15 bg-ivory px-5 py-3 text-sm font-medium text-forest transition-colors hover:bg-sage/50"
            >
              درباره ما
            </Link>
          </div>
        </div>

        <div className="order-1 md:order-2">
          <div className="relative overflow-hidden rounded-[1.85rem] bg-ivory shadow-[0_18px_50px_rgba(36,53,43,0.12)] ring-1 ring-forest/8">
            {hasSlider ? (
              <HeroSlider slides={heroSlides} />
            ) : singleSlide ? (
              <img
                src={singleSlide.src}
                alt={singleSlide.alt}
                className="aspect-[4/3] w-full object-cover md:aspect-[5/4]"
              />
            ) : (
              <FoodMedia
                tone="hero"
                alt="نمای تزئینی سفره ایرانی رستوران پارسیان"
                className="aspect-[4/3] md:aspect-[5/4]"
              />
            )}
          </div>
        </div>
      </div>
    </section>
  )
}

function HeroSlider({ slides }) {
  const [index, setIndex] = useState(0)

  useEffect(() => {
    const timer = window.setInterval(() => {
      setIndex((value) => (value + 1) % slides.length)
    }, 6000)
    return () => window.clearInterval(timer)
  }, [slides.length])

  const current = slides[index]

  return (
    <div className="relative">
      <img
        src={current.src}
        alt={current.alt}
        className="aspect-[4/3] w-full object-cover md:aspect-[5/4]"
      />
      <div className="absolute inset-x-0 bottom-3 flex items-center justify-center gap-2 px-3">
        <button
          type="button"
          className="inline-flex h-9 w-9 items-center justify-center rounded-full bg-ivory/90 text-lg text-forest shadow-sm"
          aria-label="اسلاید قبلی"
          onClick={() =>
            setIndex((value) => (value - 1 + slides.length) % slides.length)
          }
        >
          ‹
        </button>
        {slides.map((slide, slideIndex) => (
          <button
            key={`${slide.src}-${slideIndex}`}
            type="button"
            aria-label={`اسلاید ${slideIndex + 1}`}
            aria-current={slideIndex === index ? 'true' : undefined}
            className={[
              'h-2.5 w-2.5 rounded-full transition-colors',
              slideIndex === index ? 'bg-accent' : 'bg-ivory/70',
            ].join(' ')}
            onClick={() => setIndex(slideIndex)}
          />
        ))}
        <button
          type="button"
          className="inline-flex h-9 w-9 items-center justify-center rounded-full bg-ivory/90 text-lg text-forest shadow-sm"
          aria-label="اسلاید بعدی"
          onClick={() => setIndex((value) => (value + 1) % slides.length)}
        >
          ›
        </button>
      </div>
    </div>
  )
}

export default HeroSection
