export function formatCartMergeNotices(notices) {
  if (!Array.isArray(notices) || notices.length === 0) return ''

  return notices
    .map((notice) => (typeof notice?.message === 'string' ? notice.message.trim() : ''))
    .filter(Boolean)
    .join(' ')
}
