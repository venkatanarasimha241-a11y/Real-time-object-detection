# Testing Guide

## Automated Test Suite
Run all backend unit, AI pipeline, repository abstraction, authentication, RBAC, and end-to-end API workflow tests:
```bash
py -3.12 -m pytest backend/tests -v
```

### Covered Scenarios
1. Application startup & `/health` verification
2. Authentication login, logout, `/me`, and invalid credentials handling
3. Role-based access control (`SUPER_ADMIN`, `DEPARTMENT_ADMIN` cross-department isolation, `SECURITY_OFFICER` biometric restriction)
4. Face detection on no-face frames, single-face frames, and multi-face frames
5. Invalid/corrupted base64 image error handling without server crash
6. Face embedding generation & L2 normalization
7. Conservative matching (`MATCHED`, `REVIEW_REQUIRED`, `UNRECOGNIZED`)
8. Person registration with biometric embedding privacy verification (never leaked in API responses)
9. End-to-end recognized person → department lookup → detection event creation
10. End-to-end unrecognized person → alert creation → dashboard visibility → security officer resolution
11. Firebase configuration & repository abstraction tests

## Frontend Verification
```bash
cd frontend
npm run lint
npm run build
```

## Generating Demo Face Fixtures
```bash
python scripts/generate_demo_dataset.py
```
