import { Outlet } from 'react-router-dom'
import Footer from '../components/Footer'
import Header from '../components/Header'

/**
 * Shared public layout: brand header/footer around routed pages.
 */
function MainLayout() {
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
