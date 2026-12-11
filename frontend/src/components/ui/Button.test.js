import assert from 'node:assert/strict'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import test from 'node:test'

import { loadJsx } from '../../test/loadJsx.js'

const { default: Button } = await loadJsx('/src/components/ui/Button.jsx')

test('a loading button keeps its label, stays disabled, and shows a busy state', () => {
  const html = renderToStaticMarkup(
    createElement(Button, { type: 'submit', loading: true }, 'ورود به حساب'),
  )

  assert.match(html, /type="submit"/)
  assert.match(html, /disabled/)
  assert.match(html, /aria-busy="true"/)
  assert.match(html, /ورود به حساب/)
  assert.match(html, /min-h-11/)
  assert.match(html, /bg-primary/)
})

test('danger is visually separate from the primary action', () => {
  const html = renderToStaticMarkup(
    createElement(Button, { variant: 'danger' }, 'حذف'),
  )

  assert.match(html, /bg-error-surface/)
  assert.match(html, /text-error/)
  assert.equal(html.includes('bg-primary'), false)
})

test('a disabled button uses the disabled surface', () => {
  const html = renderToStaticMarkup(
    createElement(Button, { disabled: true }, 'ثبت'),
  )

  assert.match(html, /disabled/)
  assert.match(html, /bg-disabled/)
})
