# Authorized Test & Demo Dataset

This directory holds **synthetic / authorized test & demo data only** for validating face detection, embedding generation, and conservative identity matching without requiring real student/faculty biometric photos.

## Privacy & Ethical Policy

- **Do NOT** store real student, faculty, or visitor photographs in source control.
- All enrolled biometric embeddings in production are stored solely in the protected Firestore `persons` collection and **never** exposed over public or standard frontend REST responses.
- Demo tests use procedurally generated test face portraits or explicit authorized demo fixtures via `scripts/generate_demo_dataset.py` and `scripts/seed_demo_data.py`.

## Generating Local Demo Fixtures

```bash
python scripts/generate_demo_dataset.py
```

This creates synthetic face images under `dataset/demo_faces/` (gitignored if desired) that can be used to verify enrollment and recognition locally.
