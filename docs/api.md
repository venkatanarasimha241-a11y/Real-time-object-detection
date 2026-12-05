# REST API Reference

All protected endpoints require `Authorization: Bearer <jwt_token>`.

## Health
- `GET /health` — Public system health check reporting app environment, Firebase connectivity mode, and AI detector readiness.

## Authentication (`/api/auth`)
- `POST /api/auth/login` — Body: `{ "email": string, "password": string }` → Returns `{ access_token, token_type, expires_in, user }`. Error `401` on bad credentials.
- `POST /api/auth/firebase-login` — Body: `{ "id_token": string }` → Exchanges a verified Firebase ID token for a scoped backend JWT.
- `POST /api/auth/logout` — Records audit logout event.
- `GET /api/auth/me` — Returns current authenticated `UserPublic`.
- `POST /api/auth/users` (`SUPER_ADMIN`) — Creates dashboard operator accounts.

## Persons (`/api/persons`) — `SUPER_ADMIN`, `DEPARTMENT_ADMIN`
- `POST /api/persons` — Body: `{ college_id, name, email?, phone_number?, role, department_id, status, face_images[], consent_confirmed }`. Validates face count/quality, generates averaged 128-D SFace embedding, stores securely, returns `PersonRegisterResponse` without embeddings. Errors: `400`, `403`, `404`, `409`, `422`.
- `GET /api/persons` — Query: `department_id`, `role`, `status`, `search`, `limit`, `offset` → Returns `PersonListResponse` (embeddings stripped).
- `GET /api/persons/{id}` — Returns `PersonPublic` (embeddings stripped).
- `PUT /api/persons/{id}` — Updates profile/status/department or re-enrolls face images.
- `DELETE /api/persons/{id}` — Permanently deletes person and biometric embedding.

## Departments (`/api/departments`)
- `POST /api/departments` (`SUPER_ADMIN`) — Body: `{ name, code, status }`.
- `GET /api/departments` — Lists configured departments (scoped for `DEPARTMENT_ADMIN`).
- `GET /api/departments/{id}` — Single department details.

## Cameras (`/api/cameras`)
- `POST /api/cameras` (`SUPER_ADMIN`, `SECURITY_OFFICER`) — Body: `{ name, location, type, stream_url?, department_id?, status }`.
- `GET /api/cameras` — Lists accessible cameras.
- `GET /api/cameras/{id}` — Single camera details.
- `PUT /api/cameras/{id}` (`SUPER_ADMIN`, `SECURITY_OFFICER`) — Updates camera fields.

## Detections (`/api/detections`)
- `POST /api/detections/process` — Body: `{ camera_id, frame_base64, frame_index, force_recognize, detect_objects?, object_labels? }`. Runs frame-skip/interval throttling, YuNet face detection, quality validation, SFace embedding, matching, department routing, alert creation, and optional open-vocabulary everyday object detection (`objects[]`, `objects_detected`). Errors: `403`, `404`, `422`, `503`.
- `GET /api/detections` — Paginated detections scoped by role/department.
- `GET /api/detections/{id}` — Single detection record.
- `GET /api/detections/snapshots/{filename}` — Authenticated JPEG snapshot retrieval.

## Alerts & Notifications (`/api/alerts`, `/api/notifications`)
- `GET /api/alerts` — Query: `status`, `camera_id`, `department_id`, `limit`, `offset`.
- `GET /api/alerts/{id}` — Single alert details.
- `PATCH /api/alerts/{id}` (`SUPER_ADMIN`, `SECURITY_OFFICER`) — Body: `{ status, notes }`.
- `POST /api/alerts/{id}/resolve` (`SUPER_ADMIN`, `SECURITY_OFFICER`) — Body: `{ notes }`.
- `GET /api/notifications` — Recent dashboard notifications scoped by role.
- `PATCH /api/notifications/{id}/read` — Marks notification read.

## Dashboard & Settings (`/api/dashboard`, `/api/settings`)
- `GET /api/dashboard/summary` — KPI summary counts.
- `GET /api/dashboard/recent-events` — Formatted recent events table rows.
- `GET /api/dashboard/statistics` — Department breakdown, hourly timeline, camera activity (`by_camera`), role distribution (`by_role`), and status counts.
- `GET /api/settings` — Active AI thresholds and storage backend mode.
- `PUT /api/settings` (`SUPER_ADMIN`) — Updates runtime thresholds and frame optimization settings.
