# Phase 4 — Testing, security and deployment

## Included

- Production Docker image builds the Vite/React application and serves it from Django/WhiteNoise on the same origin.
- Root route serves the React application when the compiled bundle is present; the previous Django dashboard remains available at `/dashboard/` and is used as a development fallback when no frontend build exists.
- Session logout is exposed as a CSRF-protected `POST /api/v1/auth/logout/` endpoint.
- Production settings require a non-default secret key and explicit allowed hosts.
- Secure proxy, HSTS, content-type, frame, referrer, session and CSRF settings are configured.
- DRF has default anonymous/user API throttles.
- Source and stdin size limits are applied to code submissions.
- The in-process Python runner is disabled by default when `DEBUG=False`; a dedicated isolated runner is required before enabling public code execution.
- CI builds the React app, runs Django tests against PostgreSQL, and runs `manage.py check --deploy`.
- Render and Railway configurations use the Dockerfile.

## Local development

```bash
docker compose up --build
```

Open `http://localhost:5173`. The React development server proxies API requests to Django at `http://localhost:8000`.

## Production checklist

- [ ] Set a unique `DJANGO_SECRET_KEY` (40+ characters) using the hosting secret manager.
- [ ] Set exact `DJANGO_ALLOWED_HOSTS` and HTTPS `DJANGO_CSRF_TRUSTED_ORIGINS`.
- [ ] Set `DJANGO_DEBUG=False`, `DJANGO_SECURE_SSL_REDIRECT=True`, and secure session/CSRF cookies.
- [ ] Configure PostgreSQL credentials and verify automated backups.
- [ ] Keep `CODE_EXECUTION_ENABLED=False` until a separately isolated runner has been deployed and security-reviewed.
- [ ] Configure private persistent object storage for resume files. Local container storage is not durable across many hosting redeploys/restarts.
- [ ] Configure a real email provider for password reset.
- [ ] Configure monitoring, log retention, quotas, and deletion/retention policies for uploaded resumes and interview data.
- [ ] Run `python manage.py check --deploy` against the actual production environment.

## Verification

The source tree was checked with Python `compileall` and JSON/YAML parsers. The full Django test suite and Vite production build were not run in this environment because Django dependencies were not installed and npm dependency installation timed out. CI is configured to run both when pushed to GitHub.
