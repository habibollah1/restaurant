import { Link, useLocation } from 'react-router-dom'
import PagePlaceholder from '../components/PagePlaceholder'

/**
 * Only same-origin relative paths (e.g. /checkout).
 * Rejects protocol-relative //host, absolute URLs, and backslashes.
 */
function resolveReturnPath(from) {
  if (typeof from !== 'string' || from.length === 0) return '/'
  if (!from.startsWith('/') || from.startsWith('//')) return '/'
  if (from.includes('://') || from.includes('\\')) return '/'
  return from
}

function LoginPage() {
  const location = useLocation()
  const returnTo = resolveReturnPath(location.state?.from)

  return (
    <PagePlaceholder
      title="ورود"
      description="مسیر موقت /login — احراز هویت هنوز پیاده نشده است."
    >
      <p className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-slate-700">
        پس از ورود، برای ادامه به{' '}
        <Link className="font-medium text-emerald-700 underline" to={returnTo}>
          {returnTo}
        </Link>{' '}
        بازگردید. (فرم ورود در مراحل بعد فعال می‌شود.)
      </p>
      <p className="text-sm text-slate-600">
        حساب ندارید؟{' '}
        <Link className="text-emerald-700 underline" to="/register">
          ثبت‌نام
        </Link>
      </p>
    </PagePlaceholder>
  )
}

export default LoginPage
