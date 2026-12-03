import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { test } from 'node:test'

const source = readFileSync(
  join(dirname(fileURLToPath(import.meta.url)), 'PaymentResultPage.jsx'),
  'utf8',
)

const notice =
  'تأیید پرداخت از درگاه دریافت شد، اما ثبت نهایی آن موقتاً با مشکل مواجه شد. لطفاً وضعیت پرداخت را دوباره بررسی کنید.'

test('finalization notice is shown only for the known pending code', () => {
  assert.ok(source.includes(notice))
  assert.ok(source.includes("searchParams.get('notice') === 'finalization_pending'"))
  assert.ok(source.includes('finalizationNotice && paymentStatus === \'pending\''))
  const pendingCopy = source.indexOf("title: 'در انتظار تأیید پرداخت'")
  const noticeUse = source.indexOf('FINALIZATION_PENDING_NOTICE')
  assert.ok(pendingCopy !== -1)
  assert.ok(noticeUse > pendingCopy)
})
