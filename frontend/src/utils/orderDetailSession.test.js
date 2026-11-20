import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'

import {
  selectOrderDetailView,
  shouldCommitSessionResult,
} from './orderDetailSession.js'

const orderA = {
  id: 5,
  status: 'u',
  items: [{ id: 1, food: { name: 'پیتزا' } }],
  total_price: '90.00',
}

test('before the API confirms ownership, a history seed is not visible', () => {
  const view = selectOrderDetailView({
    order: null,
    orderSubject: 'B',
    subject: 'B',
    status: 'loading',
    orderVerified: false,
  })

  assert.equal(view.viewOrder, null)
  assert.equal(view.actionsUnlocked, false)
})

test('user B does not see user A order while logged out or after switch', () => {
  const hidden = selectOrderDetailView({
    order: orderA,
    orderSubject: 'A',
    subject: null,
    status: 'ready',
    orderVerified: true,
  })
  const switched = selectOrderDetailView({
    order: orderA,
    orderSubject: 'A',
    subject: 'B',
    status: 'ready',
    orderVerified: true,
  })

  assert.equal(hidden.viewOrder, null)
  assert.equal(hidden.viewStatus, 'loading')
  assert.equal(switched.viewOrder, null)
  assert.equal(switched.actionsUnlocked, false)
})

test('404 clears the order from the view', () => {
  const view = selectOrderDetailView({
    order: null,
    orderSubject: 'B',
    subject: 'B',
    status: 'error',
    orderVerified: false,
  })

  assert.equal(view.viewOrder, null)
  assert.equal(view.viewStatus, 'error')
  assert.equal(view.actionsUnlocked, false)
})

test('an unverified payload is not shown and cannot be paid or canceled', () => {
  const view = selectOrderDetailView({
    order: orderA,
    orderSubject: 'B',
    subject: 'B',
    status: 'ready',
    orderVerified: false,
  })

  assert.equal(view.viewOrder, null)
  assert.equal(view.actionsUnlocked, false)
})

test('late cancel or payment from A does not commit onto B', () => {
  assert.equal(shouldCommitSessionResult('A', 'B', false), false)
  assert.equal(shouldCommitSessionResult('A', 'A', true), false)
  assert.equal(shouldCommitSessionResult('A', null, false), false)
})

test('the owner still sees a server-confirmed order and can act on it', () => {
  assert.equal(shouldCommitSessionResult('A', 'A', false), true)
  const view = selectOrderDetailView({
    order: orderA,
    orderSubject: 'A',
    subject: 'A',
    status: 'ready',
    orderVerified: true,
  })

  assert.equal(view.viewOrder, orderA)
  assert.equal(view.viewVerified, true)
  assert.equal(view.actionsUnlocked, true)
})

test('order detail page does not trust location.state as an order seed', () => {
  const source = readFileSync(
    new URL('../pages/OrderDetailPage.jsx', import.meta.url),
    'utf8',
  )

  assert.equal(source.includes('location.state'), false)
  assert.equal(source.includes('isCompatibleOrderSeed'), false)
  assert.equal(source.includes('shouldCommitSessionResult'), true)
})
