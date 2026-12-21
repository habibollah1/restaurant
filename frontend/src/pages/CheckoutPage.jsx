import { useEffect, useRef, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import FoodMedia from '../components/home/FoodMedia'
import SectionState from '../components/home/SectionState'
import Alert from '../components/ui/Alert'
import Button, { buttonClassName } from '../components/ui/Button'
import PageHeader from '../components/ui/PageHeader'
import { useCart } from '../context/CartContext'
import { ApiError } from '../services/api'
import { getMyCustomer } from '../services/customers'
import { useAuthSession } from '../context/AuthSessionContext'
import { createOrder } from '../services/orders'
import { formatCartMergeNotices } from '../utils/cartMergeNotice'
import { formatToman } from '../utils/formatMoney'
import { mapCartItemVisual } from '../utils/menuDisplay'

const LOGIN_RETURN_STATE = { from: '/checkout' }

export function formatApiError(error, fallback) {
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

function CheckoutPage() {
  const { isAuthenticated, subject } = useAuthSession()
  const navigate = useNavigate()
  const {
    cart,
    items,
    status: cartStatus,
    errorMessage: cartErrorMessage,
    isEmpty,
    mergeNotices,
    clearMergeNotices,
    refreshCart,
  } = useCart()

  const [customer, setCustomer] = useState(null)
  const [customerSubject, setCustomerSubject] = useState(subject)
  const [customerStatus, setCustomerStatus] = useState('loading')
  const [customerError, setCustomerError] = useState('')
  const [customerReloadKey, setCustomerReloadKey] = useState(0)

  const [submitting, setSubmitting] = useState(false)
  const [submitError, setSubmitError] = useState('')
  const [createdOrder, setCreatedOrder] = useState(null)
  const submittingRef = useRef(false)
  /** Stays true after a successful create so a second POST cannot race state. */
  const orderCompletedRef = useRef(false)

  useEffect(() => {
    if (!isAuthenticated) return undefined

    const controller = new AbortController()
    let alive = true

    ;(async () => {
      setCustomerStatus('loading')
      setCustomerError('')
      setCustomer(null)

      try {
        const profile = await getMyCustomer({ signal: controller.signal })
        if (!alive || controller.signal.aborted) return
        setCustomer(profile)
        setCustomerSubject(subject)
        setCustomerStatus('ready')
      } catch (error) {
        if (!alive || controller.signal.aborted) return
        setCustomer(null)
        setCustomerSubject(subject)
        setCustomerStatus('error')
        if (error instanceof ApiError && error.status === 404) {
          setCustomerError(
            'پروفایل مشتری برای این حساب یافت نشد. آدرس تحویل در سیستم ثبت نشده است.',
          )
          return
        }
        setCustomerError(
          formatApiError(error, 'دریافت آدرس مشتری ناموفق بود.'),
        )
      }
    })()

    return () => {
      alive = false
      controller.abort()
    }
  }, [isAuthenticated, subject, customerReloadKey])

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={LOGIN_RETURN_STATE} />
  }

  const sessionMatches = customerSubject === subject
  const viewCustomer = sessionMatches ? customer : null
  const viewCustomerStatus = sessionMatches ? customerStatus : 'loading'

  const cartReady = cartStatus === 'ready'
  const canSubmit =
    cartReady &&
    !isEmpty &&
    Boolean(cart?.id) &&
    viewCustomerStatus === 'ready' &&
    Boolean(viewCustomer?.address?.trim()) &&
    !submitting &&
    !createdOrder

  const handlePlaceOrder = async () => {
    if (
      submittingRef.current ||
      orderCompletedRef.current ||
      createdOrder ||
      !canSubmit
    ) {
      return
    }

    submittingRef.current = true
    setSubmitting(true)
    setSubmitError('')

    try {
      const order = await createOrder({ cart_id: cart.id })

      // Lock retries immediately (ref + state) before any async follow-up work.
      orderCompletedRef.current = true
      setCreatedOrder(order)
      setSubmitting(false)

      navigate(`/orders/${order.id}`, {
        replace: true,
        state: { order },
      })

      // Refresh must not block navigation or surface as order failure.
      void refreshCart().catch(() => {})
    } catch (error) {
      if (orderCompletedRef.current) return

      submittingRef.current = false
      setSubmitting(false)
      setSubmitError(
        formatApiError(error, 'ثبت سفارش ناموفق بود. لطفاً دوباره تلاش کنید.'),
      )
    }
  }

  return (
    <div className="overflow-x-clip bg-cream">
      <section className="mx-auto max-w-6xl px-4 py-8 md:px-6 md:py-10">
        <PageHeader
          className="mb-6"
          eyebrow="تکمیل خرید"
          title="ثبت سفارش"
          description="خلاصه سبد و آدرس تحویل را بررسی کنید، سپس سفارش را ثبت نمایید."
        />

        {cartStatus === 'ready' && formatCartMergeNotices(mergeNotices) ? (
          <Alert tone="warning" className="mb-4">
            <p>{formatCartMergeNotices(mergeNotices)}</p>
            <button
              type="button"
              className="mt-2 text-sm font-bold text-forest"
              onClick={clearMergeNotices}
            >
              متوجه شدم
            </button>
          </Alert>
        ) : null}

        {cartStatus === 'loading' || cartStatus === 'error' ? (
          <SectionState
            status={cartStatus}
            errorMessage={cartErrorMessage}
            onRetry={() => refreshCart()}
          />
        ) : null}

        {cartReady && isEmpty ? (
          <div className="rounded-card border border-border bg-surface px-5 py-10 text-center shadow-card">
            <p className="text-base font-bold text-ink">سبد خرید خالی است</p>
            <p className="mt-2 text-sm leading-7 text-muted">
              برای ثبت سفارش ابتدا از منو غذایی به سبد اضافه کنید.
            </p>
            <div className="mt-5 flex flex-wrap items-center justify-center gap-3">
              <Link to="/menu" className={buttonClassName('primary')}>
                مشاهده منو
              </Link>
              <Link to="/cart" className={buttonClassName('outline')}>
                بازگشت به سبد
              </Link>
            </div>
          </div>
        ) : null}

        {cartReady && !isEmpty ? (
          <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem] lg:items-start">
            <div className="space-y-4">
              <section className="space-y-3 rounded-card border border-border bg-surface p-4 sm:p-5">
                <h2 className="text-lg font-extrabold text-ink">اقلام سفارش</h2>
                <ul className="space-y-3">
                  {items.map((item) => {
                    const visual = mapCartItemVisual(item)
                    return (
                      <li
                        key={item.id}
                        className="flex flex-col gap-3 border-b border-forest/8 pb-3 last:border-b-0 last:pb-0 sm:flex-row sm:items-center"
                      >
                        <div className="h-20 w-full shrink-0 overflow-hidden rounded-2xl sm:h-20 sm:w-24">
                          <FoodMedia
                            src={visual.image}
                            tone={visual.imageTone}
                            alt={visual.name}
                            className="h-full w-full"
                          />
                        </div>
                        <div className="min-w-0 flex-1 space-y-1">
                          <h3 className="text-sm font-bold text-ink">{visual.name}</h3>
                          <p className="text-xs text-muted">
                            تعداد: {visual.quantity} × {visual.unitPriceLabel}{' '}
                            تومان
                          </p>
                        </div>
                        <p className="text-sm font-extrabold text-forest sm:text-left">
                          {visual.itemTotalLabel}
                          <span className="mr-1 text-xs font-medium text-muted">
                            تومان
                          </span>
                        </p>
                      </li>
                    )
                  })}
                </ul>
              </section>

              <section className="space-y-3 rounded-card border border-border bg-surface p-4 sm:p-5">
                <h2 className="text-lg font-extrabold text-ink">آدرس تحویل</h2>
                {viewCustomerStatus === 'loading' || viewCustomerStatus === 'error' ? (
                  <SectionState
                    status={viewCustomerStatus}
                    errorMessage={sessionMatches ? customerError : ''}
                    onRetry={() => setCustomerReloadKey((value) => value + 1)}
                  />
                ) : null}
                {viewCustomerStatus === 'ready' ? (
                  <div className="space-y-2 text-sm">
                    <p className="leading-7 text-ink whitespace-pre-wrap">
                      {viewCustomer.address}
                    </p>
                    {viewCustomer.coordinates ? (
                      <p className="text-xs text-muted">
                        مختصات: {viewCustomer.coordinates}
                      </p>
                    ) : null}
                  </div>
                ) : null}
              </section>
            </div>

            <aside className="space-y-4 rounded-card border border-border bg-surface p-5 shadow-card">
              <h2 className="text-lg font-extrabold text-ink">خلاصه پرداخت</h2>

              <dl className="space-y-3 text-sm">
                <div className="flex items-center justify-between gap-3">
                  <dt className="text-muted">جمع اقلام</dt>
                  <dd className="font-semibold text-ink">
                    {formatToman(cart?.subtotal)} تومان
                  </dd>
                </div>
                <div className="flex items-center justify-between gap-3">
                  <dt className="text-muted">تخفیف کوپن</dt>
                  <dd className="font-semibold text-ink">
                    {formatToman(cart?.discount_amount)} تومان
                  </dd>
                </div>
                {cart?.coupon_code ? (
                  <div className="flex items-center justify-between gap-3">
                    <dt className="text-muted">کد تخفیف</dt>
                    <dd className="font-semibold text-forest">{cart.coupon_code}</dd>
                  </div>
                ) : null}
                {cart?.coupon_notice ? (
                  <p className="text-xs leading-6 text-forest" role="status">
                    {cart.coupon_notice}
                  </p>
                ) : null}
                <div className="border-t border-forest/8 pt-3">
                  <div className="flex items-center justify-between gap-3">
                    <dt className="font-bold text-ink">مبلغ قابل پرداخت</dt>
                    <dd className="text-base font-extrabold text-forest">
                      {formatToman(cart?.total_price)} تومان
                    </dd>
                  </div>
                </div>
              </dl>

              {submitError ? <Alert tone="error">{submitError}</Alert> : null}

              {createdOrder ? (
                <Alert tone="success">
                  سفارش #{createdOrder.id} ثبت شد. در حال انتقال…
                </Alert>
              ) : null}

              <Button
                type="button"
                className="w-full"
                disabled={!canSubmit}
                loading={submitting}
                onClick={handlePlaceOrder}
              >
                ثبت سفارش
              </Button>

              {!viewCustomer?.address?.trim() && viewCustomerStatus === 'ready' ? (
                <p className="text-xs text-muted">
                  بدون آدرس معتبر امکان ثبت سفارش از این صفحه وجود ندارد.
                </p>
              ) : null}

              <Link
                to="/cart"
                className={buttonClassName('outline', 'w-full')}
              >
                بازگشت به سبد خرید
              </Link>
            </aside>
          </div>
        ) : null}
      </section>
    </div>
  )
}

export default CheckoutPage
