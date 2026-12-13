"use client";

import Link from "next/link";
import { LoginForm } from "@/components/auth/LoginForm";
import { Card, PageHeader } from "@/components/ui";

async function fakeSubmit(): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, 500));
}

export default function LoginPage() {
  return (
    <div className="mx-auto max-w-md">
      <PageHeader title="Log in" subtitle="Welcome back. Enter your details to continue." />
      <Card>
        <LoginForm onSubmit={fakeSubmit} />
      </Card>
      <p className="mt-4 text-sm">
        New to TrustLend?{" "}
        <Link href="/register" className="font-medium text-brand underline">
          Register
        </Link>
      </p>
    </div>
  );
}