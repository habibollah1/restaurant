import foodChicken from '../assets/illustrations/food-chicken.svg'
import foodKebab from '../assets/illustrations/food-kebab.svg'
import foodPizza from '../assets/illustrations/food-pizza.svg'
import foodStew from '../assets/illustrations/food-stew.svg'
import { discountPercentFromPrices, formatToman } from './formatMoney'

const ILLUSTRATIONS = [
  { tone: 'kebab', src: foodKebab },
  { tone: 'chicken', src: foodChicken },
  { tone: 'stew', src: foodStew },
  { tone: 'pizza', src: foodPizza },
]

const CATEGORY_ICON_RULES = [
  { icon: 'kebab', match: /کباب|kebab/i },
  { icon: 'stew', match: /خورشت|خورش|stew/i },
  { icon: 'pizza', match: /پیتزا|pizza/i },
  { icon: 'burger', match: /برگر|burger/i },
  { icon: 'starter', match: /پیش.?غذا|starter|appetizer/i },
  { icon: 'drink', match: /نوشید|drink|beverage/i },
  { icon: 'dessert', match: /دسر|dessert|شیرینی/i },
]

export const ALL_CATEGORY_ID = 'all'

export function guessCategoryIcon(category) {
  const haystack = `${category?.name ?? ''} ${category?.slug ?? ''}`
  const found = CATEGORY_ICON_RULES.find((rule) => rule.match.test(haystack))
  return found?.icon ?? 'all'
}

export function mapCategory(category) {
  return {
    id: category.id,
    name: category.name,
    slug: category.slug,
    description: category.description ?? '',
    featured: Boolean(category.featured),
    foodsCount: category.foods_count ?? 0,
    icon: guessCategoryIcon(category),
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
    },
    ...mapped,
  ]
}

function pickIllustration(food) {
  const seed = String(food?.id ?? food?.name ?? '0')
  let hash = 0
  for (let i = 0; i < seed.length; i += 1) {
    hash = (hash + seed.charCodeAt(i) * (i + 1)) % ILLUSTRATIONS.length
  }
  return ILLUSTRATIONS[hash]
}

/**
 * Map FoodListSerializer payload to FoodCard props.
 * No image field exists on the Food model — use local illustrations only.
 */
export function mapFoodForCard(food) {
  const illustration = pickIllustration(food)
  const discountPercent = discountPercentFromPrices(food.price, food.final_price)
  const hasDiscount = discountPercent != null && discountPercent > 0

  return {
    id: food.id,
    name: food.name ?? 'بدون نام',
    description: food.description ?? '',
    categoryName: food.category_name ?? '',
    price: formatToman(food.final_price ?? food.price),
    originalPrice: hasDiscount ? formatToman(food.price) : null,
    discountPercent: hasDiscount ? discountPercent : null,
    image: illustration.src,
    imageTone: illustration.tone,
  }
}

/**
 * Map FoodDetailSerializer payload for the detail page.
 * Related items reuse FoodListSerializer → mapFoodForCard.
 */
export function mapFoodDetail(food) {
  const illustration = pickIllustration(food)
  const discountPercent = discountPercentFromPrices(food.price, food.final_price)
  const hasDiscount = discountPercent != null && discountPercent > 0

  return {
    id: food.id,
    name: food.name ?? 'بدون نام',
    description: food.description ?? '',
    categoryName: food.category?.name ?? '',
    price: formatToman(food.final_price ?? food.price),
    originalPrice: hasDiscount ? formatToman(food.price) : null,
    discountPercent: hasDiscount ? discountPercent : null,
    image: illustration.src,
    imageTone: illustration.tone,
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
  const illustration = pickIllustration(food)
  return {
    id: item.id,
    foodId: food.id,
    name: food.name ?? 'بدون نام',
    unitPriceLabel: formatToman(food.final_price),
    itemTotalLabel: formatToman(item.item_total),
    quantity: item.quantity ?? 0,
    image: illustration.src,
    imageTone: illustration.tone,
  }
}
