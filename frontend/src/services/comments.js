import api from './api'

/**
 * Public food comments. The API returns only approved comments
 * for anonymous and non-staff callers.
 */
export function listFoodComments(foodId, options = {}) {
  return api.get(`/foods/${foodId}/comments/`, {
    ...options,
    auth: false,
  })
}
