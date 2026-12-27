# API Conventions (Frozen)

Changes to these conventions are allowed only through a PR approved by Jeet.

## 1. Authentication

- Header: `Authorization: Bearer <JWT>`
- Algorithm: RS256
- Issuer: `trustlend-identity`
- Audience: `trustlend`
- Token lifetime: 1 hour.
- Claims:
  - `sub` (user UUID)
  - `role` (`applicant` | `officer` | `admin`)
  - `iat`
  - `exp`

## 2. Correlation ID

Every request may include `X-Correlation-Id`.

- If missing, the service generates one.
- The service returns it in the response header.
- The correlation ID is passed to all downstream services.

## 3. Standard Error Response

Every non-2xx response must follow this structure:

    {
      "error": {
        "code": "STRING_CODE",
        "message": "text",
        "correlationId": "..."
      }
    }

### Supported Error Codes

| Error Code | HTTP Status |
|---|---|
| `VALIDATION_ERROR` | 400 |
| `INVALID_JSON` | 400 |
| `UNAUTHORIZED` | 401 |
| `FORBIDDEN` | 403 |
| `NOT_FOUND` | 404 |
| `CONFLICT` | 409 |
| `INTERNAL_ERROR` | 500 |

Services may introduce additional specific error codes.

## 4. Audit Authentication

Service-to-service audit calls use the `X-Service-Key` header with the shared secret stored in `AUDIT_SERVICE_KEY`.

## 5. Health Check

Every service must expose:

`GET /health`

Response:

    {
      "status": "ok",
      "service": "<name>"
    }

## 6. Service-to-Service Calls

**Decision for Issue #47**

### Rule

When one service calls another, it must use a service token. It must not forward a user's token or use a shared key for ordinary service-to-service authentication.

### Why

A user token would allow any logged-in applicant to call internal services such as scoring or sim directly. Background jobs may also operate without a user token.

A shared key does not identify the calling service and never expires.

A service token:
- Identifies the calling service.
- Expires quickly.
- Uses the same RS256 verification mechanism already implemented across services.

### 6.1 Service Token Specification

A service token is a JWT issued by `identity` and signed using the same key as user tokens.

| Claim | Value |
|---|---|
| `iss` | `trustlend-identity` |
| `aud` | `trustlend` |
| `sub` | Calling service name (e.g. `lending`) |
| `role` | `service` |
| `iat` | Issued-at timestamp |
| `exp` | 5 minutes after `iat` |

### 6.2 Obtaining a Service Token

**Endpoint:** `POST /auth/service-token` on `identity`.

**Header:**

`X-Service-Key: <the calling service's own key>`

**Request Body:**

    {
      "service": "lending"
    }

**Response:**

    {
      "token": "<jwt>",
      "expiresIn": 300
    }

An incorrect service key returns `401 UNAUTHORIZED`.

The calling service must cache the token and request a replacement 30 seconds before it expires.

### 6.3 Sending Service Requests

Every service-to-service request must include:

- `Authorization: Bearer <service token>`
- `X-Correlation-Id`

The user's JWT must never be forwarded.

### 6.4 Receiving Service Requests

The receiving service must:

1. Verify the JWT signature using `JWT_PUBLIC_KEY_B64`.
2. Validate the issuer (`iss`).
3. Validate the audience (`aud`).
4. Validate the expiration (`exp`).
5. Verify that `role` is `service`.
6. Verify that `sub` is included in the endpoint's allowed-caller list.

`GET /health` remains publicly accessible.

### 6.5 Authentication and Authorization Errors

| HTTP Status | Condition | Error Code |
|---|---|---|
| 401 | Missing, malformed, expired, or incorrectly signed token | `UNAUTHORIZED` |
| 403 | Valid service token, but caller is not authorized for the endpoint | `FORBIDDEN` |

Both responses must follow the standard error response structure.

### 6.6 Allowed Service Callers

Whenever a new service-to-service call is introduced, its destination and permitted callers must be added to this list.

| Destination Service | Allowed Callers |
|---|---|
| `scoring` | `lending` |
| `sim` | `consent` |

### 6.7 Acting on Behalf of a User

A service may include:

`X-On-Behalf-Of: <user UUID>`

This header is exclusively for audit events.

- It must never be used to determine access permissions.
- The user's original JWT must never be forwarded.

### 6.8 Secret Management

- Each calling service maintains its own `SERVICE_KEY` in its `.env` file.
- `identity` maintains the complete list of service keys through `SERVICE_KEYS`.

Example:

`SERVICE_KEYS=lending:<key>,consent:<key>`

- Service keys must never be exposed to the browser.
- Service keys must never be written to application logs.

### 6.9 Existing Audit Authentication (Unchanged)

Calls to `review-audit` continue using:

`X-Service-Key: <AUDIT_SERVICE_KEY>`

The existing audit authentication mechanism remains unchanged.