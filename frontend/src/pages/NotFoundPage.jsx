import { Link } from 'react-router-dom'
import PagePlaceholder from '../components/PagePlaceholder'
import { buttonClassName } from '../components/ui/Button'

function NotFoundPage() {
  return (
    <PagePlaceholder
      title="صفحه پیدا نشد"
      description="مسیر درخواستی تعریف نشده است."
    >
      <Link className={buttonClassName('primary')} to="/">
        بازگشت به خانه
      </Link>
    </PagePlaceholder>
  )
}

export default NotFoundPage
