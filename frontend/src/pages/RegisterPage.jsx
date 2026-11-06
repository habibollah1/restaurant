import { Link } from 'react-router-dom'
import PagePlaceholder from '../components/PagePlaceholder'

function RegisterPage() {
  return (
    <PagePlaceholder
      title="ثبت‌نام"
      description="مسیر موقت /register — احراز هویت هنوز پیاده نشده است."
    >
      <p className="text-sm text-slate-600">
        قبلاً ثبت‌نام کرده‌اید؟{' '}
        <Link className="text-emerald-700 underline" to="/login">
          ورود
        </Link>
      </p>
    </PagePlaceholder>
  )
}

export default RegisterPage
