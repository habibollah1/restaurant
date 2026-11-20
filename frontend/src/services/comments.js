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

/**
 * Create a comment for the signed-in user.
 * The payload is only `{ body }`. Status stays waiting on the server
 * and is not added to the public approved list by this client.
 */
export function createFoodComment(foodId, body, options = {}) {
  return api.post(
    `/foods/${foodId}/comments/`,
    { body },
    {
      ...options,
      auth: true,
      includeStatus: true,
    },
  )
}

export function updateFoodComment(foodId, commentId, body, options = {}) {
  return api.patch(
    `/foods/${foodId}/comments/${commentId}/`,
    { body },
    {
      ...options,
      auth: true,
      includeStatus: true,
    },
  )
}

export function deleteFoodComment(foodId, commentId, options = {}) {
  return api.delete(`/foods/${foodId}/comments/${commentId}/`, {
    ...options,
    auth: true,
    includeStatus: true,
  })
}
