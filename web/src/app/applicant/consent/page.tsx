import { PageHeader } from "@/components/ui";
import { ConsentForm } from "@/components/consent/ConsentForm";

export default function ConsentPage() {
  return (
    <main className="min-h-screen bg-background px-4 py-10 text-brand">
      <div className="mx-auto max-w-3xl">
        <PageHeader
          title="Data Sharing Consent"
          subtitle="Review and manage your consent for sharing bank statements."
        />
        <ConsentForm />
      </div>
    </main>
  );
}