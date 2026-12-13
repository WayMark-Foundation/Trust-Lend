import Link from "next/link";

export function Hero() {
  return (
    <section className="rounded-lg bg-accent px-6 py-12 sm:px-12 sm:py-16">
      <h1 className="max-w-2xl text-3xl font-semibold leading-tight text-brand sm:text-5xl">
        Fair loans for people with no credit history
      </h1>
      <p className="mt-4 max-w-xl text-base sm:text-lg">
        Apply for a loan, share only the data you choose to share, and see the reasons behind every decision.
      </p>
      <Link
        href="/register"
        className="mt-8 inline-block rounded-md bg-brand px-5 py-2.5 text-sm font-medium text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
      >
        Apply now
      </Link>
    </section>
  );
}