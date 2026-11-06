import { Link } from 'react-router-dom'

function FoodCard({ food }) {
  return (
    <article className="group relative flex h-full flex-col overflow-hidden rounded-[1.5rem] border border-forest/8 bg-ivory shadow-[0_8px_24px_rgba(36,53,43,0.05)]">
      <button
        type="button"
        className="absolute top-3 left-3 z-10 inline-flex h-9 w-9 items-center justify-center rounded-full bg-ivory/95 text-forest shadow-sm ring-1 ring-forest/10 transition-colors hover:bg-sage"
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

      <div className="aspect-[5/4] overflow-hidden">
        <img
          src={food.image}
          alt={food.name}
          className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.03]"
          loading="lazy"
        />
      </div>

      <div className="flex flex-1 flex-col gap-3 p-4 md:p-5">
        <div className="space-y-1.5">
          <h3 className="text-base font-bold text-ink md:text-lg">{food.name}</h3>
          <p className="text-sm leading-6 text-muted">{food.description}</p>
        </div>

        <div className="mt-auto flex items-center justify-between gap-3 pt-1">
          <p className="text-base font-extrabold text-forest">
            {food.price}
            <span className="mr-1 text-xs font-medium text-muted">تومان</span>
          </p>
          <div className="flex items-center gap-2">
            <Link
              to={`/foods/${food.id}`}
              className="rounded-full px-2 py-1.5 text-xs font-medium text-muted hover:text-forest"
            >
              جزئیات
            </Link>
            <button
              type="button"
              className="rounded-full bg-forest px-3 py-2 text-xs font-semibold text-ivory transition-opacity hover:opacity-90"
            >
              افزودن به سبد
            </button>
          </div>
        </div>
      </div>
    </article>
  )
}

export default FoodCard
