# Event Crew, Teams, Locations, Availability & Payment Management — API Documentation

Separate API documentation for managing **event teams, modifiable team types, individual workers, cross-event roles, multi-location event schedules, event managers/coordinators, terms-accepted availability confirmations, and individual/team payments (advance, remaining, refund)**.

- **Base URL**: `https://api.cinigama.in`
- **API Prefix**: `/api/v1` (also aliased at `/v1`)
- **Authentication**: Bearer Token (`Authorization: Bearer <ORGANISER_TOKEN>`) for management endpoints. Worker availability confirmation via `confirmation_token` is public (OTP omitted for testing; `otp_verified` field is reserved for future OTP integration).

---

## 1. Modifiable Team Types (`/api/v1/team-types`)

Manage dynamic event/service categories (e.g., `Candid Photography`, `Traditional Photography`, `Catering`, `Videography`, `DJ`, `Dance`, `Dance-2`).

### 1.1 Create Team Type
`POST /api/v1/team-types`
```bash
curl -X POST "https://api.cinigama.in/api/v1/team-types" \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Candid Photography",
    "description": "Candid event coverage team"
  }'
```

### 1.2 List Team Types
`GET /api/v1/team-types?include_inactive=false`

### 1.3 Modify / Rename Team Type
`PATCH /api/v1/team-types/{team_type_id}`
```bash
curl -X PATCH "https://api.cinigama.in/api/v1/team-types/<TEAM_TYPE_ID>" \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"name": "Dance-2", "is_active": true}'
```

### 1.4 Delete / Deactivate Team Type
`DELETE /api/v1/team-types/{team_type_id}`

---

## 2. Individual Workers (`/api/v1/workers`)

Store reusable individual worker profiles (`full_name`, `mobile`, `email`, `address`). The same worker can work in **Photography** on one event and **Catering** on another.

### 2.1 Create Worker Profile
`POST /api/v1/workers`
```bash
curl -X POST "https://api.cinigama.in/api/v1/workers" \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "full_name": "Arun Kumar",
    "mobile": "+919876543210",
    "email": "arun@example.com",
    "address": "12 Gandhi Road, Namakkal",
    "notes": "Works in both photography and catering"
  }'
```

### 2.2 List / Search Workers (Paginated)
`GET /api/v1/workers?search=Arun&page=1&page_size=20`

### 2.3 Get Worker Details
`GET /api/v1/workers/{worker_id}`

### 2.4 Update Worker Details
`PATCH /api/v1/workers/{worker_id}`

### 2.5 Get Cross-Event Work History
`GET /api/v1/workers/{worker_id}/history`
- Returns all events, teams, team types, locations, and availability confirmation records for this worker (e.g., Candid Photography in Event A, Catering in Event B).
- Organisers/admins can view any worker's history; registered workers can only view their own history.

### 2.6 Worker Self-Registration & Assigned Events Access
> **Access Control Rule**: Only **registered workers** can view event details, and **only for events they are assigned to** (via team assignment, team coordinator, or event management staff). Unassigned events return `403 Forbidden`.

#### Register as a Worker
`POST /api/v1/workers/register`
```bash
curl -X POST "https://api.cinigama.in/api/v1/workers/register" \
  -H "Content-Type: application/json" \
  -d '{
    "full_name": "Arun Kumar",
    "mobile": "+919876543210",
    "email": "arun@example.com",
    "password": "StrongPassword123!",
    "address": "12 Gandhi Road, Namakkal"
  }'
```
*If an organiser already created a worker profile with that mobile/email, it automatically links to the new account and returns JWT access & refresh tokens.*

#### Get Logged-in Worker Profile
`GET /api/v1/workers/me` (`Authorization: Bearer <WORKER_TOKEN>`)

#### List ONLY Assigned Events (Paginated)
`GET /api/v1/workers/me/events?page=1&page_size=20` (`Authorization: Bearer <WORKER_TOKEN>`)
- Returns only events assigned to the authenticated registered worker (with locations, roles, and assignments).

#### Get Details of an Assigned Event
`GET /api/v1/workers/me/events/{event_id}` (`Authorization: Bearer <WORKER_TOKEN>`)
- Returns event info, locations/schedules, management staff, worker's teams, assignments, and worker's own payments.
- Returns `403 Forbidden` if the worker is not assigned to `{event_id}`.

---

## 3. Event Locations & Schedules (`/api/v1/events/{event_id}/locations`)

An event can have multiple locations/sub-events such as **Engagement**, **Haldi**, **Marriage**, **Reception**, each with its own event time, assemble time, venue, and address.

### 3.1 Add Event Location
`POST /api/v1/events/{event_id}/locations`
```bash
curl -X POST "https://api.cinigama.in/api/v1/events/52630/locations" \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "event_type": "Engagement",
    "event_time": "9 AM to 1 PM",
    "assemble_time": "8:30 AM",
    "venue_name": "Kurinji Mahal",
    "location": "Kurinji Mahal, Namakkal"
  }'
```

### 3.2 List Event Locations
`GET /api/v1/events/{event_id}/locations`

### 3.3 Update Event Location
`PATCH /api/v1/events/{event_id}/locations/{location_id}`

### 3.4 Delete Event Location
`DELETE /api/v1/events/{event_id}/locations/{location_id}`

---

## 4. Event Manager & Event Coordinators (`/api/v1/events/{event_id}/management-staff`)

Assign an **Event Manager** (`event_manager`) and **Event Coordinators** (`event_coordinator`) to oversee all teams and crew for an event.

### 4.1 Assign Manager or Coordinator
`POST /api/v1/events/{event_id}/management-staff`
```bash
curl -X POST "https://api.cinigama.in/api/v1/events/52630/management-staff" \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "worker_id": "<WORKER_UUID>",
    "role": "event_manager",
    "notes": "Overall event in-charge"
  }'
```
*Allowed `role` values*: `"event_manager"`, `"event_coordinator"`.

### 4.2 List Management Staff
`GET /api/v1/events/{event_id}/management-staff`

### 4.3 Remove Management Staff
`DELETE /api/v1/events/{event_id}/management-staff/{staff_id}`

---

## 5. Event Teams & Team Coordinators (`/api/v1/events/{event_id}/teams`)

Create teams under an event (optionally linked to a specific location/sub-event and a **Team Coordinator**).

### 5.1 Create Event Team
`POST /api/v1/events/{event_id}/teams`
```bash
curl -X POST "https://api.cinigama.in/api/v1/events/52630/teams" \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "team_type_id": "<TEAM_TYPE_UUID>",
    "team_name": "Dance-2",
    "location_id": "<LOCATION_UUID>",
    "coordinator_id": "<COORDINATOR_WORKER_UUID>"
  }'
```

### 5.2 List Event Teams
`GET /api/v1/events/{event_id}/teams`

### 5.3 Update Team / Change Team Coordinator
`PATCH /api/v1/events/{event_id}/teams/{team_id}`

### 5.4 Delete Event Team
`DELETE /api/v1/events/{event_id}/teams/{team_id}`

---

## 6. Crew Assignments & Availability Confirmation

Assign individuals to a team for a specific event, and let them confirm availability by accepting terms and conditions (timestamp stored automatically; OTP omitted for testing).

### 6.1 Assign Worker to Event Team
`POST /api/v1/events/{event_id}/crew`
```bash
curl -X POST "https://api.cinigama.in/api/v1/events/52630/crew" \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "team_id": "<TEAM_UUID>",
    "worker_id": "<WORKER_UUID>",
    "location_id": "<LOCATION_UUID>",
    "role_in_team": "Lead Candid Photographer"
  }'
```
*Response includes a unique `confirmation_token` for the worker.*

### 6.2 List Event Crew Assignments
`GET /api/v1/events/{event_id}/crew?team_id=<UUID>&availability_status=confirmed`

### 6.3 Confirm Availability & Accept Terms (Public Token Endpoint)
`POST /api/v1/crew/confirm/{confirmation_token}`
```bash
curl -X POST "https://api.cinigama.in/api/v1/crew/confirm/<CONFIRMATION_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "availability_status": "confirmed",
    "terms_accepted": true,
    "notes": "Confirmed, will assemble at 8:30 AM"
  }'
```
- When `availability_status` is `"confirmed"`, `terms_accepted` **must** be `true` (returns `400 TERMS_NOT_ACCEPTED` otherwise).
- Records `terms_accepted_at` UTC timestamp automatically.
- `otp_verified` defaults to `false` (ready for future OTP verification).

### 6.4 Confirm Availability by Assignment ID
`POST /api/v1/events/{event_id}/crew/{assignment_id}/confirm`

### 6.5 Remove Crew Assignment
`DELETE /api/v1/events/{event_id}/crew/{assignment_id}`

---

## 7. Individual & Team Payments (`/api/v1/events/{event_id}/payments`)

Manage payments at either the **individual worker** (`payment_scope: "individual"`) or **team** (`payment_scope: "team"`) level, automatically tracking **total**, **advance paid**, **remaining balance**, **refund amount/status**, and timestamped transactions.

### 7.1 Create Payment Record
`POST /api/v1/events/{event_id}/payments`

**Individual Payment Example:**
```bash
curl -X POST "https://api.cinigama.in/api/v1/events/52630/payments" \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "payment_scope": "individual",
    "worker_id": "<WORKER_UUID>",
    "total_amount": 10000,
    "advance_paid": 3000,
    "notes": "Candid photography fee"
  }'
```

**Team Payment Example:**
```bash
curl -X POST "https://api.cinigama.in/api/v1/events/52630/payments" \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "payment_scope": "team",
    "team_id": "<TEAM_UUID>",
    "total_amount": 50000,
    "advance_paid": 20000,
    "notes": "Catering team package"
  }'
```
- `remaining_amount` is calculated automatically (`total_amount - advance_paid`).
- `payment_status` automatically updates to `pending`, `partial`, `paid`, or `refunded`.

### 7.2 List Event Payments
`GET /api/v1/events/{event_id}/payments?payment_scope=individual&worker_id=<UUID>`

### 7.3 Get Payment Details & Transaction History
`GET /api/v1/events/{event_id}/payments/{payment_id}`

### 7.4 Update Payment Summary / Refund Details
`PATCH /api/v1/events/{event_id}/payments/{payment_id}`
```bash
curl -X PATCH "https://api.cinigama.in/api/v1/events/52630/payments/<PAYMENT_UUID>" \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "refund_amount": 2000,
    "refund_status": "pending",
    "refund_reason": "Cancelled half-day session"
  }'
```

### 7.5 Record a Payment or Refund Transaction
`POST /api/v1/events/{event_id}/payments/{payment_id}/transactions`
```bash
curl -X POST "https://api.cinigama.in/api/v1/events/52630/payments/<PAYMENT_UUID>/transactions" \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_type": "balance",
    "amount": 7000,
    "payment_method": "upi",
    "reference_no": "UPI987654321",
    "notes": "Final settlement"
  }'
```
- Allowed `transaction_type` values: `"advance"`, `"balance"`, `"refund"`.
- Automatically updates `advance_paid`, `remaining_amount`, `refund_amount`, `refund_status`, and `payment_status`.

