import { useState } from 'react'
import { categories as initialCategories } from '../../data/homeSampleData'
import CategoryCard from './CategoryCard'

function CategorySection() {
  const [activeId, setActiveId] = useState(
    initialCategories.find((item) => item.active)?.id ?? initialCategories[0].id,
  )

  return (
    <section className="mx-auto max-w-6xl px-4 pb-2 md:px-6 md:pb-4">
      <div className="mb-4 flex items-end justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-accent">دسته‌بندی</p>
          <h2 className="mt-1 text-xl font-extrabold text-ink md:text-2xl">
            انتخاب بر اساس سلیقه
          </h2>
        </div>
      </div>

      <div className="category-scroll -mx-4 flex gap-3 overflow-x-auto overscroll-x-contain px-4 pb-2 md:mx-0 md:px-0">
        {initialCategories.map((category) => (
          <CategoryCard
            key={category.id}
            category={category}
            active={category.id === activeId}
            onSelect={setActiveId}
          />
        ))}
      </div>
    </section>
  )
}

export default CategorySection
