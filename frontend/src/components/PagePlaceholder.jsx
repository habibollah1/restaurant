/**
 * Temporary page shell for routes that are not designed yet.
 */
function PagePlaceholder({ title, description, children }) {
  return (
    <section className="mx-auto max-w-5xl space-y-3 px-4 py-10 md:px-6">
      <h1 className="text-2xl font-bold text-ink">{title}</h1>
      {description ? (
        <p className="text-sm text-muted">{description}</p>
      ) : null}
      {children}
    </section>
  )
}

export default PagePlaceholder
