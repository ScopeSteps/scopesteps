# Auth0 branding runbook

How the Auth0 login and sign-up pages are made to look like ScopeSteps, and how to set them up
again on a new tenant. Sign-in through Auth0 is [ADR 0034](../adr/0034-sign-in-through-auth0-with-openid-connect.md).
Auth0 keeps these settings itself, not in this repository, so this page is their record. Each
value comes from a design token in [apps/web/src/index.css](../../apps/web/src/index.css). When
a token changes, change it here and in Auth0 too.

The login pages use the app's **dark** theme, for everyone. Auth0's no-code theme has one fixed
set of colours and cannot follow the visitor's system theme (see [Light and dark](#light-and-dark)).
The light values are kept below, to switch back.

## Tenant

**Settings → General → Friendly Name:** `ScopeSteps`.

## Theme

**Branding → Universal Login → Update branding theme**, then **Save And Publish**.

### Colours

| Field                       | Dark (live) | Light     | Token                          |
| --------------------------- | ----------- | --------- | ------------------------------ |
| Primary button              | `#4F46E5`   | `#4F46E5` | `--indigo`, light value ¹      |
| Primary button label        | `#FFFFFF`   | `#FFFFFF` | `--indigo-fg`                  |
| Secondary button border     | `#334155`   | `#E2E8F0` | `--line`                       |
| Secondary button label      | `#F8FAFC`   | `#0F172A` | `--fg`                         |
| Read-only background        | `#172033`   | `#F1F5F9` | `--surface-2`                  |
| Base Focus Color            | `#6366F1`   | `#4F46E5` | `--indigo`                     |
| Base Hover Color            | `#4338CA`   | `#4338CA` | Light `--indigo-hover` ²       |
| Links & focused components  | `#A5B4FC`   | `#4338CA` | `--indigo-ink`                 |
| Header                      | `#F8FAFC`   | `#0F172A` | `--fg`                         |
| Body                        | `#94A3B8`   | `#475569` | `--muted`                      |
| Widget background           | `#1E293B`   | `#FFFFFF` | `--surface`                    |
| Widget border               | `#334155`   | `#E2E8F0` | `--line`                       |
| Input labels & placeholders | `#94A3B8`   | `#64748B` | `--subtle`                     |
| Input filled text           | `#F8FAFC`   | `#0F172A` | `--fg`                         |
| Input border                | `#64748B`   | `#64748B` | No token yet ⁴                 |
| Input background            | `#0F172A`   | `#FFFFFF` | Dark `--bg`, light `--surface` |
| Icons                       | `#94A3B8`   | `#64748B` | `--subtle`                     |
| Error                       | `#FCA5A5`   | `#B91C1C` | `--bad-ink` ³                  |
| Success                     | `#6EE7B7`   | `#047857` | `--ok-ink`                     |
| Captcha Widget Theme        | Dark        | Light     | The page's theme               |

1. The dark `--indigo` (`#6366F1`) with white text is 4.47:1, under the 4.5:1 AA minimum, so
   the button keeps the light value (6.3:1).
2. The dark `--indigo-hover` (`#818CF8`) would put white text on a light colour, so hover keeps
   the light value.
3. Auth0 also uses this colour for error banners and picks dark text on it, which reads well.
4. A form field's edge needs at least 3:1 contrast with what is around it (WCAG 1.4.11).
   `--line` gives 1.41:1 on the dark card and 1.23:1 on the light one; `#64748B` gives 3.07:1 and
   4.76:1. The app's `TextField` still uses `--line`. The dark input fill is the page colour, so
   the field reads as a box sunk into the card.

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

- **Logo URL:** the light-on-dark mark,
  `https://cdn.jsdelivr.net/gh/ScopeSteps/scopesteps@<commit>/apps/web/public/brand/scopesteps-mark-dark.png`,
  at 52px. `<commit>` is a commit on `main` that has the file. On the light theme, use
  `scopesteps-mark.png`, whose dark outline would almost disappear on a dark page.
- **Applications → ScopeSteps → Settings → Application Logo:** `scopesteps-mark.png`, the dark
  outline. Auth0 shows it on its own light pages, not on the login page.

The free Render service sleeps, so images come from jsDelivr's CDN, not from the service.
Pinned to a commit, a URL never changes. When the image changes, set the new commit.

### Page

- **Favicon URL:**
  `https://cdn.jsdelivr.net/gh/ScopeSteps/scopesteps@<commit>/apps/web/public/favicon.svg`.
- **Background colour:** `#0F172A` (`--bg`, dark). Light: `#F8FAFC`.
- **Page layout:** centre.

## Text

**Branding → Universal Login → Edit text and translations**, language English, then **Save
Changes** on each screen. The changes keep Auth0's text in the app's sentence case, and stop it
repeating "ScopeSteps": the defaults name both the tenant and the application.

| Prompt           | Screen                   | Field                | Value                                                                                                                                |
| ---------------- | ------------------------ | -------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| `login`          | `login`                  | `description`        | `Log in to continue to ${clientName}.`                                                                                               |
| `signup`         | `signup`                 | `description`        | `Sign up to continue to ${clientName}.`                                                                                              |
| `reset-password` | `reset-password-request` | `title`              | `Forgot your password?`                                                                                                              |
| `reset-password` | `reset-password-email`   | `title`              | `Check your email`                                                                                                                   |
| `reset-password` | `reset-password`         | `title`              | `Change your password`                                                                                                               |
| `reset-password` | `reset-password-success` | `eventTitle`         | `Password changed`                                                                                                                   |
| `reset-password` | `reset-password-error`   | `eventTitleExpired`  | `Link expired`                                                                                                                       |
| `reset-password` | `reset-password-error`   | `eventTitleGeneric`  | `Please try again`                                                                                                                   |
| `reset-password` | `reset-password-error`   | `eventTitleUsed`     | `Invalid link`                                                                                                                       |
| `reset-password` | `reset-password-error`   | `descriptionExpired` | `To reset your password, return to the login page and select "Reset password" to send a new email.`                                  |
| `reset-password` | `reset-password-error`   | `descriptionGeneric` | `Something went wrong. Please return to the login page and select "Reset password" to try again.`                                    |
| `reset-password` | `reset-password-error`   | `descriptionUsed`    | `This link has already been used. To reset your password, return to the login page and select "Reset password" to send a new email.` |

The error screen's defaults told people to select "Forgot Your Password", but the login page's
link says "Reset password" (`login` → `forgotPasswordText`), so the descriptions name that link.

## Check

Open the deployed app's `/sign-in`, then **Sign up** and **Reset password** on the Auth0 page.
The reset page's title is "Forgot your password?".
Every page shows the light-on-dark mark, Figtree, the indigo button and the dark background, and
the login and sign-up pages say "… to continue to ScopeSteps." Auth0 can show the old page for
a few seconds after a save.

## Light and dark

The theme is one fixed set of colours, so the pages are dark for everyone, whatever the
visitor's system theme. Following the system theme needs a custom page template with CSS for
`prefers-color-scheme`. Auth0 allows templates only on a custom domain, and they are set through
the Management API, not the dashboard. To switch the fixed theme, use the other column of
[Colours](#colours), the other logo and the other background.
