import { PageHeader } from "@/components/ui";
import { IdUploadForm } from "@/components/kyc/IdUploadForm";

export default function UploadIdPage() {
  return (
    <main className="min-h-screen bg-background px-4 py-10 text-brand">
      <div className="mx-auto max-w-3xl">
        <PageHeader
          title="Upload your ID"
          subtitle="Provide your identity details to continue your loan application."
        />
        <IdUploadForm />
      </div>
    </main>
  );
}
