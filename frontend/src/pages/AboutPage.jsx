import { Link } from 'react-router-dom'
import BenefitsSection from '../components/home/BenefitsSection'
import {
  heroSlides,
  restaurantDescription,
  restaurantName,
  restaurantSlogan,
  restaurantTagline,
} from '../data/homeSampleData'

const heroImage = heroSlides[0]

function AboutPage() {
  return (
    <div className="overflow-x-clip bg-cream">
      <section className="relative overflow-hidden border-b border-forest/8">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 bg-[linear-gradient(120deg,#F7F3E8_0%,#FFFEFA_42%,#F3E7C9_100%)]"
        />
        <div
          aria-hidden="true"
          className="persian-motif pointer-events-none absolute inset-0 opacity-40"
        />

        <div className="relative mx-auto grid max-w-6xl items-center gap-8 px-4 py-12 sm:py-14 md:grid-cols-2 md:gap-12 md:px-6 md:py-20">
          <div className="order-2 space-y-5 md:order-1 md:space-y-6">
            <p className="text-sm font-semibold text-accent">{restaurantSlogan}</p>
            <h1 className="max-w-xl text-4xl font-extrabold leading-[1.15] text-forest sm:text-5xl lg:text-[3.25rem]">
              {restaurantName}
            </h1>
            <p className="max-w-xl text-lg font-semibold leading-8 text-ink sm:text-xl">
              {restaurantTagline}
            </p>
            <p className="max-w-md text-sm leading-7 text-muted sm:text-base">
              {restaurantDescription}
            </p>
          </div>

          <div className="order-1 md:order-2">
            <div className="overflow-hidden rounded-[1.85rem] bg-ivory shadow-[0_18px_50px_rgba(36,53,43,0.12)] ring-1 ring-forest/8">
              <img
                src={heroImage.src}
                alt={heroImage.alt}
                className="aspect-[4/3] w-full object-cover md:aspect-[5/4]"
              />
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 pt-8 md:px-6 md:pt-10">
        <p className="text-sm font-medium text-accent">آنچه در پارسیان می‌بینید</p>
        <h2 className="mt-1 text-xl font-extrabold text-ink md:text-2xl">
          ارزش‌های رستوران
        </h2>
      </section>
      <BenefitsSection />

      <section className="mx-auto grid max-w-6xl gap-4 px-4 pb-4 md:grid-cols-2 md:px-6">
        <div className="rounded-[1.5rem] border border-forest/8 bg-ivory p-5 sm:p-6">
          <p className="text-sm font-medium text-accent">منو</p>
          <h2 className="mt-1 text-xl font-extrabold text-ink md:text-2xl">
            مشاهده غذاها
          </h2>
          <p className="mt-3 text-sm leading-7 text-muted">
            طعم اصیل ایرانی، فضای روشن و سفارش آنلاین برای هر وعده.
          </p>
          <Link
            to="/menu"
            className="mt-5 inline-flex min-h-11 items-center justify-center rounded-full bg-forest px-6 py-3 text-sm font-semibold text-ivory shadow-[0_8px_20px_rgba(31,77,58,0.18)] transition-opacity hover:opacity-90"
          >
            مشاهده منو
          </Link>
        </div>

        <div className="rounded-[1.5rem] border border-forest/8 bg-ivory p-5 sm:p-6">
          <p className="text-sm font-medium text-accent">ارتباط</p>
          <h2 className="mt-1 text-xl font-extrabold text-ink md:text-2xl">
            ارتباط با ما
          </h2>
          <p className="mt-3 text-sm leading-7 text-muted">
            راه‌های ارتباط در بخش تماس پایین سایت قرار دارد.
          </p>
          <a
            href="/#contact"
            className="mt-5 inline-flex min-h-11 items-center justify-center rounded-full border border-forest/15 bg-cream px-5 py-3 text-sm font-medium text-forest transition-colors hover:bg-sage/50"
          >
            رفتن به تماس
          </a>
        </div>
      </section>
    </div>
  )
}

export default AboutPage
