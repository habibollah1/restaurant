import { useCallback, useEffect, useState } from 'react'
import BenefitsSection from '../components/home/BenefitsSection'
import CategorySection from '../components/home/CategorySection'
import FeaturedFoodsSection from '../components/home/FeaturedFoodsSection'
import HeroSection from '../components/home/HeroSection'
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

function HomePage() {
  const [categories, setCategories] = useState([])
  const [categoriesStatus, setCategoriesStatus] = useState('loading')
  const [categoriesError, setCategoriesError] = useState('')
  const [catalogReloadKey, setCatalogReloadKey] = useState(0)
  const retryCatalog = useCallback(() => {
    setCatalogReloadKey((value) => value + 1)
  }, [])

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
  }, [catalogReloadKey])

  useEffect(() => {
    const controller = new AbortController()
    let alive = true

    ;(async () => {
      setFoodsStatus('loading')
      setFoodsError('')
      try {
        const params = { page: 1 }
        // Synthetic "all" must not send category=all to DjangoFilterBackend.
        if (activeCategoryId !== ALL_CATEGORY_ID) {
          params.category = activeCategoryId
        }

        const payload = await listFoods(params, { signal: controller.signal })
        if (!alive || controller.signal.aborted) return

        const collected = [...unwrapListPayload(payload)]
        let nextUrl = payload?.next
        while (nextUrl) {
          const nextPayload = await listFoodsByUrl(nextUrl, { signal: controller.signal })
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
  }, [activeCategoryId, catalogReloadKey])

  return (
    <div className="bg-cream">
      <HeroSection />
      <CategorySection
        overlap
        showShowcase
        categories={categories}
        activeId={activeCategoryId}
        onSelect={setActiveCategoryId}
        status={categoriesStatus}
        errorMessage={categoriesError}
        onRetry={retryCatalog}
      />
      <FeaturedFoodsSection
        foods={foods}
        status={foodsStatus}
        errorMessage={foodsError}
        onRetry={retryCatalog}
      />
      <BenefitsSection meetFooter />
    </div>
  )
}

export default HomePage
