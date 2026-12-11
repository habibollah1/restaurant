import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useCart } from '../../context/CartContext'
import Button, { buttonClassName } from '../ui/Button'
import FoodMedia from './FoodMedia'

function FoodCard({ food }) {
  const { addItem, isFoodPending } = useCart()
  const [feedback, setFeedback] = useState(null)
  const hasDiscount = Boolean(food.discountPercent && food.originalPrice)
  const pending = isFoodPending(food.id)

  const handleAddToCart = async (event) => {
    event.preventDefault()
    event.stopPropagation()
    if (pending) return

    setFeedback(null)
    try {
      await addItem(food.id, 1)
      setFeedback({ type: 'success', text: 'به سبد اضافه شد.' })
    } catch (error) {
      setFeedback({
        type: 'error',
        text: error?.message || 'افزودن به سبد ناموفق بود.',
      })
    }
  }

  return (
    <article className="group flex h-full min-h-0 flex-col overflow-hidden rounded-card border border-border bg-surface shadow-card">
      <div className="relative">
        <FoodMedia
          src={food.image}
          tone={food.imageTone}
          alt={food.name}
          className="aspect-[5/4] w-full"
          imgClassName="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.03]"
        />

        {hasDiscount ? (
          <span className="absolute top-3 right-3 z-10 rounded-full bg-accent px-2.5 py-1 text-[11px] font-bold text-ink shadow-sm">
            ٪{food.discountPercent}-
          </span>
        ) : null}

        <button
          type="button"
          className="absolute top-3 left-3 z-10 inline-flex h-11 w-11 items-center justify-center rounded-full bg-surface text-primary shadow-card ring-1 ring-border hover:bg-secondary"
          aria-label={`علاقه‌مندی ${food.name}`}
        >
          <svg
            width="16"
            height="16"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            aria-hidden="true"
          >
            <path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2 4 4 0 0 1 7 2c0 5.6-7 10-7 10Z" />
          </svg>
        </button>
      </div>

      <div className="flex flex-1 flex-col gap-3 p-4 sm:p-5">
        <div className="space-y-1.5">
          <h3 className="text-base font-bold text-ink md:text-lg">{food.name}</h3>
          <p className="line-clamp-2 text-sm leading-6 text-muted">
            {food.description}
          </p>
        </div>

        <div className="mt-auto space-y-3 pt-1">
          <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1">
            <p className="text-base font-extrabold text-forest">
              {food.price}
              <span className="mr-1 text-xs font-medium text-muted">تومان</span>
            </p>
            {hasDiscount ? (
              <p className="text-xs text-muted line-through decoration-forest/40">
                {food.originalPrice}
              </p>
            ) : null}
          </div>

          <div className="grid grid-cols-[auto_1fr] gap-2">
            <Link
              to={`/foods/${food.id}`}
              className={buttonClassName('ghost', 'px-3')}
            >
              جزئیات
            </Link>
            <Button
              type="button"
              className="w-full"
              loading={pending}
              onClick={handleAddToCart}
            >
              افزودن به سبد
            </Button>
          </div>

          {feedback ? (
            <p
              role="status"
              className={
                feedback.type === 'error'
                  ? 'text-xs text-error'
                  : 'text-xs text-success'
              }
            >
              {feedback.text}
            </p>
          ) : null}
        </div>
      </div>
    </article>
  )
}

export default FoodCard
