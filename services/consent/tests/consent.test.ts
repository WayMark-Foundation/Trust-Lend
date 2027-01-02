import { generateKeyPairSync, randomUUID } from "node:crypto";
import { AppError, signServiceToken, signToken } from "@trustlend/common";
import request from "supertest";
import { describe, expect, it, vi } from "vitest";
import { createApp } from "../src/app";
import type { Consent, ConsentRepo } from "../src/types";

const keys = generateKeyPairSync("rsa", {
  modulusLength: 2048,
  publicKeyEncoding: { type: "spki", format: "pem" },
  privateKeyEncoding: { type: "pkcs8", format: "pem" },
});
const USER_A = "11111111-1111-4111-8111-111111111111";
const USER_B = "22222222-2222-4222-8222-222222222222";

function memoryRepo(): ConsentRepo & { rows: Consent[] } {
  const rows: Consent[] = [];
  return {
    rows,
    async create(c) {
      rows.push(c);
    },
    async findById(id) {
      return rows.find((r) => r.id === id) ?? null;
    },
    async listByUser(userId) {
      return rows.filter((r) => r.userId === userId);
    },
    async markRevoked(id, at) {
      const r = rows.find((x) => x.id === id);
      if (r) r.revokedAt = at;
    },
  };
}

function setup(start = "2026-12-28T10:00:00.000Z") {
  let clock = new Date(start);
  const repo = memoryRepo();
  const sim = {
    createConsent: vi.fn(async () => ({ consentHandle: "handle-1" })),
    approve: vi.fn(async () => undefined),
    revoke: vi.fn(async () => undefined),
    getData: vi.fn(async () => ({ transactions: [{ date: "2026-12-01", amountPaise: 100 }] })),
  };
  const emitAudit = vi.fn(async () => true);
  const app = createApp({ repo, sim, publicKeyPem: keys.publicKey, now: () => clock, emitAudit });
  const advanceDays = (d: number) => {
    clock = new Date(clock.getTime() + d * 86_400_000);
  };
  return { app, repo, sim, emitAudit, advanceDays };
}
type Ctx = ReturnType<typeof setup>;

const user = (role: "applicant" | "officer", id = USER_A) => signToken(keys.privateKey, { id, role });
const service = (name: string) => signServiceToken(keys.privateKey, name);
const bearer = (t: string) => ({ Authorization: `Bearer ${t}` });
const loan = { purpose: "loan_scoring", accountId: "acc-riya", durationDays: 30 };

async function create(ctx: Ctx, body: object = loan, id = USER_A) {
  return request(ctx.app).post("/consents").set(bearer(await user("applicant", id))).send(body);
}

describe("consent service", () => {
  it("health returns ok", async () => {
    const res = await request(setup().app).get("/health");
    expect(res.body).toEqual({ status: "ok", service: "consent" });
  });

  it("creates a loan_scoring consent, has sim approve it, and audits it", async () => {
    const ctx = setup();
    const res = await create(ctx);
    expect(res.status).toBe(201);
    expect(res.body.status).toBe("ACTIVE");
    expect(res.body.expiresAt).toBe("2027-01-27T10:00:00.000Z");
    expect(ctx.sim.createConsent).toHaveBeenCalledWith(
      expect.objectContaining({ accountId: "acc-riya", fromDate: "2026-06-01", toDate: "2026-11-30" }),
      expect.any(String),
      USER_A,
    );
    expect(ctx.sim.approve).toHaveBeenCalledWith("handle-1", expect.any(String), USER_A);
    expect(ctx.emitAudit).toHaveBeenCalledWith(expect.objectContaining({ action: "consent.created", actorId: USER_A }));
  });

  it.each([
    ["2027-01-15T10:00:00.000Z", "2026-07-01", "2026-12-31"],
    ["2027-01-01T00:00:00.000Z", "2026-07-01", "2026-12-31"],
    ["2026-12-31T23:59:59.000Z", "2026-06-01", "2026-11-30"],
    ["2026-03-10T10:00:00.000Z", "2025-09-01", "2026-02-28"],
  ])("uses the last 6 complete calendar months when now is %s", async (now, fromDate, toDate) => {
    const ctx = setup(now);
    const res = await create(ctx);
    expect(res.status).toBe(201);
    expect(ctx.sim.createConsent).toHaveBeenCalledWith(
      expect.objectContaining({ fromDate, toDate }),
      expect.any(String),
      USER_A,
    );
  });

  it("rejects a duration other than 7, 30 or 90", async () => {
    const res = await create(setup(), { ...loan, durationDays: 5 });
    expect(res.status).toBe(400);
    expect(res.body.error.code).toBe("VALIDATION_ERROR");
  });

  it("requires an account for loan_scoring", async () => {
    const res = await create(setup(), { purpose: "loan_scoring", durationDays: 7 });
    expect(res.status).toBe(400);
  });

  it("creates a listing consent without calling sim", async () => {
    const ctx = setup();
    const res = await create(ctx, { purpose: "listing_to_lenders", durationDays: 90 });
    expect(res.status).toBe(201);
    expect(ctx.sim.createConsent).not.toHaveBeenCalled();
  });

  it("only applicants can create consents", async () => {
    const ctx = setup();
    expect((await request(ctx.app).post("/consents").send(loan)).status).toBe(401);
    const asOfficer = await request(ctx.app).post("/consents").set(bearer(await user("officer"))).send(loan);
    expect(asOfficer.status).toBe(403);
    const asService = await request(ctx.app).post("/consents").set(bearer(await service("lending"))).send(loan);
    expect(asService.status).toBe(403);
  });

  it("saves nothing when sim refuses", async () => {
    const ctx = setup();
    ctx.sim.createConsent.mockRejectedValueOnce(new AppError(404, "ACCOUNT_NOT_FOUND", "Unknown account"));
    const res = await create(ctx);
    expect(res.status).toBe(404);
    expect(res.body.error.code).toBe("ACCOUNT_NOT_FOUND");
    expect(ctx.repo.rows).toHaveLength(0);
  });

  it("lists only the caller's consents", async () => {
    const ctx = setup();
    await create(ctx, loan, USER_A);
    await create(ctx, loan, USER_B);
    const res = await request(ctx.app).get("/consents").set(bearer(await user("applicant", USER_A)));
    expect(res.body.consents).toHaveLength(1);
  });

  it("hides another applicant's consent but lets an officer read it", async () => {
    const ctx = setup();
    const id = (await create(ctx)).body.id as string;
    const other = await request(ctx.app).get(`/consents/${id}`).set(bearer(await user("applicant", USER_B)));
    expect(other.status).toBe(404);
    const officer = await request(ctx.app).get(`/consents/${id}`).set(bearer(await user("officer", USER_B)));
    expect(officer.status).toBe(200);
  });

  it("revokes once, tells sim, and treats a second revoke as done", async () => {
    const ctx = setup();
    const id = (await create(ctx)).body.id as string;
    const token = await user("applicant");
    const first = await request(ctx.app).post(`/consents/${id}/revoke`).set(bearer(token));
    expect(first.body.status).toBe("REVOKED");
    const second = await request(ctx.app).post(`/consents/${id}/revoke`).set(bearer(token));
    expect(second.status).toBe(200);
    expect(ctx.sim.revoke).toHaveBeenCalledTimes(1);
    expect(ctx.emitAudit).toHaveBeenCalledWith(expect.objectContaining({ action: "consent.revoked" }));
  });

  it("does not let another applicant revoke it", async () => {
    const ctx = setup();
    const id = (await create(ctx)).body.id as string;
    const res = await request(ctx.app).post(`/consents/${id}/revoke`).set(bearer(await user("applicant", USER_B)));
    expect(res.status).toBe(404);
  });

  it("shows EXPIRED once the duration has passed", async () => {
    const ctx = setup();
    const id = (await create(ctx)).body.id as string;
    ctx.advanceDays(31);
    const res = await request(ctx.app).get(`/consents/${id}`).set(bearer(await user("applicant")));
    expect(res.body.status).toBe("EXPIRED");
  });

  it("lets lending and marketplace check a consent, and nobody else", async () => {
    const ctx = setup();
    const id = (await create(ctx)).body.id as string;
    for (const name of ["lending", "marketplace"]) {
      const res = await request(ctx.app).get(`/internal/consents/${id}`).set(bearer(await service(name)));
      expect(res.status).toBe(200);
      expect(res.body.userId).toBe(USER_A);
    }
    expect((await request(ctx.app).get(`/internal/consents/${id}`).set(bearer(await service("consent")))).status).toBe(403);
    expect((await request(ctx.app).get(`/internal/consents/${id}`).set(bearer(await user("applicant")))).status).toBe(403);
  });

  it("releases the statement to lending only, and audits it", async () => {
    const ctx = setup();
    const id = (await create(ctx)).body.id as string;
    const ok = await request(ctx.app).get(`/internal/consents/${id}/statement`).set(bearer(await service("lending")));
    expect(ok.status).toBe(200);
    expect(ok.body.transactions).toHaveLength(1);
    expect(ctx.emitAudit).toHaveBeenCalledWith(expect.objectContaining({ action: "consent.statement_released" }));
    const denied = await request(ctx.app).get(`/internal/consents/${id}/statement`).set(bearer(await service("marketplace")));
    expect(denied.status).toBe(403);
  });

  it("refuses the statement after revoke or expiry", async () => {
    const ctx = setup();
    const revoked = (await create(ctx)).body.id as string;
    await request(ctx.app).post(`/consents/${revoked}/revoke`).set(bearer(await user("applicant")));
    const r1 = await request(ctx.app).get(`/internal/consents/${revoked}/statement`).set(bearer(await service("lending")));
    expect(r1.status).toBe(403);
    expect(r1.body.error.code).toBe("CONSENT_NOT_ACTIVE");

    const expiring = (await create(ctx)).body.id as string;
    ctx.advanceDays(31);
    const r2 = await request(ctx.app).get(`/internal/consents/${expiring}/statement`).set(bearer(await service("lending")));
    expect(r2.status).toBe(403);
  });

  it("refuses the statement for a listing consent", async () => {
    const ctx = setup();
    const id = (await create(ctx, { purpose: "listing_to_lenders", durationDays: 30 })).body.id as string;
    const res = await request(ctx.app).get(`/internal/consents/${id}/statement`).set(bearer(await service("lending")));
    expect(res.status).toBe(409);
  });

  it("returns 404 for unknown or malformed ids", async () => {
    const ctx = setup();
    const token = await service("lending");
    expect((await request(ctx.app).get(`/internal/consents/${randomUUID()}`).set(bearer(token))).status).toBe(404);
    expect((await request(ctx.app).get("/internal/consents/not-a-uuid").set(bearer(token))).status).toBe(404);
  });
});