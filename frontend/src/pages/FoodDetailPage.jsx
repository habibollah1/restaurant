import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import FoodCard from '../components/home/FoodCard'
import FoodMedia from '../components/home/FoodMedia'
import SectionState from '../components/home/SectionState'
import { ApiError } from '../services/api'
import { getFood } from '../services/menu'
import { mapFoodDetail } from '../utils/menuDisplay'

function resolveErrorMessage(error, fallback) {
  if (error instanceof ApiError && error.message) return error.message
  if (error?.message) return error.message
  return fallback
}

function FoodDetailPage() {
  const { id } = useParams()

  const [food, setFood] = useState(null)
  const [status, setStatus] = useState('loading')
  const [errorMessage, setErrorMessage] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    let alive = true

    ;(async () => {
      setStatus('loading')
      setErrorMessage('')
      setFood(null)

      try {
        const payload = await getFood(id, { signal: controller.signal })
        if (!alive || controller.signal.aborted) return

        setFood(mapFoodDetail(payload))
        setStatus('ready')
      } catch (error) {
        if (!alive || controller.signal.aborted) return

        setFood(null)
        if (error instanceof ApiError && error.status === 404) {
          setStatus('not_found')
          setErrorMessage('غذای موردنظر پیدا نشد.')
          return
        }

        setStatus('error')
        setErrorMessage(
          resolveErrorMessage(error, 'دریافت جزئیات غذا ناموفق بود.'),
        )
      }
    })()

    return () => {
      alive = false
      controller.abort()
    }
  }, [id, reloadKey])

  return (
    <div className="overflow-x-clip bg-cream">
      <section className="mx-auto max-w-6xl px-4 py-8 md:px-6 md:py-10">
        <Link
          to="/menu"
          className="mb-6 inline-flex text-sm font-medium text-forest transition-colors hover:text-accent"
        >
          بازگشت به منو
        </Link>

        {status === 'not_found' ? (
          <div
            role="alert"
            className="rounded-[1.5rem] border border-accent/30 bg-ivory px-5 py-8 text-forest"
          >
            <h1 className="text-xl font-extrabold">غذا پیدا نشد</h1>
            <p className="mt-2 text-sm leading-7 text-muted">
              {errorMessage || 'این غذا در منو وجود ندارد یا حذف شده است.'}
            </p>
            <Link
              to="/menu"
              className="mt-5 inline-flex min-h-11 items-center justify-center rounded-full bg-forest px-5 text-sm font-semibold text-ivory transition-opacity hover:opacity-90"
            >
              بازگشت به منو
            </Link>
          </div>
        ) : (
          <SectionState
            status={status === 'ready' ? 'ready' : status}
            errorMessage={errorMessage}
            onRetry={() => setReloadKey((value) => value + 1)}
          >
            {food ? (
              <div className="space-y-10">
                <div className="grid items-start gap-6 md:grid-cols-2 md:gap-10">
                  <div className="overflow-hidden rounded-[1.75rem] bg-ivory shadow-[0_12px_40px_rgba(36,53,43,0.08)] ring-1 ring-forest/5">
                    <FoodMedia
                      src={food.image}
                      tone={food.imageTone}
                      alt={food.name}
                      className="aspect-[4/3] w-full md:aspect-[5/4]"
                    />
                  </div>

                  <div className="space-y-4">
                    {food.categoryName ? (
                      <p className="text-sm font-medium text-accent">
                        {food.categoryName}
                      </p>
                    ) : null}
                    <h1 className="text-3xl font-extrabold leading-tight text-ink md:text-4xl">
                      {food.name}
                    </h1>
                    <p className="text-sm leading-7 text-muted md:text-base">
                      {food.description || 'توضیحی برای این غذا ثبت نشده است.'}
                    </p>

                    <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1 pt-2">
                      <p className="text-2xl font-extrabold text-forest">
                        {food.price}
                        <span className="mr-1 text-sm font-medium text-muted">
                          تومان
                        </span>
                      </p>
                      {food.originalPrice ? (
                        <p className="text-sm text-muted line-through decoration-forest/40">
                          {food.originalPrice}
                        </p>
                      ) : null}
                      {food.discountPercent ? (
                        <span className="rounded-full bg-accent px-2.5 py-1 text-[11px] font-bold text-ink">
                          ٪{food.discountPercent}-
                        </span>
                      ) : null}
                    </div>
                  </div>
                </div>

                <section className="space-y-4">
                  <div>
                    <p className="text-sm font-medium text-accent">پیشنهاد پارسیان</p>
                    <h2 className="mt-1 text-xl font-extrabold text-ink md:text-2xl">
                      غذاهای مرتبط
                    </h2>
                  </div>

                  {food.relatedFoods.length > 0 ? (
                    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
                      {food.relatedFoods.map((related) => (
                        <FoodCard key={related.id} food={related} />
                      ))}
                    </div>
                  ) : (
                    <p className="rounded-2xl border border-forest/8 bg-ivory px-4 py-6 text-sm text-muted">
                      غذای مرتبطی برای نمایش وجود ندارد.
                    </p>
                  )}
                </section>
              </div>
            ) : null}
          </SectionState>
        )}
      </section>
    </div>
  )
}

export default FoodDetailPage
