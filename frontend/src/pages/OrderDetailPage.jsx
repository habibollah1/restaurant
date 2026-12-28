import { useEffect, useRef, useState } from 'react'
import { Link, Navigate, useParams } from 'react-router-dom'
import SectionState from '../components/home/SectionState'
import Alert from '../components/ui/Alert'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import { ApiError } from '../services/api'
import { cancelOrder, getOrder } from '../services/orders'
import { useAuthSession } from '../context/AuthSessionContext'
import { getPaymentStatus, startPayment } from '../services/payments'
import { shouldCommitSessionResult, selectOrderDetailView } from '../utils/orderDetailSession'
import {
  ORDER_STATUS_CANCELED,
  ORDER_STATUS_PAID,
  ORDER_STATUS_UNPAID,
  formatOrderDateTime,
  formatOrderMoney,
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

/**
 * Classify POST /payments/start/ business errors from Backend detail text.
 * Backend maps PaymentError subclasses to HTTP 400 with English detail.
 */
export function resolvePaymentStartError(error) {
  if (error instanceof ApiError && error.status === 503) {
    return {
      kind: 'unavailable',
      text: 'پرداخت آنلاین فعلاً در دسترس نیست. سفارش تا پرداخت موفق، پرداخت‌نشده باقی می‌ماند.',
    }
  }

  const detail = formatApiError(error, 'شروع پرداخت ناموفق بود.')

  if (/already been paid|successful payment already exists/i.test(detail)) {
    return {
      kind: 'already_paid',
      text: detail,
    }
  }
  if (/canceled orders cannot|not available for payment/i.test(detail)) {
    return {
      kind: 'not_payable',
      text: detail,
    }
  }
  if (/does not require gateway payment/i.test(detail)) {
    return {
      kind: 'free_order',
      text: detail,
    }
  }
  if (
    /initialization is already in progress|outcome is unknown|Do not retry/i.test(
      detail,
    )
  ) {
    return {
      kind: 'in_progress',
      text: detail,
    }
  }

  return { kind: 'generic', text: detail }
}

function OrderDetailPage() {
  const { id } = useParams()
  const { isAuthenticated, subject } = useAuthSession()
  const subjectRef = useRef(subject)
  const actionAbortRef = useRef(null)

  useEffect(() => {
    subjectRef.current = subject
  }, [subject])

  const [order, setOrder] = useState(null)
  const [orderSubject, setOrderSubject] = useState(subject)
  const [status, setStatus] = useState('loading')
  /** True only after a successful GET /orders/{id}/ for the current route id. */
  const [orderVerified, setOrderVerified] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  const [canceling, setCanceling] = useState(false)
  const [cancelError, setCancelError] = useState('')
  const [cancelSuccess, setCancelSuccess] = useState('')
  const [refreshWarning, setRefreshWarning] = useState('')
  const cancelingRef = useRef(false)

  const [paying, setPaying] = useState(false)
  const [payError, setPayError] = useState('')
  const payingRef = useRef(false)
  const [paymentUnavailable, setPaymentUnavailable] = useState(false)
  const [paymentStatus, setPaymentStatus] = useState(null)

  useEffect(() => {
    if (!isAuthenticated || !id) return undefined

    const controller = new AbortController()
    let alive = true
    const requestedId = String(id)
    const startedSubject = subject

    ;(async () => {
      // History seed is not ownership. Show nothing until this GET succeeds.
      setOrderVerified(false)
      setOrder(null)
      setOrderSubject(startedSubject)
      setStatus('loading')
      setErrorMessage('')
      setCancelError('')
      setCancelSuccess('')
      setRefreshWarning('')
      setPayError('')
      setPaymentUnavailable(false)
      setPaymentStatus(null)

      try {
        const payload = await getOrder(id, { signal: controller.signal })
        if (
          !shouldCommitSessionResult(
            startedSubject,
            subjectRef.current,
            !alive || controller.signal.aborted,
          )
        ) {
          return
        }
        if (String(payload?.id) !== requestedId) return

        let nextPaymentStatus = 'none'
        try {
          const paymentPayload = await getPaymentStatus({
            order_id: payload.id,
            signal: controller.signal,
          })
          if (
            !shouldCommitSessionResult(
              startedSubject,
              subjectRef.current,
              !alive || controller.signal.aborted,
            )
          ) {
            return
          }
          nextPaymentStatus = paymentPayload?.payment_status ?? 'none'
        } catch {
          // Cancel stays locked until payment status is known.
          nextPaymentStatus = null
        }

        setOrder(payload)
        setOrderSubject(startedSubject)
        setOrderVerified(true)
        setPaymentStatus(nextPaymentStatus)
        setStatus('ready')
        setRefreshWarning('')
      } catch (error) {
        if (
          !shouldCommitSessionResult(
            startedSubject,
            subjectRef.current,
            !alive || controller.signal.aborted,
          )
        ) {
          return
        }

        setOrder(null)
        setOrderSubject(startedSubject)
        setOrderVerified(false)
        setPaymentStatus(null)
        setStatus('error')
        setErrorMessage(
          error instanceof ApiError && error.status === 404
            ? 'سفارش موردنظر پیدا نشد.'
            : formatApiError(error, 'دریافت جزئیات سفارش ناموفق بود.'),
        )
      }
    })()

    return () => {
      alive = false
      controller.abort()
      actionAbortRef.current?.abort()
    }
  }, [id, isAuthenticated, subject, reloadKey])

  if (!isAuthenticated) {
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: `/orders/${id ?? ''}` }}
      />
    )
  }

  const { viewOrder, viewStatus, viewVerified } = selectOrderDetailView({
      order,
      orderSubject,
      subject,
      status,
      orderVerified,
    })

  const statusMeta = getOrderStatusMeta(viewOrder?.status)
  const actionsUnlocked =
    viewVerified && viewStatus === 'ready' && viewOrder != null
  const paymentBlocksCancel =
    paymentStatus == null ||
    paymentStatus === 'pending' ||
    paymentStatus === 'success'
  const canCancel =
    actionsUnlocked &&
    order.status === ORDER_STATUS_UNPAID &&
    !paymentBlocksCancel &&
    !canceling &&
    !paying
  const canPay =
    actionsUnlocked &&
    order.status === ORDER_STATUS_UNPAID &&
    Number(order.total_price) > 0 &&
    !paying &&
    !canceling &&
    !paymentUnavailable

  const handleStartPayment = async () => {
    if (
      !orderVerified ||
      !order?.id ||
      payingRef.current ||
      cancelingRef.current ||
      order.status !== ORDER_STATUS_UNPAID ||
      Number(order.total_price) <= 0 ||
      paymentUnavailable
    ) {
      return
    }

    const orderId = order.id
    const startedSubject = subjectRef.current
    actionAbortRef.current?.abort()
    const controller = new AbortController()
    actionAbortRef.current = controller
    payingRef.current = true
    setPaying(true)
    setPayError('')
    setCancelError('')
    let leavingForGateway = false

    const stillCurrent = () =>
      shouldCommitSessionResult(
        startedSubject,
        subjectRef.current,
        controller.signal.aborted,
      )

    try {
      const result = await startPayment(
        { order_id: orderId },
        { signal: controller.signal },
      )
      if (!stillCurrent()) return
      const paymentUrl = result?.payment_url

      if (!paymentUrl || typeof paymentUrl !== 'string') {
        setPayError('آدرس درگاه پرداخت دریافت نشد. لطفاً دوباره تلاش کنید.')
        return
      }

      // Keep lock until the browser leaves this page for the gateway.
      leavingForGateway = true
      window.location.assign(paymentUrl)
    } catch (error) {
      if (!stillCurrent()) return
      const resolved = resolvePaymentStartError(error)
      setPayError(resolved.text)

      if (resolved.kind === 'unavailable') {
        setPaymentUnavailable(true)
        return
      }

      if (
        resolved.kind === 'already_paid' ||
        resolved.kind === 'not_payable'
      ) {
        try {
          const refreshed = await getOrder(orderId, { signal: controller.signal })
          if (!stillCurrent()) return
          setOrder(refreshed)
          setOrderSubject(startedSubject)
          setStatus('ready')
        } catch {
          if (!stillCurrent()) return
          if (resolved.kind === 'already_paid') {
            setOrder((previous) =>
              previous
                ? { ...previous, status: ORDER_STATUS_PAID }
                : previous,
            )
          } else if (/canceled orders cannot/i.test(resolved.text)) {
            setOrder((previous) =>
              previous
                ? { ...previous, status: ORDER_STATUS_CANCELED }
                : previous,
            )
          }
        }
      }
    } finally {
      if (!leavingForGateway && actionAbortRef.current === controller) {
        payingRef.current = false
        setPaying(false)
      }
    }
  }

  const handleCancel = async () => {
    if (
      !orderVerified ||
      !order?.id ||
      cancelingRef.current ||
      payingRef.current ||
      order.status !== ORDER_STATUS_UNPAID ||
      paymentBlocksCancel
    ) {
      return
    }

    const confirmed = window.confirm(
      `آیا از لغو سفارش #${order.id} مطمئن هستید؟ این عمل برای سفارش پرداخت‌نشده اعمال می‌شود.`,
    )
    if (!confirmed) return

    const orderId = order.id
    const startedSubject = subjectRef.current
    actionAbortRef.current?.abort()
    const controller = new AbortController()
    actionAbortRef.current = controller
    cancelingRef.current = true
    setCanceling(true)
    setCancelError('')
    setCancelSuccess('')
    setRefreshWarning('')

    const stillCurrent = () =>
      shouldCommitSessionResult(
        startedSubject,
        subjectRef.current,
        controller.signal.aborted,
      )

    try {
      try {
        await cancelOrder(orderId, { signal: controller.signal })
      } catch (error) {
        if (!stillCurrent()) return
        if (error instanceof ApiError && error.status === 409) {
          setCancelError(
            formatApiError(
              error,
              'این سفارش قابل لغو نیست (مثلاً پرداخت شده است).',
            ),
          )
          try {
            const refreshed = await getOrder(orderId, { signal: controller.signal })
            if (!stillCurrent()) return
            setOrder(refreshed)
            setOrderSubject(startedSubject)
            setStatus('ready')
            try {
              const paymentPayload = await getPaymentStatus({
                order_id: orderId,
                signal: controller.signal,
              })
              if (!stillCurrent()) return
              setPaymentStatus(paymentPayload?.payment_status ?? 'none')
            } catch {
              setPaymentStatus(null)
            }
          } catch {
            // Keep previous snapshot if refresh after 409 fails.
          }
        } else {
          setCancelError(
            formatApiError(error, 'لغو سفارش ناموفق بود. لطفاً دوباره تلاش کنید.'),
          )
        }
        return
      }

      if (!stillCurrent()) return

      // Cancel succeeded independently of the following refresh.
      setCancelSuccess('سفارش با موفقیت لغو شد.')
      setOrder((previous) =>
        previous
          ? { ...previous, status: ORDER_STATUS_CANCELED }
          : previous,
      )
      setOrderSubject(startedSubject)
      setStatus('ready')

      try {
        const refreshed = await getOrder(orderId, { signal: controller.signal })
        if (!stillCurrent()) return
        setOrder(refreshed)
        setOrderSubject(startedSubject)
        setRefreshWarning('')
      } catch {
        if (!stillCurrent()) return
        setRefreshWarning(
          'لغو انجام شد، اما دریافت جزئیات به‌روز ناموفق بود. برای همگام‌سازی دوباره تلاش کنید.',
        )
      }
    } finally {
      if (actionAbortRef.current === controller) {
        cancelingRef.current = false
        setCanceling(false)
      }
    }
  }

  return (
    <div className="overflow-x-clip bg-cream">
      <section className="mx-auto max-w-6xl px-4 py-8 md:px-6 md:py-10">
        <Link
          to="/orders"
          className="mb-6 inline-flex min-h-11 items-center rounded-control px-1 text-sm font-medium text-forest transition-colors hover:text-primary-hover"
        >
          بازگشت به فهرست سفارش‌ها
        </Link>

        {viewStatus === 'loading' || (viewStatus === 'error' && !viewOrder) ? (
          <SectionState
            status={viewStatus === 'error' ? 'error' : 'loading'}
            errorMessage={errorMessage}
            onRetry={() => setReloadKey((value) => value + 1)}
          />
        ) : null}

        {viewOrder ? (
          <div className="space-y-6">
            {viewStatus === 'error' && errorMessage ? (
              <div
                role="alert"
                className="rounded-2xl border border-accent/30 bg-ivory px-4 py-3 text-sm text-forest"
              >
                <p>{errorMessage}</p>
                <p className="mt-1 text-xs text-muted">
                  تا دریافت موفق جزئیات از سرور، پرداخت و لغو در دسترس نیست.
                </p>
                <Button
                  type="button"
                  variant="outline"
                  className="mt-3"
                  onClick={() => setReloadKey((value) => value + 1)}
                >
                  تلاش مجدد
                </Button>
              </div>
            ) : null}

            {!viewVerified && viewStatus === 'ready' && !errorMessage ? (
              <p className="rounded-2xl border border-forest/8 bg-ivory px-4 py-3 text-sm text-muted">
                در حال همگام‌سازی جزئیات سفارش با سرور…
              </p>
            ) : null}

            <Card as="header" className="space-y-3 p-5">
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-h1-sm text-text md:text-h1">
                  سفارش #{viewOrder.id}
                </h1>
                <span
                  className={`inline-flex rounded-full px-2.5 py-1 text-[11px] font-bold ${statusMeta.className}`}
                >
                  {statusMeta.label}
                </span>
              </div>
              <p className="text-sm text-muted">
                تاریخ ثبت: {formatOrderDateTime(order.datetime_created)}
              </p>
            </Card>

            <Card className="space-y-3 p-4 sm:p-5">
              <h2 className="text-lg font-extrabold text-ink">اقلام سفارش</h2>
              {Array.isArray(order.items) && order.items.length > 0 ? (
                <ul className="space-y-3">
                  {order.items.map((item) => (
                    <li
                      key={item.id}
                      className="flex flex-col gap-2 border-b border-forest/8 pb-3 last:border-b-0 last:pb-0 sm:flex-row sm:items-center sm:justify-between"
                    >
                      <div>
                        <p className="text-sm font-bold text-ink">
                          {item.food?.name ?? 'غذا'}
                        </p>
                        <p className="mt-1 text-xs text-muted">
                          تعداد: {(item.quantity ?? 0).toLocaleString('fa-IR')} ×{' '}
                          {formatOrderMoney(item.price)} تومان
                        </p>
                      </div>
                      <p className="text-sm font-extrabold text-forest">
                        {formatOrderMoney(item.item_total)}
                        <span className="mr-1 text-xs font-medium text-muted">
                          تومان
                        </span>
                      </p>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-muted">قلمی برای این سفارش ثبت نشده است.</p>
              )}
            </Card>

            <Card as="aside" className="space-y-4 p-5">
              <h2 className="text-lg font-extrabold text-ink">خلاصه مالی</h2>
              <dl className="space-y-3 text-sm">
                <div className="flex items-center justify-between gap-3">
                  <dt className="text-muted">جمع اقلام</dt>
                  <dd className="font-semibold text-ink">
                    {formatOrderMoney(order.subtotal)} تومان
                  </dd>
                </div>
                <div className="flex items-center justify-between gap-3">
                  <dt className="text-muted">تخفیف کوپن</dt>
                  <dd className="font-semibold text-ink">
                    {formatOrderMoney(order.discount_amount)} تومان
                  </dd>
                </div>
                {order.coupon_code ? (
                  <div className="flex items-center justify-between gap-3">
                    <dt className="text-muted">کد تخفیف</dt>
                    <dd className="font-semibold text-forest">{order.coupon_code}</dd>
                  </div>
                ) : null}
                <div className="border-t border-forest/8 pt-3">
                  <div className="flex items-center justify-between gap-3">
                    <dt className="font-bold text-ink">مبلغ قابل پرداخت</dt>
                    <dd className="text-base font-extrabold text-forest">
                      {formatOrderMoney(order.total_price)} تومان
                    </dd>
                  </div>
                </div>
              </dl>

              {cancelSuccess ? (
                <p
                  role="status"
                  className="rounded-2xl border border-forest/15 bg-cream px-4 py-3 text-sm text-forest"
                >
                  {cancelSuccess}
                </p>
              ) : null}

              {refreshWarning ? (
                <div
                  role="status"
                  className="rounded-2xl border border-accent/30 bg-cream px-4 py-3 text-sm text-forest"
                >
                  <p>{refreshWarning}</p>
                  <Button
                    type="button"
                    variant="outline"
                    className="mt-3"
                    onClick={() => setReloadKey((value) => value + 1)}
                  >
                    تلاش مجدد برای دریافت جزئیات
                  </Button>
                </div>
              ) : null}

              {cancelError ? <Alert tone="error">{cancelError}</Alert> : null}

              {payError ? <Alert tone="error">{payError}</Alert> : null}

              {actionsUnlocked && order.status === ORDER_STATUS_UNPAID ? (
                <div className="space-y-2">
                  {Number(order.total_price) > 0 ? (
                    <Button
                      type="button"
                      className="w-full"
                      disabled={!canPay}
                      loading={paying}
                      onClick={handleStartPayment}
                    >
                      {`پرداخت ${formatOrderMoney(order.total_price)} تومان`}
                    </Button>
                  ) : null}
                  {paymentBlocksCancel ? (
                    <p className="text-xs leading-6 text-muted">
                      تا وقتی پرداخت این سفارش در جریان است یا وضعیت آن مشخص
                      نشده، امکان لغو وجود ندارد.
                    </p>
                  ) : (
                    <Button
                      type="button"
                      variant="danger"
                      className="w-full"
                      disabled={!canCancel}
                      loading={canceling}
                      onClick={handleCancel}
                    >
                      لغو سفارش
                    </Button>
                  )}
                </div>
              ) : null}
            </Card>
          </div>
        ) : null}
      </section>
    </div>
  )
}

export default OrderDetailPage
