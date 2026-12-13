import { Hero } from "@/components/landing/Hero";
import { HowItWorks } from "@/components/landing/HowItWorks";

export default function HomePage() {
  return (
    <div className="flex flex-col gap-12">
      <Hero />
      <HowItWorks />
      <p className="text-sm text-text/70">Prototype using synthetic data only.</p>
    </div>
  );
}