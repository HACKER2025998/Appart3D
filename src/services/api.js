const API_ROOT = import.meta.env.VITE_API_ROOT || '/api'
const TOKEN_KEY = 'appart3d_session_token'
const USER_KEY = 'appart3d_session_user'

export const storedUser = () => {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || 'null')
  } catch {
    return null
  }
}

export const setSession = ({ token, user }) => {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export const clearSession = () => {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

export async function apiRequest(path, options = {}) {
  const token = localStorage.getItem(TOKEN_KEY)
  const response = await fetch(`${API_ROOT}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  })
  const body = await response.json().catch(() => ({}))
  if (!response.ok) {
    const error = new Error(body.detail || `Request failed (${response.status}).`)
    error.status = response.status
    throw error
  }
  return body
}

export const requestOtp = (email) => apiRequest('/auth/request-otp', { method: 'POST', body: JSON.stringify({ email }) })
export const verifyOtp = (email, code) => apiRequest('/auth/verify-otp', { method: 'POST', body: JSON.stringify({ email, code }) })
export const getCurrentUser = () => apiRequest('/auth/me')
export const createBooking = (booking) => apiRequest('/bookings', { method: 'POST', body: JSON.stringify(booking) })
export const payBooking = (bookingId, method) => apiRequest('/payments/mock', { method: 'POST', body: JSON.stringify({ booking_id: bookingId, method }) })
export const listBookings = () => apiRequest('/bookings/me')
