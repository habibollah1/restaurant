import { Link } from 'react-router-dom'
import PagePlaceholder from '../components/PagePlaceholder'

function LoginPage() {
  return (
    <PagePlaceholder
      title="ورود"
      description="مسیر موقت /login — احراز هویت هنوز پیاده نشده است."
    >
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
