"use client";

import { useState, type FormEvent } from "react";
import { Button, Card, Input } from "@/components/ui";
import { maskIdNumber } from "@/lib/mask";

const ID_TYPES = [
  "PAN",
  "Passport",
  "Voter ID",
  "Driving Licence",
] as const;

export function IdUploadForm() {
  const [fullName, setFullName] = useState("");
  const [dateOfBirth, setDateOfBirth] = useState("");
  const [idType, setIdType] = useState<(typeof ID_TYPES)[number]>("PAN");
  const [idNumber, setIdNumber] = useState("");
  const [maskedId, setMaskedId] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess(false);

    if (!fullName.trim() || !dateOfBirth || !idNumber.trim() || !file) {
      setError("Please complete all fields and select your ID document.");
      return;
    }

    setSubmitting(true);
    await new Promise((resolve) => setTimeout(resolve, 500));
    setSubmitting(false);
    setSuccess(true);
  }

  return (
    <Card className="mx-auto max-w-2xl">
      <form onSubmit={handleSubmit} className="space-y-5">
        <Input
          label="Full name"
          placeholder="Enter your full name"
          value={fullName}
          onChange={(event) => setFullName(event.target.value)}
          required
        />

        <Input
          label="Date of birth"
          type="date"
          value={dateOfBirth}
          onChange={(event) => setDateOfBirth(event.target.value)}
          max={new Date().toISOString().split("T")[0]}
          required
        />

        <div className="flex flex-col gap-1">
          <label htmlFor="id-type" className="text-sm font-medium">
            ID type
          </label>
          <select
            id="id-type"
            value={idType}
            onChange={(event) =>
              setIdType(event.target.value as (typeof ID_TYPES)[number])
            }
            className="rounded-md border border-brand/30 bg-white px-3 py-2 text-sm"
          >
            {ID_TYPES.map((type) => (
              <option key={type} value={type}>
                {type}
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-col gap-1">
          <Input
            label="ID number"
            placeholder="Enter your ID number"
            value={maskedId ? maskIdNumber(idNumber) : idNumber}
            onChange={(event) => {
              setIdNumber(event.target.value);
              setMaskedId(false);
            }}
            onBlur={() => setMaskedId(true)}
            onFocus={() => setMaskedId(false)}
            required
          />
          <p className="text-xs text-slate-500">
            Your ID number will be masked when you leave this field.
          </p>
        </div>

        <div className="flex flex-col gap-2">
          <label htmlFor="id-file" className="text-sm font-medium">
            Upload ID document
          </label>
          <input
            id="id-file"
            type="file"
            accept="image/*,application/pdf"
            onChange={(event) => {
              setFile(event.target.files?.[0] ?? null);
              setError("");
            }}
            className="block w-full rounded-md border border-brand/30 bg-white px-3 py-2 text-sm"
            required
          />
          <p className="text-xs text-slate-500">
            Accepted formats: images and PDF.
          </p>
          {file && (
            <p className="text-sm text-brand">
              Selected file: {file.name}
            </p>
          )}
        </div>

        <p className="rounded-md bg-slate-100 p-3 text-sm text-slate-700">
          We never store your full ID number.
        </p>

        {error && (
          <p role="alert" className="text-sm text-red-700">
            {error}
          </p>
        )}

        {success && (
          <p role="status" className="text-sm font-medium text-green-700">
            Your ID details have been submitted successfully!
          </p>
        )}

        <Button type="submit" disabled={submitting} className="w-full">
          {submitting ? "Submitting..." : "Submit ID"}
        </Button>
      </form>
    </Card>
  );
}
