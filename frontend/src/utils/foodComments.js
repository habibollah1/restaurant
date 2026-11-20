function normalizeComment(item) {
  if (!item || typeof item !== 'object' || Array.isArray(item)) return null

  const replies = Array.isArray(item.replies)
    ? item.replies.map(normalizeComment).filter(Boolean)
    : []

  return {
    id: item.id,
    name: typeof item.name === 'string' ? item.name : '',
    body: typeof item.body === 'string' ? item.body : '',
    datetimeCreated:
      typeof item.datetime_created === 'string' ? item.datetime_created : '',
    replies,
  }
}

/**
 * Map the comment list exactly as returned by GET /foods/{id}/comments/.
 * A non-array payload is rejected so the page can show an error.
 */
export function normalizeFoodComments(payload) {
  if (!Array.isArray(payload)) {
    return { ok: false, comments: [] }
  }

  return {
    ok: true,
    comments: payload.map(normalizeComment).filter(Boolean),
  }
}

export function selectFoodCommentsView({
  commentsFoodId,
  foodId,
  comments,
  status,
  error,
}) {
  const matches = commentsFoodId != null && commentsFoodId === foodId
  return {
    matches,
    comments: matches && Array.isArray(comments) ? comments : [],
    status: matches ? status : 'loading',
    error: matches ? error : '',
  }
}
