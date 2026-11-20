import SectionState from '../home/SectionState'
import { formatOrderDateTime } from '../../utils/orderDisplay'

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

function FoodComments({ comments, status, errorMessage, onRetry }) {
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
