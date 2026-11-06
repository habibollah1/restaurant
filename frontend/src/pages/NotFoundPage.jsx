import { Link } from 'react-router-dom'
import PagePlaceholder from '../components/PagePlaceholder'

function NotFoundPage() {
  return (
    <PagePlaceholder
      title="صفحه پیدا نشد"
      description="مسیر درخواستی تعریف نشده است."
    >
      <p className="text-sm">
        <Link className="text-emerald-700 underline" to="/">
          بازگشت به خانه
        </Link>
      </p>
    </PagePlaceholder>
  )
}

export default NotFoundPage
