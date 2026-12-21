import { Navigate, Route, Routes, useLocation } from 'react-router-dom'

import AuthLayout from '../layouts/AuthLayout'
import MainLayout from '../layouts/MainLayout'
import AboutPage from '../pages/AboutPage'
import CategoriesPage from '../pages/CategoriesPage'
import CartPage from '../pages/CartPage'
import CheckoutPage from '../pages/CheckoutPage'
import FoodDetailPage from '../pages/FoodDetailPage'
import HomePage from '../pages/HomePage'
import LoginPage from '../pages/LoginPage'
import MenuPage from '../pages/MenuPage'
import NotFoundPage from '../pages/NotFoundPage'
import OrderDetailPage from '../pages/OrderDetailPage'
import OrdersPage from '../pages/OrdersPage'
import PasswordResetConfirmPage from '../pages/PasswordResetConfirmPage'
import PasswordResetRequestPage from '../pages/PasswordResetRequestPage'
import PaymentResultPage from '../pages/PaymentResultPage'
import ProfilePage from '../pages/ProfilePage'
import RegisterPage from '../pages/RegisterPage'

/**
 * Legacy alias: keep /payment/result working and preserve query string.
 */
function PaymentResultLegacyRedirect() {
  const location = useLocation()
  return (
    <Navigate
      to={{ pathname: '/payment/pending', search: location.search }}
      replace
    />
  )
}

/**
 * Application route table.
 * Auth guards and data loading belong in later stages.
 */
function AppRoutes() {
  return (
    <Routes>
      <Route element={<AuthLayout />}>
        <Route path="login" element={<LoginPage />} />
        <Route path="register" element={<RegisterPage />} />
        <Route path="password-reset" element={<PasswordResetRequestPage />} />
        <Route
          path="password-reset/:uid/:token"
          element={<PasswordResetConfirmPage />}
        />
      </Route>

      <Route element={<MainLayout />}>
        <Route index element={<HomePage />} />
        <Route path="menu" element={<MenuPage />} />
        <Route path="categories" element={<CategoriesPage />} />
        <Route path="foods/:id" element={<FoodDetailPage />} />
        <Route path="cart" element={<CartPage />} />
        <Route path="checkout" element={<CheckoutPage />} />
        <Route path="payment/success" element={<PaymentResultPage />} />
        <Route path="payment/failed" element={<PaymentResultPage />} />
        <Route path="payment/pending" element={<PaymentResultPage />} />
        <Route path="payment/result" element={<PaymentResultLegacyRedirect />} />
        <Route path="orders" element={<OrdersPage />} />
        <Route path="orders/:id" element={<OrderDetailPage />} />
        <Route path="profile" element={<ProfilePage />} />
        <Route path="about" element={<AboutPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}

export default AppRoutes
