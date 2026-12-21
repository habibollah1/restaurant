import { useState } from 'react'
import { Link } from 'react-router-dom'
import FoodMedia from '../components/home/FoodMedia'
import SectionState from '../components/home/SectionState'
import Button, { buttonClassName } from '../components/ui/Button'
import Card from '../components/ui/Card'
import { inputClassName } from '../components/ui/Input'
import PageHeader from '../components/ui/PageHeader'
import Alert from '../components/ui/Alert'
import { useCart } from '../context/CartContext'
import { formatCartMergeNotices } from '../utils/cartMergeNotice'
import { formatToman } from '../utils/formatMoney'
import { mapCartItemVisual } from '../utils/menuDisplay'

function CartPage() {
  const {
    cart,
    items,
    status,
    errorMessage,
    actionError,
    clearActionError,
    isEmpty,
    isAuthenticated,
    isItemPending,
    couponPending,
    mergeNotices,
    clearMergeNotices,
    refreshCart,
    updateItemQuantity,
    removeItem,
    applyCartCoupon,
  } = useCart()

  const [couponCode, setCouponCode] = useState('')
  const [couponMessage, setCouponMessage] = useState('')
  const mergeNoticeText = formatCartMergeNotices(mergeNotices)

  const handleIncrease = async (item) => {
    clearActionError()
    const next = (item.quantity || 0) + 1
    if (next > 32767) return
    try {
      await updateItemQuantity(item.id, next)
    } catch {
      // actionError is set in context
    }
  }

  const handleDecrease = async (item) => {
    clearActionError()
    const next = (item.quantity || 0) - 1
    if (next < 1) return
    try {
      await updateItemQuantity(item.id, next)
    } catch {
      // actionError is set in context
    }
  }

  const handleRemove = async (itemId) => {
    clearActionError()
    try {
      await removeItem(itemId)
    } catch {
      // actionError is set in context
    }
  }

  const handleApplyCoupon = async (event) => {
    event.preventDefault()
    clearActionError()
    setCouponMessage('')
    try {
      await applyCartCoupon(couponCode)
      setCouponMessage('کد تخفیف با موفقیت اعمال شد.')
      setCouponCode('')
    } catch {
      setCouponMessage('')
    }
  }

  return (
    <div className="overflow-x-clip bg-cream">
      <section className="mx-auto max-w-6xl px-4 py-8 md:px-6 md:py-10">
        <PageHeader className="mb-6" eyebrow="سفارش شما" title="سبد خرید" />

        {status === 'loading' || status === 'error' ? (
          <SectionState
            status={status}
            errorMessage={errorMessage}
            onRetry={() => refreshCart()}
          />
        ) : null}

        {status === 'ready' && mergeNoticeText ? (
          <Alert tone="warning" className="mb-4">
            <p>{mergeNoticeText}</p>
            <button
              type="button"
              className="mt-2 text-sm font-bold text-forest"
              onClick={clearMergeNotices}
            >
              متوجه شدم
            </button>
          </Alert>
        ) : null}

        {status === 'ready' && isEmpty ? (
          <Card className="px-5 py-10 text-center">
            <p className="text-base font-bold text-ink">سبد خرید خالی است</p>
            <p className="mt-2 text-sm leading-7 text-muted">
              هنوز غذایی به سبد اضافه نکرده‌اید. از منو انتخاب کنید.
            </p>
            <Link to="/menu" className={buttonClassName('primary', 'mt-5')}>
              مشاهده منو
            </Link>
          </Card>
        ) : null}

        {status === 'ready' && !isEmpty ? (
          <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_20rem] lg:items-start">
            <div className="space-y-3">
              {actionError ? (
                <p
                  role="alert"
                  className="rounded-2xl border border-accent/30 bg-ivory px-4 py-3 text-sm text-forest"
                >
                  {actionError}
                </p>
              ) : null}

              <ul className="space-y-3">
                {items.map((item) => {
                  const visual = mapCartItemVisual(item)
                  const busy = isItemPending(item.id)

                  return (
                    <Card
                      as="li"
                      key={item.id}
                      className="flex flex-col gap-4 p-4 sm:flex-row sm:items-center sm:p-5"
                    >
                      <div className="h-24 w-full shrink-0 overflow-hidden rounded-2xl sm:h-24 sm:w-28">
                        <FoodMedia
                          src={visual.image}
                          tone={visual.imageTone}
                          alt={visual.name}
                          className="h-full w-full"
                        />
                      </div>

                      <div className="min-w-0 flex-1 space-y-3">
                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <div>
                            <h2 className="text-base font-bold text-ink">{visual.name}</h2>
                            <p className="mt-1 text-sm text-muted">
                              قیمت واحد:{' '}
                              <span className="font-semibold text-forest">
                                {visual.unitPriceLabel}
                              </span>{' '}
                              تومان
                            </p>
                          </div>
                          <p className="text-sm font-extrabold text-forest">
                            {visual.itemTotalLabel}
                            <span className="mr-1 text-xs font-medium text-muted">
                              تومان
                            </span>
                          </p>
                        </div>

                        <div className="flex flex-wrap items-center gap-2">
                          <div className="inline-flex items-center rounded-full border border-forest/12 bg-cream">
                            <Button
                              type="button"
                              variant="ghost"
                              className="size-11 !px-0"
                              aria-label="کاهش تعداد"
                              disabled={busy || visual.quantity <= 1}
                              onClick={() => handleDecrease(item)}
                            >
                              −
                            </Button>
                            <span className="min-w-8 text-center text-sm font-bold text-ink">
                              {visual.quantity}
                            </span>
                            <Button
                              type="button"
                              variant="ghost"
                              className="size-11 !px-0"
                              aria-label="افزایش تعداد"
                              disabled={busy || visual.quantity >= 32767}
                              onClick={() => handleIncrease(item)}
                            >
                              +
                            </Button>
                          </div>

                          <Button
                            type="button"
                            variant="danger"
                            disabled={busy}
                            onClick={() => handleRemove(item.id)}
                          >
                            {busy ? 'در حال انجام…' : 'حذف'}
                          </Button>
                        </div>
                      </div>
                    </Card>
                  )
                })}
              </ul>
            </div>

            <Card
              as="aside"
              className="sticky bottom-4 z-10 space-y-4 p-5 lg:top-28 lg:bottom-auto"
            >
              <h2 className="text-lg font-extrabold text-ink">خلاصه سفارش</h2>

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

              {isAuthenticated ? (
                <form className="space-y-2 border-t border-forest/8 pt-4" onSubmit={handleApplyCoupon}>
                  <label htmlFor="coupon-code" className="block text-sm font-medium text-ink">
                    کد تخفیف
                  </label>
                  <div className="flex flex-col gap-2 sm:flex-row">
                    <input
                      id="coupon-code"
                      name="coupon"
                      value={couponCode}
                      onChange={(event) => setCouponCode(event.target.value)}
                      className={inputClassName('rounded-full')}
                      placeholder="مثلاً SUMMER"
                      autoComplete="off"
                      disabled={couponPending}
                    />
                    <Button type="submit" loading={couponPending}>
                      اعمال
                    </Button>
                  </div>
                  {couponMessage ? (
                    <p className="text-xs text-forest" role="status">
                      {couponMessage}
                    </p>
                  ) : null}
                </form>
              ) : null}

              {isAuthenticated ? (
                <Link
                  to="/checkout"
                  className={buttonClassName('primary', 'w-full')}
                >
                  ادامه ثبت سفارش
                </Link>
              ) : (
                <Link
                  to="/login"
                  state={{ from: '/checkout' }}
                  className={buttonClassName('primary', 'w-full')}
                >
                  ورود برای ثبت سفارش
                </Link>
              )}

              <Link to="/menu" className={buttonClassName('outline', 'w-full')}>
                ادامه خرید از منو
              </Link>
            </Card>
          </div>
        ) : null}
      </section>
    </div>
  )
}

export default CartPage
