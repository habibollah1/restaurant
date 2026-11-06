import { useParams } from 'react-router-dom'
import PagePlaceholder from '../components/PagePlaceholder'

function OrderDetailPage() {
  const { id } = useParams()

  return (
    <PagePlaceholder
      title="جزئیات سفارش"
      description={`مسیر موقت /orders/${id}`}
    />
  )
}

export default OrderDetailPage
