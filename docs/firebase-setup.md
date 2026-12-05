# Firebase & Google Credentials Setup Guide

## Security Rules for Client Credentials
- **NEVER** commit service-account JSON files, private keys, or `.env` files to Git.
- **NEVER** place private Firebase Admin keys inside `frontend/`.

## Step 1: Create / Configure Your Firebase Project
1. Open the [Firebase Console](https://console.firebase.google.com/).
2. Enable **Cloud Firestore** (Native mode).
3. Enable **Firebase Storage** (optional, for saving unrecognized alert face crops in cloud storage; falls back to local `logs/snapshots/` if disabled).
4. Optional: Enable **Firebase Authentication** (Email/Password or Google Sign-In) if you wish to exchange Firebase ID tokens via `POST /api/auth/firebase-login`.

## Step 2: Place Your Service Account Credentials
1. In Firebase Console → **Project Settings** → **Service accounts** → **Generate new private key**.
2. Save the downloaded JSON file to:
   `credentials/firebase-adminsdk.json` (already excluded by `.gitignore`).
3. Update `.env`:
   ```env
   DATA_BACKEND=firebase
   FIREBASE_CREDENTIALS_PATH=./credentials/firebase-adminsdk.json
   FIREBASE_PROJECT_ID=your-actual-project-id
   FIREBASE_STORAGE_BUCKET=your-actual-project-id.appspot.com
   ```
   *(Alternatively, for cloud platforms like Render/Railway/Cloud Run, leave `FIREBASE_CREDENTIALS_PATH` empty and set `FIREBASE_PROJECT_ID`, `FIREBASE_CLIENT_EMAIL`, and `FIREBASE_PRIVATE_KEY` directly as secret environment variables.)*

## Step 3: Recommended Firestore Composite Indexes
To keep queries fast at campus scale, create composite indexes in Firestore for:
- `detections`: `(department_id ASC, timestamp DESC)` and `(status ASC, timestamp DESC)`
- `alerts`: `(status ASC, timestamp DESC)` and `(department_id ASC, timestamp DESC)`
- `persons`: `(status ASC, department_id ASC)`

## Step 4: Verify Connection
Start the backend and check `GET /health`:
```json
{
  "database": {
    "mode": "firebase",
    "connected": true
  }
}
```
