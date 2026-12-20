import allFoods from '../assets/illustrations/category-all.svg'
import kebab from '../assets/illustrations/category-kebab.svg'
import stew from '../assets/illustrations/category-stew.svg'
import pizza from '../assets/illustrations/category-pizza.svg'
import pasta from '../assets/illustrations/category-pasta.svg'
import burger from '../assets/illustrations/category-burger.svg'
import appetizer from '../assets/illustrations/category-appetizer.svg'
import drink from '../assets/illustrations/category-drink.svg'
import dessert from '../assets/illustrations/category-dessert.svg'
import { ALL_CATEGORY_ID, guessCategoryIcon } from '../utils/menuDisplay'

export const categoryIllustrations = {
  all: allFoods,
  kebab,
  stew,
  pizza,
  pasta,
  burger,
  starter: appetizer,
  drink,
  dessert,
}

/**
 * Homepage category chips, right-to-left in RTL.
 * Showcase items stay visual until a matching API category exists.
 */
export const categoryShowcase = [
  { id: 'showcase-kebab', key: 'kebab', name: 'کباب‌ها', image: kebab },
  { id: 'showcase-stew', key: 'stew', name: 'خورشت‌ها', image: stew },
  { id: 'showcase-pizza', key: 'pizza', name: 'پیتزا', image: pizza },
  { id: 'showcase-pasta', key: 'pasta', name: 'پاستا', image: pasta },
  { id: 'showcase-burger', key: 'burger', name: 'برگر', image: burger },
  { id: 'showcase-starter', key: 'starter', name: 'پیش‌غذا', image: appetizer },
  { id: 'showcase-drink', key: 'drink', name: 'نوشیدنی‌ها', image: drink },
  { id: 'showcase-dessert', key: 'dessert', name: 'دسرها', image: dessert },
]

export function illustrationForCategory(category) {
  const icon = category?.icon || guessCategoryIcon(category)
  return categoryIllustrations[icon] ?? categoryIllustrations.all
}

export function buildHomeCategoryChips(apiCategories = []) {
  const byIcon = new Map()
  for (const category of apiCategories) {
    if (category.id === ALL_CATEGORY_ID) continue
    const icon = category.icon || guessCategoryIcon(category)
    if (!byIcon.has(icon)) byIcon.set(icon, category)
  }

  const allCategory = apiCategories.find((category) => category.id === ALL_CATEGORY_ID) ?? {
    id: ALL_CATEGORY_ID,
    name: 'همه غذاها',
    icon: 'all',
  }

  const chips = [
    {
      ...allCategory,
      name: 'همه غذاها',
      icon: 'all',
      image: categoryIllustrations.all,
    },
  ]

  const usedIds = new Set([ALL_CATEGORY_ID])

  for (const item of categoryShowcase) {
    const match = byIcon.get(item.key)
    if (match) {
      usedIds.add(match.id)
      chips.push({
        ...match,
        name: item.name,
        icon: item.key,
        image: item.image,
      })
    } else {
      chips.push(item)
    }
  }

  for (const category of apiCategories) {
    if (usedIds.has(category.id) || category.id === ALL_CATEGORY_ID) continue
    chips.push({
      ...category,
      image: illustrationForCategory(category),
    })
  }

  return chips
}
