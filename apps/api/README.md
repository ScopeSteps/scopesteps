# scopesteps-api

The HTTP API deployable. It contains no business logic: it loads settings, mounts the routers
of the modules listed in `ENABLED_MODULES`, and exposes health checks.

```sh
just api          # from the repo root: run with reload on http://127.0.0.1:8000
```

- `GET /health/live` — the process is up.
- `GET /health/ready` — the database is reachable and fully migrated. Never calls a model
  provider.
- `GET /api/v1/config` — how this server is set up, for the web app, without a session:
  `{"email_enabled": bool}`. Feature switches only, never a setting's value or a secret.

`EMAIL_ENABLED` (off by default) chooses the email sender: the SMTP adapter, or one that sends
nothing. While it is off the notification job settles waiting emails unsent instead of sending
them (ADR 0019 and 0021, notes of 2026-11-30).

Also owns the composition root (`main.py`), the error envelope, request IDs, the cross-site
request guard (`cross_site.py`, ADR 0007), the Alembic migrations (`migrations/`, config in
`alembic.ini`) and the local seed (`just seed`).

- OpenAPI docs at `/docs` outside production.
