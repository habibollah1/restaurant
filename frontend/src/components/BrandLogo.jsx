/**
 * Circular chef-hat mark used in the header and footer.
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
      <circle cx="32" cy="32" r="32" fill="#1F4D3A" />
      <path
        d="M20 36.5c0-5.2 3.2-8.4 7.2-8.8.7-3.4 3-5.7 4.8-5.7s4.1 2.3 4.8 5.7c4 .4 7.2 3.6 7.2 8.8v1.2H20v-1.2Z"
        fill="#FFFEFA"
      />
      <path
        d="M22 38.2h20v5.2c0 1.3-1.1 2.4-2.4 2.4H24.4c-1.3 0-2.4-1.1-2.4-2.4v-5.2Z"
        fill="#FFFEFA"
      />
      <path d="M27 41.2h10" stroke="#1F4D3A" strokeWidth="1.4" strokeLinecap="round" />
    </svg>
  )
}

export default BrandLogo
