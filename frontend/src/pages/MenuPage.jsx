import { useEffect, useState } from 'react'
import CategorySection from '../components/home/CategorySection'
import FoodCard from '../components/home/FoodCard'
import SectionState from '../components/home/SectionState'
import MenuPagination from '../components/menu/MenuPagination'
import { ApiError } from '../services/api'
import {
  listCategories,
  listFoods,
  listFoodsByUrl,
} from '../services/menu'
import {
  ALL_CATEGORY_ID,
  buildCategoryOptions,
  mapFoodForCard,
  unwrapListPayload,
} from '../utils/menuDisplay'

const SEARCH_DEBOUNCE_MS = 300

function resolveErrorMessage(error, fallback) {
  if (error instanceof ApiError && error.message) return error.message
  if (error?.message) return error.message
  return fallback
}

function MenuPage() {
  const [categories, setCategories] = useState([])
  const [categoriesStatus, setCategoriesStatus] = useState('loading')
  const [categoriesError, setCategoriesError] = useState('')
  const [categoriesReloadKey, setCategoriesReloadKey] = useState(0)

  const [activeCategoryId, setActiveCategoryId] = useState(ALL_CATEGORY_ID)

  const [searchInput, setSearchInput] = useState('')
  const [debouncedSearch, setDebouncedSearch] = useState('')

  /** null => first page via listFoods(params); otherwise DRF absolute next/previous URL */
  const [pageUrl, setPageUrl] = useState(null)
  const [nextUrl, setNextUrl] = useState(null)
  const [previousUrl, setPreviousUrl] = useState(null)
  const [foodsCount, setFoodsCount] = useState(0)

  const [foods, setFoods] = useState([])
  const [foodsStatus, setFoodsStatus] = useState('loading')
  const [foodsError, setFoodsError] = useState('')
  const [foodsReloadKey, setFoodsReloadKey] = useState(0)

  // Batch search commit + pagination reset so foods effect never sees a stale pageUrl.
  useEffect(() => {
    const timer = window.setTimeout(() => {
      setPageUrl(null)
      setDebouncedSearch(searchInput)
    }, SEARCH_DEBOUNCE_MS)

    return () => window.clearTimeout(timer)
  }, [searchInput])

  useEffect(() => {
    const controller = new AbortController()
    let alive = true

    ;(async () => {
      setCategoriesStatus('loading')
      setCategoriesError('')
      try {
        const payload = await listCategories({ signal: controller.signal })
        if (!alive || controller.signal.aborted) return

        const raw = Array.isArray(payload)
          ? payload
          : unwrapListPayload(payload)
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
  }, [categoriesReloadKey])

  useEffect(() => {
    const controller = new AbortController()
    let alive = true

    ;(async () => {
      setFoodsStatus('loading')
      setFoodsError('')
      try {
        let payload

        if (pageUrl) {
          payload = await listFoodsByUrl(pageUrl, {
            signal: controller.signal,
          })
        } else {
          const params = { page: 1 }
          if (activeCategoryId !== ALL_CATEGORY_ID) {
            params.category = activeCategoryId
          }
          const trimmedSearch = debouncedSearch.trim()
          if (trimmedSearch) {
            params.search = trimmedSearch
          }
          payload = await listFoods(params, { signal: controller.signal })
        }

        if (!alive || controller.signal.aborted) return

        const mapped = unwrapListPayload(payload).map(mapFoodForCard)
        setFoods(mapped)
        setFoodsCount(typeof payload?.count === 'number' ? payload.count : mapped.length)
        setNextUrl(payload?.next ?? null)
        setPreviousUrl(payload?.previous ?? null)
        setFoodsStatus(mapped.length > 0 ? 'ready' : 'empty')
      } catch (error) {
        if (!alive || controller.signal.aborted) return
        setFoods([])
        setFoodsCount(0)
        setNextUrl(null)
        setPreviousUrl(null)
        setFoodsStatus('error')
        setFoodsError(resolveErrorMessage(error, 'دریافت غذاها ناموفق بود.'))
      }
    })()

    return () => {
      alive = false
      controller.abort()
    }
  }, [activeCategoryId, debouncedSearch, pageUrl, foodsReloadKey])

  function handleCategorySelect(categoryId) {
    setActiveCategoryId(categoryId)
    setPageUrl(null)
  }

  return (
    <div className="overflow-x-clip bg-cream">
      <section className="mx-auto max-w-6xl px-4 pt-8 md:px-6 md:pt-10">
        <div className="mb-6 space-y-2">
          <p className="text-sm font-medium text-accent">منوی پارسیان</p>
          <h1 className="text-2xl font-extrabold text-ink md:text-3xl">
            فهرست غذاها
          </h1>
          <p className="max-w-2xl text-sm leading-7 text-muted">
            دسته‌بندی، جست‌وجو و مرور صفحه‌به‌صفحه غذاها بر اساس داده واقعی منو.
          </p>
        </div>

        <label className="mb-6 block">
          <span className="mb-2 block text-xs font-semibold text-forest">
            جست‌وجوی غذا
          </span>
          <input
            type="search"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder="نام غذا یا دسته…"
            className="w-full rounded-full border border-forest/12 bg-ivory px-4 py-3 text-sm text-ink outline-none placeholder:text-muted focus:border-forest/30"
            autoComplete="off"
          />
        </label>
      </section>

      <CategorySection
        categories={categories}
        activeId={activeCategoryId}
        onSelect={handleCategorySelect}
        status={categoriesStatus}
        errorMessage={categoriesError}
        onRetry={() => setCategoriesReloadKey((value) => value + 1)}
      />

      <section className="mx-auto max-w-6xl px-4 pb-10 md:px-6 md:pb-14">
        <SectionState
          status={foodsStatus}
          errorMessage={foodsError}
          emptyMessage="غذایی با این فیلتر پیدا نشد."
          onRetry={() => setFoodsReloadKey((value) => value + 1)}
        >
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {foods.map((food) => (
              <FoodCard key={food.id} food={food} />
            ))}
          </div>
        </SectionState>

        {foodsStatus === 'ready' || foodsStatus === 'empty' ? (
          <MenuPagination
            count={foodsCount}
            nextUrl={nextUrl}
            previousUrl={previousUrl}
            disabled={foodsStatus === 'loading'}
            onNext={(url) => setPageUrl(url)}
            onPrevious={(url) => setPageUrl(url)}
          />
        ) : null}
      </section>
    </div>
  )
}

export default MenuPage
