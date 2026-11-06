import api from './api'

/**
 * Catalog endpoints backed by menu.FoodViewSet / CategoryViewSet.
 *
 * Foods support DRF filter/search/pagination from the backend:
 * - filterset_fields: category, price
 * - search_fields: name, category__name
 * - page size: 10 (PageNumberPagination)
 */

export function listCategories(options = {}) {
  return api.get('/categories/', {
    auth: false,
    ...options,
  })
}

/**
 * @param {object} [params]
 * @param {string|number} [params.category]
 * @param {string|number} [params.price]
 * @param {string} [params.search]
 * @param {number|string} [params.page]
 * @param {string} [params.ordering] Passed through only if caller supplies it
 */
export function listFoods(params = {}, options = {}) {
  const query = {}
  if (params.category !== undefined) query.category = params.category
  if (params.price !== undefined) query.price = params.price
  if (params.search !== undefined) query.search = params.search
  if (params.page !== undefined) query.page = params.page
  if (params.ordering !== undefined) query.ordering = params.ordering

  return api.get('/foods/', {
    auth: false,
    query,
    ...options,
  })
}

/**
 * Follow DRF absolute pagination links (`next` / `previous`).
 * api.buildUrl already accepts full http(s) URLs unchanged.
 */
export function listFoodsByUrl(url, options = {}) {
  if (!url) {
    return Promise.reject(new Error('Pagination URL is required'))
  }

  return api.get(url, {
    auth: false,
    ...options,
  })
}

export function getFood(foodId, options = {}) {
  return api.get(`/foods/${foodId}/`, {
    auth: false,
    ...options,
  })
}
