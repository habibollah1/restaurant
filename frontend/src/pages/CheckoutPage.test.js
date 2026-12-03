import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { test } from 'node:test'

const source = readFileSync(
  join(dirname(fileURLToPath(import.meta.url)), 'CheckoutPage.jsx'),
  'utf8',
)

test('checkout session subject is available for the initial customer state', () => {
  const sessionHook = source.indexOf(
    'const { isAuthenticated, subject } = useAuthSession()',
  )
  const subjectState = source.indexOf('useState(subject)')

  assert.notEqual(sessionHook, -1)
  assert.notEqual(subjectState, -1)
  assert.ok(sessionHook < subjectState)
})
