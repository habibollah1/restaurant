import { featuredFoods } from '../../data/homeSampleData'
import FoodCard from './FoodCard'

function FeaturedFoodsSection() {
  return (
    <section className="mx-auto max-w-6xl px-4 py-8 md:px-6 md:py-10">
      <div className="mb-6 flex flex-col gap-2 md:mb-8 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-medium text-accent">منتخب پارسیان</p>
          <h2 className="mt-1 text-2xl font-extrabold text-ink md:text-3xl">
            محبوب‌ترین غذاها
          </h2>
        </div>
        <p className="max-w-sm text-sm leading-6 text-muted">
          انتخاب‌های پرتقاضا از منوی ایرانی و مدرن، آماده سفارش سریع.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <div className="sm:col-span-2 xl:col-span-4">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {featuredFoods.map((food) => (
              <FoodCard key={food.id} food={food} />
            ))}
          </div>
        </div>

        <aside className="relative overflow-hidden rounded-[1.5rem] bg-forest p-6 text-ivory shadow-[0_12px_30px_rgba(31,77,58,0.22)] sm:col-span-2 xl:col-span-1">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute -left-8 -bottom-10 h-36 w-36 rounded-full bg-sage/20 blur-2xl"
          />
          <div className="relative flex h-full min-h-56 flex-col justify-between gap-6 xl:min-h-full">
            <div className="space-y-3">
              <p className="text-xs font-semibold tracking-wide text-sage">
                پیشنهاد هفته
              </p>
              <h3 className="text-xl font-extrabold leading-8">
                تخفیف ویژه آخر هفته
              </h3>
              <p className="text-3xl font-extrabold text-accent">تا ۳۰٪ تخفیف</p>
              <p className="text-sm leading-6 text-sage">
                روی منتخبی از کباب‌ها و خورشت‌های محبوب پارسیان.
              </p>
            </div>
            <button
              type="button"
              className="inline-flex w-full items-center justify-center rounded-full bg-accent px-4 py-3 text-sm font-bold text-ink transition-opacity hover:opacity-90"
            >
              مشاهده پیشنهادها
            </button>
          </div>
        </aside>
      </div>
    </section>
  )
}

export default FeaturedFoodsSection
