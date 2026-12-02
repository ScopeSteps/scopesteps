# Auth0 branding runbook

How the Auth0 login and sign-up pages are made to look like ScopeSteps, and how to set them up
again on a new tenant. Sign-in through Auth0 is [ADR 0034](../adr/0034-sign-in-through-auth0-with-openid-connect.md).
Auth0 keeps these settings itself, not in this repository, so this page is their record. Each
value comes from a design token in [apps/web/src/index.css](../../apps/web/src/index.css) (light
theme). When a token changes, change it here and in Auth0 too.

The login page is light only. Auth0's no-code theme has one fixed set of colours and cannot
follow the visitor's system theme (see [Dark mode](#dark-mode)).

## Tenant

**Settings → General → Friendly Name:** `ScopeSteps`.

## Theme

**Branding → Universal Login → Update branding theme**, then **Save And Publish**.

### Colours

| Field                       | Value     | Token                     |
| --------------------------- | --------- | ------------------------- |
| Primary button              | `#4F46E5` | `--indigo` (accent)       |
| Primary button label        | `#FFFFFF` | `--indigo-fg`             |
| Secondary button border     | `#E2E8F0` | `--line`                  |
| Secondary button label      | `#0F172A` | `--fg`                    |
| Read-only background        | `#F1F5F9` | `--surface-2`             |
| Base Focus Color            | `#4F46E5` | `--indigo`                |
| Base Hover Color            | `#4338CA` | `--indigo-hover`          |
| Links & focused components  | `#4338CA` | `--indigo-ink`            |
| Header                      | `#0F172A` | `--fg`                    |
| Body                        | `#475569` | `--muted`                 |
| Widget background           | `#FFFFFF` | `--surface`               |
| Widget border               | `#E2E8F0` | `--line`                  |
| Input labels & placeholders | `#64748B` | `--subtle`                |
| Input filled text           | `#0F172A` | `--fg`                    |
| Input border                | `#E2E8F0` | `--line` (as `TextField`) |
| Input background            | `#FFFFFF` | `--surface`               |
| Icons                       | `#64748B` | `--subtle`                |
| Error                       | `#B91C1C` | `--bad-ink`               |
| Success                     | `#047857` | `--ok-ink`                |
| Captcha Widget Theme        | Light     | The page is light only    |

### Fonts

- **Font URL:**
  `https://cdn.jsdelivr.net/npm/@fontsource-variable/figtree@5.3.0/files/figtree-latin-wght-normal.woff2`.
  This is Figtree at the version the app bundles. It is the variable file, so one file covers
  every weight. Auth0 needs a direct link to a woff or woff2 file.
- **Bold:** Title and Buttons text (the app's headings and primary buttons are semibold), and
  Links (Auth0's default).
- **Sizes:** Auth0's defaults. A 16px reference with body text at 87.5% gives 14px, the app's
  base size.

### Borders

| Field                 | Value | App                                              |
| --------------------- | ----- | ------------------------------------------------ |
| Button border radius  | 8px   | `rounded-lg` on buttons                          |
| Input border radius   | 8px   | `rounded-lg` on `TextField`                      |
| Widget corner radius  | 16px  | `rounded-2xl` on the sign-in card (`AuthLayout`) |
| Widget border weight  | 1px   | `border` on the sign-in card                     |
| Show widget shadow    | Off   | The sign-in card has no shadow                   |
| Button, input weights | 1px   | Auth0's default                                  |

### Widget

- **Logo URL:** the ScopeSteps mark,
  `https://cdn.jsdelivr.net/gh/ScopeSteps/scopesteps@<commit>/apps/web/public/brand/scopesteps-mark.png`,
  at 52px. `<commit>` is a commit on `main` that has the file.
- Set the same URL in **Applications → ScopeSteps → Settings → Application Logo**.

The free Render service sleeps, so images come from jsDelivr's CDN, not from the service.
Pinned to a commit, a URL never changes. When the image changes, set the new commit.

### Page

- **Favicon URL:**
  `https://cdn.jsdelivr.net/gh/ScopeSteps/scopesteps@<commit>/apps/web/public/favicon.svg`.
- **Background colour:** `#F8FAFC` (`--bg`).
- **Page layout:** centre.

## Text

**Branding → Universal Login → Edit text and translations**, language English, then **Save
Changes**. The defaults name both the tenant and the application, which are both "ScopeSteps",
so they repeat the name.

| Prompt   | Screen   | Field         | Value                                   |
| -------- | -------- | ------------- | --------------------------------------- |
| `login`  | `login`  | `description` | `Log in to continue to ${clientName}.`  |
| `signup` | `signup` | `description` | `Sign up to continue to ${clientName}.` |

## Check

Open the deployed app's `/sign-in`, then **Sign up** on the Auth0 page. Both pages show the
mark, Figtree, the indigo button and the light background, and say "… to continue to
ScopeSteps." Auth0 can show the old page for a few seconds after a save.

## Dark mode

Following the system theme needs a custom page template with CSS for
`prefers-color-scheme: dark`. Auth0 allows templates only on a custom domain, and they are set
through the Management API, not the dashboard. Without that, the page stays light: dark mode
would need a second logo with a light outline, and Auth0's default text and error colours are
designed for light pages.
