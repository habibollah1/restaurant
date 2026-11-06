import { Link, Outlet } from 'react-router-dom'

/**
 * Narrow layout for login/register.
 * No final visual design in this stage.
 */
function AuthLayout() {
  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      <div className="mx-auto flex min-h-screen max-w-md flex-col justify-center px-4 py-10">
        <div className="mb-6 text-center">
          <Link to="/" className="text-lg font-semibold">
            رستوران
          </Link>
          <p className="mt-1 text-sm text-slate-500">ورود و ثبت‌نام</p>
        </div>
        <div className="rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
          <Outlet />
        </div>
      </div>
    </div>
  )
}

export default AuthLayout
