import { randomUUID } from "node:crypto";
import {
  AppError,
  correlationMiddleware,
  emitAuditEvent,
  errorHandler,
  notFoundHandler,
  requireAuth,
  requireService,
  type AuthUser,
} from "@trustlend/common";
import express from "express";
import { z } from "zod";
import { statusOf, type Consent, type ConsentRepo, type SimGateway } from "./types";

export interface AppDeps {
  repo: ConsentRepo;
  sim: SimGateway;
  publicKeyPem: string;
  now?: () => Date;
  emitAudit?: typeof emitAuditEvent;
}

const DAY = 86_400_000;
const ymd = (d: Date) => d.toISOString().slice(0, 10);

/** The last 6 complete calendar months, in UTC: first day 6 months back to the last day of last month. */
export function scoringWindow(now: Date): { fromDate: string; toDate: string } {
  const year = now.getUTCFullYear();
  const month = now.getUTCMonth();
  return {
    fromDate: ymd(new Date(Date.UTC(year, month - 6, 1))),
    toDate: ymd(new Date(Date.UTC(year, month, 0))),
  };
}

const createSchema = z
  .strictObject({
    purpose: z.enum(["loan_scoring", "listing_to_lenders"]),
    accountId: z.string().trim().min(1).max(50).optional(),
    durationDays: z.union([z.literal(7), z.literal(30), z.literal(90)]),
  })
  .refine((v) => v.purpose !== "loan_scoring" || !!v.accountId, {
    message: "accountId is required for loan_scoring",
    path: ["accountId"],
  });

const publicView = (c: Consent, now: Date) => ({
  id: c.id,
  purpose: c.purpose,
  status: statusOf(c, now),
  durationDays: c.durationDays,
  createdAt: c.createdAt,
  expiresAt: c.expiresAt,
  revokedAt: c.revokedAt,
});

const internalView = (c: Consent, now: Date) => ({ ...publicView(c, now), userId: c.userId, accountId: c.accountId });

export function createApp(deps: AppDeps) {
  const clock = deps.now ?? (() => new Date());
  const emit = deps.emitAudit ?? emitAuditEvent;
  const isUuid = (v: string) => z.uuid().safeParse(v).success;

  async function findFor(id: string, user: AuthUser): Promise<Consent> {
    const c = isUuid(id) ? await deps.repo.findById(id) : null;
    // Another applicant's consent looks the same as one that does not exist.
    if (!c || (user.role === "applicant" && c.userId !== user.id)) throw new AppError(404, "NOT_FOUND", "Consent not found");
    return c;
  }

  async function findAny(id: string): Promise<Consent> {
    const c = isUuid(id) ? await deps.repo.findById(id) : null;
    if (!c) throw new AppError(404, "NOT_FOUND", "Consent not found");
    return c;
  }

  const app = express();
  app.use(correlationMiddleware);
  app.use(express.json({ limit: "100kb" }));

  app.get("/health", (_req, res) => {
    res.json({ status: "ok", service: "consent" });
  });

  app.post("/consents", requireAuth(deps.publicKeyPem, ["applicant"]), async (req, res) => {
    const user = res.locals.user as AuthUser;
    const correlationId = String(res.locals.correlationId);
    const body = createSchema.parse(req.body);
    const now = clock();
    const expiresAt = new Date(now.getTime() + body.durationDays * DAY);

    let aaHandle: string | null = null;
    let fromDate: string | null = null;
    let toDate: string | null = null;
    if (body.purpose === "loan_scoring") {
          ({ fromDate, toDate } = scoringWindow(now));
      const created = await deps.sim.createConsent(
        { accountId: body.accountId as string, purpose: body.purpose, fromDate, toDate, expiresAt: expiresAt.toISOString() },
        correlationId,
        user.id,
      );
      await deps.sim.approve(created.consentHandle, correlationId, user.id);
      aaHandle = created.consentHandle;
    }

    const consent: Consent = {
      id: randomUUID(),
      userId: user.id,
      purpose: body.purpose,
      accountId: body.purpose === "loan_scoring" ? (body.accountId ?? null) : null,
      aaHandle,
      durationDays: body.durationDays,
      fromDate,
      toDate,
      createdAt: now.toISOString(),
      expiresAt: expiresAt.toISOString(),
      revokedAt: null,
    };
    try {
      await deps.repo.create(consent);
    } catch (e) {
      if (aaHandle) await deps.sim.revoke(aaHandle, correlationId, user.id).catch(() => undefined);
      throw e;
    }
    void emit({
      service: "consent",
      action: "consent.created",
      actorId: user.id,
      correlationId,
      payload: { consentId: consent.id, purpose: consent.purpose, durationDays: consent.durationDays },
    });
    res.status(201).json(publicView(consent, now));
  });

  app.get("/consents", requireAuth(deps.publicKeyPem, ["applicant"]), async (_req, res) => {
    const user = res.locals.user as AuthUser;
    const now = clock();
    const all = await deps.repo.listByUser(user.id);
    res.json({ consents: all.map((c) => publicView(c, now)) });
  });

  app.get("/consents/:id", requireAuth(deps.publicKeyPem, ["applicant", "officer", "admin"]), async (req, res) => {
    const c = await findFor(req.params.id, res.locals.user as AuthUser);
    res.json(publicView(c, clock()));
  });

  app.post("/consents/:id/revoke", requireAuth(deps.publicKeyPem, ["applicant"]), async (req, res) => {
    const user = res.locals.user as AuthUser;
    const correlationId = String(res.locals.correlationId);
    const c = await findFor(req.params.id, user);
    if (!c.revokedAt) {
      if (c.aaHandle) await deps.sim.revoke(c.aaHandle, correlationId, user.id);
      const at = clock().toISOString();
      await deps.repo.markRevoked(c.id, at);
      c.revokedAt = at;
      void emit({
        service: "consent",
        action: "consent.revoked",
        actorId: user.id,
        correlationId,
        payload: { consentId: c.id, purpose: c.purpose },
      });
    }
    res.json(publicView(c, clock()));
  });

  // Internal routes: service tokens only (see contracts/conventions.md, section 6).
  app.get("/internal/consents/:id", requireService(deps.publicKeyPem, ["lending", "marketplace"]), async (req, res) => {
    const c = await findAny(req.params.id);
    res.json(internalView(c, clock()));
  });

  app.get("/internal/consents/:id/statement", requireService(deps.publicKeyPem, ["lending"]), async (req, res) => {
    const correlationId = String(res.locals.correlationId);
    const caller = (res.locals.service as { service: string }).service;
    const c = await findAny(req.params.id);
    if (c.purpose !== "loan_scoring" || !c.aaHandle) {
      throw new AppError(409, "CONFLICT", "This consent does not cover bank data");
    }
    if (statusOf(c, clock()) !== "ACTIVE") throw new AppError(403, "CONSENT_NOT_ACTIVE", "Consent is not active");
    const data = await deps.sim.getData(c.aaHandle, correlationId, c.userId);
    void emit({
      service: "consent",
      action: "consent.statement_released",
      actorId: c.userId,
      correlationId,
      payload: { consentId: c.id, caller, transactionCount: data.transactions.length },
    });
    res.json({ consentId: c.id, userId: c.userId, accountId: c.accountId, transactions: data.transactions });
  });

  app.use(notFoundHandler);
  app.use(errorHandler);
  return app;
}