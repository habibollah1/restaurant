import pennePhoto from '../assets/photos/pasta-penne.jpg'
import fusilliPhoto from '../assets/photos/pasta-fusilli.jpg'
import kebabPhoto from '../assets/photos/hero-chelo-kabab.jpg'
import pepperoniPhoto from '../assets/photos/pizza-pepperoni.jpg'
import chickenPizzaPhoto from '../assets/photos/pizza-chicken-mushroom.jpg'
import veggiePizzaPhoto from '../assets/photos/pizza-veggie.jpg'
import mirzaPhoto from '../assets/photos/mirza-ghasemi.jpg'
import friesPhoto from '../assets/photos/french-fries.jpg'
import mastPhoto from '../assets/photos/mast-o-khiar.jpg'
import dooghPhoto from '../assets/photos/doogh.jpg'
import orangePhoto from '../assets/photos/orange-juice.jpg'
import lemonadePhoto from '../assets/photos/lemonade.jpg'
import colaPhoto from '../assets/photos/cola.jpg'
import ghormehPhoto from '../assets/photos/ghormeh-sabzi.jpg'
import gheymehPhoto from '../assets/photos/gheymeh.jpg'
import fesenjanPhoto from '../assets/photos/fesenjan.jpg'
import joojehPhoto from '../assets/photos/joojeh-kabab.jpg'
import bargPhoto from '../assets/photos/barg-kabab.jpg'
import bastaniPhoto from '../assets/photos/saffron-ice-cream.jpg'
import sholePhoto from '../assets/photos/sholezard.jpg'
import cakePhoto from '../assets/photos/chocolate-cake.jpg'
import allFoodsIcon from '../assets/illustrations/category-all.svg'
import kebabIcon from '../assets/illustrations/category-kebab.svg'
import stewIcon from '../assets/illustrations/category-stew.svg'
import pizzaIcon from '../assets/illustrations/category-pizza.svg'
import pastaIcon from '../assets/illustrations/category-pasta.svg'
import burgerIcon from '../assets/illustrations/category-burger.svg'
import appetizerIcon from '../assets/illustrations/category-appetizer.svg'
import drinkIcon from '../assets/illustrations/category-drink.svg'
import dessertIcon from '../assets/illustrations/category-dessert.svg'
import { discountPercentFromPrices, formatToman } from './formatMoney'

const CATEGORY_ILLUSTRATIONS = {
  all: allFoodsIcon,
  kebab: kebabIcon,
  stew: stewIcon,
  pizza: pizzaIcon,
  pasta: pastaIcon,
  burger: burgerIcon,
  starter: appetizerIcon,
  drink: drinkIcon,
  dessert: dessertIcon,
}

const CATEGORY_NAME_FA = [
  { match: /pasta|پاستا/i, name: 'پاستا' },
  { match: /kebab|کباب/i, name: 'کباب‌ها' },
  { match: /stew|خورشت|خورش/i, name: 'خورشت‌ها' },
  { match: /pizza|پیتزا/i, name: 'پیتزا' },
  { match: /burger|برگر/i, name: 'برگر' },
  { match: /starter|appetizer|پیش.?غذا/i, name: 'پیش‌غذا' },
  { match: /drink|beverage|نوشید/i, name: 'نوشیدنی‌ها' },
  { match: /dessert|دسر|شیرینی/i, name: 'دسرها' },
]

const FOOD_PHOTOS = [
  { match: /فسیلی|فوزیلی|fusilli/i, src: fusilliPhoto, position: 'center' },
  { match: /پنه|penne|\bpenn\b/i, src: pennePhoto, position: 'center 28%' },
  { match: /پپرونی|pepperoni/i, src: pepperoniPhoto, position: 'center' },
  { match: /مرغ و قارچ|chicken.+mushroom/i, src: chickenPizzaPhoto, position: 'center' },
  { match: /پیتزا سبزیجات|vegetable pizza/i, src: veggiePizzaPhoto, position: 'center 42%' },
  { match: /میرزا/, src: mirzaPhoto, position: 'center' },
  { match: /سیب.?زمینی|french fries/i, src: friesPhoto, position: 'center' },
  { match: /ماست و خیار|mast.?o.?kh/i, src: mastPhoto, position: 'center' },
  { match: /دوغ|doogh/i, src: dooghPhoto, position: 'center' },
  { match: /پرتقال|orange juice/i, src: orangePhoto, position: 'center' },
  { match: /لیموناد|lemonade/i, src: lemonadePhoto, position: '90% center' },
  { match: /کوکا|cola|نوشابه/i, src: colaPhoto, position: 'center' },
  { match: /قورمه|قرمه|ghormeh/i, src: ghormehPhoto, position: 'center' },
  { match: /قیمه|gheymeh/i, src: gheymehPhoto, position: 'center 32%' },
  { match: /فسنجان|fesenjan/i, src: fesenjanPhoto, position: 'center' },
  { match: /کوبیده|koobideh/i, src: kebabPhoto, position: 'center' },
  { match: /جوجه|joojeh|jujeh/i, src: joojehPhoto, position: 'center' },
  { match: /برگ|barg/i, src: bargPhoto, position: 'center' },
  { match: /بستنی|bastani/i, src: bastaniPhoto, position: 'center' },
  { match: /شله|shole/i, src: sholePhoto, position: 'center' },
  { match: /کیک|cake/i, src: cakePhoto, position: 'center' },
]

function localFoodPhoto(food) {
  const name = String(food?.name ?? '')
  const found = FOOD_PHOTOS.find((item) => item.match.test(name))
  return found ? { src: found.src, position: found.position } : null
}

const CATEGORY_ICON_RULES = [
  { icon: 'kebab', match: /کباب|kebab/i },
  { icon: 'stew', match: /خورشت|خورش|stew/i },
  { icon: 'pizza', match: /پیتزا|pizza/i },
  { icon: 'pasta', match: /پاستا|pasta/i },
  { icon: 'burger', match: /برگر|burger/i },
  { icon: 'starter', match: /پیش.?غذا|starter|appetizer/i },
  { icon: 'drink', match: /نوشید|drink|beverage/i },
  { icon: 'dessert', match: /دسر|dessert|شیرینی/i },
]

export function displayCategoryName(name) {
  const value = String(name ?? '').trim()
  const found = CATEGORY_NAME_FA.find((rule) => rule.match.test(value))
  return found?.name ?? value
}

export const ALL_CATEGORY_ID = 'all'

export function guessCategoryIcon(category) {
  const haystack = `${category?.name ?? ''} ${category?.slug ?? ''}`
  const found = CATEGORY_ICON_RULES.find((rule) => rule.match.test(haystack))
  return found?.icon ?? 'all'
}

export function mapCategory(category) {
  const mapped = {
    id: category.id,
    name: displayCategoryName(category.name),
    slug: category.slug,
    description: category.description ?? '',
    featured: Boolean(category.featured),
    foodsCount: category.foods_count ?? 0,
    icon: guessCategoryIcon(category),
  }
  return {
    ...mapped,
    image: CATEGORY_ILLUSTRATIONS[mapped.icon] ?? CATEGORY_ILLUSTRATIONS.all,
  }
}

export function buildCategoryOptions(apiCategories) {
  const mapped = (apiCategories ?? []).map(mapCategory)
  return [
    {
      id: ALL_CATEGORY_ID,
      name: 'همه غذاها',
      slug: 'all',
      description: '',
      featured: false,
      foodsCount: 0,
      icon: 'all',
      image: CATEGORY_ILLUSTRATIONS.all,
    },
    ...mapped,
  ]
}

/**
 * Map FoodListSerializer payload to FoodCard props.
 * The API has no image field, so each dish uses a local photo matched by name.
 */
export function mapFoodForCard(food) {
  const discountPercent = discountPercentFromPrices(food.price, food.final_price)
  const hasDiscount = discountPercent != null && discountPercent > 0
  const photo = localFoodPhoto(food)

  return {
    id: food.id,
    name: food.name ?? 'بدون نام',
    description: food.description ?? '',
    categoryName: displayCategoryName(food.category_name ?? ''),
    price: formatToman(food.final_price ?? food.price),
    originalPrice: hasDiscount ? formatToman(food.price) : null,
    discountPercent: hasDiscount ? discountPercent : null,
    image: photo?.src ?? null,
    imagePosition: photo?.position ?? 'center',
    imageTone: 'default',
  }
}

/**
 * Map FoodDetailSerializer payload for the detail page.
 * Related items reuse FoodListSerializer → mapFoodForCard.
 */
export function mapFoodDetail(food) {
  const discountPercent = discountPercentFromPrices(food.price, food.final_price)
  const hasDiscount = discountPercent != null && discountPercent > 0
  const photo = localFoodPhoto(food)

  return {
    id: food.id,
    name: food.name ?? 'بدون نام',
    description: food.description ?? '',
    categoryName: displayCategoryName(food.category?.name ?? ''),
    price: formatToman(food.final_price ?? food.price),
    originalPrice: hasDiscount ? formatToman(food.price) : null,
    discountPercent: hasDiscount ? discountPercent : null,
    image: photo?.src ?? null,
    imagePosition: photo?.position ?? 'center',
    imageTone: 'default',
    relatedFoods: Array.isArray(food.related_foods)
      ? food.related_foods.map(mapFoodForCard)
      : [],
  }
}

export function unwrapListPayload(payload) {
  if (Array.isArray(payload)) return payload
  if (payload && Array.isArray(payload.results)) return payload.results
  return []
}

/**
 * Visual props for a CartItemSerializer food snippet (id, name, final_price only).
 */
export function mapCartItemVisual(item) {
  const food = item?.food ?? {}
  const photo = localFoodPhoto(food)
  return {
    id: item.id,
    foodId: food.id,
    name: food.name ?? 'بدون نام',
    unitPriceLabel: formatToman(food.final_price),
    itemTotalLabel: formatToman(item.item_total),
    quantity: item.quantity ?? 0,
    image: photo?.src ?? null,
    imageTone: 'default',
  }
}
