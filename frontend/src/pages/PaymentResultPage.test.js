import assert from 'node:assert/strict'
import test from 'node:test'

import { loadJsx } from '../test/loadJsx.js'

const { shouldShowFinalizationNotice } = await loadJsx(
  '/src/pages/PaymentResultPage.jsx',
)

test('the finalization notice follows payment status, not the query alone', () => {
  assert.equal(
    shouldShowFinalizationNotice('finalization_pending', 'pending'),
    true,
  )
  assert.equal(
    shouldShowFinalizationNotice('finalization_pending', 'success'),
    false,
  )
  assert.equal(shouldShowFinalizationNotice('finalization_pending', 'paid'), false)
  assert.equal(shouldShowFinalizationNotice('success', 'pending'), false)
  assert.equal(shouldShowFinalizationNotice(null, 'pending'), false)
})
