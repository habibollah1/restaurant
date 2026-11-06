import { Link } from 'react-router-dom'
import PagePlaceholder from '../components/PagePlaceholder'

function OrdersPage() {
  return (
    <PagePlaceholder
      title="سفارش‌های من"
      description="مسیر موقت /orders"
    >
      <p className="text-sm">
        نمونه جزئیات سفارش:{' '}
        <Link className="text-emerald-700 underline" to="/orders/1">
          /orders/1
        </Link>
      </p>
    </PagePlaceholder>
  )
}

export default OrdersPage
