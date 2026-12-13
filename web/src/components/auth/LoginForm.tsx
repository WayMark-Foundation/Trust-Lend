"use client";

import { useState, type FormEvent } from "react";
import { Button, Input } from "@/components/ui";

export interface LoginValues {
  email: string;
  password: string;
}

type Errors = Partial<Record<keyof LoginValues, string>>;

function validate(values: LoginValues): Errors {
  const errors: Errors = {};
  if (!values.email.includes("@")) errors.email = "Email must contain @";
  if (values.password.length < 8) errors.password = "Password must be at least 8 characters";
  return errors;
}

export function LoginForm({ onSubmit }: { onSubmit: (values: LoginValues) => Promise<void> }) {
  const [values, setValues] = useState<LoginValues>({ email: "", password: "" });
  const [submitted, setSubmitted] = useState(false);
  const [loading, setLoading] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  const errors: Errors = submitted ? validate(values) : {};

  function change(field: keyof LoginValues, value: string) {
    setValues((current) => ({ ...current, [field]: value }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitted(true);
    setFailure(null);
    setDone(false);
    if (Object.keys(validate(values)).length > 0) return;
    setLoading(true);
    try {
      await onSubmit(values);
      setDone(true);
    } catch (error) {
      setFailure(error instanceof Error ? error.message : "Something went wrong. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-4">
      <Input
        label="Email"
        name="email"
        type="email"
        autoComplete="email"
        value={values.email}
        onChange={(event) => change("email", event.target.value)}
        error={errors.email}
      />
      <Input
        label="Password"
        name="password"
        type="password"
        autoComplete="current-password"
        value={values.password}
        onChange={(event) => change("password", event.target.value)}
        error={errors.password}
      />
      {failure && (
        <p role="alert" className="rounded-md bg-danger/10 px-3 py-2 text-sm text-danger">
          {failure}
        </p>
      )}
      {done && (
        <p role="status" className="rounded-md bg-accent px-3 py-2 text-sm text-brand">
          Submitted. This is a demo, so no account is checked yet.
        </p>
      )}
      <Button type="submit" disabled={loading} aria-busy={loading} className="w-full">
        {loading ? "Logging in..." : "Log in"}
      </Button>
    </form>
  );
}