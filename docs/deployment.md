# Deployment Guide

## Critical HTTPS Requirement for Browser Webcam
Modern browsers (`Chrome`, `Edge`, `Firefox`, `Safari`) **only allow `navigator.mediaDevices.getUserMedia()` on `https://` origins** (or `http://localhost` during local development). Always terminate TLS/HTTPS in front of your production frontend (via Cloudflare, Vercel, Cloud Run, Render, Nginx + Certbot, or an Application Load Balancer).

## Option 1: Docker Compose (Full Stack)
1. Configure `.env` with production values:
   - `APP_ENV=production`
   - `JWT_SECRET_KEY=<64-char random secret>`
   - `DATA_BACKEND=firebase`
   - Valid Firebase Admin credentials (`credentials/firebase-adminsdk.json` or inline env vars)
   - `CORS_ORIGINS=https://your-campus-domain.edu`
2. Build and run:
   ```bash
   docker compose up --build -d
   ```
3. Verify:
   - Backend: `http://localhost:8000/health`
   - Frontend: `http://localhost:8080` (place behind HTTPS reverse proxy in production)

## Option 2: Separate Frontend & Backend Deployment
- **Backend** (Cloud Run / Railway / Render / Azure Container Apps / VM):
  Build from root `Dockerfile`, expose port `8000`, inject `.env` secrets.
- **Frontend** (Vercel / Netlify / Cloud Storage + CDN):
  Build inside `frontend/` with `VITE_API_BASE_URL=https://api.your-campus-domain.edu` and `npm run build`.
  Add `CORS_ORIGINS=https://your-frontend-domain.edu` to backend environment variables.
