import { BrowserRouter } from 'react-router-dom'
import { AuthSessionProvider } from './context/AuthSessionContext'
import { CartProvider } from './context/CartContext'
import AppRoutes from './routes'

function App() {
  return (
    <BrowserRouter>
      <AuthSessionProvider>
        <CartProvider>
          <AppRoutes />
        </CartProvider>
      </AuthSessionProvider>
    </BrowserRouter>
  )
}

export default App
