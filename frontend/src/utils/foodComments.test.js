import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'

import {
  COMMENT_CREATED_MESSAGE,
  canManageComment,
  canShowCommentForm,
  commentsAfterCreate,
  isCommentCreateSuccess,
  isCommentDeleteSuccess,
  isCommentUpdateSuccess,
  nextCommentDraftAfterCreate,
  nextEditDraft,
  normalizeFoodComments,
  removeCommentById,
  replaceCommentBody,
  selectFoodCommentsView,
  shouldCommitCommentCreate,
  shouldDeleteComment,
  validateCommentBody,
} from './foodComments.js'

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

test('create comment posts only body for an authenticated caller', () => {
  const service = readFileSync(
    new URL('../services/comments.js', import.meta.url),
    'utf8',
  )
  const createBlock = service.slice(service.indexOf('export function createFoodComment'))

  assert.match(createBlock, /api\.post\(/)
  assert.match(createBlock, /\/foods\/\$\{foodId\}\/comments\//)
  assert.match(createBlock, /\{\s*body\s*\}/)
  assert.match(createBlock, /auth:\s*true/)
  assert.equal(createBlock.includes('name:'), false)
  assert.equal(createBlock.includes('status:'), false)
  assert.equal(createBlock.includes('user:'), false)
  assert.equal(createBlock.includes('datetime_created'), false)
})

test('guests do not get the comment form', () => {
  assert.equal(canShowCommentForm(false), false)
  assert.equal(canShowCommentForm(true), true)
})

test('empty or whitespace comment text is rejected', () => {
  assert.notEqual(validateCommentBody(''), '')
  assert.notEqual(validateCommentBody('   '), '')
  assert.equal(validateCommentBody('  عالی  '), '')
})

test('a 201 response clears the draft and does not append the pending comment', () => {
  const approved = [{ id: 1, body: 'قبلی' }]
  assert.equal(isCommentCreateSuccess(201), true)
  assert.equal(isCommentCreateSuccess(200), false)
  assert.equal(
    nextCommentDraftAfterCreate({
      draft: 'نظر تازه',
      status: 201,
      committed: true,
    }),
    '',
  )
  assert.deepEqual(commentsAfterCreate(approved), approved)
  assert.equal(COMMENT_CREATED_MESSAGE.includes('پس از تأیید'), true)
})

test('a failed create keeps the draft', () => {
  assert.equal(
    nextCommentDraftAfterCreate({
      draft: 'نظر ذخیره نشده',
      status: 400,
      committed: true,
    }),
    'نظر ذخیره نشده',
  )
})

test('manage buttons follow the signed-in comment owner, including replies', () => {
  const root = { id: 1, user: 12, body: 'ریشه', replies: [] }
  const reply = { id: 2, user: 15, body: 'پاسخ', replies: [] }
  const owner = { isAuthenticated: true, subject: '12' }

  assert.equal(canManageComment({ ...owner, comment: root }), true)
  assert.equal(canManageComment({ ...owner, comment: reply }), false)
  assert.equal(
    canManageComment({ isAuthenticated: false, subject: null, comment: root }),
    false,
  )
  assert.equal(
    canManageComment({ isAuthenticated: true, subject: '9', comment: root }),
    false,
  )
  assert.equal(
    canManageComment({
      isAuthenticated: true,
      subject: 'authenticated',
      comment: root,
    }),
    false,
  )
})

test('a successful edit replaces only that comment body', () => {
  const comments = [
    {
      id: 1,
      user: 12,
      body: 'قدیم',
      replies: [{ id: 2, user: 12, body: 'پاسخ', replies: [] }],
    },
  ]
  assert.equal(isCommentUpdateSuccess(200), true)
  assert.equal(validateCommentBody('   '), 'متن نظر را وارد کنید.')
  assert.equal(
    nextEditDraft({ draft: 'جدید', status: 400, committed: true }),
    'جدید',
  )
  assert.equal(
    nextEditDraft({ draft: 'جدید', status: 200, committed: true }),
    '',
  )
  const updated = replaceCommentBody(comments, 2, 'پاسخ تازه')
  assert.equal(updated[0].body, 'قدیم')
  assert.equal(updated[0].replies[0].body, 'پاسخ تازه')
})

test('delete removes the owned comment only after confirmation', () => {
  const comments = [
    {
      id: 1,
      body: 'ریشه',
      replies: [{ id: 2, body: 'پاسخ', replies: [] }],
    },
  ]
  assert.equal(shouldDeleteComment(false), false)
  assert.equal(shouldDeleteComment(true), true)
  assert.equal(isCommentDeleteSuccess(204), true)
  assert.equal(isCommentDeleteSuccess(200), false)
  assert.deepEqual(removeCommentById(comments, 2), [
    { id: 1, body: 'ریشه', replies: [] },
  ])
  assert.deepEqual(comments[0].replies.length, 1)
})

test('comment update and delete use patch and delete with only body', () => {
  const service = readFileSync(
    new URL('../services/comments.js', import.meta.url),
    'utf8',
  )
  const updateBlock = service.slice(service.indexOf('export function updateFoodComment'))
  const deleteBlock = service.slice(service.indexOf('export function deleteFoodComment'))

  assert.match(updateBlock, /api\.patch\(/)
  assert.equal(updateBlock.includes('api.put'), false)
  assert.match(updateBlock, /\{\s*body\s*\}/)
  assert.match(deleteBlock, /api\.delete\(/)
  assert.match(
    readFileSync(new URL('../components/food/FoodComments.jsx', import.meta.url), 'utf8'),
    /window\.confirm\(/,
  )
})

test('a late create response is ignored after the account changes', () => {
  assert.equal(
    shouldCommitCommentCreate({
      startedSubject: 'A',
      currentSubject: 'B',
      startedFoodId: '1',
      currentFoodId: '1',
    }),
    false,
  )
  assert.equal(
    shouldCommitCommentCreate({
      startedSubject: 'A',
      currentSubject: 'A',
      startedFoodId: '1',
      currentFoodId: '1',
      aborted: true,
    }),
    false,
  )
})
