# syntax=docker/dockerfile:1

# The API and the built web app in one image, served from one origin (ADR 0033).
# Build: docker build -t scopesteps .

FROM node:24-slim AS web
ENV COREPACK_ENABLE_DOWNLOAD_PROMPT=0
RUN corepack enable
WORKDIR /app
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/web/package.json apps/web/
COPY packages/api-client/package.json packages/api-client/
COPY e2e/package.json e2e/
RUN --mount=type=cache,target=/root/.local/share/pnpm/store \
    pnpm install --frozen-lockfile --filter "@scopesteps/web..."
COPY packages/api-client packages/api-client
COPY apps/web apps/web
RUN pnpm --filter @scopesteps/web build


FROM ghcr.io/astral-sh/uv:0.13.13 AS uv


FROM python:3.14-slim AS python
COPY --from=uv /uv /usr/local/bin/uv
# Packages are installed into the environment, not linked to the source, so the runtime image
# needs only /app/.venv.
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_EDITABLE=1 \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /app
COPY . .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --package scopesteps-api


FROM python:3.14-slim AS runtime
RUN groupadd --system scopesteps \
    && useradd --system --gid scopesteps --no-create-home --shell /usr/sbin/nologin scopesteps
WORKDIR /app
COPY --from=python /app/.venv /app/.venv
COPY apps/api/alembic.ini apps/api/alembic.ini
COPY --from=web /app/apps/web/dist /app/apps/web/dist
# APP_ENV=production is the safe default when a host sets nothing: no reload, no /docs, HSTS.
# render.yaml sets the real environment. Render assigns PORT; 10000 is its default.
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production \
    API_HOST=0.0.0.0 \
    PORT=10000 \
    WEB_DIST_DIR=/app/apps/web/dist
USER scopesteps
EXPOSE 10000
# Migrations run before the API starts: Render's free plan has no pre-deploy command.
CMD ["sh", "-c", "alembic -c apps/api/alembic.ini upgrade head && exec scopesteps-api"]
