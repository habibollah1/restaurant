import { Link } from 'react-router-dom'
import BrandLogo from './BrandLogo'
import { restaurantName } from '../data/homeSampleData'

const COPYRIGHT_YEAR = 2026

const navLinkClass =
  'inline-flex min-h-11 items-center rounded-control px-1 text-sm text-ivory transition-colors hover:text-secondary'

const contactLinkClass =
  'inline-flex min-h-11 max-w-full items-center rounded-control px-1 text-sm text-sage underline-offset-4 transition-colors hover:text-ivory hover:underline'

function Footer() {
  return (
    <footer
      id="contact"
      className="relative mt-auto overflow-hidden bg-forest text-ivory scroll-mt-24"
    >
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 opacity-[0.14]"
        style={{
          backgroundImage:
            'radial-gradient(circle at 8% 40%, rgba(255,254,250,0.16) 0 10px, transparent 11px), radial-gradient(circle at 92% 60%, rgba(255,254,250,0.12) 0 14px, transparent 15px)',
        }}
      />

      <div className="relative mx-auto flex max-w-6xl flex-col items-center gap-5 px-4 py-8 text-center md:px-6 md:py-10">
        <div className="flex items-center gap-2.5">
          <BrandLogo className="h-10 w-10" />
          <p className="text-base font-extrabold">{restaurantName}</p>
        </div>

        <nav aria-label="پاورقی" className="flex flex-wrap items-center justify-center gap-x-3">
          <Link className={navLinkClass} to="/">
            صفحه اصلی
          </Link>
          <Link className={navLinkClass} to="/menu">
            منو
          </Link>
          <Link className={navLinkClass} to="/about">
            درباره ما
          </Link>
          <Link className={navLinkClass} to="/about">
            قوانین و مقررات
          </Link>
        </nav>

        <ul className="flex max-w-full flex-col items-center gap-1 text-sm sm:flex-row sm:flex-wrap sm:justify-center sm:gap-x-4">
          <li className="text-sage">تهران، خیابان ولیعصر، پلاک ۱۲</li>
          <li>
            <a className={contactLinkClass} href="tel:+982191234567">
              ۰۲۱-۹۱۲۳۴۵۶۷
            </a>
          </li>
          <li className="max-w-full">
            <a
              className="inline-block min-h-11 max-w-full break-all rounded-control px-1 py-2.5 text-sm leading-6 text-sage underline-offset-4 transition-colors hover:text-ivory hover:underline"
              href="mailto:hello@parsian-restaurant.example"
            >
              hello@parsian-restaurant.example
            </a>
          </li>
        </ul>

        <button
          type="button"
          className="inline-flex min-h-11 items-center justify-center rounded-full bg-[#2C6B4A] px-6 text-sm font-bold text-ivory ring-1 ring-ivory/25 transition-colors hover:bg-[#347856]"
        >
          عضویت در خبرنامه
        </button>
        <p className="max-w-md text-xs leading-6 text-sage/90">
          دکمه خبرنامه نمایشی است و به سرویس عضویت متصل نیست. © {COPYRIGHT_YEAR}{' '}
          {restaurantName}
        </p>
      </div>
    </footer>
  )
}

export default Footer
