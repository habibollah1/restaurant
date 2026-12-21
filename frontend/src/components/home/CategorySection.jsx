import { buildHomeCategoryChips } from '../../data/categoryShowcase'
import CategoryCard from './CategoryCard'
import SectionState from './SectionState'

function CategorySection({
  categories = [],
  activeId,
  onSelect,
  status = 'ready',
  errorMessage,
  onRetry,
  overlap = false,
  showShowcase = false,
  hideHeading = false,
}) {
  const chips = showShowcase ? buildHomeCategoryChips(categories) : categories

  return (
    <section
      className={[
        'mx-auto max-w-6xl px-4 md:px-6',
        overlap ? 'relative z-10 -mt-7 pb-2 md:-mt-9' : 'pb-2 md:pb-4',
      ].join(' ')}
    >
      {overlap || hideHeading ? null : (
        <div className="mb-4 flex items-end justify-between gap-3">
          <div>
            <p className="text-sm font-medium text-primary">دسته‌بندی</p>
            <h2 className="mt-1 text-xl font-extrabold text-ink md:text-2xl">
              انتخاب بر اساس سلیقه
            </h2>
          </div>
        </div>
      )}

      <SectionState
        status={status}
        errorMessage={errorMessage}
        emptyMessage="هنوز دسته‌بندی‌ای ثبت نشده است."
        onRetry={onRetry}
      >
        <div className="category-scroll flex w-full justify-start gap-2.5 overflow-x-auto overscroll-x-contain px-1 pb-2">
          {chips.map((category) => (
            <CategoryCard
              key={category.id}
              category={category}
              active={category.id === activeId}
              onSelect={onSelect}
              interactive={category.id !== undefined && !String(category.id).startsWith('showcase-')}
            />
          ))}
        </div>
      </SectionState>
    </section>
  )
}

export default CategorySection
