import { Link } from 'react-router-dom'
import PagePlaceholder from '../components/PagePlaceholder'

function MenuPage() {
  return (
    <PagePlaceholder
      title="فهرست غذاها"
      description="مسیر موقت /menu"
    >
      <p className="text-sm">
        نمونه لینک جزئیات:{' '}
        <Link className="text-emerald-700 underline" to="/foods/1">
          /foods/1
        </Link>
      </p>
    </PagePlaceholder>
  )
}

export default MenuPage
