function normalizeComment(item) {
  if (!item || typeof item !== 'object' || Array.isArray(item)) return null

  const replies = Array.isArray(item.replies)
    ? item.replies.map(normalizeComment).filter(Boolean)
    : []

  return {
    id: item.id,
    user: item.user ?? null,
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

export const COMMENT_CREATED_MESSAGE =
  'نظر شما ثبت شد و پس از تأیید نمایش داده می‌شود.'

export function canShowCommentForm(isAuthenticated) {
  return isAuthenticated === true
}

export function validateCommentBody(body) {
  if (typeof body !== 'string' || body.trim() === '') {
    return 'متن نظر را وارد کنید.'
  }
  return ''
}

export function isCommentCreateSuccess(status) {
  return status === 201
}

export function shouldCommitCommentCreate({
  startedSubject,
  currentSubject,
  startedFoodId,
  currentFoodId,
  aborted = false,
}) {
  return (
    aborted !== true &&
    startedSubject != null &&
    startedSubject === currentSubject &&
    startedFoodId === currentFoodId
  )
}

export function nextCommentDraftAfterCreate({ draft, status, committed }) {
  if (committed && isCommentCreateSuccess(status)) return ''
  return draft
}

export function commentsAfterCreate(comments) {
  return Array.isArray(comments) ? comments : []
}

export function commentOwnerId(comment) {
  const user = comment?.user
  if (user == null || user === '') return null
  if (typeof user === 'object') {
    return user.id == null || user.id === '' ? null : String(user.id)
  }
  return String(user)
}

export function canManageComment({ isAuthenticated, subject, comment }) {
  if (isAuthenticated !== true) return false
  if (subject == null || subject === '' || subject === 'authenticated') return false
  const ownerId = commentOwnerId(comment)
  return ownerId != null && ownerId === String(subject)
}

export function isCommentUpdateSuccess(status) {
  return status === 200
}

export function isCommentDeleteSuccess(status) {
  return status === 204
}

export function shouldDeleteComment(confirmed) {
  return confirmed === true
}

export function replaceCommentBody(comments, commentId, body) {
  if (!Array.isArray(comments)) return []
  return comments.map((comment) => ({
    ...comment,
    body: String(comment.id) === String(commentId) ? body : comment.body,
    replies: replaceCommentBody(comment.replies, commentId, body),
  }))
}

export function removeCommentById(comments, commentId) {
  if (!Array.isArray(comments)) return []
  return comments
    .filter((comment) => String(comment.id) !== String(commentId))
    .map((comment) => ({
      ...comment,
      replies: removeCommentById(comment.replies, commentId),
    }))
}

export function nextEditDraft({ draft, status, committed }) {
  if (committed && isCommentUpdateSuccess(status)) return ''
  return draft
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
