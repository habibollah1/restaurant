import { useEffect, useRef, useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { useAuthSession } from '../context/AuthSessionContext'
import { useCart } from '../context/CartContext'
import BrandLogo from './BrandLogo'
import { restaurantName, restaurantSlogan } from '../data/homeSampleData'
import { getCurrentUser, logout } from '../services/auth'

const navItems = [
  { to: '/', label: 'صفحه اصلی', end: true, type: 'nav' },
  { to: '/menu', label: 'منو', type: 'nav' },
  { to: '/about', label: 'درباره ما', type: 'nav' },
  { to: '/about', label: 'قوانین و مقررات', type: 'link' },
  { to: '/#contact', label: 'تماس با ما', type: 'hash' },
]

const linkClass = ({ isActive }) =>
  [
    'inline-flex min-h-11 min-w-11 items-center justify-center rounded-full px-3 text-sm font-medium transition-colors whitespace-nowrap',
    isActive
      ? 'bg-forest text-ivory'
      : 'text-muted hover:bg-sage/70 hover:text-forest',
  ].join(' ')

const plainLinkClass =
  'inline-flex min-h-11 min-w-11 items-center justify-center rounded-full px-3 text-sm font-medium text-muted transition-colors hover:bg-sage/70 hover:text-forest whitespace-nowrap'

function Header() {
  const { itemCount } = useCart()
  const { isAuthenticated, subject } = useAuthSession()
  const [menuOpen, setMenuOpen] = useState(false)
  const [profile, setProfile] = useState({ subject: null, label: '' })
  const [loggingOut, setLoggingOut] = useState(false)
  const loggingOutRef = useRef(false)
  const badgeLabel = itemCount > 0 ? itemCount.toLocaleString('fa-IR') : null
  const accountLabel =
    isAuthenticated && profile.subject === subject ? profile.label : ''

  useEffect(() => {
    if (!isAuthenticated) return undefined

    const controller = new AbortController()
    let alive = true
    const requestedSubject = subject

    ;(async () => {
      try {
        const user = await getCurrentUser({ signal: controller.signal })
        if (!alive || controller.signal.aborted) return
        const label =
          (typeof user?.username === 'string' && user.username.trim()) ||
          (typeof user?.first_name === 'string' && user.first_name.trim()) ||
          'حساب من'
        setProfile({ subject: requestedSubject, label })
      } catch {
        if (!alive || controller.signal.aborted) return
        setProfile({ subject: requestedSubject, label: 'حساب من' })
      }
    })()

    return () => {
      alive = false
      controller.abort()
    }
  }, [isAuthenticated, subject])

  useEffect(() => {
    if (!menuOpen) return undefined
    const onKey = (event) => {
      if (event.key === 'Escape') setMenuOpen(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [menuOpen])

  const handleLogout = async () => {
    if (loggingOutRef.current) return
    loggingOutRef.current = true
    setLoggingOut(true)
    try {
      await logout()
    } finally {
      loggingOutRef.current = false
      setLoggingOut(false)
      setMenuOpen(false)
    }
  }

  return (
    <header className="sticky top-0 z-40 border-b border-forest/8 bg-cream/95 shadow-[0_1px_0_rgba(36,53,43,0.04)] backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-3 md:gap-4 md:px-6 md:py-3.5">
        <Link
          to="/"
          className="flex min-h-11 min-w-11 items-center gap-2.5"
          onClick={() => setMenuOpen(false)}
        >
          <BrandLogo className="h-11 w-11 shrink-0" />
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
            className="relative inline-flex min-h-11 min-w-11 items-center justify-center gap-1.5 rounded-full border border-forest/12 bg-ivory px-3 text-sm font-medium text-forest transition-colors hover:bg-sage/60"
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

          {isAuthenticated ? (
            <div className="hidden items-center gap-2 md:flex">
              <Link
                to="/profile"
                className="inline-flex min-h-11 max-w-[9rem] items-center truncate rounded-full border border-border-strong bg-surface px-3 text-sm font-medium text-primary hover:bg-secondary"
                title={accountLabel || 'پروفایل'}
              >
                {accountLabel || 'پروفایل'}
              </Link>
              <button
                type="button"
                className="inline-flex min-h-11 items-center rounded-full border border-border-strong bg-background px-4 text-sm font-semibold text-primary hover:bg-secondary disabled:bg-disabled disabled:text-disabled-text"
                onClick={handleLogout}
                disabled={loggingOut}
              >
                {loggingOut ? 'خروج…' : 'خروج'}
              </button>
            </div>
          ) : (
            <Link
              to="/login"
              className="hidden min-h-11 items-center rounded-full border border-border-strong bg-surface px-4 text-sm font-medium text-primary hover:bg-secondary md:inline-flex"
            >
              ورود
            </Link>
          )}

          <button
            type="button"
            className="inline-flex h-11 w-11 items-center justify-center rounded-full border border-border-strong bg-surface text-primary lg:hidden"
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
                    className={`${plainLinkClass} w-full justify-start px-3.5`}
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
                    className={`${plainLinkClass} w-full justify-start px-3.5`}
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
                  className={(state) => `${linkClass(state)} w-full justify-start px-3.5`}
                  onClick={() => setMenuOpen(false)}
                >
                  {item.label}
                </NavLink>
              )
            })}

            {isAuthenticated ? (
              <>
                <p className="mt-2 px-3.5 text-xs text-muted">
                  وارد شده به‌عنوان{' '}
                  <span className="font-semibold text-forest">
                    {accountLabel || 'کاربر'}
                  </span>
                </p>
                <Link
                  to="/profile"
                  className={`${plainLinkClass} w-full justify-start px-3.5`}
                  onClick={() => setMenuOpen(false)}
                >
                  پروفایل
                </Link>
                <button
                  type="button"
                  className="mt-1 inline-flex min-h-11 w-full items-center justify-center rounded-full border border-accent/35 bg-ivory px-3 text-center text-sm font-semibold text-forest disabled:opacity-50"
                  onClick={handleLogout}
                  disabled={loggingOut}
                >
                  {loggingOut ? 'در حال خروج…' : 'خروج از حساب'}
                </button>
              </>
            ) : (
              <Link
                to="/login"
                className="mt-1 inline-flex min-h-11 w-full items-center justify-center rounded-full bg-forest px-3 text-center text-sm font-medium text-ivory"
                onClick={() => setMenuOpen(false)}
              >
                ورود به حساب
              </Link>
            )}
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
