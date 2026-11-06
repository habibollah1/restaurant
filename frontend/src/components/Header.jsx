import { useEffect, useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { useCart } from '../context/CartContext'
import BrandLogo from './BrandLogo'
import { restaurantName, restaurantSlogan } from '../data/homeSampleData'

const navItems = [
  { to: '/', label: 'صفحه اصلی', end: true, type: 'nav' },
  { to: '/menu', label: 'منو', type: 'nav' },
  { to: '/about', label: 'درباره ما', type: 'nav' },
  { to: '/about', label: 'قوانین و مقررات', type: 'link' },
  { to: '/#contact', label: 'تماس با ما', type: 'hash' },
]

const linkClass = ({ isActive }) =>
  [
    'rounded-full px-3 py-2 text-sm font-medium transition-colors whitespace-nowrap',
    isActive
      ? 'bg-forest text-ivory'
      : 'text-muted hover:bg-sage/70 hover:text-forest',
  ].join(' ')

const plainLinkClass =
  'rounded-full px-3 py-2 text-sm font-medium text-muted transition-colors hover:bg-sage/70 hover:text-forest whitespace-nowrap'

function Header() {
  const { itemCount } = useCart()
  const [menuOpen, setMenuOpen] = useState(false)
  const badgeLabel = itemCount > 0 ? itemCount.toLocaleString('fa-IR') : null

  useEffect(() => {
    if (!menuOpen) return undefined
    const onKey = (event) => {
      if (event.key === 'Escape') setMenuOpen(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [menuOpen])

  return (
    <header className="sticky top-0 z-40 border-b border-forest/8 bg-cream/95 shadow-[0_1px_0_rgba(36,53,43,0.04)] backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-3 md:gap-4 md:px-6 md:py-3.5">
        <Link
          to="/"
          className="flex min-w-0 items-center gap-2.5"
          onClick={() => setMenuOpen(false)}
        >
          <BrandLogo className="h-10 w-10 shrink-0" />
          <span className="min-w-0">
            <span className="block truncate text-base font-extrabold tracking-tight text-forest md:text-lg">
              {restaurantName}
            </span>
            <span className="hidden truncate text-[11px] text-muted sm:block">
              {restaurantSlogan}
            </span>
          </span>
        </Link>

        <nav
          className="hidden items-center gap-0.5 lg:flex"
          aria-label="منوی اصلی"
        >
          {navItems.map((item) => {
            if (item.type === 'hash') {
              return (
                <a key={item.label} href={item.to} className={plainLinkClass}>
                  {item.label}
                </a>
              )
            }
            if (item.type === 'link') {
              return (
                <Link key={item.label} to={item.to} className={plainLinkClass}>
                  {item.label}
                </Link>
              )
            }
            return (
              <NavLink
                key={item.label}
                to={item.to}
                end={item.end}
                className={linkClass}
              >
                {item.label}
              </NavLink>
            )
          })}
        </nav>

        <div className="flex shrink-0 items-center gap-2">
          <Link
            to="/cart"
            className="relative inline-flex items-center gap-1.5 rounded-full border border-forest/12 bg-ivory px-3 py-2 text-sm font-medium text-forest transition-colors hover:bg-sage/60"
            aria-label={
              badgeLabel ? `سبد خرید، ${badgeLabel} قلم` : 'سبد خرید'
            }
          >
            <CartIcon />
            <span className="hidden sm:inline">سبد خرید</span>
            {badgeLabel ? (
              <span className="absolute -top-1.5 -left-1.5 inline-flex min-h-5 min-w-5 items-center justify-center rounded-full bg-accent px-1 text-[10px] font-bold text-ink">
                {badgeLabel}
              </span>
            ) : null}
          </Link>
          <Link
            to="/login"
            className="hidden rounded-full border border-forest/12 bg-ivory px-4 py-2 text-sm font-medium text-forest transition-colors hover:bg-sage/60 md:inline-flex"
          >
            حساب کاربری
          </Link>
          <button
            type="button"
            className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-forest/12 bg-ivory text-forest lg:hidden"
            aria-expanded={menuOpen}
            aria-controls="mobile-nav"
            aria-label={menuOpen ? 'بستن منو' : 'باز کردن منو'}
            onClick={() => setMenuOpen((open) => !open)}
          >
            <span aria-hidden="true" className="text-lg leading-none">
              {menuOpen ? '×' : '☰'}
            </span>
          </button>
        </div>
      </div>

      {menuOpen ? (
        <div
          id="mobile-nav"
          className="border-t border-forest/8 bg-cream px-4 py-3 lg:hidden"
        >
          <nav className="flex flex-col gap-1" aria-label="منوی موبایل">
            {navItems.map((item) => {
              if (item.type === 'hash') {
                return (
                  <a
                    key={item.label}
                    href={item.to}
                    className={`${plainLinkClass} px-3.5 py-2.5`}
                    onClick={() => setMenuOpen(false)}
                  >
                    {item.label}
                  </a>
                )
              }
              if (item.type === 'link') {
                return (
                  <Link
                    key={item.label}
                    to={item.to}
                    className={`${plainLinkClass} px-3.5 py-2.5`}
                    onClick={() => setMenuOpen(false)}
                  >
                    {item.label}
                  </Link>
                )
              }
              return (
                <NavLink
                  key={item.label}
                  to={item.to}
                  end={item.end}
                  className={linkClass}
                  onClick={() => setMenuOpen(false)}
                >
                  {item.label}
                </NavLink>
              )
            })}
            <Link
              to="/login"
              className="mt-1 rounded-full bg-forest px-3 py-2.5 text-center text-sm font-medium text-ivory"
              onClick={() => setMenuOpen(false)}
            >
              حساب کاربری
            </Link>
          </nav>
        </div>
      ) : null}
    </header>
  )
}

function CartIcon() {
  return (
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      aria-hidden="true"
    >
      <path d="M6 6h15l-1.5 9h-12z" />
      <path d="M6 6 5 3H2" />
      <circle cx="9" cy="20" r="1.2" />
      <circle cx="18" cy="20" r="1.2" />
    </svg>
  )
}

export default Header
