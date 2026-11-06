import { Outlet } from 'react-router-dom'

/**
 * Shell for auth routes. Pages own their full-bleed composition
 * (e.g. Login split layout); Register may still use a simpler page chrome.
 */
function AuthLayout() {
  return <Outlet />
}

export default AuthLayout
