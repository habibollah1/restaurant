import assert from 'node:assert/strict'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import test from 'node:test'

import { loadJsx } from '../../test/loadJsx.js'

const { default: FormField } = await loadJsx('/src/components/ui/FormField.jsx')
const { default: Input } = await loadJsx('/src/components/ui/Input.jsx')

test('form field connects the label, hint, and error without renaming the API field', () => {
  const html = renderToStaticMarkup(
    createElement(FormField, {
      id: 'login-username',
      label: 'نام کاربری',
      hint: 'نام حساب',
      error: 'نام کاربری را وارد کنید.',
      required: true,
      children: (field) =>
        createElement(Input, {
          ...field,
          name: 'username',
          autoComplete: 'username',
        }),
    }),
  )

  assert.match(html, /for="login-username"/)
  assert.match(html, /id="login-username"/)
  assert.match(html, /name="username"/)
  assert.match(html, /aria-invalid="true"/)
  assert.match(html, /aria-required="true"/)
  assert.match(html, /aria-describedby="login-username-hint login-username-error"/)
  assert.match(html, /نام کاربری را وارد کنید\./)
  assert.match(html, /border-border-strong/)
})

test('a read-only input is not marked invalid', () => {
  const html = renderToStaticMarkup(
    createElement(Input, {
      id: 'address',
      readOnly: true,
      defaultValue: 'تهران',
    }),
  )

  assert.match(html, /readOnly|readonly/)
  assert.equal(html.includes('aria-invalid='), false)
})
