import assert from 'node:assert/strict'
import test from 'node:test'

import { formatCartMergeNotices } from './cartMergeNotice.js'

test('merge notices are joined for the cart page', () => {
  assert.equal(formatCartMergeNotices([]), '')
  assert.equal(
    formatCartMergeNotices([
      { message: '«کباب» دیگر قابل سفارش نیست و به سبد منتقل نشد.' },
      { message: 'تعداد «دوغ» به حداکثر مجاز کاهش یافت.' },
    ]),
    '«کباب» دیگر قابل سفارش نیست و به سبد منتقل نشد. تعداد «دوغ» به حداکثر مجاز کاهش یافت.',
  )
})
