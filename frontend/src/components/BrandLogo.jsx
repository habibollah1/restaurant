/**
 * Inline brand mark for Parsian — local SVG, no external asset dependency.
 */
function BrandLogo({ className = 'h-10 w-10', title = 'لوگوی رستوران پارسیان' }) {
  return (
    <svg
      className={className}
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      aria-label={title}
    >
      <rect width="64" height="64" rx="18" fill="#1F4D3A" />
      <path
        d="M18 40.5c4.2-9.8 10.4-16.2 14-18.8 3.6 2.6 9.8 9 14 18.8"
        stroke="#DDE8D8"
        strokeWidth="2.4"
        strokeLinecap="round"
      />
      <path
        d="M22 28.5c3.2-1.4 6.6-2.2 10-2.2s6.8.8 10 2.2"
        stroke="#D99A45"
        strokeWidth="2.2"
        strokeLinecap="round"
      />
      <circle cx="32" cy="22" r="3.2" fill="#D99A45" />
      <path
        d="M20 44h24"
        stroke="#FFFEFA"
        strokeWidth="2"
        strokeLinecap="round"
        opacity="0.85"
      />
    </svg>
  )
}

export default BrandLogo
