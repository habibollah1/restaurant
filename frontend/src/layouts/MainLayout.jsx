import { useEffect } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import Footer from '../components/Footer'
import Header from '../components/Header'

const footerHashes = new Set(['#footer-about', '#footer-terms', '#contact'])

/**
 * Shared public layout: brand header/footer around routed pages.
 */
function MainLayout() {
  const location = useLocation()

  useEffect(() => {
    if (!footerHashes.has(location.hash)) return undefined

    const frame = window.requestAnimationFrame(() => {
      document
        .getElementById(location.hash.slice(1))
        ?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    })

    return () => window.cancelAnimationFrame(frame)
  }, [location.pathname, location.hash, location.key])

  return (
    <div className="flex min-h-screen flex-col bg-cream text-ink">
      <Header />
      <main className="site-main flex-1">
        <Outlet />
      </main>
      <Footer />
    </div>
  )
}

export default MainLayout
