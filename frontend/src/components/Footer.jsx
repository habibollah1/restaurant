import { Link } from 'react-router-dom'
import { restaurantName } from '../data/homeSampleData'
import './footer.css'

const COPYRIGHT_YEAR = 2026

const quickLinks = [
  { to: '/', label: 'صفحه اصلی' },
  { to: '/menu', label: 'منو' },
  { to: '/about', label: 'درباره ما' },
  { to: '/about', label: 'قوانین و مقررات' },
]

function FooterIcon({ children }) {
  return (
    <svg
      className="site-footer__icon"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {children}
    </svg>
  )
}

function StartMotif() {
  return (
    <svg
      className="site-footer__motif site-footer__motif--start"
      viewBox="0 0 220 180"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M28 132c18-8 34-6 48 8"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinecap="round"
      />
      <path
        d="M46 118c-8-22 2-46 24-58 8 20 4 42-8 58"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinecap="round"
      />
      <path
        d="M54 96c8-10 18-16 30-18"
        stroke="currentColor"
        strokeWidth="1.2"
        strokeLinecap="round"
      />
      <path
        d="M118 46c10 4 16 14 16 26 0 18-12 30-28 30s-28-12-28-30c0-12 6-22 16-26"
        stroke="currentColor"
        strokeWidth="1.4"
      />
      <path
        d="M106 42c2-8 8-12 14-12"
        stroke="currentColor"
        strokeWidth="1.3"
        strokeLinecap="round"
      />
      <path
        d="M168 78c8-22 28-28 42-18-4 18-16 32-34 36-8-8-12-12-8-18Z"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinejoin="round"
      />
      <path
        d="M186 52c4-10 12-16 22-16"
        stroke="currentColor"
        strokeWidth="1.3"
        strokeLinecap="round"
      />
      <path
        d="M92 138c16 2 30-4 40-16"
        stroke="currentColor"
        strokeWidth="1.3"
        strokeLinecap="round"
      />
      <path
        d="M78 150c14 10 36 12 54 4"
        stroke="currentColor"
        strokeWidth="1.3"
        strokeLinecap="round"
      />
      <ellipse
        cx="168"
        cy="142"
        rx="28"
        ry="10"
        stroke="currentColor"
        strokeWidth="1.3"
      />
      <path
        d="M146 140c6-16 16-24 28-24s22 8 28 24"
        stroke="currentColor"
        strokeWidth="1.3"
      />
    </svg>
  )
}

function EndMotif() {
  return (
    <svg
      className="site-footer__motif site-footer__motif--end"
      viewBox="0 0 220 180"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M36 58c14-4 26 2 32 14"
        stroke="currentColor"
        strokeWidth="1.3"
        strokeLinecap="round"
      />
      <path
        d="M48 46c-2 16 6 30 20 38"
        stroke="currentColor"
        strokeWidth="1.3"
        strokeLinecap="round"
      />
      <path
        d="M78 78c10-18 28-24 44-16-2 16-12 30-30 34-10-6-16-10-14-18Z"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinejoin="round"
      />
      <circle cx="156" cy="62" r="22" stroke="currentColor" strokeWidth="1.4" />
      <path
        d="M156 40c0 8 0 36 0 44M134 62h44M142 48l28 28M170 48l-28 28"
        stroke="currentColor"
        strokeWidth="1.15"
      />
      <path
        d="M42 128c22-6 46-4 64 8"
        stroke="currentColor"
        strokeWidth="1.3"
        strokeLinecap="round"
      />
      <ellipse
        cx="118"
        cy="142"
        rx="52"
        ry="16"
        stroke="currentColor"
        strokeWidth="1.4"
      />
      <path
        d="M78 136c10-18 24-26 40-26s30 8 40 26"
        stroke="currentColor"
        strokeWidth="1.3"
      />
      <path
        d="M168 118c12-20 28-24 42-14"
        stroke="currentColor"
        strokeWidth="1.3"
        strokeLinecap="round"
      />
      <path
        d="M176 108c8 4 12 12 12 22"
        stroke="currentColor"
        strokeWidth="1.2"
        strokeLinecap="round"
      />
    </svg>
  )
}

function Footer() {
  function handleNewsletterSubmit(event) {
    event.preventDefault()
  }

  return (
    <footer id="contact" className="site-footer scroll-mt-24" dir="rtl">
      <div className="site-footer__motifs" aria-hidden="true">
        <StartMotif />
        <EndMotif />
      </div>

      <div className="site-footer__inner">
        <div className="site-footer__grid">
          <section className="site-footer__col" aria-labelledby="footer-brand">
            <h2 id="footer-brand" className="site-footer__brand">
              {restaurantName}
            </h2>
            <p className="site-footer__tagline">طعم اصیل ایرانی</p>
          </section>

          <nav className="site-footer__col" aria-labelledby="footer-links">
            <h2 id="footer-links" className="site-footer__title">
              دسترسی سریع
            </h2>
            <ul className="site-footer__links">
              {quickLinks.map((item) => (
                <li
                  key={item.label}
                  id={
                    item.label === 'درباره ما'
                      ? 'footer-about'
                      : item.label === 'قوانین و مقررات'
                        ? 'footer-terms'
                        : undefined
                  }
                  className="scroll-mt-24"
                >
                  <Link className="site-footer__link" to={item.to}>
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>

          <section className="site-footer__col" aria-labelledby="footer-contact">
            <h2 id="footer-contact" className="site-footer__title">
              ارتباط با ما
            </h2>
            <ul className="site-footer__contact">
              <li className="site-footer__contact-text">
                <FooterIcon>
                  <path d="M12 21s6.2-5.1 6.2-10.1A6.2 6.2 0 0 0 5.8 10.9C5.8 15.9 12 21 12 21Z" />
                  <circle cx="12" cy="10.8" r="2.1" />
                </FooterIcon>
                <span>گلستان، گنبدکاووس</span>
              </li>
              <li>
                <a className="site-footer__contact-link" href="tel:09351193642">
                  <FooterIcon>
                    <path d="M7.2 4.8h2.4l1.2 3-1.6 1.2a11.2 11.2 0 0 0 5.8 5.8l1.2-1.6 3 1.2v2.4c0 .8-.6 1.5-1.4 1.6A13.8 13.8 0 0 1 4.4 6.2c.1-.8.8-1.4 1.6-1.4Z" />
                  </FooterIcon>
                  <span className="site-footer__ltr">09351193642</span>
                </a>
              </li>
              <li>
                <a
                  className="site-footer__contact-link"
                  href="mailto:haabibkhojamli@gmail.com"
                >
                  <FooterIcon>
                    <rect x="3.6" y="5.6" width="16.8" height="12.8" rx="2" />
                    <path d="m4.4 7.2 7.6 5.4 7.6-5.4" />
                  </FooterIcon>
                  <span className="site-footer__ltr">haabibkhojamli@gmail.com</span>
                </a>
              </li>
            </ul>
          </section>

          <section className="site-footer__col" aria-labelledby="footer-news">
            <h2 id="footer-news" className="site-footer__title">
              عضویت در خبرنامه
            </h2>
            <form className="site-footer__news" onSubmit={handleNewsletterSubmit}>
              <label className="sr-only" htmlFor="footer-newsletter-email">
                ایمیل
              </label>
              <input
                id="footer-newsletter-email"
                className="site-footer__input"
                type="email"
                name="email"
                placeholder="ایمیل خود را وارد کنید"
                autoComplete="email"
              />
              <button className="site-footer__submit" type="submit">
                عضویت در خبرنامه
              </button>
            </form>
          </section>
        </div>

        <hr className="site-footer__rule" />
        <p className="site-footer__copy">
          © {COPYRIGHT_YEAR} {restaurantName}
        </p>
      </div>
    </footer>
  )
}

export default Footer
