import { useRef, useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import BrandLogo from '../components/BrandLogo'
import Alert from '../components/ui/Alert'
import Button from '../components/ui/Button'
import FormField from '../components/ui/FormField'
import Input from '../components/ui/Input'
import heroFeast from '../assets/illustrations/hero-feast.svg'
import { benefits, restaurantName, restaurantSlogan } from '../data/homeSampleData'
import { ApiError } from '../services/api'
import { useAuthSession } from '../context/AuthSessionContext'
import { login } from '../services/auth'
import { carryAuthState, resolveReturnPath } from '../utils/authNavigation'

function resolveLoginError(error) {
  if (error instanceof ApiError) {
    if (error.code === 'NETWORK_ERROR' || error.status === 0) {
      return 'خطا در برقراری ارتباط با سرور. اتصال اینترنت را بررسی کنید.'
    }
    if (error.status === 429 || error.code === 'TOO_MANY_REQUESTS') {
      return 'تعداد تلاش‌های ورود بیش از حد مجاز است. کمی بعد دوباره تلاش کنید.'
    }
    if (error.status === 401 || error.code === 'UNAUTHORIZED') {
      return 'نام کاربری یا رمز عبور نادرست است.'
    }
    if (error.status === 400 && error.details) {
      const parts = Object.values(error.details).flatMap((value) => {
        if (Array.isArray(value)) return value.map(String)
        if (value == null) return []
        return [String(value)]
      })
      if (parts.length > 0) {
        // Prefer Persian UX copy over raw DRF English field text.
        if (/username|password|credentials|no active account/i.test(parts.join(' '))) {
          return 'نام کاربری یا رمز عبور نادرست است.'
        }
        return 'اطلاعات واردشده معتبر نیست. لطفاً دوباره بررسی کنید.'
      }
    }
    return 'ورود ناموفق بود. لطفاً دوباره تلاش کنید.'
  }
  return 'ورود ناموفق بود. لطفاً دوباره تلاش کنید.'
}

function BenefitIcon({ type }) {
  const common = {
    width: 18,
    height: 18,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: '1.7',
    'aria-hidden': true,
  }

  if (type === 'pay') {
    return (
      <svg {...common}>
        <rect x="3" y="6" width="18" height="12" rx="2" />
        <path d="M3 10h18" />
      </svg>
    )
  }
  if (type === 'delivery') {
    return (
      <svg {...common}>
        <path d="M3 7h11v10H3zM14 10h4l3 3v4h-7" />
        <circle cx="7" cy="18" r="1.5" />
        <circle cx="17" cy="18" r="1.5" />
      </svg>
    )
  }
  if (type === 'support') {
    return (
      <svg {...common}>
        <path d="M12 3a7 7 0 0 0-7 7v2a3 3 0 0 0 3 3h1v-5H6a6 6 0 0 1 12 0h-3v5h1a3 3 0 0 0 3-3v-2a7 7 0 0 0-7-7Z" />
      </svg>
    )
  }
  return (
    <svg {...common}>
      <path d="m12 3 2.2 4.5L19 8.2l-3.5 3.4.8 4.9L12 14.8 7.7 16.5l.8-4.9L5 8.2l4.8-.7L12 3Z" />
    </svg>
  )
}

function LoginPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const { isAuthenticated } = useAuthSession()
  const returnTo = resolveReturnPath(location.state?.from)
  const submittingRef = useRef(false)

  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [fieldErrors, setFieldErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const signupSuccess = Boolean(location.state?.signupSuccess)

  if (isAuthenticated) {
    return <Navigate to={returnTo} replace />
  }

  const validate = () => {
    const next = {}
    const trimmedUser = username.trim()
    if (!trimmedUser) {
      next.username = 'نام کاربری را وارد کنید.'
    }
    if (!password) {
      next.password = 'رمز عبور را وارد کنید.'
    } else if (password.length < 8) {
      next.password = 'رمز عبور باید حداقل ۸ نویسه باشد.'
    }
    setFieldErrors(next)
    return Object.keys(next).length === 0
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    if (submittingRef.current) return

    setFormError('')
    if (!validate()) return

    submittingRef.current = true
    setSubmitting(true)

    try {
      await login({
        username: username.trim(),
        password,
      })
      navigate(returnTo, { replace: true })
    } catch (error) {
      setFormError(resolveLoginError(error))
    } finally {
      submittingRef.current = false
      setSubmitting(false)
    }
  }

  return (
    <div className="relative min-h-screen overflow-x-clip bg-cream text-ink">
      <div
        aria-hidden="true"
        className="persian-motif pointer-events-none absolute inset-0 opacity-30"
      />

      {/*
        Physical panel positions follow the approved mock (brand LEFT, form RIGHT).
        The grid uses dir=ltr so document RTL does not swap columns; each panel
        restores dir=rtl for Persian copy.
        Mobile: form first (order-1) for quick access; brand below.
      */}
      <div
        dir="ltr"
        className="relative grid min-h-screen w-full lg:grid-cols-2"
      >
        {/* Brand panel — physical LEFT on desktop */}
        <section
          dir="rtl"
          className="relative order-2 flex flex-col justify-between overflow-hidden bg-forest px-6 py-8 text-ivory sm:px-8 sm:py-10 lg:order-1 lg:min-h-screen lg:px-10 lg:py-12"
        >
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_30%_20%,rgba(217,154,69,0.22),transparent_55%),linear-gradient(160deg,rgba(15,40,30,0.2),rgba(15,40,30,0.75))]"
          />
          <img
            src={heroFeast}
            alt=""
            aria-hidden="true"
            className="pointer-events-none absolute inset-x-0 bottom-0 h-[58%] w-full object-cover object-bottom opacity-55 mix-blend-luminosity lg:h-[62%]"
          />
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 bg-gradient-to-t from-forest via-forest/55 to-forest/30"
          />

          <div className="relative z-10 flex items-center gap-3">
            <BrandLogo className="h-12 w-12 shrink-0 ring-1 ring-accent/40" />
            <div className="min-w-0">
              <p className="truncate text-lg font-extrabold tracking-tight text-ivory">
                {restaurantName}
              </p>
              <p className="truncate text-xs font-medium text-sage">
                {restaurantSlogan}
              </p>
            </div>
          </div>

          <div className="relative z-10 mt-10 max-w-md space-y-4 lg:mt-0 lg:mb-16">
            <h1 className="text-h1-sm font-extrabold leading-snug sm:text-h1">
              به{' '}
              <span className="text-accent">رستوران پارسیان</span>{' '}
              خوش آمدید
            </h1>
            <p className="text-sm leading-7 text-sage/95 sm:text-base">
              لذت طعم‌های اصیل ایرانی در فضایی دلنشین
            </p>
            <Link
              to="/menu"
              className="inline-flex min-h-11 items-center gap-2 rounded-full border border-accent/50 bg-forest/40 px-5 text-sm font-semibold text-ivory transition-colors hover:border-accent hover:bg-forest/60"
            >
              مشاهده منو
              <span aria-hidden="true" className="text-accent">
                ←
              </span>
            </Link>
          </div>

          <ul className="relative z-10 mt-10 grid grid-cols-2 gap-3 text-[11px] text-sage sm:text-xs lg:hidden">
            {benefits.slice(0, 4).map((item) => (
              <li
                key={item.id}
                className="flex items-center gap-2 rounded-full border border-ivory/10 bg-forest/50 px-3 py-2"
              >
                <span className="text-accent">
                  <BenefitIcon type={item.icon} />
                </span>
                <span>{item.title}</span>
              </li>
            ))}
          </ul>
        </section>

        {/* Form panel — physical RIGHT on desktop */}
        <section
          dir="rtl"
          className="relative order-1 flex flex-col justify-center bg-cream px-4 py-10 sm:px-8 lg:order-2 lg:px-12 lg:py-12"
        >
          <div className="mx-auto w-full max-w-md">
            <div className="rounded-card border border-border bg-surface-elevated p-6 shadow-overlay sm:p-8">
              <header className="mb-6 space-y-2 text-right">
                <h2 className="text-2xl font-extrabold text-forest">
                  ورود به حساب کاربری
                </h2>
                <p className="text-sm leading-7 text-muted">
                  برای ورود به حساب خود، اطلاعات زیر را وارد کنید
                </p>
              </header>

              {signupSuccess ? (
                <Alert tone="success" className="mb-4">
                  ثبت‌نام با موفقیت انجام شد. اکنون می‌توانید وارد شوید.
                </Alert>
              ) : null}

              <form className="space-y-4" onSubmit={handleSubmit} noValidate>
                <FormField
                  id="login-username"
                  label="نام کاربری"
                  error={fieldErrors.username}
                >
                  {(field) => (
                    <div className="relative">
                      <Input
                        {...field}
                        name="username"
                        type="text"
                        autoComplete="username"
                        value={username}
                        onChange={(event) => {
                          setUsername(event.target.value)
                          if (fieldErrors.username) {
                            setFieldErrors((prev) => ({ ...prev, username: undefined }))
                          }
                        }}
                        disabled={submitting}
                        className="pr-11"
                        placeholder="نام کاربری"
                      />
                      <span
                        className="pointer-events-none absolute inset-y-0 right-3 flex items-center text-text-muted"
                        aria-hidden="true"
                      >
                        <UserIcon />
                      </span>
                    </div>
                  )}
                </FormField>

                <FormField
                  id="login-password"
                  label="رمز عبور"
                  error={fieldErrors.password}
                >
                  {(field) => (
                    <div className="relative">
                      <Input
                        {...field}
                        name="password"
                        type={showPassword ? 'text' : 'password'}
                        autoComplete="current-password"
                        value={password}
                        onChange={(event) => {
                          setPassword(event.target.value)
                          if (fieldErrors.password) {
                            setFieldErrors((prev) => ({ ...prev, password: undefined }))
                          }
                        }}
                        disabled={submitting}
                        className="py-2 pr-11 pl-12"
                        placeholder="رمز عبور"
                      />
                      <span
                        className="pointer-events-none absolute inset-y-0 right-3 flex items-center text-text-muted"
                        aria-hidden="true"
                      >
                        <LockIcon />
                      </span>
                      <button
                        type="button"
                        className="absolute inset-y-0 left-1 my-auto inline-flex size-11 items-center justify-center rounded-full text-text-muted hover:bg-secondary hover:text-primary"
                        onClick={() => setShowPassword((value) => !value)}
                        aria-label={
                          showPassword ? 'مخفی کردن رمز عبور' : 'نمایش رمز عبور'
                        }
                        disabled={submitting}
                      >
                        {showPassword ? <EyeOffIcon /> : <EyeIcon />}
                      </button>
                    </div>
                  )}
                </FormField>

                {formError ? <Alert tone="error">{formError}</Alert> : null}

                <Button type="submit" loading={submitting} className="w-full">
                  ورود به حساب
                </Button>
              </form>

              <div className="my-6 flex items-center gap-3 text-xs text-muted">
                <span className="h-px flex-1 bg-forest/10" />
                یا
                <span className="h-px flex-1 bg-forest/10" />
              </div>

              <p className="text-center text-sm text-muted">
                حساب کاربری ندارید؟{' '}
                <Link
                  to="/register"
                  state={carryAuthState(location.state)}
                  className="font-semibold text-primary underline decoration-primary/40 underline-offset-4 hover:decoration-primary"
                >
                  ثبت‌نام کنید
                </Link>
              </p>
            </div>

            <ul className="mt-8 hidden grid-cols-4 gap-2 lg:grid">
              {benefits.slice(0, 4).map((item) => (
                <li
                  key={item.id}
                  className="flex flex-col items-center gap-1.5 rounded-2xl border border-forest/8 bg-ivory/80 px-2 py-3 text-center"
                >
                  <span className="text-forest">
                    <BenefitIcon type={item.icon} />
                  </span>
                  <span className="text-[11px] font-medium text-muted">
                    {item.title}
                  </span>
                </li>
              ))}
            </ul>

            <p className="mt-6 text-center text-xs text-muted">
              <Link to="/" className="hover:text-forest">
                بازگشت به صفحه اصلی
              </Link>
            </p>
          </div>
        </section>
      </div>
    </div>
  )
}

function UserIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <circle cx="12" cy="8" r="3.5" />
      <path d="M5.5 19a6.5 6.5 0 0 1 13 0" />
    </svg>
  )
}

function LockIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <rect x="5" y="11" width="14" height="10" rx="2" />
      <path d="M8 11V8a4 4 0 0 1 8 0v3" />
    </svg>
  )
}

function EyeIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" />
      <circle cx="12" cy="12" r="2.5" />
    </svg>
  )
}

function EyeOffIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <path d="M3 3l18 18" />
      <path d="M10.6 10.6a2.5 2.5 0 0 0 3.4 3.4" />
      <path d="M9.9 5.2A11 11 0 0 1 12 5c6.5 0 10 7 10 7a18 18 0 0 1-4.2 4.8" />
      <path d="M6.1 6.1C3.9 7.8 2 12 2 12s3.5 7 10 7a10 10 0 0 0 4.2-.9" />
    </svg>
  )
}

export default LoginPage
