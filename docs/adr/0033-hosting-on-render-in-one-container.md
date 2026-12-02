# 0033. Hosted on Render: one container for the API and the web app, free plan first

- Status: Proposed
- Date: 2026-11-30

## Context

Release 1 puts ScopeSteps online for a few invited people. Until now it ran only on a laptop:
Vite served the web app and proxied `/api` to the API. Hosting needs a place for the API, the
built web app and Postgres ([ADR 0003](0003-sqlite-locally-and-table-prefixes.md)), automatic
deploys from `main`, and a cost that starts at zero while the trial runs on synthetic data.

The workload constrains the choice:

- One agent step can hold a request for minutes (the longest step timeout in the profiles is
  420 s, [ADR 0032](0032-claude-models-through-per-step-profiles.md)), until runs become
  asynchronous.
- Two background loops run as threads in the API process: the Jira publish sender
  ([ADR 0029](0029-one-way-jira-publishing-through-an-outbox.md)) and the notification job. They
  need CPU between requests.
- Sign-in uses an `HttpOnly`, `__Host-` session cookie ([ADR 0007](0007-password-sign-in-and-server-side-sessions.md)),
  which is simplest when the web app and the API share one origin.

Options compared on 2026-11-28 (vendor pages; check prices again before paying):

| Option           | Finding                                                                                |
| ---------------- | -------------------------------------------------------------------------------------- |
| Render           | Requests up to 100 minutes; always on when paid. Web $7 and Postgres $6 a month        |
| Google Cloud Run | Free tier, but with default billing the CPU runs only during requests: the loops stop  |
| Neon (database)  | Free, 1 GB, restore of 6 hours only, and a second provider to run                      |
| Supabase (db)    | Free plan pauses after a week without use and has no backups; Pro is $25 a month       |
| Fly.io           | Usage-based with a card; the smallest machine (256 MB) is likely too small for the API |

## Decision

- **Render hosts the web service and Postgres**, declared in `render.yaml` (a Blueprint):
  `scopesteps-web` from the repository's `Dockerfile`, and `scopesteps-db`, in the same region.
  Render deploys `main` only after its GitHub checks pass.
- **One container serves both.** The `Dockerfile` builds the web app with pnpm and installs the
  Python packages with uv into a slim image that runs as a non-root user. FastAPI serves
  `apps/web/dist` from its own origin when `WEB_DIST_DIR` is set, with `index.html` for the
  browser's routes; the API's own paths (`/api`, `/health`, `/docs`, `/openapi.json`) never
  reach it. Locally nothing changes: `WEB_DIST_DIR` is unset and Vite proxies as before.
- **The container fits the host.** It listens on `0.0.0.0` and on `PORT` when the host sets it.
  It accepts `postgres://` and `postgresql://` URLs and uses the psycopg driver for them.
  The client's address and scheme come from the proxy's headers only when the peer is in
  `FORWARDED_ALLOW_IPS`, so per-IP sign-in limits count the client, not Render's proxy (see the
  note of 2026-12-01).
- **Every response carries security headers:** a Content Security Policy allowing only the
  app's own origin (`/docs` gets a looser one for Swagger UI's CDN), `frame-ancestors 'none'` and
  `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, a `Referrer-Policy`, and HSTS
  outside `local` and `test`.
- **Free plan first, for the trial only.** The free database has no backups and expires after
  30 days, so it is upgraded to the paid Postgres plan before day 30; the free web service
  sleeps after 15 minutes without traffic. Only synthetic data goes on it.
- **Migrations run in the start command** (`alembic upgrade head`, then the API), because the
  free plan has no pre-deploy command. On a paid plan they move to the pre-deploy command.
- **CI builds and starts the image** on every pull request, so a broken `Dockerfile` fails
  before it reaches Render. Dependabot keeps the base images current.

## Consequences

- One deploy updates the web app and the API together: no CORS between them, and the session
  cookie stays same-site.
- While the free service sleeps, the background loops stop with it, and the first request after
  a pause waits about a minute. Acceptable for a trial, not for real use.
- Two instances would run the start command at the same time. Alembic's version table makes a
  second run a no-op once the first has finished, but the service must stay at one instance
  until migrations move to a pre-deploy step.
- Render's proxy behaviour for `X-Forwarded-For` is not documented precisely; the deploy
  runbook checks that the logged client address is right after the first deploy.
- Must do: upgrade Postgres before day 30; set the secrets in the Render dashboard (never in
  `render.yaml`); choose the region on purpose, as it cannot change later. The steps are in the
  [deploy runbook](../runbooks/deploy-render.md).
- Later, on paid plans: migrations in the pre-deploy command, the background loops in their own
  worker service, and a deploy hook behind a GitHub Environment with required reviewers.

## Note (2026-12-01): client address behind Render

The first deploy logged every user as `127.0.0.1`: Render's proxy reaches the app from there, and
`FORWARDED_ALLOW_IPS` trusted only private ranges. Trusting `127.0.0.1` alone would not be enough.
A demo service on Render ([header-test](https://github.com/johnbeynon/header-test)) shows that
`X-Forwarded-For` keeps whatever the client sent and then appends the client, a Cloudflare edge
address and a Render address, so reading it from the right past our proxies gives Cloudflare's
address. The same demo shows the edge overwrites `True-Client-IP` with the real client address.

So the app reads the client itself (`ForwardedClientMiddleware`), and uvicorn's proxy handling
is off: when the peer is in `FORWARDED_ALLOW_IPS` (`127.0.0.1` on Render), the address comes from
`CLIENT_IP_HEADER` (`True-Client-IP`) and the scheme from `X-Forwarded-Proto`; from any other peer
nothing is believed. Without `CLIENT_IP_HEADER`, `X-Forwarded-For` is read from the right past the
trusted proxies, as before. This rests on observed behaviour, not on a Render document, so the
runbook's log check stays after every change to the hosting.

## Note (2026-12-01): YouTube frames on the landing page

The public landing page at `/` plays the demo videos in YouTube's privacy-enhanced player. The app
policy now adds `frame-src https://www.youtube-nocookie.com` and nothing else: no script, style or
image from YouTube. The page adds the frame only when a visitor clicks play, so until then nothing
loads from YouTube and it sets no cookie.
