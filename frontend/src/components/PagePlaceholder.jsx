import PageHeader from './ui/PageHeader'

/**
 * Simple page shell for routes that only need a title and a short action.
 */
function PagePlaceholder({ title, description, children }) {
  return (
    <section className="mx-auto max-w-5xl space-y-4 px-4 py-10 md:px-6">
      <PageHeader title={title} description={description} />
      {children}
    </section>
  )
}

export default PagePlaceholder
