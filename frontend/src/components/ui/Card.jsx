function Card({ as: Tag = 'section', className = '', children, ...props }) {
  return (
    <Tag
      className={[
        'rounded-card border border-border bg-surface text-text shadow-card',
        className,
      ]
        .filter(Boolean)
        .join(' ')}
      {...props}
    >
      {children}
    </Tag>
  )
}

export default Card
