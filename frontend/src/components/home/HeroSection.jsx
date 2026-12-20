import { Link } from 'react-router-dom'
import heroPhoto from '../../assets/photos/hero-home-plate.jpg'
import './hero-section.css'

function HeroSection() {
  return (
    <section className="hero" aria-labelledby="hero-title">
      <div className="hero__layout">
        <div className="hero__copy">
          <PersepolisArt />
          <Leaf className="hero__leaf hero__leaf--copy" />
          <h1 id="hero-title" className="hero__title">
            رستوران پارسیان
          </h1>
          <p className="hero__lead">تجربه‌ای متفاوت از طعم اصیل ایرانی</p>
          <p className="hero__desc">
            با بهترین مواد اولیه و دستور پخت سنتی، طعمی بی‌نظیر را تجربه کنید.
          </p>
          <Link to="/menu" className="hero__btn">
            <ForkKnifeIcon />
            مشاهده منو
          </Link>
        </div>

        <div className="hero__media">
          <Leaf className="hero__leaf hero__leaf--photo-top" />
          <Leaf className="hero__leaf hero__leaf--photo-bottom" />
          <img
            className="hero__photo"
            src={heroPhoto}
            alt="چلوکباب کوبیده با برنج زعفرانی، گوجه کبابی و سبزی روی بشقاب سنتی"
            width={806}
            height={310}
            loading="eager"
            fetchPriority="high"
            decoding="async"
          />
          <button
            type="button"
            className="hero__arrow hero__arrow--prev"
            aria-label="اسلاید قبلی"
            disabled
          >
            <Chevron dir="next" />
          </button>
          <button
            type="button"
            className="hero__arrow hero__arrow--next"
            aria-label="اسلاید بعدی"
            disabled
          >
            <Chevron dir="prev" />
          </button>
        </div>
      </div>

      {/* تزئینی: اسلایدر فعالی در Hero وجود ندارد. */}
      <div className="hero__dots" aria-hidden="true">
        <span className="hero__dot" />
        <span className="hero__dot hero__dot--active" />
        <span className="hero__dot" />
        <span className="hero__dot" />
      </div>
    </section>
  )
}

function PersepolisArt() {
  return (
    <svg className="hero__ruins" viewBox="0 0 280 220" fill="none" aria-hidden="true">
      <path d="M18 196h244" stroke="currentColor" strokeWidth="1.2" />
      <path d="M36 196V78h18v118M70 196V62h16v134M102 196V48h20v148M138 196V70h16v126M170 196V86h18v110M206 196V58h22v138M244 196V92h16v104" stroke="currentColor" strokeWidth="1.15" />
      <path d="M28 78h34M62 62h32M94 48h36M130 70h32M162 86h36M198 58h40M236 92h28" stroke="currentColor" strokeWidth="1.15" />
      <path d="M40 196V168M78 196V150M112 196V132M146 196V156M180 196V170M214 196V140M250 196V174" stroke="currentColor" strokeWidth="1" />
      <path d="M24 168c18 10 40 8 58-4M96 140c16 12 36 10 52-2M168 174c14 8 30 6 44-4" stroke="currentColor" strokeWidth="1" />
    </svg>
  )
}

function Leaf({ className }) {
  return (
    <svg className={className} viewBox="0 0 64 64" fill="currentColor" aria-hidden="true">
      <path d="M8 40c8-18 22-28 40-32-2 16-8 28-20 36 6 2 14 2 22 0-8 10-20 14-32 10-4-8-8-12-10-14Z" />
      <path d="M18 42c8-6 16-14 22-24" fill="none" stroke="#f6e7cf" strokeWidth="1.2" />
    </svg>
  )
}

function ForkKnifeIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <path d="M8 3v8c0 1.1.9 2 2 2v8" strokeLinecap="round" />
      <path d="M8 3c0 2 1 3.5 2 4.5" strokeLinecap="round" />
      <path d="M16 3v18" strokeLinecap="round" />
      <path d="M13 3h6" strokeLinecap="round" />
    </svg>
  )
}

function Chevron({ dir }) {
  const d = dir === 'prev' ? 'M14 6 8 12l6 6' : 'M10 6l6 6-6 6'
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
      <path d={d} strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

export default HeroSection
