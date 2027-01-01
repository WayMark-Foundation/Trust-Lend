export interface AuditEntry {
  seq: number;
  /** ISO 8601 UTC */
  time: string;
  service: string;
  action: string;
  actor: string;
  /** Full 64-character hex hash. The table shows the first 8. */
  hash: string;
}

/** The entry the "Simulate tampering" switch pretends was edited. */
export const tamperedSeq = 4;

// Makes a fixed, hash-looking value from a number, so the mock needs no real hashing.
function fakeHash(seed: number): string {
  let x = seed;
  let out = "";
  for (let i = 0; i < 8; i++) {
    x = Math.imul(x ^ (x >>> 15), 0x85ebca6b) >>> 0;
    x = Math.imul(x ^ (x >>> 13), 0xc2b2ae35) >>> 0;
    x = (x ^ (x >>> 16)) >>> 0;
    out += x.toString(16).padStart(8, "0");
    x = (x + 0x9e3779b9) >>> 0;
  }
  return out;
}

const rows: Omit<AuditEntry, "hash">[] = [
  { seq: 1, time: "2026-12-14T09:02:11Z", service: "identity", action: "user.registered", actor: "applicant 3f2b8c1e" },
  { seq: 2, time: "2026-12-14T09:03:40Z", service: "identity", action: "user.logged_in", actor: "applicant 3f2b8c1e" },
  { seq: 3, time: "2026-12-14T09:07:25Z", service: "kyc", action: "id.submitted", actor: "applicant 3f2b8c1e" },
  { seq: 4, time: "2026-12-14T09:07:58Z", service: "kyc", action: "screening.cleared", actor: "system" },
  { seq: 5, time: "2026-12-14T09:12:03Z", service: "consent", action: "consent.granted", actor: "applicant 3f2b8c1e" },
  { seq: 6, time: "2026-12-14T09:12:41Z", service: "consent", action: "statement.fetched", actor: "system" },
  { seq: 7, time: "2026-12-14T09:13:20Z", service: "lending", action: "score.computed", actor: "system" },
  { seq: 8, time: "2026-12-14T09:13:52Z", service: "review-audit", action: "review.case_opened", actor: "system" },
  { seq: 9, time: "2026-12-14T10:05:32Z", service: "review-audit", action: "review.approved", actor: "officer 7c4e91d0" },
  { seq: 10, time: "2026-12-14T10:06:10Z", service: "lending", action: "loan.approved", actor: "officer 7c4e91d0" },
];

export const auditEntries: AuditEntry[] = rows.map((row) => ({ ...row, hash: fakeHash(row.seq) }));