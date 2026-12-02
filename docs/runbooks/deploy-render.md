# Deploy runbook (Render)

How the hosted trial is set up, deployed and kept alive. The decision is
[ADR 0033](../adr/0033-hosting-on-render-in-one-container.md); the services are declared in
[render.yaml](../../render.yaml) and built from the [Dockerfile](../../Dockerfile). Synthetic
data only, as everywhere else.

## Build and run the image locally

```sh
docker build -t scopesteps .
docker run --rm -p 10000:10000 \
  -e DATABASE_URL=sqlite:////tmp/scopesteps.db -e ANTHROPIC_API_KEY=placeholder scopesteps
```

Then open http://localhost:10000. The container migrates the database, then starts the API, which
serves the web app from the same origin. The image defaults to `APP_ENV=production` (no `/docs`,
HSTS on); pass `-e APP_ENV=demo` to keep `/docs`. CI builds and starts the image the same way.

## First setup

Do this once, after the `Dockerfile` and `render.yaml` are on `main`.

1. Choose the region for the web service and the database (`region` in `render.yaml`, both the
   same). It decides where data is stored and cannot change later.
2. Check that `OIDC_ISSUER` and `OIDC_CLIENT_ID` in `render.yaml` are the Auth0 application's
   values. They are public; the client secret is set in Render only.
3. Sign in to Render with GitHub and give it access to this repository only.
4. **New → Blueprint**, pick the repository. Render reads `render.yaml` and asks for the secrets
   marked `sync: false`:

   | Secret                        | Where it comes from                                                                |
   | ----------------------------- | ---------------------------------------------------------------------------------- |
   | `ANTHROPIC_API_KEY`           | Claude Console; set a monthly spending limit there too                             |
   | `JIRA_TOKEN_KEY`              | A new Fernet key (see `.env.example`); empty leaves Jira off                       |
   | `OIDC_CLIENT_SECRET`          | The Auth0 application                                                              |
   | `OIDC_STATE_SECRET`           | A new random value, for example `openssl rand -base64 32`                          |
   | `OIDC_SIGN_UP_ALLOWED_EMAILS` | The first people's emails, comma-separated; they may sign up without an invitation |

5. Check that **Settings → Auto-Deploy** says "After CI Checks Pass" (`autoDeployTrigger` in the
   Blueprint sets it).
6. If Render gave the service an address other than `https://scopesteps-web.onrender.com`,
   change `APP_BASE_URL`, `CORS_ALLOWED_ORIGINS` and `OIDC_REDIRECT_URL` in `render.yaml`.
7. Add the address to Auth0: `<address>/api/v1/auth/callback` to Allowed Callback URLs and
   `<address>/signed-out` to Allowed Logout URLs.
8. Brand the Auth0 login page in **Branding → Universal Login**: primary colour `#4F46E5`,
   page background `#F8FAFC`. Set the logo in that page's **Company Logo** and in the
   application's **Application Logo**, both to
   `https://cdn.jsdelivr.net/gh/ScopeSteps/scopesteps@<commit>/apps/web/public/brand/scopesteps-mark.png`,
   where `<commit>` is a commit on `main` that has the file. The free Render service sleeps, so
   the logo comes from jsDelivr's CDN, not from the service. Pinned to a commit, the URL never
   changes. When the logo changes, set the new commit.
9. Put a reminder in the calendar for day 25: upgrade Postgres (below).

## After every deploy

1. **Events** shows the deploy as live. The health check is `/health/ready`: it fails while the
   database is unreachable or not migrated.
2. Open the address and sign in with a synthetic account.
3. After the first deploy only: open the service's **Logs** and find your own request in the
   access log. The address at the start of the line must be your public IP. If it is an internal
   `10.x` address, `127.0.0.1`, or a Cloudflare address (`172.64.x` to `172.71.x`, `104.x`),
   Render's headers no longer match `FORWARDED_ALLOW_IPS` and `CLIENT_IP_HEADER`: per-IP limits
   would then count everybody as one client. Compare with what a "what is my IP" site shows, and
   fix it before inviting anyone.

## Before day 30: upgrade Postgres

The free database has no backups, expires 30 days after it was created and is deleted 14 days
later. In the dashboard, open `scopesteps-db` → **Change plan** and pick the paid plan, then set
`plan` in `render.yaml` to the same value so a later Blueprint sync keeps it.

## When something is wrong

- **The deploy fails before the health check.** Read the deploy log: the start command runs
  `alembic upgrade head` first, and a failed migration stops the API from starting. Fix the
  migration on a branch; never edit a merged one.
- **The API refuses to start with a settings error.** The message names the setting. A secret
  left empty in the dashboard is the usual cause (`ANTHROPIC_API_KEY` for the model profile).
- **The first page takes about a minute.** The free service sleeps after 15 minutes without
  traffic, and the background jobs sleep with it.
- **Roll back.** In **Events**, pick the last good deploy → **Rollback**. A rollback does not undo
  migrations: an older image does not know a newer migration, so its `alembic upgrade head`
  fails and it never starts. Past a migration, fix forward instead.
