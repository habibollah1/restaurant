import { useEffect, useState } from 'react'
import { Link, Navigate } from 'react-router-dom'
import MenuPagination from '../components/menu/MenuPagination'
import SectionState from '../components/home/SectionState'
import { ApiError } from '../services/api'
import { useAuthSession } from '../context/AuthSessionContext'
import { listOrders, listOrdersByUrl } from '../services/orders'
import {
  formatOrderDateTime,
  formatOrderMoney,
  getOrderStatusMeta,
  normalizeOrdersListPayload,
  sumOrderItemQuantities,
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

function OrdersPage() {
  const { isAuthenticated, subject } = useAuthSession()

  const [orders, setOrders] = useState([])
  const [dataSubject, setDataSubject] = useState(subject)
  const [status, setStatus] = useState('loading')
  const [errorMessage, setErrorMessage] = useState('')
  const [reloadKey, setReloadKey] = useState(0)
  const [pageUrl, setPageUrl] = useState(null)
  const [nextUrl, setNextUrl] = useState(null)
  const [previousUrl, setPreviousUrl] = useState(null)
  const [ordersCount, setOrdersCount] = useState(0)
  const [paginated, setPaginated] = useState(false)

  useEffect(() => {
    if (!isAuthenticated) return undefined

    const controller = new AbortController()
    let alive = true

    ;(async () => {
      setStatus('loading')
      setErrorMessage('')
      setOrders([])

      try {
        const payload = pageUrl
          ? await listOrdersByUrl(pageUrl, { signal: controller.signal })
          : await listOrders({ signal: controller.signal })

        if (!alive || controller.signal.aborted) return

        const normalized = normalizeOrdersListPayload(payload)
        setDataSubject(subject)
        setOrders(normalized.results)
        setNextUrl(normalized.next)
        setPreviousUrl(normalized.previous)
        setOrdersCount(normalized.count)
        setPaginated(normalized.paginated)
        setStatus(normalized.results.length === 0 ? 'empty' : 'ready')
      } catch (error) {
        if (!alive || controller.signal.aborted) return
        setOrders([])
        setDataSubject(subject)
        setNextUrl(null)
        setPreviousUrl(null)
        setOrdersCount(0)
        setPaginated(false)
        setStatus('error')
        setErrorMessage(
          formatApiError(error, 'دریافت فهرست سفارش‌ها ناموفق بود.'),
        )
      }
    })()

    return () => {
      alive = false
      controller.abort()
    }
  }, [isAuthenticated, subject, pageUrl, reloadKey])

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: '/orders' }} />
  }

  const sessionMatches = dataSubject === subject
  const visibleOrders = sessionMatches ? orders : []
  const visibleStatus = sessionMatches ? status : 'loading'

  return (
    <div className="overflow-x-clip bg-cream">
      <section className="mx-auto max-w-6xl px-4 py-8 md:px-6 md:py-10">
        <div className="mb-6 space-y-1">
          <p className="text-sm font-medium text-accent">حساب کاربری</p>
          <h1 className="text-2xl font-extrabold text-ink md:text-3xl">
            سفارش‌های من
          </h1>
          <p className="text-sm text-muted">
            فهرست سفارش‌های ثبت‌شده و وضعیت پرداخت آن‌ها.
          </p>
        </div>

        {visibleStatus === 'loading' || visibleStatus === 'error' ? (
          <SectionState
            status={visibleStatus}
            errorMessage={sessionMatches ? errorMessage : ''}
            onRetry={() => {
              setPageUrl(null)
              setReloadKey((value) => value + 1)
            }}
          />
        ) : null}

        {visibleStatus === 'empty' ? (
          <div className="rounded-[1.5rem] border border-forest/8 bg-ivory px-5 py-10 text-center">
            <p className="text-base font-bold text-ink">هنوز سفارشی ندارید</p>
            <p className="mt-2 text-sm leading-7 text-muted">
              پس از ثبت سفارش از سبد خرید، سفارش‌ها اینجا نمایش داده می‌شوند.
            </p>
            <Link
              to="/menu"
              className="mt-5 inline-flex min-h-11 items-center justify-center rounded-full bg-forest px-5 text-sm font-semibold text-ivory transition-opacity hover:opacity-90"
            >
              مشاهده منو
            </Link>
          </div>
        ) : null}

        {visibleStatus === 'ready' ? (
          <div className="space-y-4">
            <ul className="space-y-3">
              {visibleOrders.map((order) => {
                const statusMeta = getOrderStatusMeta(order.status)
                const qty = sumOrderItemQuantities(order)

                return (
                  <li key={order.id}>
                    <Link
                      to={`/orders/${order.id}`}
                      className="block rounded-[1.5rem] border border-forest/8 bg-ivory p-4 transition-colors hover:bg-sage/30 sm:p-5"
                    >
                      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                        <div className="space-y-1.5">
                          <div className="flex flex-wrap items-center gap-2">
                            <h2 className="text-base font-bold text-ink">
                              سفارش #{order.id}
                            </h2>
                            <span
                              className={`inline-flex rounded-full px-2.5 py-1 text-[11px] font-bold ${statusMeta.className}`}
                            >
                              {statusMeta.label}
                            </span>
                          </div>
                          <p className="text-xs text-muted">
                            {formatOrderDateTime(order.datetime_created)}
                          </p>
                          <p className="text-sm text-muted">
                            {qty.toLocaleString('fa-IR')} قلم
                          </p>
                        </div>

                        <div className="flex items-center justify-between gap-4 sm:flex-col sm:items-end sm:justify-center">
                          <p className="text-base font-extrabold text-forest">
                            {formatOrderMoney(order.total_price)}
                            <span className="mr-1 text-xs font-medium text-muted">
                              تومان
                            </span>
                          </p>
                          <span className="text-xs font-medium text-forest">
                            مشاهده جزئیات
                          </span>
                        </div>
                      </div>
                    </Link>
                  </li>
                )
              })}
            </ul>

            {paginated ? (
              <MenuPagination
                count={ordersCount}
                nextUrl={nextUrl}
                previousUrl={previousUrl}
                disabled={visibleStatus === 'loading'}
                onNext={(url) => setPageUrl(url)}
                onPrevious={(url) => setPageUrl(url)}
              />
            ) : null}
          </div>
        ) : null}
      </section>
    </div>
  )
}

export default OrdersPage
