"use client";

import Link from "next/link";
import { RegisterForm } from "@/components/auth/RegisterForm";
import { Card, PageHeader } from "@/components/ui";

async function fakeSubmit(): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, 500));
}

export default function RegisterPage() {
  return (
    <div className="mx-auto max-w-md">
      <PageHeader title="Register" subtitle="Create an account to start your application." />
      <Card>
        <RegisterForm onSubmit={fakeSubmit} />
      </Card>
      <p className="mt-4 text-sm">
        Already have an account?{" "}
        <Link href="/login" className="font-medium text-brand underline">
          Log in
        </Link>
      </p>
    </div>
  );
}