import { Link } from 'react-router-dom'
import { restaurantName } from '../data/homeSampleData'

function Footer() {
  return (
    <footer className="relative mt-auto overflow-hidden bg-forest text-ivory">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 opacity-[0.08]"
        style={{
          backgroundImage:
            'radial-gradient(circle at 20% 20%, #dde8d8 0.8px, transparent 1px), radial-gradient(circle at 80% 70%, #d99a45 0.7px, transparent 1px)',
          backgroundSize: '28px 28px, 36px 36px',
        }}
      />

      <div className="relative mx-auto grid max-w-6xl gap-8 px-4 py-12 md:grid-cols-4 md:px-6">
        <div className="space-y-3 md:col-span-1">
          <p className="text-lg font-extrabold">{restaurantName}</p>
          <p className="text-sm leading-7 text-sage">
            طعم اصیل ایرانی، فضای روشن و سفارش آنلاین برای هر وعده.
          </p>
        </div>

        <div className="space-y-3">
          <p className="text-sm font-semibold text-sage">دسترسی</p>
          <ul className="space-y-2 text-sm">
            <li>
              <Link className="hover:text-accent" to="/">
                خانه
              </Link>
            </li>
            <li>
              <Link className="hover:text-accent" to="/menu">
                منو
              </Link>
            </li>
            <li>
              <Link className="hover:text-accent" to="/about">
                درباره ما
              </Link>
            </li>
            <li>
              <Link className="hover:text-accent" to="/orders">
                سفارش‌ها
              </Link>
            </li>
          </ul>
        </div>

        <div className="space-y-3">
          <p className="text-sm font-semibold text-sage">تماس</p>
          <ul className="space-y-2 text-sm text-sage">
            <li>تهران، خیابان ولیعصر، پلاک ۱۲</li>
            <li>۰۲۱-۹۱۲۳۴۵۶۷</li>
            <li>hello@parsian-restaurant.example</li>
          </ul>
        </div>

        <div className="space-y-3">
          <p className="text-sm font-semibold text-sage">عضویت در خبرنامه</p>
          <p className="text-xs leading-6 text-sage/90">
            پیشنهادهای هفتگی و تخفیف‌های منتخب را دریافت کنید.
          </p>
          <form
            className="flex flex-col gap-2 sm:flex-row"
            onSubmit={(event) => event.preventDefault()}
          >
            <label className="sr-only" htmlFor="newsletter-email">
              ایمیل
            </label>
            <input
              id="newsletter-email"
              type="email"
              placeholder="ایمیل شما"
              className="w-full rounded-full border border-ivory/15 bg-ivory/10 px-4 py-2.5 text-sm text-ivory outline-none placeholder:text-sage/70 focus:border-accent"
            />
            <button
              type="submit"
              className="rounded-full bg-accent px-4 py-2.5 text-sm font-bold text-ink transition-opacity hover:opacity-90"
            >
              عضویت
            </button>
          </form>
        </div>
      </div>

      <div className="relative border-t border-ivory/10">
        <p className="mx-auto max-w-6xl px-4 py-4 text-xs text-sage/80 md:px-6">
          © {new Date().getFullYear()} {restaurantName} — نسخه نمایشی فرانت‌اند
        </p>
      </div>
    </footer>
  )
}

export default Footer
