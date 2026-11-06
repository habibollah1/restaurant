import { Link } from 'react-router-dom'
import PagePlaceholder from '../components/PagePlaceholder'

/**
 * Signup UI belongs to Phase 10 Step 2.
 * Minimal chrome kept so AuthLayout passthrough still feels intentional.
 */
function RegisterPage() {
  return (
    <div className="min-h-screen bg-cream px-4 py-10">
      <div className="mx-auto max-w-md">
        <PagePlaceholder
          title="ثبت‌نام"
          description="مسیر موقت /register — ثبت‌نام در مرحله بعد فعال می‌شود."
        >
          <p className="text-sm text-muted">
            قبلاً ثبت‌نام کرده‌اید؟{' '}
            <Link className="font-semibold text-accent hover:text-forest" to="/login">
              ورود
            </Link>
          </p>
        </PagePlaceholder>
      </div>
    </div>
  )
}

export default RegisterPage
