import { Link } from 'react-router-dom'
import {
  heroImage,
  restaurantDescription,
  restaurantName,
  restaurantTagline,
} from '../../data/homeSampleData'

function HeroSection() {
  return (
    <section className="relative overflow-hidden">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -left-16 top-8 h-56 w-56 rounded-full bg-sage/50 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -right-10 bottom-0 h-40 w-40 rounded-full bg-accent/10 blur-3xl"
      />

      <div className="relative mx-auto grid max-w-6xl items-center gap-6 px-4 py-10 md:grid-cols-2 md:gap-10 md:px-6 md:py-14">
        {/* In RTL this column sits on the right */}
        <div className="order-2 space-y-5 md:order-1">
          <p className="text-sm font-semibold tracking-wide text-forest">
            {restaurantName}
          </p>
          <h1 className="max-w-xl text-3xl font-extrabold leading-[1.25] text-ink md:text-4xl lg:text-[2.75rem]">
            {restaurantTagline}
          </h1>
          <p className="max-w-md text-sm leading-7 text-muted md:text-base">
            {restaurantDescription}
          </p>
          <div className="pt-1">
            <Link
              to="/menu"
              className="inline-flex rounded-full bg-forest px-6 py-3 text-sm font-semibold text-ivory shadow-[0_8px_20px_rgba(31,77,58,0.18)] transition-opacity hover:opacity-90"
            >
              مشاهده منو
            </Link>
          </div>
        </div>

        <div className="order-1 md:order-2">
          <div className="overflow-hidden rounded-[1.75rem] bg-ivory shadow-[0_12px_40px_rgba(36,53,43,0.08)] ring-1 ring-forest/5">
            <img
              src={heroImage}
              alt="چلوکباب ایرانی با برنج زعفرانی و دورچین تازه"
              className="aspect-[4/3] w-full object-cover md:aspect-[5/4]"
            />
          </div>
        </div>
      </div>
    </section>
  )
}

export default HeroSection
