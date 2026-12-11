import { Link } from 'react-router-dom'
import BrandLogo from './BrandLogo'
import { restaurantName, restaurantSlogan } from '../data/homeSampleData'

const COPYRIGHT_YEAR = 2026

const navLinkClass =
  'inline-flex min-h-11 min-w-11 items-center rounded-control px-1 text-ivory transition-colors hover:text-secondary'

const contactLinkClass =
  'inline-flex min-h-11 min-w-11 max-w-full items-center rounded-control px-1 text-sage underline-offset-4 transition-colors hover:text-ivory hover:underline'

function Footer() {
  return (
    <footer
      id="contact"
      className="relative mt-auto overflow-hidden bg-forest text-ivory scroll-mt-24"
    >
      <div
        aria-hidden="true"
        className="persian-motif pointer-events-none absolute inset-0 opacity-[0.12]"
      />

      <div className="relative mx-auto grid max-w-6xl gap-10 px-4 py-12 sm:grid-cols-2 md:grid-cols-4 md:px-6 md:py-14">
        <div className="space-y-3 sm:col-span-2 md:col-span-1">
          <div className="flex items-center gap-3">
            <BrandLogo className="h-11 w-11" />
            <div>
              <p className="text-lg font-extrabold">{restaurantName}</p>
              <p className="text-xs text-sage">{restaurantSlogan}</p>
            </div>
          </div>
          <p className="text-sm leading-7 text-sage">
            طعم اصیل ایرانی، فضای روشن و سفارش آنلاین برای هر وعده.
          </p>
        </div>

        <div className="space-y-3">
          <p className="text-sm font-semibold text-sage">دسترسی</p>
          <ul className="space-y-2 text-sm">
            <li>
              <Link className={navLinkClass} to="/">
                صفحه اصلی
              </Link>
            </li>
            <li>
              <Link className={navLinkClass} to="/menu">
                منو
              </Link>
            </li>
            <li>
              <Link className={navLinkClass} to="/about">
                درباره ما
              </Link>
            </li>
            <li>
              <Link className={navLinkClass} to="/about">
                قوانین و مقررات
              </Link>
            </li>
          </ul>
        </div>

        <div className="space-y-3">
          <p className="text-sm font-semibold text-sage">تماس با ما</p>
          <ul className="space-y-2 text-sm text-sage">
            <li>تهران، خیابان ولیعصر، پلاک ۱۲</li>
            <li>
              <a className={contactLinkClass} href="tel:+982191234567">
                ۰۲۱-۹۱۲۳۴۵۶۷
              </a>
            </li>
            <li>
              <a
                className="inline-block min-h-11 max-w-full break-all rounded-control px-1 py-2.5 text-sm leading-6 text-sage underline-offset-4 transition-colors hover:text-ivory hover:underline"
                href="mailto:hello@parsian-restaurant.example"
              >
                hello@parsian-restaurant.example
              </a>
            </li>
          </ul>
        </div>

        <div className="space-y-3">
          <p className="text-sm font-semibold text-sage">عضویت در خبرنامه</p>
          <p className="text-xs leading-6 text-sage/90">
            فرم نمایشی است و هنوز به بک‌اند متصل نیست.
          </p>
          <form
            className="flex flex-col gap-2 sm:flex-row"
            onSubmit={(event) => event.preventDefault()}
            noValidate
          >
            <label className="sr-only" htmlFor="newsletter-email">
              ایمیل
            </label>
            <input
              id="newsletter-email"
              type="email"
              placeholder="ایمیل شما"
              autoComplete="email"
              className="min-h-11 w-full min-w-0 rounded-full border border-ivory/40 bg-ivory/10 px-4 text-sm text-ivory placeholder:text-sage/80"
            />
            <button
              type="submit"
              className="inline-flex min-h-11 shrink-0 items-center justify-center rounded-full bg-accent px-4 text-sm font-bold text-ink transition-opacity hover:opacity-90"
            >
              عضویت
            </button>
          </form>
        </div>
      </div>

      <div className="relative border-t border-ivory/10">
        <p className="mx-auto max-w-6xl px-4 py-4 text-xs text-sage/80 md:px-6">
          © {COPYRIGHT_YEAR} {restaurantName} — نسخه نمایشی فرانت‌اند
        </p>
      </div>
    </footer>
  )
}

export default Footer
