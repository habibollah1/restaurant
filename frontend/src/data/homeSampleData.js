import heroFeast from '../assets/illustrations/hero-feast.svg'
import foodChicken from '../assets/illustrations/food-chicken.svg'
import foodKebab from '../assets/illustrations/food-kebab.svg'
import foodPizza from '../assets/illustrations/food-pizza.svg'
import foodStew from '../assets/illustrations/food-stew.svg'

export const restaurantName = 'رستوران پارسیان'

export const restaurantSlogan = 'طعم اصیل، میز روشن'

export const restaurantTagline = 'تجربه‌ای متفاوت از طعم اصیل ایرانی'

export const restaurantDescription =
  'از کباب‌های آتشی تا خورشت‌های خانگی؛ منویی روشن، تازه و آماده سفارش آنلاین.'

/**
 * Local hero slides. Only local bundled assets — never remote URLs.
 * These are branded illustrations (not photographic food stock).
 */
export const heroSlides = [
  {
    src: heroFeast,
    alt: 'تصویرسازی سفره ایرانی رستوران پارسیان با برنج و کباب',
  },
]

export const categories = [
  { id: 'all', name: 'همه غذاها', icon: 'all', active: true },
  { id: 'kebab', name: 'کباب‌ها', icon: 'kebab' },
  { id: 'stew', name: 'خورشت‌ها', icon: 'stew' },
  { id: 'pizza', name: 'پیتزا', icon: 'pizza' },
  { id: 'burger', name: 'برگر', icon: 'burger' },
  { id: 'starter', name: 'پیش‌غذاها', icon: 'starter' },
  { id: 'drink', name: 'نوشیدنی‌ها', icon: 'drink' },
  { id: 'dessert', name: 'دسرها', icon: 'dessert' },
]

/**
 * Featured foods use local SVG illustrations until real photos are provided.
 * imageTone remains as fallback if image is null.
 */
export const featuredFoods = [
  {
    id: 1,
    name: 'چلوکباب کوبیده',
    description: 'دو سیخ کوبیده با برنج ایرانی، گوجه کبابی و کره محلی',
    price: '۳۸۵٬۰۰۰',
    originalPrice: '۴۵۰٬۰۰۰',
    discountPercent: 15,
    image: foodKebab,
    imageTone: 'kebab',
  },
  {
    id: 2,
    name: 'جوجه‌کباب',
    description: 'جوجه زعفرانی تنوری با برنج و دورچین تازه',
    price: '۳۴۵٬۰۰۰',
    originalPrice: null,
    discountPercent: null,
    image: foodChicken,
    imageTone: 'chicken',
  },
  {
    id: 3,
    name: 'خورشت قورمه‌سبزی',
    description: 'سبزی سرخ‌شده، لوبیا قرمز و گوشت با عطر لیمو عمانی',
    price: '۲۹۵٬۰۰۰',
    originalPrice: '۳۴۰٬۰۰۰',
    discountPercent: 13,
    image: foodStew,
    imageTone: 'stew',
  },
  {
    id: 4,
    name: 'پیتزای مخصوص',
    description: 'خمیر تازه، پنیر کش‌دار و ترکیب سبزیجات فصل',
    price: '۳۱۵٬۰۰۰',
    originalPrice: null,
    discountPercent: null,
    image: foodPizza,
    imageTone: 'pizza',
  },
]

export const promoBanner = {
  eyebrow: 'پیشنهاد هفته',
  title: 'تخفیف ویژه آخر هفته',
  discountLabel: 'تا ۳۰٪',
  description: 'روی منتخبی از کباب‌ها و خورشت‌های محبوب پارسیان.',
  ctaLabel: 'مشاهده پیشنهادها',
  ctaTo: '/menu',
}

export const benefits = [
  {
    id: 1,
    title: 'کیفیت تضمینی',
    description: 'طعم اصیل با مواد تازه و پخت دقیق.',
    icon: 'quality',
  },
  {
    id: 2,
    title: 'پرداخت امن',
    description: 'مسیر پرداخت مطمئن و شفاف برای سفارش.',
    icon: 'pay',
  },
  {
    id: 3,
    title: 'ارسال سریع',
    description: 'تحویل منظم به سراسر شهر در کمترین زمان.',
    icon: 'delivery',
  },
  {
    id: 4,
    title: 'پشتیبانی سریع',
    description: 'همراهی پاسخ‌گو در طول مسیر سفارش شما.',
    icon: 'support',
  },
]
