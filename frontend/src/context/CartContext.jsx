import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react'
import { ApiError } from '../services/api'
import {
  addCartItem,
  applyCoupon,
  clearGuestCartSession,
  createGuestCart,
  ensureGuestCart,
  getCart,
  getCurrentCart,
  mergeStoredGuestCart,
  removeCartItem,
  takeMergeNotices,
  updateCartItem,
} from '../services/cart'
import { useAuthSession } from './AuthSessionContext'
import { getAuthSubject, isAuthenticated as hasAccessToken } from '../services/tokenStorage'

const CartContext = createContext(null)

function resolveErrorMessage(error, fallback) {
  if (error instanceof ApiError && error.message) return error.message
  if (error?.message) return error.message
  return fallback
}

function isAbortError(error) {
  return (
    error?.name === 'AbortError' ||
    (error instanceof ApiError &&
      error.code === 'NETWORK_ERROR' &&
      /زمان درخواست|aborted|Abort/i.test(String(error.message || '')))
  )
}

function sumItemQuantities(cart) {
  if (!cart?.items?.length) return 0
  return cart.items.reduce((total, item) => total + (Number(item.quantity) || 0), 0)
}

function isAuthenticatedMode() {
  return hasAccessToken()
}

function currentAuthSubject() {
  return getAuthSubject()
}

async function fetchActiveCart(signal) {
  if (isAuthenticatedMode()) {
    await mergeStoredGuestCart()
    return getCurrentCart({ signal })
  }

  try {
    return await ensureGuestCart({ signal })
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      clearGuestCartSession()
      return createGuestCart({ signal })
    }
    throw error
  }
}

async function refreshCartByMode(cartId, signal) {
  if (isAuthenticatedMode()) {
    return getCurrentCart({ signal })
  }
  return getCart(cartId, { guest: true, signal })
}

function createStaleCartError() {
  return new ApiError({
    message: 'سبد فعال تغییر کرده است. لطفاً دوباره تلاش کنید.',
    status: 0,
    code: 'HTTP_ERROR',
  })
}

export function CartProvider({ children }) {
  const { isAuthenticated, subject } = useAuthSession()
  const [cart, setCart] = useState(null)
  const [status, setStatus] = useState('loading')
  const [errorMessage, setErrorMessage] = useState('')
  const [actionError, setActionError] = useState('')
  const [pendingItemIds, setPendingItemIds] = useState(() => new Set())
  const [pendingFoodIds, setPendingFoodIds] = useState(() => new Set())
  const [couponPending, setCouponPending] = useState(false)
  const [mergeNotices, setMergeNotices] = useState([])

  const loadGeneration = useRef(0)
  const authIdentityRef = useRef(currentAuthSubject())
  const [cartSubject, setCartSubject] = useState(subject)
  /** Ownership of the cart currently in state: 'auth' | 'guest' | null */
  const cartOwnershipRef = useRef(null)
  const loadControllerRef = useRef(null)
  const mountedRef = useRef(true)
  const pendingFoodRef = useRef(new Set())
  const pendingItemRef = useRef(new Set())
  const couponPendingRef = useRef(false)

  useEffect(() => {
    mountedRef.current = true
    return () => {
      mountedRef.current = false
      loadControllerRef.current?.abort()
    }
  }, [])

  const currentOwnership = useCallback(
    () => (isAuthenticatedMode() ? 'auth' : 'guest'),
    [],
  )

  const isMutationCurrent = useCallback((generation) => {
    return (
      mountedRef.current &&
      generation === loadGeneration.current &&
      authIdentityRef.current === currentAuthSubject()
    )
  }, [])

  const commitCart = useCallback((generation, nextCart) => {
    if (!isMutationCurrent(generation)) return false
    setCart(nextCart)
    setCartSubject(currentAuthSubject())
    setStatus('ready')
    setErrorMessage('')
    cartOwnershipRef.current = currentOwnership()
    return true
  }, [currentOwnership, isMutationCurrent])

  const setPendingItem = useCallback((itemId, pending) => {
    if (pending) pendingItemRef.current.add(itemId)
    else pendingItemRef.current.delete(itemId)

    setPendingItemIds((prev) => {
      const next = new Set(prev)
      if (pending) next.add(itemId)
      else next.delete(itemId)
      return next
    })
  }, [])

  const setPendingFood = useCallback((foodId, pending) => {
    if (pending) pendingFoodRef.current.add(foodId)
    else pendingFoodRef.current.delete(foodId)

    setPendingFoodIds((prev) => {
      const next = new Set(prev)
      if (pending) next.add(foodId)
      else next.delete(foodId)
      return next
    })
  }, [])

  const loadCart = useCallback(async (signal) => {
    const generation = ++loadGeneration.current
    authIdentityRef.current = currentAuthSubject()

    if (mountedRef.current) {
      setStatus('loading')
      setErrorMessage('')
      setActionError('')
    }

    try {
      const nextCart = await fetchActiveCart(signal)
      if (!mountedRef.current || signal?.aborted || generation !== loadGeneration.current) {
        return
      }
      setCart(nextCart)
      setCartSubject(currentAuthSubject())
      setStatus('ready')
      cartOwnershipRef.current = currentOwnership()
      const notices = isAuthenticatedMode() ? takeMergeNotices() : []
      setMergeNotices(notices)
    } catch (error) {
      if (!mountedRef.current || signal?.aborted || generation !== loadGeneration.current) {
        return
      }
      if (isAbortError(error) && signal?.aborted) return

      setCart(null)
      setCartSubject(currentAuthSubject())
      cartOwnershipRef.current = null
      setStatus('error')
      setMergeNotices([])
      setErrorMessage(
        resolveErrorMessage(
          error,
          isAuthenticatedMode()
            ? 'انتقال سبد خرید مهمان ناموفق بود. اقلام قبلی حفظ شده‌اند؛ دوباره تلاش کنید.'
            : 'دریافت سبد خرید ناموفق بود.',
        ),
      )
    }
  }, [currentOwnership])

  const beginLoad = useCallback(() => {
    loadControllerRef.current?.abort()
    const controller = new AbortController()
    loadControllerRef.current = controller
    return loadCart(controller.signal)
  }, [loadCart])

  useEffect(() => {
    beginLoad()
    return () => {
      loadControllerRef.current?.abort()
    }
  }, [beginLoad, subject])

  const refreshCart = useCallback(async () => {
    await beginLoad()
  }, [beginLoad])

  const ensureCartId = useCallback(async () => {
    const generationAtStart = loadGeneration.current
    const ownership = currentOwnership()

    if (
      cart?.id &&
      isMutationCurrent(generationAtStart) &&
      cartOwnershipRef.current === ownership
    ) {
      return cart.id
    }

    const nextCart = await fetchActiveCart()
    if (!commitCart(generationAtStart, nextCart)) {
      throw createStaleCartError()
    }
    return nextCart.id
  }, [cart, commitCart, currentOwnership, isMutationCurrent])

  const addItem = useCallback(
    async (foodId, quantity = 1) => {
      const qty = Number(quantity)
      if (!Number.isInteger(qty) || qty < 1 || qty > 32767) {
        const message = 'تعداد باید بین ۱ تا ۳۲۷۶۷ باشد.'
        setActionError(message)
        throw new ApiError({ message, status: 400, code: 'VALIDATION_ERROR' })
      }

      if (pendingFoodRef.current.has(foodId)) {
        throw new ApiError({
          message: 'درخواست قبلی هنوز در حال انجام است.',
          status: 0,
          code: 'HTTP_ERROR',
        })
      }

      const generationAtStart = loadGeneration.current
      setPendingFood(foodId, true)
      setActionError('')

      try {
        const cartId = await ensureCartId()
        if (!isMutationCurrent(generationAtStart)) {
          throw createStaleCartError()
        }

        const guest = !isAuthenticatedMode()
        await addCartItem(cartId, { food: foodId, quantity: qty }, { guest })
        if (!isMutationCurrent(generationAtStart)) {
          throw createStaleCartError()
        }

        const nextCart = await refreshCartByMode(cartId)
        if (!commitCart(generationAtStart, nextCart)) {
          throw createStaleCartError()
        }
        return nextCart
      } catch (error) {
        if (isMutationCurrent(generationAtStart) && !isAbortError(error)) {
          setActionError(resolveErrorMessage(error, 'افزودن به سبد ناموفق بود.'))
        }
        throw error
      } finally {
        setPendingFood(foodId, false)
      }
    },
    [commitCart, ensureCartId, isMutationCurrent, setPendingFood],
  )

  const updateItemQuantity = useCallback(
    async (itemId, quantity) => {
      const qty = Number(quantity)
      if (!Number.isInteger(qty) || qty < 1) {
        const message = 'برای حذف قلم از دکمه حذف استفاده کنید.'
        setActionError(message)
        throw new ApiError({ message, status: 400, code: 'VALIDATION_ERROR' })
      }
      if (qty > 32767) {
        const message = 'حداکثر تعداد مجاز ۳۲۷۶۷ است.'
        setActionError(message)
        throw new ApiError({ message, status: 400, code: 'VALIDATION_ERROR' })
      }
      if (!cart?.id || pendingItemRef.current.has(itemId)) return cart

      const generationAtStart = loadGeneration.current
      const cartId = cart.id
      setPendingItem(itemId, true)
      setActionError('')

      try {
        const guest = !isAuthenticatedMode()
        await updateCartItem(cartId, itemId, { quantity: qty }, { guest })
        if (!isMutationCurrent(generationAtStart)) {
          throw createStaleCartError()
        }

        const nextCart = await refreshCartByMode(cartId)
        if (!commitCart(generationAtStart, nextCart)) {
          throw createStaleCartError()
        }
        return nextCart
      } catch (error) {
        if (isMutationCurrent(generationAtStart) && !isAbortError(error)) {
          setActionError(resolveErrorMessage(error, 'به‌روزرسانی تعداد ناموفق بود.'))
        }
        throw error
      } finally {
        setPendingItem(itemId, false)
      }
    },
    [cart, commitCart, isMutationCurrent, setPendingItem],
  )

  const removeItem = useCallback(
    async (itemId) => {
      if (!cart?.id || pendingItemRef.current.has(itemId)) return cart

      const generationAtStart = loadGeneration.current
      const cartId = cart.id
      setPendingItem(itemId, true)
      setActionError('')

      try {
        const guest = !isAuthenticatedMode()
        await removeCartItem(cartId, itemId, { guest })
        if (!isMutationCurrent(generationAtStart)) {
          throw createStaleCartError()
        }

        const nextCart = await refreshCartByMode(cartId)
        if (!commitCart(generationAtStart, nextCart)) {
          throw createStaleCartError()
        }
        return nextCart
      } catch (error) {
        if (isMutationCurrent(generationAtStart) && !isAbortError(error)) {
          setActionError(resolveErrorMessage(error, 'حذف قلم از سبد ناموفق بود.'))
        }
        throw error
      } finally {
        setPendingItem(itemId, false)
      }
    },
    [cart, commitCart, isMutationCurrent, setPendingItem],
  )

  const applyCartCoupon = useCallback(
    async (code) => {
      const trimmed = String(code || '').trim()
      if (!trimmed) {
        const message = 'کد تخفیف را وارد کنید.'
        setActionError(message)
        throw new ApiError({ message, status: 400, code: 'VALIDATION_ERROR' })
      }
      if (!isAuthenticatedMode()) {
        const message = 'اعمال کوپن فقط برای کاربران واردشده امکان‌پذیر است.'
        setActionError(message)
        throw new ApiError({ message, status: 403, code: 'FORBIDDEN' })
      }
      if (!cart?.id || couponPendingRef.current) return cart

      const generationAtStart = loadGeneration.current
      couponPendingRef.current = true
      setCouponPending(true)
      setActionError('')

      try {
        const nextCart = await applyCoupon(cart.id, { code: trimmed })
        if (!commitCart(generationAtStart, nextCart)) {
          throw createStaleCartError()
        }
        return nextCart
      } catch (error) {
        if (isMutationCurrent(generationAtStart) && !isAbortError(error)) {
          setActionError(resolveErrorMessage(error, 'اعمال کد تخفیف ناموفق بود.'))
        }
        throw error
      } finally {
        couponPendingRef.current = false
        setCouponPending(false)
      }
    },
    [cart, commitCart, isMutationCurrent],
  )

  const clearActionError = useCallback(() => setActionError(''), [])
  const clearMergeNotices = useCallback(() => setMergeNotices([]), [])

  const value = useMemo(() => {
    const sessionMatches = cartSubject === subject
    const visibleCart = sessionMatches ? cart : null
    const visibleStatus = sessionMatches ? status : 'loading'
    const items = visibleCart?.items ?? []
    const itemCount = visibleStatus === 'ready' ? sumItemQuantities(visibleCart) : 0
    const isEmpty = visibleStatus === 'ready' && items.length === 0

    return {
      cart: visibleCart,
      items,
      status: visibleStatus,
      errorMessage: sessionMatches ? errorMessage : '',
      actionError: sessionMatches ? actionError : '',
      clearActionError,
      itemCount,
      isEmpty,
      isAuthenticated,
      pendingItemIds,
      pendingFoodIds,
      couponPending,
      mergeNotices: sessionMatches ? mergeNotices : [],
      clearMergeNotices,
      isFoodPending: (foodId) => pendingFoodIds.has(foodId),
      isItemPending: (itemId) => pendingItemIds.has(itemId),
      refreshCart,
      addItem,
      updateItemQuantity,
      removeItem,
      applyCartCoupon,
    }
  }, [
    cart,
    cartSubject,
    subject,
    status,
    errorMessage,
    actionError,
    clearActionError,
    pendingItemIds,
    pendingFoodIds,
    couponPending,
    mergeNotices,
    clearMergeNotices,
    isAuthenticated,
    refreshCart,
    addItem,
    updateItemQuantity,
    removeItem,
    applyCartCoupon,
  ])

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}

export function useCart() {
  const context = useContext(CartContext)
  if (!context) {
    throw new Error('useCart باید داخل CartProvider استفاده شود.')
  }
  return context
}
