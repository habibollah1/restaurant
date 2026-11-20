import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'

import { normalizeFoodComments, selectFoodCommentsView } from './foodComments.js'

const htmlBody = '<script>alert(1)</script><b>متن</b>'

test('approved comment list keeps name, body, date, and nested replies as text', () => {
  const result = normalizeFoodComments([
    {
      id: 1,
      name: 'نادر',
      body: htmlBody,
      status: 'a',
      datetime_created: '2026-11-20T12:00:00Z',
      replies: [
        {
          id: 2,
          name: 'سارا',
          body: 'پاسخ',
          datetime_created: '2026-11-20T13:00:00Z',
          replies: [],
        },
      ],
    },
  ])

  assert.equal(result.ok, true)
  assert.equal(result.comments.length, 1)
  assert.equal(result.comments[0].name, 'نادر')
  assert.equal(result.comments[0].body, htmlBody)
  assert.equal(result.comments[0].datetimeCreated, '2026-11-20T12:00:00Z')
  assert.equal(result.comments[0].status, undefined)
  assert.equal(result.comments[0].replies[0].body, 'پاسخ')
})

test('a non-array comment payload is rejected', () => {
  const result = normalizeFoodComments({ results: [] })
  assert.equal(result.ok, false)
  assert.deepEqual(result.comments, [])
})

test('comments from another food id stay hidden', () => {
  const view = selectFoodCommentsView({
    commentsFoodId: '4',
    foodId: '9',
    comments: [{ id: 1, name: 'نادر', body: 'قدیمی', replies: [] }],
    status: 'ready',
    error: '',
  })

  assert.equal(view.matches, false)
  assert.deepEqual(view.comments, [])
  assert.equal(view.status, 'loading')
})

test('comment service is a public GET and the list does not render raw HTML', () => {
  const service = readFileSync(
    new URL('../services/comments.js', import.meta.url),
    'utf8',
  )
  const component = readFileSync(
    new URL('../components/food/FoodComments.jsx', import.meta.url),
    'utf8',
  )

  assert.match(service, /\/foods\/\$\{foodId\}\/comments\//)
  assert.match(service, /auth:\s*false/)
  assert.equal(component.includes('dangerouslySetInnerHTML'), false)
  assert.equal(component.includes('comment.status'), false)
})
