import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useCart } from '../../context/CartContext'
import Button from '../ui/Button'
import FoodMedia from './FoodMedia'

function suitableDescription(value) {
  const text = String(value ?? '').trim()
  if (!text) return ''
  return /[\u0600-\u06FF]/.test(text) ? text : ''
}

function FoodCard({ food }) {
  const { addItem, isFoodPending } = useCart()
  const [feedback, setFeedback] = useState(null)
  const hasDiscount = Boolean(food.discountPercent && food.originalPrice)
  const pending = isFoodPending(food.id)
  const description = suitableDescription(food.description)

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
    <article className="flex h-full w-full min-h-0 flex-col overflow-hidden rounded-card border border-border bg-surface shadow-card">
      <Link to={`/foods/${food.id}`} className="flex min-h-0 flex-1 flex-col">
        <div className="relative">
          <FoodMedia
            src={food.image}
            alt={food.name}
            className="aspect-[4/3] w-full"
            imgClassName="aspect-[4/3] h-full w-full object-cover"
            imagePosition={food.imagePosition}
          />
          {hasDiscount ? (
            <span className="absolute top-3 right-3 z-10 rounded-full bg-accent px-2.5 py-1 text-xs font-bold text-ink shadow-sm">
              {Number(food.discountPercent).toLocaleString('fa-IR')}٪
            </span>
          ) : null}
        </div>

        <div className="flex flex-1 flex-col gap-2 p-4">
          <h3 className="text-base font-bold text-ink">{food.name}</h3>
          {description ? (
            <p className="line-clamp-2 text-sm leading-6 text-muted">{description}</p>
          ) : null}
          <div className="mt-auto flex flex-wrap items-baseline gap-x-2 pt-2">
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
        </div>
      </Link>

      <div className="px-4 pb-4">
        <Button
          type="button"
          className="w-full"
          loading={pending}
          onClick={handleAddToCart}
        >
          افزودن به سبد
        </Button>
        {feedback ? (
          <p
            role="status"
            className={
              feedback.type === 'error'
                ? 'mt-2 text-xs text-error'
                : 'mt-2 text-xs text-success'
            }
          >
            {feedback.text}
          </p>
        ) : null}
      </div>
    </article>
  )
}

export default FoodCard
