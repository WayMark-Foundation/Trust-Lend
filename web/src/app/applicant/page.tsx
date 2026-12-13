import { StepTracker } from "@/components/applicant/StepTracker";
import { Card, PageHeader } from "@/components/ui";
import { applicantName, applicantSteps } from "@/mocks/applicant";

export default function ApplicantPage() {
  return (
    <>
      <PageHeader title={`Hello, ${applicantName}`} subtitle="Here is where your application stands." />
      <Card>
        <h2 className="mb-4 text-base font-semibold">Application progress</h2>
        <StepTracker steps={applicantSteps} />
      </Card>
    </>
  );
}