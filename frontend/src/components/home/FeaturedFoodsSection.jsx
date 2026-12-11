import FoodCard from './FoodCard'
import SectionState from './SectionState'

function FeaturedFoodsSection({
  foods = [],
  status = 'ready',
  errorMessage,
  onRetry,
}) {
  return (
    <section className="mx-auto max-w-6xl px-4 py-8 md:px-6 md:py-10">
      <div className="mb-6 flex flex-col gap-2 md:mb-8 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-medium text-primary">منتخب پارسیان</p>
          <h2 className="mt-1 text-2xl font-extrabold text-ink md:text-3xl">
            محبوب‌ترین غذاها
          </h2>
        </div>
        <p className="max-w-sm text-sm leading-6 text-muted">
          انتخاب‌های پرتقاضا از منوی ایرانی و مدرن، آماده سفارش سریع.
        </p>
      </div>

      <SectionState
        status={status}
        errorMessage={errorMessage}
        emptyMessage="غذایی برای نمایش در این دسته پیدا نشد."
        onRetry={onRetry}
      >
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {foods.map((food) => (
            <FoodCard key={food.id} food={food} />
          ))}
        </div>
      </SectionState>
    </section>
  )
}

export default FeaturedFoodsSection
