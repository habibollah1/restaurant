import { useRef, useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import Alert from '../components/ui/Alert'
import Button from '../components/ui/Button'
import FormField from '../components/ui/FormField'
import Input from '../components/ui/Input'
import loginPlate from '../../docs/design-references/login-references.png'
import { restaurantName } from '../data/homeSampleData'
import './login-page.css'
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
  const passwordResetSuccess = Boolean(location.state?.passwordResetSuccess)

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
    <div className="login-page">
      <img
        className="login-page__photo"
        src={loginPlate}
        alt=""
        aria-hidden="true"
      />
      <div className="login-page__shade" aria-hidden="true" />
      <div className="login-page__wash" aria-hidden="true" />
      <LoginPattern />
      <LoginArchitecture />

      <div className="login-page__stage">
        <section className="login-page__brand">
          <Link to="/" className="login-page__logo">
            <LoginMark />
            <span>
              <p className="login-page__brand-name">{restaurantName}</p>
              <p className="login-page__brand-slogan">
                <span aria-hidden="true" />
                طعمی اصیل، تجربه‌ای متفاوت
                <span aria-hidden="true" />
              </p>
            </span>
          </Link>

          <div className="login-page__welcome">
            <h1 className="login-page__title">
              به <span>رستوران پارسیان</span> خوش آمدید
            </h1>
            <p className="login-page__lead">
              لذت طعم‌های اصیل ایرانی در فضایی دلنشین
            </p>
            <Link to="/menu" className="login-page__menu">
              مشاهده منو
              <span aria-hidden="true">←</span>
            </Link>
          </div>

          <ul className="login-page__benefits">
            <li className="login-page__benefit">
              <BenefitIcon type="pay" />
              پرداخت امن
            </li>
            <li className="login-page__benefit">
              <BenefitIcon type="delivery" />
              ارسال سریع
            </li>
            <li className="login-page__benefit">
              <BenefitIcon type="support" />
              پشتیبانی سریع
            </li>
            <li className="login-page__benefit">
              <BenefitIcon type="quality" />
              کیفیت تضمینی
            </li>
          </ul>
        </section>

        <section className="login-page__panel">
          <div className="login-page__card">
              <header className="mb-6 space-y-2 text-right">
                <h2>
                  ورود به حساب کاربری
                </h2>
                <p className="login-page__card-lead">
                  برای ورود به حساب خود، اطلاعات زیر را وارد کنید
                </p>
              </header>

              {signupSuccess ? (
                <Alert tone="success" className="mb-4">
                  ثبت‌نام با موفقیت انجام شد. اکنون می‌توانید وارد شوید.
                </Alert>
              ) : null}

              {passwordResetSuccess ? (
                <Alert tone="success" className="mb-4">
                  رمز عبور با موفقیت تغییر کرد. اکنون می‌توانید وارد شوید.
                </Alert>
              ) : null}

              <form
                id="login-form"
                name="login-form"
                className="space-y-4"
                onSubmit={handleSubmit}
                noValidate
                autoComplete="on"
              >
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
                        autoComplete="section-login username"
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
                        autoComplete="section-login current-password"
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

                <Button
                  type="submit"
                  loading={submitting}
                  className="login-page__submit w-full"
                >
                  ورود به حساب
                </Button>
              </form>

              <p className="mt-4 text-center text-sm text-muted">
                <Link to="/password-reset" className="login-page__register">
                  رمز عبور را فراموش کرده‌اید؟
                </Link>
              </p>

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
                  className="login-page__register"
                >
                  ثبت‌نام کنید
                </Link>
              </p>
            <p className="login-page__home">
              <Link to="/">بازگشت به صفحه اصلی</Link>
            </p>
          </div>
        </section>
      </div>
    </div>
  )
}

function LoginMark() {
  return (
    <svg className="login-page__mark" viewBox="0 0 64 64" fill="none" aria-hidden="true">
      <path d="M32 8c1.2 3.2 3.4 5 6.2 5.4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
      <path d="M14 30c2.2-9.2 9.2-15 18-15s15.8 5.8 18 15" stroke="currentColor" strokeWidth="1.7" />
      <path d="M12 32h40" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
      <path d="M18 32v4.5c0 6.2 6.2 10.5 14 10.5s14-4.3 14-10.5V32" stroke="currentColor" strokeWidth="1.7" />
      <path d="M24 50h16" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  )
}

function LoginPattern() {
  return (
    <svg className="login-page__pattern" viewBox="0 0 80 80" fill="none" aria-hidden="true">
      <path d="M40 8 48 24 66 24 52 36 58 54 40 44 22 54 28 36 14 24 32 24Z" stroke="currentColor" strokeWidth="1.2" />
      <circle cx="40" cy="40" r="28" stroke="currentColor" strokeWidth="1" />
    </svg>
  )
}

function LoginArchitecture() {
  return (
    <svg className="login-page__arch" viewBox="0 0 280 120" fill="none" aria-hidden="true">
      <path d="M18 112V78c0-16 12-28 28-28s28 12 28 28v34" stroke="currentColor" strokeWidth="1.3" />
      <path d="M46 50c0-10 6-18 14-18" stroke="currentColor" strokeWidth="1.2" />
      <path d="M96 112V70h36v42" stroke="currentColor" strokeWidth="1.3" />
      <path d="M104 70c0-14 8-24 20-24s20 10 20 24" stroke="currentColor" strokeWidth="1.3" />
      <path d="M150 112V62c8-18 22-28 40-28s32 10 40 28v50" stroke="currentColor" strokeWidth="1.3" />
      <path d="M176 34c2-8 8-14 14-14s12 6 14 14" stroke="currentColor" strokeWidth="1.2" />
      <path d="M236 112V74h28v38" stroke="currentColor" strokeWidth="1.3" />
      <path d="M8 112h264" stroke="currentColor" strokeWidth="1.2" />
    </svg>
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
