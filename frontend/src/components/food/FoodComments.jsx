import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuthSession } from '../../context/AuthSessionContext'
import { ApiError } from '../../services/api'
import { createFoodComment } from '../../services/comments'
import {
  COMMENT_CREATED_MESSAGE,
  canShowCommentForm,
  isCommentCreateSuccess,
  nextCommentDraftAfterCreate,
  shouldCommitCommentCreate,
  validateCommentBody,
} from '../../utils/foodComments'
import { formatOrderDateTime } from '../../utils/orderDisplay'
import SectionState from '../home/SectionState'

function CommentThread({ comment, depth = 0 }) {
  return (
    <article
      className={
        depth > 0
          ? 'mt-3 border-r border-forest/10 pr-4'
          : 'rounded-2xl border border-forest/8 bg-ivory px-4 py-4'
      }
    >
      <header className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="text-sm font-semibold text-ink">
          {comment.name.trim() || 'کاربر'}
        </p>
        <time
          className="text-xs text-muted"
          dateTime={comment.datetimeCreated || undefined}
        >
          {formatOrderDateTime(comment.datetimeCreated)}
        </time>
      </header>
      <p className="mt-2 whitespace-pre-wrap text-sm leading-7 text-forest">
        {comment.body}
      </p>
      {comment.replies.length > 0 ? (
        <div className="mt-1">
          {comment.replies.map((reply, index) => (
            <CommentThread
              key={reply.id ?? `${depth}-${index}`}
              comment={reply}
              depth={depth + 1}
            />
          ))}
        </div>
      ) : null}
    </article>
  )
}

function detailText(details, key) {
  const value = details?.[key]
  if (Array.isArray(value)) return value.map(String).join(' ')
  if (value == null) return ''
  return String(value)
}

function FoodCommentComposer({ foodId }) {
  const { isAuthenticated, subject } = useAuthSession()
  const subjectRef = useRef(subject)
  const foodIdRef = useRef(foodId)
  const savingRef = useRef(false)
  const abortRef = useRef(null)
  const [body, setBody] = useState('')
  const [fieldError, setFieldError] = useState('')
  const [formError, setFormError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')
  const [saving, setSaving] = useState(false)

  useLayoutEffect(() => {
    subjectRef.current = subject
    foodIdRef.current = foodId
  }, [subject, foodId])

  useEffect(() => {
    abortRef.current?.abort()
    abortRef.current = null
    savingRef.current = false
    setSaving(false)
    setBody('')
    setFieldError('')
    setFormError('')
    setSuccessMessage('')
  }, [foodId, subject, isAuthenticated])

  if (!canShowCommentForm(isAuthenticated)) {
    return (
      <p className="rounded-2xl border border-forest/8 bg-ivory px-4 py-4 text-sm leading-7 text-muted">
        برای ثبت نظر وارد حساب خود شوید.{' '}
        <Link
          to="/login"
          state={{ from: `/foods/${foodId}` }}
          className="font-semibold text-forest"
        >
          ورود
        </Link>
      </p>
    )
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    if (savingRef.current) return

    const validationError = validateCommentBody(body)
    setSuccessMessage('')
    if (validationError) {
      setFieldError(validationError)
      setFormError('')
      return
    }

    const startedSubject = subjectRef.current
    const startedFoodId = foodId
    const controller = new AbortController()
    abortRef.current = controller
    savingRef.current = true
    setSaving(true)
    setFieldError('')
    setFormError('')

    const stillCurrent = (aborted = controller.signal.aborted) =>
      shouldCommitCommentCreate({
        startedSubject,
        currentSubject: subjectRef.current,
        startedFoodId,
        currentFoodId: foodIdRef.current,
        aborted,
      })

    try {
      const result = await createFoodComment(startedFoodId, body.trim(), {
        signal: controller.signal,
      })
      if (!stillCurrent()) return
      if (!isCommentCreateSuccess(result?.status)) {
        setFormError('ثبت نظر ناموفق بود.')
        return
      }
      setBody(
        nextCommentDraftAfterCreate({
          draft: body,
          status: result.status,
          committed: true,
        }),
      )
      setSuccessMessage(COMMENT_CREATED_MESSAGE)
    } catch (error) {
      if (!stillCurrent()) return
      const bodyError = detailText(
        error instanceof ApiError ? error.details : null,
        'body',
      )
      if (bodyError) {
        setFieldError(bodyError)
        setFormError('')
        return
      }
      setFormError(
        error instanceof ApiError && error.message
          ? error.message
          : 'ثبت نظر ناموفق بود.',
      )
    } finally {
      savingRef.current = false
      if (stillCurrent(false)) setSaving(false)
    }
  }

  return (
    <form className="space-y-3" onSubmit={handleSubmit} noValidate>
      <label htmlFor="food-comment-body" className="block text-sm font-medium text-ink">
        نظر شما
      </label>
      <textarea
        id="food-comment-body"
        name="body"
        value={body}
        rows={4}
        disabled={saving}
        onChange={(event) => {
          setBody(event.target.value)
          setFieldError('')
          setSuccessMessage('')
        }}
        className="w-full rounded-lg border border-forest/10 bg-[#eceae4] px-3.5 py-2.5 text-sm text-ink outline-none transition-colors placeholder:text-muted/75 focus:border-forest/30 focus:bg-ivory disabled:opacity-60"
        placeholder="نظر خود را بنویسید"
        aria-invalid={Boolean(fieldError)}
        aria-describedby={fieldError ? 'food-comment-body-error' : undefined}
      />
      {fieldError ? (
        <p id="food-comment-body-error" className="text-xs text-red-700" role="alert">
          {fieldError}
        </p>
      ) : null}
      {formError ? (
        <p role="alert" className="rounded-xl border border-accent/30 bg-cream px-4 py-3 text-sm text-forest">
          {formError}
        </p>
      ) : null}
      {successMessage ? (
        <p role="status" className="rounded-xl border border-forest/10 bg-sage/40 px-4 py-3 text-sm text-forest">
          {successMessage}
        </p>
      ) : null}
      <button
        type="submit"
        disabled={saving}
        className="inline-flex min-h-11 items-center justify-center rounded-full bg-forest px-5 text-sm font-semibold text-ivory transition-opacity hover:opacity-90 disabled:opacity-60"
      >
        {saving ? 'در حال ثبت…' : 'ثبت نظر'}
      </button>
    </form>
  )
}

function FoodComments({ foodId, comments, status, errorMessage, onRetry }) {
  return (
    <section className="space-y-4" aria-labelledby="food-comments-title">
      <div>
        <p className="text-sm font-medium text-accent">نظر مشتریان</p>
        <h2
          id="food-comments-title"
          className="mt-1 text-xl font-extrabold text-ink md:text-2xl"
        >
          نظرات
        </h2>
      </div>

      <FoodCommentComposer foodId={foodId} />

      {status === 'loading' || status === 'error' ? (
        <SectionState
          status={status}
          errorMessage={errorMessage || 'دریافت نظرات ناموفق بود.'}
          onRetry={status === 'error' ? onRetry : undefined}
        />
      ) : null}

      {status === 'ready' && comments.length === 0 ? (
        <p className="rounded-2xl border border-forest/8 bg-ivory px-4 py-6 text-sm text-muted">
          هنوز نظری برای این غذا ثبت نشده است.
        </p>
      ) : null}

      {status === 'ready' && comments.length > 0 ? (
        <div className="space-y-3">
          {comments.map((comment, index) => (
            <CommentThread
              key={comment.id ?? `comment-${index}`}
              comment={comment}
            />
          ))}
        </div>
      ) : null}
    </section>
  )
}

export default FoodComments
