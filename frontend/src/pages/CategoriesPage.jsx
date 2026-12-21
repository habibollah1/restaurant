import { useCallback, useEffect, useState } from 'react'
import CategorySection from '../components/home/CategorySection'
import FoodCard from '../components/home/FoodCard'
import SectionState from '../components/home/SectionState'
import { ApiError } from '../services/api'
import { listCategories, listFoods, listFoodsByUrl } from '../services/menu'
import {
  ALL_CATEGORY_ID,
  buildCategoryOptions,
  mapFoodForCard,
  unwrapListPayload,
} from '../utils/menuDisplay'

function resolveErrorMessage(error, fallback) {
  if (error instanceof ApiError && error.message) return error.message
  if (error?.message) return error.message
  return fallback
}

function CategoriesPage() {
  const [categories, setCategories] = useState([])
  const [categoriesStatus, setCategoriesStatus] = useState('loading')
  const [categoriesError, setCategoriesError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)
  const [activeCategoryId, setActiveCategoryId] = useState(ALL_CATEGORY_ID)

  const [foods, setFoods] = useState([])
  const [foodsStatus, setFoodsStatus] = useState('loading')
  const [foodsError, setFoodsError] = useState('')
  const [foodsReloadKey, setFoodsReloadKey] = useState(0)

  const retryCategories = useCallback(() => {
    setReloadKey((value) => value + 1)
  }, [])

  const retryFoods = useCallback(() => {
    setFoodsReloadKey((value) => value + 1)
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    let alive = true

    ;(async () => {
      setCategoriesStatus('loading')
      setCategoriesError('')
      try {
        const payload = await listCategories({ signal: controller.signal })
        if (!alive || controller.signal.aborted) return

        const raw = Array.isArray(payload) ? payload : unwrapListPayload(payload)
        const list = buildCategoryOptions(raw)
        setCategories(list)
        setCategoriesStatus(list.length > 1 ? 'ready' : 'empty')
      } catch (error) {
        if (!alive || controller.signal.aborted) return
        setCategories([])
        setCategoriesStatus('error')
        setCategoriesError(
          resolveErrorMessage(error, 'دریافت دسته‌بندی‌ها ناموفق بود.'),
        )
      }
    })()

    return () => {
      alive = false
      controller.abort()
    }
  }, [reloadKey])

  useEffect(() => {
    const controller = new AbortController()
    let alive = true

    ;(async () => {
      setFoodsStatus('loading')
      setFoodsError('')
      try {
        const params = { page: 1 }
        if (activeCategoryId !== ALL_CATEGORY_ID) {
          params.category = activeCategoryId
        }

        const payload = await listFoods(params, { signal: controller.signal })
        if (!alive || controller.signal.aborted) return

        const collected = [...unwrapListPayload(payload)]
        let nextUrl = payload?.next
        while (nextUrl) {
          const nextPayload = await listFoodsByUrl(nextUrl, {
            signal: controller.signal,
          })
          if (!alive || controller.signal.aborted) return
          collected.push(...unwrapListPayload(nextPayload))
          nextUrl = nextPayload?.next
        }

        const mapped = collected.map(mapFoodForCard)
        setFoods(mapped)
        setFoodsStatus(mapped.length > 0 ? 'ready' : 'empty')
      } catch (error) {
        if (!alive || controller.signal.aborted) return
        setFoods([])
        setFoodsStatus('error')
        setFoodsError(resolveErrorMessage(error, 'دریافت غذاها ناموفق بود.'))
      }
    })()

    return () => {
      alive = false
      controller.abort()
    }
  }, [activeCategoryId, foodsReloadKey])

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }, [])

  return (
    <div className="bg-cream">
      <section className="mx-auto max-w-6xl px-4 pt-8 md:px-6 md:pt-10">
        <h1 className="text-2xl font-extrabold text-ink md:text-3xl">
          دسته‌بندی غذاها
        </h1>
      </section>
      <div id="food-categories" className="scroll-mt-24 mt-6 md:mt-8">
        <CategorySection
          hideHeading
          showShowcase
          categories={categories}
          activeId={activeCategoryId}
          onSelect={setActiveCategoryId}
          status={categoriesStatus}
          errorMessage={categoriesError}
          onRetry={retryCategories}
        />
      </div>

      <section className="mx-auto max-w-6xl px-4 pt-4 pb-10 md:px-6 md:pb-14">
        <SectionState
          status={foodsStatus}
          errorMessage={foodsError}
          emptyMessage="غذایی در این دسته پیدا نشد."
          onRetry={retryFoods}
        >
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {foods.map((food) => (
              <FoodCard key={food.id} food={food} />
            ))}
          </div>
        </SectionState>
      </section>
    </div>
  )
}

export default CategoriesPage
