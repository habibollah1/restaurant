import { useRef, useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import BrandLogo from '../components/BrandLogo'
import Button from '../components/ui/Button'
import heroFeast from '../assets/illustrations/hero-feast.svg'
import { restaurantName } from '../data/homeSampleData'
import { ApiError } from '../services/api'
import { useAuthSession } from '../context/AuthSessionContext'
import { register } from '../services/auth'
import { carryAuthState, resolveReturnPath } from '../utils/authNavigation'

const ADDRESS_MAX = 100
/** Django AUTH_PASSWORD_VALIDATORS → MinimumLengthValidator default. */
const PASSWORD_MIN_LENGTH = 8
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

const brandHighlights = [
  { id: 'atmosphere', title: 'محیط دلنشین', icon: 'heart' },
  { id: 'quality', title: 'کیفیت ممتاز', icon: 'diamond' },
  { id: 'food', title: 'غذای اصیل ایرانی', icon: 'cloche' },
]

function translateFieldMessage(field, raw) {
  const text = String(raw || '')
  if (/already exists|unique|taken|duplicate|user with this/i.test(text)) {
    if (field === 'username') return 'این نام کاربری قبلاً ثبت شده است.'
    if (field === 'email') return 'این ایمیل قبلاً ثبت شده است.'
    return 'این مقدار قبلاً ثبت شده است.'
  }
  if (field === 'email' && /valid|enter a valid|invalid/i.test(text)) {
    return 'ایمیل واردشده معتبر نیست.'
  }
  if (field === 'username' && /required|blank|may not be/i.test(text)) {
    return 'نام کاربری را وارد کنید.'
  }
  if (field === 'password') {
    if (/too short|at least|minimum/i.test(text)) {
      return `رمز عبور باید حداقل ${PASSWORD_MIN_LENGTH} نویسه باشد.`
    }
    if (/too common|common/i.test(text)) {
      return 'این رمز عبور بسیار رایج است. رمز دیگری انتخاب کنید.'
    }
    if (/entirely numeric|numeric/i.test(text)) {
      return 'رمز عبور نمی‌تواند فقط عدد باشد.'
    }
    if (/similar|similarity/i.test(text)) {
      return 'رمز عبور به اطلاعات حساب بسیار شبیه است.'
    }
    if (/required|blank/i.test(text)) {
      return 'رمز عبور را وارد کنید.'
    }
    return 'رمز عبور با قوانین سرور سازگار نیست.'
  }
  if (field === 'address') {
    if (/max|at most|no more than|ensure this field has no more/i.test(text)) {
      return `آدرس حداکثر ${ADDRESS_MAX} نویسه می‌تواند باشد.`
    }
    if (/required|blank/i.test(text)) {
      return 'آدرس را وارد کنید.'
    }
    return 'آدرس واردشده معتبر نیست.'
  }
  if (/required|blank|may not be/i.test(text)) {
    return 'این فیلد الزامی است.'
  }
  return null
}

function mapRegisterFieldErrors(details) {
  if (!details || typeof details !== 'object') return {}
  const next = {}
  for (const [field, value] of Object.entries(details)) {
    const parts = Array.isArray(value)
      ? value.map(String)
      : value == null
        ? []
        : [String(value)]
    if (parts.length === 0) continue
    const translated = parts
      .map((part) => translateFieldMessage(field, part))
      .find(Boolean)
    next[field] = translated || 'مقدار این فیلد معتبر نیست.'
  }
  return next
}

function resolveRegisterFormError(error, fieldErrors) {
  if (Object.keys(fieldErrors).length > 0) {
    return 'لطفاً خطاهای مشخص‌شده در فرم را برطرف کنید.'
  }
  if (error instanceof ApiError) {
    if (error.code === 'NETWORK_ERROR' || error.status === 0) {
      return 'خطا در برقراری ارتباط با سرور. اتصال اینترنت را بررسی کنید.'
    }
    if (error.status === 429 || error.code === 'TOO_MANY_REQUESTS') {
      return 'تعداد تلاش‌های ثبت‌نام بیش از حد مجاز است. کمی بعد دوباره تلاش کنید.'
    }
    return 'ثبت‌نام ناموفق بود. لطفاً دوباره تلاش کنید.'
  }
  return 'ثبت‌نام ناموفق بود. لطفاً دوباره تلاش کنید.'
}

function BrandHighlightIcon({ type }) {
  const common = {
    width: 22,
    height: 22,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: '1.6',
    'aria-hidden': true,
  }

  if (type === 'heart') {
    return (
      <svg {...common}>
        <path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.6-7 10-7 10Z" />
      </svg>
    )
  }
  if (type === 'diamond') {
    return (
      <svg {...common}>
        <path d="M3 9.5 7.5 4h9L21 9.5 12 20 3 9.5Z" />
        <path d="M3 9.5h18" />
      </svg>
    )
  }
  return (
    <svg {...common}>
      <path d="M7 11h10v7a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2v-7Z" />
      <path d="M8 11V9a4 4 0 0 1 8 0v2" />
      <path d="M9 7h6" />
    </svg>
  )
}

function RegisterPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const { isAuthenticated } = useAuthSession()
  const returnTo = resolveReturnPath(location.state?.from)
  const submittingRef = useRef(false)

  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [firstName, setFirstName] = useState('')
  const [lastName, setLastName] = useState('')
  const [address, setAddress] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const [fieldErrors, setFieldErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (isAuthenticated) {
    return <Navigate to={returnTo} replace />
  }

  const clearFieldError = (field) => {
    setFieldErrors((prev) => {
      if (!prev[field]) return prev
      const next = { ...prev }
      delete next[field]
      return next
    })
  }

  const passwordMismatchMessage = 'رمز عبور و تکرار آن یکسان نیستند.'

  /** Live match check — frontend-only; never sent to the API. */
  const syncPasswordMatchError = (nextPassword, nextConfirm) => {
    setFieldErrors((prev) => {
      const next = { ...prev }
      if (!nextConfirm) {
        if (next.confirmPassword === passwordMismatchMessage) {
          delete next.confirmPassword
        }
        return next
      }
      if (nextPassword !== nextConfirm) {
        next.confirmPassword = passwordMismatchMessage
      } else {
        delete next.confirmPassword
      }
      return next
    })
  }

  const validate = () => {
    const next = {}
    const trimmedUser = username.trim()
    const trimmedEmail = email.trim()
    const trimmedAddress = address.trim()

    if (!trimmedUser) next.username = 'نام کاربری را وارد کنید.'
    if (!trimmedEmail) next.email = 'ایمیل را وارد کنید.'
    else if (!EMAIL_PATTERN.test(trimmedEmail)) {
      next.email = 'ایمیل واردشده معتبر نیست.'
    }
    if (!trimmedAddress) next.address = 'آدرس را وارد کنید.'
    else if (trimmedAddress.length > ADDRESS_MAX) {
      next.address = `آدرس حداکثر ${ADDRESS_MAX} نویسه می‌تواند باشد.`
    }
    if (!password) next.password = 'رمز عبور را وارد کنید.'
    else if (password.length < PASSWORD_MIN_LENGTH) {
      next.password = `رمز عبور باید حداقل ${PASSWORD_MIN_LENGTH} نویسه باشد.`
    }
    if (!confirmPassword) {
      next.confirmPassword = 'تکرار رمز عبور را وارد کنید.'
    } else if (password !== confirmPassword) {
      next.confirmPassword = passwordMismatchMessage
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
      await register({
        username: username.trim(),
        email: email.trim(),
        password,
        address: address.trim(),
        first_name: firstName.trim(),
        last_name: lastName.trim(),
      })
      navigate('/login', {
        replace: true,
        state: carryAuthState(location.state, { signupSuccess: true }),
      })
    } catch (error) {
      const mapped =
        error instanceof ApiError && error.status === 400
          ? mapRegisterFieldErrors(error.details)
          : {}
      setFieldErrors(mapped)
      setFormError(resolveRegisterFormError(error, mapped))
    } finally {
      submittingRef.current = false
      setSubmitting(false)
    }
  }

  const loginLinkState = carryAuthState(location.state)

  return (
    <div className="relative min-h-screen overflow-x-clip bg-primary text-text">
      <div
        dir="ltr"
        className="relative grid min-h-screen w-full lg:grid-cols-2"
      >
        {/* Brand — physical LEFT */}
        <section
          dir="rtl"
          className="relative order-2 flex flex-col justify-between overflow-hidden bg-forest px-6 py-8 text-ivory sm:px-8 sm:py-10 lg:order-1 lg:min-h-screen lg:px-10 lg:py-12"
        >
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_40%_15%,rgba(217,154,69,0.28),transparent_50%),linear-gradient(165deg,rgba(12,36,28,0.15),rgba(12,36,28,0.82))]"
          />
          <img
            src={heroFeast}
            alt=""
            aria-hidden="true"
            className="pointer-events-none absolute inset-x-0 bottom-0 h-[55%] w-full object-cover object-bottom opacity-60 mix-blend-luminosity lg:h-[60%]"
          />
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 bg-gradient-to-t from-forest via-forest/50 to-forest/25"
          />

          <div className="relative z-10 flex flex-col items-start gap-2">
            <BrandLogo className="h-14 w-14 shrink-0 ring-1 ring-accent/45" />
            <p className="text-xl font-extrabold tracking-tight text-ivory">
              {restaurantName}
            </p>
          </div>

          <div className="relative z-10 mt-10 max-w-lg space-y-5 lg:mt-0 lg:mb-10">
            <h1 className="text-3xl font-extrabold leading-snug sm:text-[2.15rem]">
              به خانواده بزرگ{' '}
              <span className="text-accent">رستوران پارسیان</span> بپیوندید
            </h1>
            <p className="text-sm leading-7 text-sage/95 sm:text-base">
              تجربه‌ای فراموش‌نشدنی از طعم اصیل ایرانی
            </p>

            <ul className="grid grid-cols-3 gap-2 pt-2 sm:gap-3">
              {brandHighlights.map((item) => (
                <li
                  key={item.id}
                  className="flex flex-col items-center gap-2 rounded-2xl border border-accent/25 bg-forest/45 px-2 py-3 text-center backdrop-blur-sm"
                >
                  <span className="text-accent">
                    <BrandHighlightIcon type={item.icon} />
                  </span>
                  <span className="text-[10px] font-semibold leading-4 text-ivory sm:text-[11px]">
                    {item.title}
                  </span>
                </li>
              ))}
            </ul>
          </div>

          <div className="relative z-10 mt-8 h-2 lg:mt-0" aria-hidden="true" />
        </section>

        {/* Form — physical RIGHT */}
        <section
          dir="rtl"
          className="relative order-1 flex flex-col justify-center bg-background px-4 py-8 sm:px-8 lg:order-2 lg:px-12 lg:py-10"
        >
          <div
            aria-hidden="true"
            className="persian-motif pointer-events-none absolute inset-0 opacity-25"
          />

          <div className="relative mx-auto w-full max-w-[26rem]">
            <div className="rounded-card border border-border bg-surface-elevated p-6 shadow-overlay sm:p-8">
              <header className="mb-6 space-y-2 text-center">
                <div
                  aria-hidden="true"
                  className="mx-auto mb-1 text-accent"
                >
                  <GoldOrnament />
                </div>
                <h2 className="text-2xl font-extrabold text-forest">
                  ثبت‌نام در رستوران پارسیان
                </h2>
                <p className="text-sm leading-7 text-muted">
                  برای تجربه بهتر، لطفاً اطلاعات خود را وارد کنید
                </p>
              </header>

              <form
                id="register-form"
                name="register-form"
                className="space-y-4"
                onSubmit={handleSubmit}
                noValidate
                autoComplete="on"
              >
                <Field
                  id="register-username"
                  label="نام کاربری"
                  required
                  value={username}
                  onChange={(value) => {
                    setUsername(value)
                    clearFieldError('username')
                  }}
                  error={fieldErrors.username}
                  disabled={submitting}
                  autoComplete="section-register username"
                  placeholder="نام کاربری"
                  icon={<UserIcon />}
                />

                <Field
                  id="register-email"
                  label="ایمیل"
                  required
                  type="email"
                  value={email}
                  onChange={(value) => {
                    setEmail(value)
                    clearFieldError('email')
                  }}
                  error={fieldErrors.email}
                  disabled={submitting}
                  autoComplete="section-register email"
                  placeholder="ایمیل"
                  icon={<MailIcon />}
                />

                <Field
                  id="register-first-name"
                  label="نام"
                  value={firstName}
                  onChange={setFirstName}
                  disabled={submitting}
                  autoComplete="section-register given-name"
                  placeholder="نام"
                  icon={<UserIcon />}
                />

                <Field
                  id="register-last-name"
                  label="نام خانوادگی"
                  value={lastName}
                  onChange={setLastName}
                  disabled={submitting}
                  autoComplete="section-register family-name"
                  placeholder="نام خانوادگی"
                  icon={<UserIcon />}
                />

                <Field
                  id="register-address"
                  label="آدرس"
                  required
                  value={address}
                  onChange={(value) => {
                    setAddress(value)
                    clearFieldError('address')
                  }}
                  error={fieldErrors.address}
                  disabled={submitting}
                  autoComplete="section-register street-address"
                  placeholder="آدرس"
                  icon={<PinIcon />}
                  maxLength={ADDRESS_MAX}
                  hint={`${address.trim().length.toLocaleString('fa-IR')} / ${ADDRESS_MAX.toLocaleString('fa-IR')}`}
                />

                <PasswordField
                  id="register-password"
                  label="رمز عبور"
                  required
                  value={password}
                  show={showPassword}
                  onToggleShow={() => setShowPassword((value) => !value)}
                  onChange={(value) => {
                    setPassword(value)
                    clearFieldError('password')
                    syncPasswordMatchError(value, confirmPassword)
                  }}
                  error={fieldErrors.password}
                  disabled={submitting}
                  placeholder="رمز عبور"
                />

                <PasswordField
                  id="register-confirm-password"
                  name="confirmPassword"
                  label="تکرار رمز عبور"
                  required
                  value={confirmPassword}
                  show={showConfirmPassword}
                  onToggleShow={() =>
                    setShowConfirmPassword((value) => !value)
                  }
                  onChange={(value) => {
                    setConfirmPassword(value)
                    syncPasswordMatchError(password, value)
                  }}
                  error={fieldErrors.confirmPassword}
                  disabled={submitting}
                  placeholder="تکرار رمز عبور"
                />

                {formError ? (
                  <p
                    role="alert"
                    className="rounded-xl border border-accent/30 bg-cream px-4 py-3 text-sm text-forest"
                  >
                    {formError}
                  </p>
                ) : null}

                <Button type="submit" loading={submitting} className="mt-1 w-full">
                  ثبت‌نام
                </Button>
              </form>

              <p className="mt-5 text-center text-sm text-muted">
                قبلاً حساب کاربری دارید؟{' '}
                <Link
                  to="/login"
                  state={loginLinkState}
                  className="font-semibold text-primary underline decoration-primary/40 underline-offset-4 hover:decoration-primary"
                >
                  ورود به حساب
                </Link>
              </p>
            </div>
          </div>
        </section>
      </div>
    </div>
  )
}

function RequiredMark() {
  return (
    <span className="mr-0.5 text-sm font-bold text-error" aria-hidden="true">
      *
    </span>
  )
}

function Field({
  id,
  label,
  value,
  onChange,
  error,
  disabled,
  placeholder,
  autoComplete,
  type = 'text',
  icon,
  required = false,
  maxLength,
  hint,
}) {
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between gap-2">
        <label htmlFor={id} className="block text-sm font-medium text-ink">
          {label}
          {required ? <RequiredMark /> : null}
        </label>
        {hint ? <span className="text-[11px] text-muted">{hint}</span> : null}
      </div>
      <div className="relative">
        <input
          id={id}
          name={id}
          type={type}
          autoComplete={autoComplete}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          disabled={disabled}
          maxLength={maxLength}
          className={[
            'min-h-11 w-full rounded-control border border-border-strong bg-surface px-3.5 text-base text-text placeholder:text-text-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary aria-invalid:border-error disabled:cursor-not-allowed disabled:bg-disabled disabled:text-disabled-text',
            icon ? 'pr-10' : '',
          ].join(' ')}
          placeholder={placeholder}
          aria-invalid={Boolean(error)}
          aria-required={required || undefined}
          aria-describedby={error ? `${id}-error` : undefined}
        />
        {icon ? (
          <span
            className="pointer-events-none absolute inset-y-0 right-3 flex items-center text-muted"
            aria-hidden="true"
          >
            {icon}
          </span>
        ) : null}
      </div>
      {error ? (
        <p id={`${id}-error`} className="text-sm text-error" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  )
}

function PasswordField({
  id,
  name,
  label,
  value,
  onChange,
  show,
  onToggleShow,
  error,
  disabled,
  placeholder,
  required = false,
}) {
  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className="block text-sm font-medium text-ink">
        {label}
        {required ? <RequiredMark /> : null}
      </label>
      <div className="relative">
        <input
          id={id}
          name={name || id}
          type={show ? 'text' : 'password'}
          autoComplete="section-register new-password"
          value={value}
          onChange={(event) => onChange(event.target.value)}
          disabled={disabled}
          className="min-h-11 w-full rounded-control border border-border-strong bg-surface py-2 pr-10 pl-12 text-base text-text placeholder:text-text-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary aria-invalid:border-error disabled:cursor-not-allowed disabled:bg-disabled disabled:text-disabled-text"
          placeholder={placeholder}
          aria-invalid={Boolean(error)}
          aria-required={required || undefined}
          aria-describedby={error ? `${id}-error` : undefined}
        />
        <span
          className="pointer-events-none absolute inset-y-0 right-3 flex items-center text-muted"
          aria-hidden="true"
        >
          <LockIcon />
        </span>
        <button
          type="button"
          className="absolute inset-y-0 left-1 my-auto inline-flex size-11 items-center justify-center rounded-full text-text-muted hover:bg-secondary hover:text-primary"
          onClick={onToggleShow}
          aria-label={show ? `مخفی کردن ${label}` : `نمایش ${label}`}
          disabled={disabled}
        >
          {show ? <EyeOffIcon /> : <EyeIcon />}
        </button>
      </div>
      {error ? (
        <p id={`${id}-error`} className="text-sm text-error" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  )
}

function GoldOrnament() {
  return (
    <svg width="28" height="16" viewBox="0 0 28 16" fill="none" aria-hidden="true">
      <path
        d="M14 1.5c1.2 2.2 3.4 3.6 6 3.6-2.6 0-4.8 1.4-6 3.6-1.2-2.2-3.4-3.6-6-3.6 2.6 0 4.8-1.4 6-3.6Z"
        stroke="currentColor"
        strokeWidth="1.4"
      />
      <circle cx="14" cy="8" r="1.4" fill="currentColor" />
    </svg>
  )
}

function UserIcon() {
  return (
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <circle cx="12" cy="8" r="3.5" />
      <path d="M5.5 19a6.5 6.5 0 0 1 13 0" />
    </svg>
  )
}

function MailIcon() {
  return (
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <rect x="3" y="5" width="18" height="14" rx="2" />
      <path d="m4 7 8 6 8-6" />
    </svg>
  )
}

function PinIcon() {
  return (
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <path d="M12 21s7-5.2 7-11a7 7 0 1 0-14 0c0 5.8 7 11 7 11Z" />
      <circle cx="12" cy="10" r="2.2" />
    </svg>
  )
}

function LockIcon() {
  return (
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <rect x="5" y="11" width="14" height="10" rx="2" />
      <path d="M8 11V8a4 4 0 0 1 8 0v3" />
    </svg>
  )
}

function EyeIcon() {
  return (
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" />
      <circle cx="12" cy="12" r="2.5" />
    </svg>
  )
}

function EyeOffIcon() {
  return (
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <path d="M3 3l18 18" />
      <path d="M10.6 10.6a2.5 2.5 0 0 0 3.4 3.4" />
      <path d="M9.9 5.2A11 11 0 0 1 12 5c6.5 0 10 7 10 7a18 18 0 0 1-4.2 4.8" />
      <path d="M6.1 6.1C3.9 7.8 2 12 2 12s3.5 7 10 7a10 10 0 0 0 4.2-.9" />
    </svg>
  )
}

export default RegisterPage
