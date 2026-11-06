import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { restaurantName } from '../data/homeSampleData'

const navItems = [
  { to: '/', label: 'خانه', end: true },
  { to: '/menu', label: 'منو' },
  { to: '/about', label: 'درباره ما' },
]

const linkClass = ({ isActive }) =>
  [
    'rounded-full px-3.5 py-2 text-sm font-medium transition-colors',
    isActive
      ? 'bg-forest text-ivory'
      : 'text-muted hover:bg-sage/70 hover:text-forest',
  ].join(' ')

function Header() {
  const [menuOpen, setMenuOpen] = useState(false)

  return (
    <header className="sticky top-0 z-40 border-b border-forest/8 bg-cream/95 shadow-[0_1px_0_rgba(36,53,43,0.04)] backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3.5 md:px-6">
        <Link
          to="/"
          className="text-lg font-extrabold tracking-tight text-forest md:text-xl"
          onClick={() => setMenuOpen(false)}
        >
          {restaurantName}
        </Link>

        <nav
          className="hidden items-center gap-1 md:flex"
          aria-label="منوی اصلی"
        >
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={linkClass}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          <Link
            to="/cart"
            className="inline-flex items-center gap-1.5 rounded-full border border-forest/12 bg-ivory px-3 py-2 text-sm font-medium text-forest transition-colors hover:bg-sage/60"
            aria-label="سبد خرید"
          >
            <CartIcon />
            <span className="hidden sm:inline">سبد خرید</span>
          </Link>
          <Link
            to="/login"
            className="hidden rounded-full border border-forest/12 bg-ivory px-4 py-2 text-sm font-medium text-forest transition-colors hover:bg-sage/60 sm:inline-flex"
          >
            حساب کاربری
          </Link>
          <button
            type="button"
            className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-forest/12 bg-ivory text-forest md:hidden"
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
          className="border-t border-forest/8 bg-cream px-4 py-3 md:hidden"
        >
          <nav className="flex flex-col gap-1" aria-label="منوی موبایل">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={linkClass}
                onClick={() => setMenuOpen(false)}
              >
                {item.label}
              </NavLink>
            ))}
            <Link
              to="/login"
              className="rounded-full bg-forest px-3 py-2.5 text-center text-sm font-medium text-ivory"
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
