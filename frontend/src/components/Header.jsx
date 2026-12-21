import { useEffect, useRef, useState } from 'react'
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { useAuthSession } from '../context/AuthSessionContext'
import { useCart } from '../context/CartContext'
import BrandLogo from './BrandLogo'
import { restaurantName } from '../data/homeSampleData'
import { getCurrentUser, logout } from '../services/auth'

const navItems = [
  { to: '/', label: 'صفحه اصلی', end: true, type: 'nav' },
  { to: '/menu', label: 'منو', type: 'nav' },
  { hash: '#footer-about', label: 'درباره ما', type: 'hash' },
  { hash: '#footer-terms', label: 'قوانین و مقررات', type: 'hash' },
  { hash: '#contact', label: 'تماس با ما', type: 'hash' },
]

function navLinkClass({ isActive }) {
  return [
    'relative inline-flex min-h-11 items-center justify-center px-3 pb-0.5 text-sm font-medium whitespace-nowrap transition-colors',
    isActive
      ? 'text-ink after:absolute after:inset-x-2 after:bottom-0 after:h-0.5 after:rounded-full after:bg-forest'
      : 'text-muted hover:text-forest',
  ].join(' ')
}

const plainNavClass =
  'inline-flex min-h-11 items-center justify-center px-3 text-sm font-medium whitespace-nowrap text-muted transition-colors hover:text-forest'

function Header() {
  const { itemCount } = useCart()
  const { isAuthenticated, subject } = useAuthSession()
  const location = useLocation()
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)
  const [profile, setProfile] = useState({ subject: null, label: '' })
  const [loggingOut, setLoggingOut] = useState(false)
  const loggingOutRef = useRef(false)
  const badgeLabel = itemCount > 0 ? itemCount.toLocaleString('fa-IR') : null
  const accountHref = isAuthenticated ? '/profile' : '/login'
  const accountLabel = isAuthenticated ? 'حساب کاربری' : 'ورود'
  function footerLinkTarget(hash) {
    return { pathname: location.pathname, hash }
  }

  function scrollToFooterSection(event, hash) {
    setMenuOpen(false)
    if (location.hash !== hash) return

    const target = document.getElementById(hash.slice(1))
    if (!target) return

    event.preventDefault()
    target.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  useEffect(() => {
    if (!isAuthenticated) {
      setProfile({ subject: null, label: '' })
      return undefined
    }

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

  useEffect(() => {
    setMenuOpen(false)
  }, [location.pathname, location.hash])

  const handleLogout = async () => {
    if (loggingOutRef.current) return
    loggingOutRef.current = true
    setLoggingOut(true)
    try {
      await logout()
      navigate('/', { replace: true })
    } finally {
      loggingOutRef.current = false
      setLoggingOut(false)
      setMenuOpen(false)
    }
  }

  return (
    <header className="sticky top-0 z-40 border-b border-forest/10 bg-cream">
      <div className="mx-auto flex min-h-[5rem] max-w-[87.5rem] items-center justify-between gap-3 px-4 py-2 md:min-h-[5.5rem] md:grid md:grid-cols-[1fr_auto_1fr] md:items-center md:gap-4 md:px-6 lg:gap-6">
        <Link
          to="/"
          className="flex min-h-11 min-w-0 items-center gap-3"
          onClick={() => setMenuOpen(false)}
        >
          <BrandLogo className="h-11 w-11 shrink-0 sm:h-12 sm:w-12" />
          <span className="min-w-0 leading-tight">
            <span className="block truncate text-lg font-extrabold text-ink sm:text-xl md:text-2xl">
              {restaurantName}
            </span>
            <span className="block truncate text-[0.7rem] font-medium text-forest/75 sm:text-xs">
              طعم اصیل ایرانی
            </span>
          </span>
        </Link>

        <nav
          className="hidden items-center justify-center gap-0.5 md:flex"
          aria-label="منوی اصلی"
        >
          {navItems.map((item) => {
            if (item.type === 'hash') {
              return (
                <Link
                  key={item.label}
                  to={footerLinkTarget(item.hash)}
                  onClick={(event) => scrollToFooterSection(event, item.hash)}
                  className={[
                    plainNavClass,
                    'relative pb-0.5',
                    location.hash === item.hash
                      ? 'text-ink after:absolute after:inset-x-2 after:bottom-0 after:h-0.5 after:rounded-full after:bg-forest'
                      : '',
                  ].join(' ')}
                >
                  {item.label}
                </Link>
              )
            }
            if (item.type === 'link') {
              return (
                <Link key={item.label} to={item.to} className={plainNavClass}>
                  {item.label}
                </Link>
              )
            }
            return (
              <NavLink
                key={item.label}
                to={item.to}
                end={item.end}
                className={navLinkClass}
              >
                {item.label}
              </NavLink>
            )
          })}
        </nav>

        <div className="flex shrink-0 items-center justify-end gap-1.5 sm:gap-2">
          <Link
            to="/cart"
            className="relative inline-flex min-h-11 min-w-11 items-center justify-center gap-2 rounded-xl border border-forest/10 bg-ivory px-3 text-sm font-medium text-ink transition-colors hover:border-forest/20 sm:min-w-0 sm:px-4"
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

          <div className="flex items-center gap-2">
            <Link
              to={accountHref}
              className="hidden min-h-11 items-center gap-1 rounded-lg px-2 text-sm font-medium text-ink transition-colors hover:text-forest sm:inline-flex"
              title={
                isAuthenticated && profile.subject === subject
                  ? profile.label || 'حساب کاربری'
                  : accountLabel
              }
            >
              <UserIcon />
              <span>{accountLabel}</span>
            </Link>

            <Link
              to={accountHref}
              className="inline-flex min-h-11 min-w-11 items-center justify-center rounded-lg text-ink transition-colors hover:text-forest sm:hidden"
              aria-label={accountLabel}
            >
              <UserIcon />
            </Link>

            {isAuthenticated ? (
              <button
                type="button"
                className="inline-flex min-h-11 items-center gap-1 rounded-lg bg-cream px-2 text-sm font-medium text-error transition-colors hover:text-error/80 disabled:opacity-50"
                onClick={handleLogout}
                disabled={loggingOut}
              >
                <LogoutIcon />
                <span>خروج</span>
              </button>
            ) : null}
          </div>

          <button
            type="button"
            className="inline-flex h-11 w-11 items-center justify-center rounded-xl border border-forest/10 bg-ivory text-forest md:hidden"
            aria-expanded={menuOpen}
            aria-controls="mobile-nav"
            aria-label={menuOpen ? 'بستن منو' : 'باز کردن منو'}
            onClick={() => setMenuOpen((open) => !open)}
          >
            <MenuIcon open={menuOpen} />
          </button>
        </div>
      </div>

      {menuOpen ? (
        <div
          id="mobile-nav"
          className="border-t border-forest/10 bg-cream px-4 py-3 md:hidden"
        >
          <nav className="flex flex-col gap-0.5" aria-label="منوی موبایل">
            {navItems.map((item) => {
              if (item.type === 'hash') {
                return (
                  <Link
                    key={item.label}
                    to={footerLinkTarget(item.hash)}
                    className={`${plainNavClass} w-full justify-start rounded-lg px-3`}
                    onClick={(event) => scrollToFooterSection(event, item.hash)}
                  >
                    {item.label}
                  </Link>
                )
              }
              if (item.type === 'link') {
                return (
                  <Link
                    key={item.label}
                    to={item.to}
                    className={`${plainNavClass} w-full justify-start rounded-lg px-3`}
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
                  className={(state) =>
                    `${navLinkClass(state)} w-full justify-start rounded-lg px-3`
                  }
                  onClick={() => setMenuOpen(false)}
                >
                  {item.label}
                </NavLink>
              )
            })}

            {isAuthenticated ? (
              <>
                <p className="mt-2 px-3 text-xs text-muted">
                  وارد شده به‌عنوان{' '}
                  <span className="font-semibold text-ink">
                    {profile.subject === subject ? profile.label : 'کاربر'}
                  </span>
                </p>
                <Link
                  to="/profile"
                  className={`${plainNavClass} w-full justify-start rounded-lg px-3`}
                  onClick={() => setMenuOpen(false)}
                >
                  پروفایل
                </Link>
                <button
                  type="button"
                  className="mt-1 inline-flex min-h-11 w-full items-center justify-center rounded-xl border border-forest/15 bg-ivory px-3 text-center text-sm font-semibold text-forest disabled:opacity-50"
                  onClick={handleLogout}
                  disabled={loggingOut}
                >
                  {loggingOut ? 'در حال خروج…' : 'خروج از حساب'}
                </button>
              </>
            ) : (
              <Link
                to="/login"
                className="mt-1 inline-flex min-h-11 w-full items-center justify-center rounded-xl border border-forest/15 bg-ivory px-3 text-center text-sm font-medium text-forest"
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

function LogoutIcon() {
  return (
    <svg
      width="18"
      height="18"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      aria-hidden="true"
      className="shrink-0"
    >
      <path d="M10 7V5.8A1.8 1.8 0 0 1 11.8 4h6.4A1.8 1.8 0 0 1 20 5.8v12.4a1.8 1.8 0 0 1-1.8 1.8h-6.4A1.8 1.8 0 0 1 10 18.2V17" strokeLinecap="round" />
      <path d="M4 12h10" strokeLinecap="round" />
      <path d="m7 9-3 3 3 3" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

function UserIcon() {
  return (
    <svg
      width="18"
      height="18"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      aria-hidden="true"
      className="shrink-0"
    >
      <circle cx="12" cy="8" r="3.2" />
      <path d="M5 19c1.4-3 3.8-4.5 7-4.5S17.6 16 19 19" strokeLinecap="round" />
    </svg>
  )
}

function CartIcon() {
  return (
    <svg
      width="18"
      height="18"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      aria-hidden="true"
      className="shrink-0"
    >
      <path d="M6 6h15l-1.5 9h-12z" strokeLinejoin="round" />
      <path d="M6 6 5 3H2" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="9" cy="20" r="1.2" fill="currentColor" stroke="none" />
      <circle cx="18" cy="20" r="1.2" fill="currentColor" stroke="none" />
    </svg>
  )
}

function MenuIcon({ open }) {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      aria-hidden="true"
    >
      {open ? (
        <path d="M6 6l12 12M18 6L6 18" strokeLinecap="round" />
      ) : (
        <>
          <path d="M4 7h16" strokeLinecap="round" />
          <path d="M4 12h16" strokeLinecap="round" />
          <path d="M4 17h16" strokeLinecap="round" />
        </>
      )}
    </svg>
  )
}

export default Header