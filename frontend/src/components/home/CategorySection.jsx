import { useState } from 'react'
import { categories as initialCategories } from '../../data/homeSampleData'
import CategoryCard from './CategoryCard'

function CategorySection() {
  const [activeId, setActiveId] = useState(
    initialCategories.find((item) => item.active)?.id ?? initialCategories[0].id,
  )

  return (
    <section className="mx-auto max-w-6xl px-4 pb-4 md:px-6 md:pb-6">
      <div className="category-scroll -mx-4 flex gap-3 overflow-x-auto px-4 pb-2 md:mx-0 md:px-0">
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
