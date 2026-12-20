import { useMemo, useState } from 'react'
import sidebarFallback from '../../assets/photos/hero-chelo-kabab.jpg'
import FeaturedFoodCard from './FeaturedFoodCard'
import SectionState from './SectionState'
import './featured-foods.css'

const FILTERS = [
  { id: 'bestseller', label: 'پرفروش‌ترین‌ها', supported: false },
  { id: 'popular', label: 'محبوب‌ترین‌ها', supported: true },
  { id: 'newest', label: 'جدیدترین‌ها', supported: true },
  { id: 'discount', label: 'دارای تخفیف', supported: true },
]

function discountedFoods(foods) {
  return foods
    .filter((food) => Number(food.discountPercent) > 0 && food.originalPrice)
    .slice()
    .sort((left, right) => Number(right.discountPercent) - Number(left.discountPercent))
}

function FeaturedFoodsSection({
  foods = [],
  status = 'ready',
  errorMessage,
  onRetry,
}) {
  const [filterId, setFilterId] = useState('popular')

  const visibleFoods = useMemo(() => {
    if (filterId === 'discount') return discountedFoods(foods)
    if (filterId === 'newest') {
      return foods.slice().sort((left, right) => Number(right.id) - Number(left.id))
    }
    return foods
  }, [filterId, foods])

  const topDiscount = discountedFoods(foods)[0] ?? null
  const maxDiscount = topDiscount ? Number(topDiscount.discountPercent) : 0

  return (
    <section className="featured-foods" aria-labelledby="featured-foods-title">
      <div className="featured-foods__container">
        <div className="featured-foods__header">
          <h2 id="featured-foods-title" className="featured-foods__title">
            محبوب‌ترین غذاها
          </h2>
          <StarIcon />
        </div>

        <SectionState
          status={status}
          errorMessage={errorMessage}
          emptyMessage="غذایی برای نمایش در این دسته پیدا نشد."
          onRetry={onRetry}
        >
          <div className="featured-foods__layout">
            <div className="featured-foods__main">
              <div className="featured-foods__filters" role="toolbar" aria-label="فیلتر غذاها">
                {FILTERS.map((filter) => (
                  <button
                    key={filter.id}
                    type="button"
                    className={[
                      'featured-foods__filter',
                      filterId === filter.id ? 'is-active' : '',
                    ].join(' ')}
                    aria-pressed={filterId === filter.id}
                    disabled={!filter.supported}
                    title={
                      filter.supported
                        ? undefined
                        : 'این فیلتر در داده فعلی منو پشتیبانی نمی‌شود'
                    }
                    onClick={() => {
                      if (filter.supported) setFilterId(filter.id)
                    }}
                  >
                    {filter.label}
                  </button>
                ))}
              </div>

              {visibleFoods.length > 0 ? (
                <div className="featured-foods__grid">
                  {visibleFoods.map((food) => (
                    <FeaturedFoodCard key={food.id} food={food} />
                  ))}
                </div>
              ) : (
                <p className="featured-foods__empty">غذایی با این فیلتر پیدا نشد.</p>
              )}
            </div>

            <DiscountSidebar
              food={topDiscount}
              maxDiscount={maxDiscount}
              onShowDiscounts={() => setFilterId('discount')}
            />
          </div>
        </SectionState>
      </div>
    </section>
  )
}

function DiscountSidebar({ food, maxDiscount, onShowDiscounts }) {
  const percentLabel = maxDiscount > 0 ? maxDiscount.toLocaleString('fa-IR') : '۰'
  const imageSrc = food?.image || sidebarFallback

  return (
    <aside className="discount-sidebar" aria-label="تخفیف‌های ویژه این هفته">
      <LeafIcon className="discount-sidebar__leaf discount-sidebar__leaf--top" />
      <LeafIcon className="discount-sidebar__leaf discount-sidebar__leaf--bottom" />
      <h3 className="discount-sidebar__title">
        تخفیف‌های ویژه
        <br />
        این هفته
      </h3>
      <div className="discount-sidebar__badge">
        <strong>{percentLabel}٪</strong>
        <span>تخفیف</span>
      </div>
      <img
        className="discount-sidebar__image"
        src={imageSrc}
        alt={food?.name || 'غذای تخفیف‌دار'}
      />
      <button type="button" className="discount-sidebar__cta" onClick={onShowDiscounts}>
        مشاهده تخفیف‌ها
        <ArrowIcon />
      </button>
    </aside>
  )
}

function StarIcon() {
  return (
    <svg className="featured-foods__star" viewBox="0 0 24 24" aria-hidden="true">
      <path
        fill="currentColor"
        d="m12 3.2 2.1 4.7 5.1.6-3.8 3.4.9 5.1L12 14.6 7.7 17l.9-5.1L4.8 8.5l5.1-.6L12 3.2Z"
      />
    </svg>
  )
}

function LeafIcon({ className }) {
  return (
    <svg className={className} viewBox="0 0 64 64" fill="currentColor" aria-hidden="true">
      <path d="M8 40c8-18 22-28 40-32-2 16-8 28-20 36 6 2 14 2 22 0-8 10-20 14-32 10-4-8-8-12-10-14Z" />
    </svg>
  )
}

function ArrowIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M14 6 8 12l6 6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

export default FeaturedFoodsSection
