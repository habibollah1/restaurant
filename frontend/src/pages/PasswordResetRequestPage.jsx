import { useState } from 'react'
import { Link } from 'react-router-dom'
import Alert from '../components/ui/Alert'
import Button from '../components/ui/Button'
import FormField from '../components/ui/FormField'
import Input from '../components/ui/Input'
import { ApiError } from '../services/api'
import { requestPasswordReset } from '../services/auth'
import { restaurantName } from '../data/homeSampleData'

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export function resolveRequestError(error) {
  if (error instanceof ApiError) {
    if (error.code === 'NETWORK_ERROR' || error.status === 0) {
      return 'خطا در برقراری ارتباط با سرور. اتصال اینترنت را بررسی کنید.'
    }
    if (error.status === 429 || error.code === 'TOO_MANY_REQUESTS') {
      return 'تعداد درخواست‌ها بیش از حد مجاز است. کمی بعد دوباره تلاش کنید.'
    }
    if (error.status === 503) {
      return 'بازیابی رمز عبور فعلاً به دلیل غیرفعال بودن سرویس ایمیل در دسترس نیست.'
    }
  }
  return 'ارسال لینک بازیابی ناموفق بود. لطفاً دوباره تلاش کنید.'
}

function PasswordResetRequestPage() {
  const [email, setEmail] = useState('')
  const [fieldError, setFieldError] = useState('')
  const [formError, setFormError] = useState('')
  const [submitted, setSubmitted] = useState(false)
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    setFormError('')
    const trimmed = email.trim()
    if (!trimmed || !EMAIL_PATTERN.test(trimmed)) {
      setFieldError('ایمیل معتبر وارد کنید.')
      return
    }
    setFieldError('')
    setSubmitting(true)
    try {
      await requestPasswordReset({ email: trimmed })
      setSubmitted(true)
    } catch (error) {
      setFormError(resolveRequestError(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center gap-6 px-4 py-10">
      <header className="space-y-2 text-right">
        <p className="text-sm text-text-muted">{restaurantName}</p>
        <h1 className="text-2xl font-bold text-text">بازیابی رمز عبور</h1>
        <p className="text-sm leading-7 text-text-muted">
          ایمیل حساب خود را وارد کنید. اگر حسابی با این ایمیل وجود داشته باشد،
          لینک بازیابی برایتان ارسال می‌شود.
        </p>
      </header>

      {submitted ? (
        <Alert tone="success">
          اگر حسابی با این ایمیل وجود داشته باشد، لینک بازیابی ارسال شده است.
          صندوق ورودی و پوشه هرزنامه را بررسی کنید.
        </Alert>
      ) : (
        <form className="space-y-4" onSubmit={handleSubmit} noValidate>
          {formError ? <Alert tone="error">{formError}</Alert> : null}
          <FormField id="reset-email" label="ایمیل" error={fieldError} required>
            {(field) => (
              <Input
                {...field}
                type="email"
                autoComplete="email"
                value={email}
                onChange={(event) => {
                  setEmail(event.target.value)
                  if (fieldError) setFieldError('')
                }}
                disabled={submitting}
                placeholder="you@example.com"
                dir="ltr"
                className="text-left"
              />
            )}
          </FormField>
          <Button type="submit" disabled={submitting} className="w-full">
            {submitting ? 'در حال ارسال…' : 'ارسال لینک بازیابی'}
          </Button>
        </form>
      )}

      <p className="text-center text-sm text-text-muted">
        <Link to="/login" className="text-primary hover:underline">
          بازگشت به ورود
        </Link>
      </p>
    </main>
  )
}

export default PasswordResetRequestPage
