import BenefitsSection from '../components/home/BenefitsSection'
import CategorySection from '../components/home/CategorySection'
import FeaturedFoodsSection from '../components/home/FeaturedFoodsSection'
import HeroSection from '../components/home/HeroSection'

function HomePage() {
  return (
    <div className="bg-cream">
      <HeroSection />
      <CategorySection />
      <FeaturedFoodsSection />
      <BenefitsSection />
    </div>
  )
}

export default HomePage
