/**
 * Order detail may render a payload only after GET /orders/{id}/ succeeds
 * for the subject that started that request.
 */

export function shouldCommitSessionResult(startedSubject, currentSubject, aborted = false) {
  return aborted !== true && startedSubject != null && startedSubject === currentSubject
}

export function selectOrderDetailView({
  order,
  orderSubject,
  subject,
  status,
  orderVerified,
}) {
  const sessionMatches = orderSubject === subject
  const viewVerified = Boolean(sessionMatches && orderVerified && order)
  const viewOrder = viewVerified ? order : null
  const viewStatus = sessionMatches ? status : 'loading'
  const actionsUnlocked = viewVerified && viewStatus === 'ready'

  return {
    sessionMatches,
    viewOrder,
    viewStatus,
    viewVerified,
    actionsUnlocked,
  }
}
