import { useEffect, useState } from 'react'
import BenefitsSection from '../components/home/BenefitsSection'
import CategorySection from '../components/home/CategorySection'
import FeaturedFoodsSection from '../components/home/FeaturedFoodsSection'
import HeroSection from '../components/home/HeroSection'
import PromoBanner from '../components/home/PromoBanner'
import { ApiError } from '../services/api'
import { listCategories, listFoods } from '../services/menu'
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

function HomePage() {
  const [categories, setCategories] = useState([])
  const [categoriesStatus, setCategoriesStatus] = useState('loading')
  const [categoriesError, setCategoriesError] = useState('')

  const [activeCategoryId, setActiveCategoryId] = useState(ALL_CATEGORY_ID)

  const [foods, setFoods] = useState([])
  const [foodsStatus, setFoodsStatus] = useState('loading')
  const [foodsError, setFoodsError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    let alive = true

    ;(async () => {
      setCategoriesStatus('loading')
      setCategoriesError('')
      try {
        const payload = await listCategories({ signal: controller.signal })
        if (!alive || controller.signal.aborted) return

        // CategoryViewSet is not paginated; tolerate either a bare list or results.
        const raw = Array.isArray(payload)
          ? payload
          : unwrapListPayload(payload)
        const list = buildCategoryOptions(raw)

        setCategories(list)
        // ready when API categories exist (synthetic "all" alone counts as empty)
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
  }, [])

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

        const mapped = unwrapListPayload(payload).map(mapFoodForCard)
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
  }, [activeCategoryId])

  return (
    <div className="overflow-x-clip bg-cream">
      <HeroSection />
      <CategorySection
        categories={categories}
        activeId={activeCategoryId}
        onSelect={setActiveCategoryId}
        status={categoriesStatus}
        errorMessage={categoriesError}
      />
      <FeaturedFoodsSection
        foods={foods}
        status={foodsStatus}
        errorMessage={foodsError}
      />
      <PromoBanner />
      <BenefitsSection />
    </div>
  )
}

export default HomePage
