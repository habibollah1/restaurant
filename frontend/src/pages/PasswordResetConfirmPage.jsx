import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import Alert from '../components/ui/Alert'
import Button from '../components/ui/Button'
import FormField from '../components/ui/FormField'
import Input from '../components/ui/Input'
import { ApiError } from '../services/api'
import { confirmPasswordReset } from '../services/auth'
import { restaurantName } from '../data/homeSampleData'

const PASSWORD_MIN_LENGTH = 8

function resolveConfirmError(error) {
  if (error instanceof ApiError) {
    if (error.code === 'NETWORK_ERROR' || error.status === 0) {
      return 'خطا در برقراری ارتباط با سرور. اتصال اینترنت را بررسی کنید.'
    }
    if (error.status === 429 || error.code === 'TOO_MANY_REQUESTS') {
      return 'تعداد تلاش‌ها بیش از حد مجاز است. کمی بعد دوباره تلاش کنید.'
    }
    if (error.status === 400 && error.details) {
      const blob = JSON.stringify(error.details)
      if (/token|uid|invalid|stale|expired/i.test(blob)) {
        return 'لینک بازیابی نامعتبر یا منقضی است. دوباره درخواست دهید.'
      }
      if (/password|too short|common|similar|numeric/i.test(blob)) {
        return 'رمز عبور با قوانین سرور سازگار نیست.'
      }
    }
  }
  return 'تغییر رمز عبور ناموفق بود. لطفاً دوباره تلاش کنید.'
}

function PasswordResetConfirmPage() {
  const { uid = '', token = '' } = useParams()
  const navigate = useNavigate()
  const [password, setPassword] = useState('')
  const [password2, setPassword2] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const linkMissing = !uid.trim() || !token.trim()

  async function handleSubmit(event) {
    event.preventDefault()
    setFormError('')
    const nextErrors = {}
    if (password.length < PASSWORD_MIN_LENGTH) {
      nextErrors.password = `رمز عبور باید حداقل ${PASSWORD_MIN_LENGTH} نویسه باشد.`
    }
    if (password !== password2) {
      nextErrors.password2 = 'تکرار رمز عبور یکسان نیست.'
    }
    if (Object.keys(nextErrors).length > 0) {
      setFieldErrors(nextErrors)
      return
    }
    setFieldErrors({})
    setSubmitting(true)
    try {
      await confirmPasswordReset({
        uid,
        token,
        newPassword: password,
      })
      navigate('/login', {
        replace: true,
        state: { passwordResetSuccess: true },
      })
    } catch (error) {
      setFormError(resolveConfirmError(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center gap-6 px-4 py-10">
      <header className="space-y-2 text-right">
        <p className="text-sm text-text-muted">{restaurantName}</p>
        <h1 className="text-2xl font-bold text-text">تنظیم رمز عبور جدید</h1>
        <p className="text-sm leading-7 text-text-muted">
          رمز عبور جدید حساب خود را وارد کنید.
        </p>
      </header>

      {linkMissing ? (
        <Alert tone="error">
          لینک بازیابی ناقص است.{' '}
          <Link to="/password-reset" className="underline">
            درخواست لینک جدید
          </Link>
        </Alert>
      ) : (
        <form className="space-y-4" onSubmit={handleSubmit} noValidate>
          {formError ? <Alert tone="error">{formError}</Alert> : null}
          <FormField
            id="reset-password"
            label="رمز عبور جدید"
            error={fieldErrors.password}
            required
          >
            {(field) => (
              <Input
                {...field}
                type="password"
                autoComplete="new-password"
                value={password}
                onChange={(event) => {
                  setPassword(event.target.value)
                  if (fieldErrors.password) {
                    setFieldErrors((prev) => ({ ...prev, password: undefined }))
                  }
                }}
                disabled={submitting}
              />
            )}
          </FormField>
          <FormField
            id="reset-password2"
            label="تکرار رمز عبور"
            error={fieldErrors.password2}
            required
          >
            {(field) => (
              <Input
                {...field}
                type="password"
                autoComplete="new-password"
                value={password2}
                onChange={(event) => {
                  setPassword2(event.target.value)
                  if (fieldErrors.password2) {
                    setFieldErrors((prev) => ({ ...prev, password2: undefined }))
                  }
                }}
                disabled={submitting}
              />
            )}
          </FormField>
          <Button type="submit" disabled={submitting} className="w-full">
            {submitting ? 'در حال ذخیره…' : 'ذخیره رمز جدید'}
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

export default PasswordResetConfirmPage
