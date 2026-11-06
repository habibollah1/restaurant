import { useState } from 'react'
import { Link } from 'react-router-dom'
import FoodMedia from '../components/home/FoodMedia'
import SectionState from '../components/home/SectionState'
import { useCart } from '../context/CartContext'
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
    refreshCart,
    updateItemQuantity,
    removeItem,
    applyCartCoupon,
  } = useCart()

  const [couponCode, setCouponCode] = useState('')
  const [couponMessage, setCouponMessage] = useState('')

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
        <div className="mb-6 space-y-1">
          <p className="text-sm font-medium text-accent">سفارش شما</p>
          <h1 className="text-2xl font-extrabold text-ink md:text-3xl">سبد خرید</h1>
        </div>

        {status === 'loading' || status === 'error' ? (
          <SectionState
            status={status}
            errorMessage={errorMessage}
            onRetry={() => refreshCart()}
          />
        ) : null}

        {status === 'ready' && isEmpty ? (
          <div className="rounded-[1.5rem] border border-forest/8 bg-ivory px-5 py-10 text-center">
            <p className="text-base font-bold text-ink">سبد خرید خالی است</p>
            <p className="mt-2 text-sm leading-7 text-muted">
              هنوز غذایی به سبد اضافه نکرده‌اید. از منو انتخاب کنید.
            </p>
            <Link
              to="/menu"
              className="mt-5 inline-flex min-h-11 items-center justify-center rounded-full bg-forest px-5 text-sm font-semibold text-ivory transition-opacity hover:opacity-90"
            >
              مشاهده منو
            </Link>
          </div>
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
                    <li
                      key={item.id}
                      className="flex flex-col gap-4 rounded-[1.5rem] border border-forest/8 bg-ivory p-4 sm:flex-row sm:items-center sm:p-5"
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
                            <button
                              type="button"
                              className="inline-flex h-10 w-10 items-center justify-center text-forest disabled:opacity-40"
                              aria-label="کاهش تعداد"
                              disabled={busy || visual.quantity <= 1}
                              onClick={() => handleDecrease(item)}
                            >
                              −
                            </button>
                            <span className="min-w-8 text-center text-sm font-bold text-ink">
                              {visual.quantity}
                            </span>
                            <button
                              type="button"
                              className="inline-flex h-10 w-10 items-center justify-center text-forest disabled:opacity-40"
                              aria-label="افزایش تعداد"
                              disabled={busy || visual.quantity >= 32767}
                              onClick={() => handleIncrease(item)}
                            >
                              +
                            </button>
                          </div>

                          <button
                            type="button"
                            className="inline-flex min-h-10 items-center justify-center rounded-full px-4 text-xs font-semibold text-muted transition-colors hover:bg-sage/60 hover:text-forest disabled:opacity-40"
                            disabled={busy}
                            onClick={() => handleRemove(item.id)}
                          >
                            {busy ? 'در حال انجام…' : 'حذف'}
                          </button>
                        </div>
                      </div>
                    </li>
                  )
                })}
              </ul>
            </div>

            <aside className="space-y-4 rounded-[1.5rem] border border-forest/8 bg-ivory p-5 shadow-[0_8px_24px_rgba(36,53,43,0.05)]">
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
                      className="min-h-11 flex-1 rounded-full border border-forest/12 bg-cream px-4 text-sm text-ink outline-none focus:border-forest/30"
                      placeholder="مثلاً SUMMER"
                      autoComplete="off"
                      disabled={couponPending}
                    />
                    <button
                      type="submit"
                      className="inline-flex min-h-11 items-center justify-center rounded-full bg-forest px-4 text-sm font-semibold text-ivory transition-opacity hover:opacity-90 disabled:opacity-50"
                      disabled={couponPending}
                    >
                      {couponPending ? 'در حال اعمال…' : 'اعمال'}
                    </button>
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
                  className="inline-flex w-full min-h-11 items-center justify-center rounded-full bg-forest px-4 text-sm font-semibold text-ivory transition-opacity hover:opacity-90"
                >
                  ادامه ثبت سفارش
                </Link>
              ) : (
                <Link
                  to="/login"
                  state={{ from: '/checkout' }}
                  className="inline-flex w-full min-h-11 items-center justify-center rounded-full bg-forest px-4 text-sm font-semibold text-ivory transition-opacity hover:opacity-90"
                >
                  ورود برای ثبت سفارش
                </Link>
              )}

              <Link
                to="/menu"
                className="inline-flex w-full min-h-11 items-center justify-center rounded-full border border-forest/12 bg-cream px-4 text-sm font-medium text-forest transition-colors hover:bg-sage/60"
              >
                ادامه خرید از منو
              </Link>
            </aside>
          </div>
        ) : null}
      </section>
    </div>
  )
}

export default CartPage
