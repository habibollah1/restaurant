function PageHeader({ eyebrow, title, description, className = '' }) {
  return (
    <header className={['space-y-2', className].filter(Boolean).join(' ')}>
      {eyebrow ? <p className="text-sm font-semibold text-primary">{eyebrow}</p> : null}
      <h1 className="text-h1-sm text-text md:text-h1">{title}</h1>
      {description ? (
        <p className="max-w-2xl text-sm leading-7 text-text-muted md:text-base">{description}</p>
      ) : null}
    </header>
  )
}

export default PageHeader
