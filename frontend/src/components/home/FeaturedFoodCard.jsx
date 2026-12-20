import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useCart } from '../../context/CartContext'

function suitableDescription(value) {
  const text = String(value ?? '').trim()
  if (!text) return ''
  return /[\u0600-\u06FF]/.test(text) ? text : ''
}

function FeaturedFoodCard({ food }) {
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
    <article className="featured-card">
      <div className="featured-card__media">
        <Link to={`/foods/${food.id}`} aria-label={food.name}>
          {food.image ? (
            <img
              src={food.image}
              alt={food.name}
              style={{ objectPosition: food.imagePosition || 'center' }}
              loading="lazy"
              decoding="async"
            />
          ) : (
            <div className="featured-card__placeholder" role="img" aria-label={`${food.name}، تصویر ثبت نشده`}>
              تصویر ثبت نشده
            </div>
          )}
        </Link>
        {hasDiscount ? (
          <span className="featured-card__badge">
            {Number(food.discountPercent).toLocaleString('fa-IR')}٪
          </span>
        ) : null}
        <button
          type="button"
          className="featured-card__favorite"
          aria-label="علاقه‌مندی غیرفعال است"
          disabled
        >
          <HeartIcon />
        </button>
      </div>

      <div className="featured-card__body">
        <Link to={`/foods/${food.id}`}>
          <h3 className="featured-card__title" dir="auto">
            {food.name}
          </h3>
        </Link>
        {description ? <p className="featured-card__desc">{description}</p> : null}

        <div className="featured-card__meta">
          <div className="featured-card__prices">
            <p className="featured-card__price">
              {food.price}
              <span> تومان</span>
            </p>
            {hasDiscount ? (
              <p className="featured-card__price-old">{food.originalPrice}</p>
            ) : null}
          </div>
          <button
            type="button"
            className="featured-card__cart"
            disabled={pending}
            onClick={handleAddToCart}
          >
            <CartIcon />
            افزودن به سبد
          </button>
          {feedback ? (
            <p
              role="status"
              className={[
                'featured-card__feedback',
                feedback.type === 'error' ? 'is-error' : 'is-success',
              ].join(' ')}
            >
              {feedback.text}
            </p>
          ) : null}
        </div>
      </div>
    </article>
  )
}

function HeartIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M12 20s-7-4.4-7-9.2C5 8 6.8 6.4 9 6.4c1.3 0 2.4.6 3 1.6.6-1 1.7-1.6 3-1.6 2.2 0 4 1.6 4 4.4C19 15.6 12 20 12 20Z"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function CartIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M4 5h2l1.2 9.2A2 2 0 0 0 9.2 16H18a2 2 0 0 0 2-1.6L21 8H7" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="10" cy="19" r="1.3" fill="currentColor" />
      <circle cx="17" cy="19" r="1.3" fill="currentColor" />
    </svg>
  )
}

export default FeaturedFoodCard
