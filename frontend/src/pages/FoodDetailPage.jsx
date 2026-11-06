import { useParams } from 'react-router-dom'
import PagePlaceholder from '../components/PagePlaceholder'

function FoodDetailPage() {
  const { id } = useParams()

  return (
    <PagePlaceholder
      title="جزئیات غذا"
      description={`مسیر موقت /foods/${id}`}
    />
  )
}

export default FoodDetailPage
