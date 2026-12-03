import { useEffect, useRef, useState } from 'react'
import { Link, Navigate, useLocation, useSearchParams } from 'react-router-dom'
import SectionState from '../components/home/SectionState'
import { ApiError } from '../services/api'
import { useAuthSession } from '../context/AuthSessionContext'
import { getPaymentStatus } from '../services/payments'
import { formatToman } from '../utils/formatMoney'
import {
  getOrderStatusMeta,
} from '../utils/orderDisplay'

function formatApiError(error, fallback) {
  if (error instanceof ApiError) {
    if (error.details && typeof error.details === 'object') {
      const parts = Object.values(error.details).flatMap((value) => {
        if (Array.isArray(value)) return value.map(String)
        if (value == null) return []
        return [String(value)]
      })
      if (parts.length > 0) return parts.join(' ')
    }
    if (error.message) return error.message
  }
  if (error?.message) return error.message
  return fallback
}

function parseOrderId(raw) {
  if (raw == null || String(raw).trim() === '') return null
  const asNumber = Number(raw)
  if (!Number.isInteger(asNumber) || asNumber <= 0) return null
  return asNumber
}

function paymentStatusCopy(paymentStatus) {
  switch (paymentStatus) {
    case 'success':
      return {
        title: 'پرداخت موفق',
        body: 'پرداخت شما با موفقیت تأیید شد.',
        tone: 'success',
      }
    case 'pending':
      return {
        title: 'در انتظار تأیید پرداخت',
        body: 'وضعیت پرداخت هنوز قطعی نیست. کمی بعد دوباره بررسی کنید.',
        tone: 'pending',
      }
    case 'failed':
      return {
        title: 'پرداخت ناموفق',
        body: 'پرداخت تأیید نشد. در صورت کسر وجه، وضعیت را دوباره بررسی کنید یا با پشتیبانی تماس بگیرید.',
        tone: 'error',
      }
    case 'canceled':
      return {
        title: 'پرداخت لغو یا تکمیل نشد',
        body: 'فرایند پرداخت لغو شده یا به پایان نرسیده است.',
        tone: 'error',
      }
    case 'duplicate':
      return {
        title: 'پرداخت تکراری نیازمند بررسی',
        body: 'درگاه پرداخت را تأیید کرده، اما اعمال روی سفارش نیازمند بررسی دستی است. این حالت به‌معنای موفقیت قطعی سفارش نیست.',
        tone: 'warning',
      }
    case 'none':
      return {
        title: 'سابقه پرداخت یافت نشد',
        body: 'برای این سفارش سابقه پرداخت معتبری ثبت نشده است. موفقیت یا شکست قطعی قابل اعلام نیست.',
        tone: 'muted',
      }
    default:
      return {
        title: 'وضعیت پرداخت نامشخص',
        body: paymentStatus
          ? `وضعیت دریافت‌شده از سرور: ${paymentStatus}`
          : 'وضعیت پرداخت مشخص نیست.',
        tone: 'muted',
      }
  }
}

const FINALIZATION_PENDING_NOTICE =
  'تأیید پرداخت از درگاه دریافت شد، اما ثبت نهایی آن موقتاً با مشکل مواجه شد. لطفاً وضعیت پرداخت را دوباره بررسی کنید.'

function toneClasses(tone) {
  if (tone === 'success') return 'border-forest/20 bg-sage/40'
  if (tone === 'pending' || tone === 'warning') return 'border-accent/30 bg-accent/10'
  if (tone === 'error') return 'border-accent/40 bg-cream'
  return 'border-forest/8 bg-ivory'
}

function PaymentResultPage() {
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const { isAuthenticated, subject } = useAuthSession()

  const orderId = parseOrderId(searchParams.get('order_id'))
  const resultHint = searchParams.get('result')
  const finalizationNotice =
    searchParams.get('notice') === 'finalization_pending'
  const returnFrom = `${location.pathname}${location.search}`

  const [snapshot, setSnapshot] = useState(null)
  const [snapshotSubject, setSnapshotSubject] = useState(subject)
  const [status, setStatus] = useState(orderId ? 'loading' : 'missing_order')
  const [errorMessage, setErrorMessage] = useState('')
  const [reloadKey, setReloadKey] = useState(0)
  const [retrying, setRetrying] = useState(false)
  const retryingRef = useRef(false)

  useEffect(() => {
    if (!isAuthenticated) return undefined

    if (orderId == null) return undefined

    const controller = new AbortController()
    let alive = true
    const requestedOrderId = orderId

    ;(async () => {
      setStatus('loading')
      setErrorMessage('')
      setSnapshot(null)

      try {
        const payload = await getPaymentStatus({
          order_id: requestedOrderId,
          signal: controller.signal,
        })
        if (!alive || controller.signal.aborted) return
        if (Number(payload?.order_id) !== requestedOrderId) return

        setSnapshot(payload)
        setSnapshotSubject(subject)
        setStatus('ready')
      } catch (error) {
        if (!alive || controller.signal.aborted) return

        setSnapshot(null)
        setSnapshotSubject(subject)
        if (error instanceof ApiError && error.status === 401) {
          setStatus('error')
          setErrorMessage('نشست کاربری منقضی شده است. لطفاً دوباره وارد شوید.')
          return
        }
        if (error instanceof ApiError && error.status === 404) {
          setStatus('error')
          setErrorMessage('سفارش موردنظر پیدا نشد یا به این حساب تعلق ندارد.')
          return
        }
        setStatus('error')
        setErrorMessage(
          formatApiError(error, 'دریافت وضعیت پرداخت ناموفق بود.'),
        )
      } finally {
        if (alive) {
          retryingRef.current = false
          setRetrying(false)
        }
      }
    })()

    return () => {
      alive = false
      controller.abort()
    }
  }, [isAuthenticated, subject, orderId, reloadKey])

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: returnFrom }} />
  }

  const sessionMatches = snapshotSubject === subject
  const viewSnapshot = sessionMatches ? snapshot : null
  const viewStatus = sessionMatches ? status : orderId ? 'loading' : 'missing_order'

  const handleRetry = () => {
    if (orderId == null || retryingRef.current) return
    retryingRef.current = true
    setRetrying(true)
    setReloadKey((value) => value + 1)
  }

  const paymentStatus = viewSnapshot?.payment_status
  const copy = paymentStatusCopy(paymentStatus)
  const orderStatusMeta = getOrderStatusMeta(viewSnapshot?.order_status)
  const canRetry =
    viewStatus === 'error' ||
    paymentStatus === 'pending' ||
    paymentStatus === 'failed' ||
    paymentStatus === 'canceled' ||
    paymentStatus === 'none' ||
    paymentStatus === 'duplicate'

  const loadingHint =
    resultHint === 'success'
      ? 'در حال تأیید نتیجه پرداخت…'
      : resultHint === 'failed'
        ? 'در حال بررسی نتیجه ناموفق گزارش‌شده…'
        : resultHint === 'pending'
          ? 'در حال بررسی وضعیت در انتظار…'
          : 'در حال دریافت وضعیت پرداخت از سرور…'

  return (
    <div className="overflow-x-clip bg-cream">
      <section className="mx-auto max-w-3xl px-4 py-8 md:px-6 md:py-10">
        <div className="mb-6 space-y-1">
          <p className="text-sm font-medium text-accent">پرداخت</p>
          <h1 className="text-2xl font-extrabold text-ink md:text-3xl">
            نتیجه پرداخت
          </h1>
          <p className="text-sm text-muted">
            وضعیت نهایی فقط پس از دریافت پاسخ سرور نمایش داده می‌شود.
          </p>
        </div>

        {orderId == null ? (
          <div className="space-y-4 rounded-[1.5rem] border border-accent/30 bg-ivory px-5 py-8">
            <h2 className="text-lg font-extrabold text-ink">
              امکان تشخیص سفارش وجود ندارد
            </h2>
            <p className="text-sm leading-7 text-muted">
              شناسه سفارش در آدرس صفحه موجود نیست یا معتبر نیست. بدون آن نمی‌توان
              وضعیت پرداخت را از سرور دریافت کرد.
            </p>
            <div className="flex flex-wrap gap-3">
              <Link
                to="/orders"
                className="inline-flex min-h-11 items-center justify-center rounded-full bg-forest px-5 text-sm font-semibold text-ivory transition-opacity hover:opacity-90"
              >
                فهرست سفارش‌ها
              </Link>
              <Link
                to="/menu"
                className="inline-flex min-h-11 items-center justify-center rounded-full border border-forest/12 bg-cream px-5 text-sm font-medium text-forest transition-colors hover:bg-sage/60"
              >
                بازگشت به منو
              </Link>
            </div>
          </div>
        ) : null}

        {orderId != null && (viewStatus === 'loading' || viewStatus === 'error') ? (
          <div className="space-y-3">
            {viewStatus === 'loading' ? (
              <p className="rounded-2xl border border-forest/8 bg-ivory px-4 py-6 text-sm text-muted">
                {retrying ? 'در حال بررسی مجدد…' : loadingHint}
              </p>
            ) : (
              <SectionState
                status="error"
                errorMessage={errorMessage}
                onRetry={handleRetry}
              />
            )}
          </div>
        ) : null}

        {orderId != null && viewStatus === 'ready' && viewSnapshot ? (
          <div className="space-y-5">
            <div
              className={`rounded-[1.5rem] border px-5 py-6 ${toneClasses(copy.tone)}`}
              role="status"
            >
              <h2 className="text-xl font-extrabold text-ink">{copy.title}</h2>
              <p className="mt-2 text-sm leading-7 text-muted">{copy.body}</p>
            </div>
            {finalizationNotice && paymentStatus === 'pending' ? (
              <p className="text-sm leading-7 text-muted" role="status">
                {FINALIZATION_PENDING_NOTICE}
              </p>
            ) : null}
            {viewSnapshot.duplicate_review && paymentStatus !== 'duplicate' ? (
              <div
                className="rounded-[1.5rem] border border-accent/30 bg-accent/10 px-5 py-6"
                role="status"
              >
                <h2 className="text-xl font-extrabold text-ink">
                  پرداخت تکراری نیازمند بررسی
                </h2>
                <p className="mt-2 text-sm leading-7 text-muted">
                  یک پرداخت دیگر توسط درگاه تأیید شده اما روی این سفارش اعمال
                  نشده است. وضعیت سفارش بالا معتبر است و پرداخت اضافی باید
                  جداگانه بررسی شود.
                </p>
              </div>
            ) : null}

            <dl className="space-y-3 rounded-[1.5rem] border border-forest/8 bg-ivory p-5 text-sm">
              <div className="flex items-center justify-between gap-3">
                <dt className="text-muted">شناسه سفارش</dt>
                <dd className="font-bold text-ink">#{viewSnapshot.order_id}</dd>
              </div>
              <div className="flex items-center justify-between gap-3">
                <dt className="text-muted">وضعیت سفارش</dt>
                <dd>
                  <span
                    className={`inline-flex rounded-full px-2.5 py-1 text-[11px] font-bold ${orderStatusMeta.className}`}
                  >
                    {orderStatusMeta.label}
                  </span>
                </dd>
              </div>
              <div className="flex items-center justify-between gap-3">
                <dt className="text-muted">وضعیت پرداخت</dt>
                <dd className="font-semibold text-ink">
                  {String(viewSnapshot.payment_status ?? '—')}
                </dd>
              </div>
              {viewSnapshot.payment_id != null ? (
                <div className="flex items-center justify-between gap-3">
                  <dt className="text-muted">شناسه پرداخت</dt>
                  <dd className="font-semibold text-ink">#{viewSnapshot.payment_id}</dd>
                </div>
              ) : null}
              {viewSnapshot.amount != null && viewSnapshot.amount !== '' ? (
                <div className="flex items-center justify-between gap-3 border-t border-forest/8 pt-3">
                  <dt className="font-bold text-ink">مبلغ</dt>
                  <dd className="text-base font-extrabold text-forest">
                    {formatToman(viewSnapshot.amount)}
                    <span className="mr-1 text-xs font-medium text-muted">
                      تومان
                    </span>
                  </dd>
                </div>
              ) : null}
            </dl>

            <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap">
              {canRetry ? (
                <button
                  type="button"
                  className="inline-flex min-h-11 items-center justify-center rounded-full border border-forest/12 bg-cream px-5 text-sm font-semibold text-forest transition-colors hover:bg-sage/60 disabled:opacity-50"
                  disabled={retrying || viewStatus === 'loading'}
                  onClick={handleRetry}
                >
                  {retrying ? 'در حال بررسی…' : 'بررسی مجدد'}
                </button>
              ) : null}
              <Link
                to={`/orders/${viewSnapshot.order_id}`}
                className="inline-flex min-h-11 items-center justify-center rounded-full bg-forest px-5 text-sm font-semibold text-ivory transition-opacity hover:opacity-90"
              >
                مشاهده جزئیات سفارش
              </Link>
              <Link
                to="/orders"
                className="inline-flex min-h-11 items-center justify-center rounded-full border border-forest/12 bg-ivory px-5 text-sm font-medium text-forest transition-colors hover:bg-sage/60"
              >
                فهرست سفارش‌ها
              </Link>
            </div>
          </div>
        ) : null}
      </section>
    </div>
  )
}

export default PaymentResultPage
