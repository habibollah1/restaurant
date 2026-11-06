import BenefitsSection from '../components/home/BenefitsSection'
import CategorySection from '../components/home/CategorySection'
import FeaturedFoodsSection from '../components/home/FeaturedFoodsSection'
import HeroSection from '../components/home/HeroSection'
import PromoBanner from '../components/home/PromoBanner'

function HomePage() {
  return (
    <div className="overflow-x-clip bg-cream">
      <HeroSection />
      <CategorySection />
      <FeaturedFoodsSection />
      <PromoBanner />
      <BenefitsSection />
    </div>
  )
}

export default HomePage
