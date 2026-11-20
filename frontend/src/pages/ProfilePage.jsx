import { useEffect, useRef, useState } from 'react'
import { Navigate } from 'react-router-dom'
import SectionState from '../components/home/SectionState'
import { useAuthSession } from '../context/AuthSessionContext'
import { ApiError } from '../services/api'
import { getCurrentUser } from '../services/auth'
import { getMyCustomer, updateMyCustomer } from '../services/customers'

const ADDRESS_MAX = 500
const COORDINATES_MAX = 100
const LOGIN_RETURN_STATE = { from: '/profile' }
const MISSING_PROFILE_MESSAGE = 'پروفایل مشتری برای این حساب یافت نشد'

function fieldText(details, key) {
  const value = details?.[key]
  if (Array.isArray(value)) return value.map(String).join(' ')
  if (value == null) return ''
  return String(value)
}

function formatApiError(error, fallback) {
  if (error instanceof ApiError) {
    if (error.message) return error.message
  }
  if (error?.message) return error.message
  return fallback
}

function ProfilePage() {
  const { isAuthenticated, subject } = useAuthSession()
  const subjectRef = useRef(subject)
  const savingRef = useRef(false)

  const [profileSubject, setProfileSubject] = useState(subject)
  const [status, setStatus] = useState('loading')
  const [loadError, setLoadError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  const [username, setUsername] = useState('')
  const [address, setAddress] = useState('')
  const [coordinates, setCoordinates] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    subjectRef.current = subject
  }, [subject])

  useEffect(() => {
    if (!isAuthenticated) return undefined

    const controller = new AbortController()
    let alive = true
    const startedSubject = subject

    setProfileSubject(startedSubject)
    setStatus('loading')
    setLoadError('')
    setUsername('')
    setAddress('')
    setCoordinates('')
    setFieldErrors({})
    setFormError('')
    setSuccessMessage('')

    ;(async () => {
      try {
        const [account, customer] = await Promise.all([
          getCurrentUser({ signal: controller.signal }),
          getMyCustomer({ signal: controller.signal }),
        ])
        if (!alive || controller.signal.aborted) return
        if (subjectRef.current !== startedSubject) return

        setUsername(
          typeof account?.username === 'string' ? account.username : '',
        )
        setAddress(typeof customer?.address === 'string' ? customer.address : '')
        setCoordinates(
          typeof customer?.coordinates === 'string' ? customer.coordinates : '',
        )
        setProfileSubject(startedSubject)
        setStatus('ready')
      } catch (error) {
        if (!alive || controller.signal.aborted) return
        if (subjectRef.current !== startedSubject) return

        setUsername('')
        setAddress('')
        setCoordinates('')
        setProfileSubject(startedSubject)
        setStatus('error')
        if (error instanceof ApiError && error.status === 404) {
          setLoadError(MISSING_PROFILE_MESSAGE)
          return
        }
        setLoadError(formatApiError(error, 'دریافت پروفایل ناموفق بود.'))
      }
    })()

    return () => {
      alive = false
      controller.abort()
    }
  }, [isAuthenticated, subject, reloadKey])

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={LOGIN_RETURN_STATE} />
  }

  const sessionMatches = profileSubject === subject
  const viewStatus = sessionMatches ? status : 'loading'
  const viewError = sessionMatches ? loadError : ''
  const formVisible = sessionMatches && status === 'ready'

  const handleSubmit = async (event) => {
    event.preventDefault()
    if (savingRef.current || !formVisible) return

    const startedSubject = subjectRef.current
    const nextAddress = address.trim()
    const nextCoordinates = coordinates.trim()
    const nextErrors = {}

    if (!nextAddress) nextErrors.address = 'آدرس را وارد کنید.'
    else if (nextAddress.length > ADDRESS_MAX) {
      nextErrors.address = `آدرس حداکثر ${ADDRESS_MAX.toLocaleString('fa-IR')} نویسه می‌تواند باشد.`
    }
    if (nextCoordinates.length > COORDINATES_MAX) {
      nextErrors.coordinates = `مختصات حداکثر ${COORDINATES_MAX.toLocaleString('fa-IR')} نویسه می‌تواند باشد.`
    }
    setFieldErrors(nextErrors)
    setFormError('')
    setSuccessMessage('')
    if (Object.keys(nextErrors).length > 0) return

    savingRef.current = true
    setSaving(true)

    try {
      const saved = await updateMyCustomer({
        address: nextAddress,
        coordinates: nextCoordinates,
      })
      if (subjectRef.current !== startedSubject) return

      setAddress(typeof saved?.address === 'string' ? saved.address : nextAddress)
      setCoordinates(
        typeof saved?.coordinates === 'string' ? saved.coordinates : '',
      )
      setFieldErrors({})
      setSuccessMessage('پروفایل ذخیره شد.')
    } catch (error) {
      if (subjectRef.current !== startedSubject) return
      const details = error instanceof ApiError ? error.details : null
      const addressError = fieldText(details, 'address')
      const coordinatesError = fieldText(details, 'coordinates')
      if (addressError || coordinatesError) {
        setFieldErrors({
          address: addressError,
          coordinates: coordinatesError,
        })
      }
      if (error instanceof ApiError && error.status === 404) {
        setStatus('error')
        setLoadError(MISSING_PROFILE_MESSAGE)
        setAddress('')
        setCoordinates('')
        return
      }
      setFormError(formatApiError(error, 'ذخیره پروفایل ناموفق بود.'))
    } finally {
      savingRef.current = false
      setSaving(false)
    }
  }

  return (
    <div className="overflow-x-clip bg-cream">
      <section className="mx-auto max-w-3xl px-4 py-8 md:px-6 md:py-10">
        <div className="mb-6 space-y-1">
          <p className="text-sm font-medium text-accent">حساب کاربری</p>
          <h1 className="text-2xl font-extrabold text-ink md:text-3xl">پروفایل</h1>
          <p className="text-sm text-muted">
            نام کاربری فقط برای نمایش است. آدرس تحویل را می‌توانید به‌روز کنید.
          </p>
        </div>

        {viewStatus === 'loading' || viewStatus === 'error' ? (
          <SectionState
            status={viewStatus}
            errorMessage={viewError}
            onRetry={
              viewStatus === 'error' && viewError !== MISSING_PROFILE_MESSAGE
                ? () => setReloadKey((value) => value + 1)
                : undefined
            }
          />
        ) : null}

        {formVisible ? (
          <form
            className="space-y-5 rounded-[1.5rem] border border-forest/8 bg-ivory p-4 sm:p-6"
            onSubmit={handleSubmit}
            noValidate
          >
            <div className="space-y-1.5">
              <label htmlFor="profile-username" className="block text-sm font-medium text-ink">
                نام کاربری
              </label>
              <input
                id="profile-username"
                name="username"
                value={username}
                readOnly
                className="min-h-11 w-full rounded-lg border border-forest/10 bg-[#eceae4] px-3.5 text-sm text-ink outline-none"
              />
            </div>

            <ProfileField
              id="profile-address"
              label="آدرس"
              required
              value={address}
              maxLength={ADDRESS_MAX}
              autoComplete="street-address"
              error={fieldErrors.address}
              disabled={saving}
              hint={`${address.trim().length.toLocaleString('fa-IR')} / ${ADDRESS_MAX.toLocaleString('fa-IR')}`}
              onChange={(value) => {
                setAddress(value)
                setFieldErrors((current) => ({ ...current, address: '' }))
                setSuccessMessage('')
              }}
            />

            <ProfileField
              id="profile-coordinates"
              label="مختصات"
              multiline={false}
              value={coordinates}
              maxLength={COORDINATES_MAX}
              autoComplete="off"
              placeholder="مثال: 35.7, 51.4"
              error={fieldErrors.coordinates}
              disabled={saving}
              hint={`${coordinates.trim().length.toLocaleString('fa-IR')} / ${COORDINATES_MAX.toLocaleString('fa-IR')}`}
              onChange={(value) => {
                setCoordinates(value)
                setFieldErrors((current) => ({ ...current, coordinates: '' }))
                setSuccessMessage('')
              }}
            />

            {formError ? (
              <p
                role="alert"
                className="rounded-xl border border-accent/30 bg-cream px-4 py-3 text-sm text-forest"
              >
                {formError}
              </p>
            ) : null}

            {successMessage ? (
              <p
                role="status"
                className="rounded-xl border border-forest/10 bg-sage/40 px-4 py-3 text-sm text-forest"
              >
                {successMessage}
              </p>
            ) : null}

            <button
              type="submit"
              disabled={saving}
              className="inline-flex min-h-11 items-center justify-center rounded-full bg-forest px-5 text-sm font-semibold text-ivory transition-opacity hover:opacity-90 disabled:opacity-60"
            >
              {saving ? 'در حال ذخیره…' : 'ذخیره پروفایل'}
            </button>
          </form>
        ) : null}
      </section>
    </div>
  )
}

function ProfileField({
  id,
  label,
  value,
  onChange,
  error,
  disabled,
  required = false,
  maxLength,
  hint,
  autoComplete,
  placeholder,
  multiline = true,
}) {
  const fieldClass =
    'w-full rounded-lg border border-forest/10 bg-[#eceae4] px-3.5 py-2.5 text-sm text-ink outline-none transition-colors placeholder:text-muted/75 focus:border-forest/30 focus:bg-ivory disabled:opacity-60'
  const fieldProps = {
    id,
    name: id,
    value,
    onChange: (event) => onChange(event.target.value),
    disabled,
    maxLength,
    autoComplete,
    placeholder,
    'aria-invalid': Boolean(error),
    'aria-required': required || undefined,
    'aria-describedby': error ? `${id}-error` : undefined,
    className: multiline ? fieldClass : `${fieldClass} min-h-11`,
  }

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between gap-2">
        <label htmlFor={id} className="block text-sm font-medium text-ink">
          {label}
          {required ? <span className="text-accent"> *</span> : null}
        </label>
        {hint ? <span className="text-[11px] text-muted">{hint}</span> : null}
      </div>
      {multiline ? (
        <textarea {...fieldProps} rows={4} />
      ) : (
        <input {...fieldProps} type="text" />
      )}
      {error ? (
        <p id={`${id}-error`} className="text-xs text-red-700" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  )
}

export default ProfilePage
