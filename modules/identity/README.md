# scopesteps-identity

Users, sign-in through an OpenID Connect provider or with a password, sign-up, server-side
sessions, memberships, roles, invitations and project access checks. The decisions are in
[ADR 0007](../../docs/adr/0007-password-sign-in-and-server-side-sessions.md) (password sign-in and
sessions), [ADR 0034](../../docs/adr/0034-sign-in-through-auth0-with-openid-connect.md) (sign-in
through Auth0), [ADR 0019](../../docs/adr/0019-accounts-invitations-and-project-roles.md) (sign-up,
invitations and member roles), and [ADR 0024](../../docs/adr/0024-one-ordered-role-per-project-member.md) (one ordered role per member, checked as permissions).

## Who the actor is

`AUTH_MODE` selects how `get_current_actor` resolves the user a request acts for:

| Mode      | Actor                                                                | Use                                       |
| --------- | -------------------------------------------------------------------- | ----------------------------------------- |
| `session` | The user of the session in the request's cookie, started by password | The default; interactive use              |
| `oidc`    | The same, with the session started by the identity provider (Auth0)  | Hosted use (ADR 0034)                     |
| `local`   | The seeded Local Reviewer, loopback clients only                     | Opt-in, for tests and scripted local work |

Project access (`ProjectAccess.require_member`, `require`) is the same in every mode: it
reads the actor's membership.

## Endpoints

| Route                                                | Needs a session | Does                                                          |
| ---------------------------------------------------- | --------------- | ------------------------------------------------------------- |
| `POST /api/v1/auth/sign-in`                          | No              | Checks `{email, password}`, starts a session, sets the cookie |
| `POST /api/v1/auth/sign-out`                         | No              | Ends the presented session and clears the cookie; always 204  |
| `GET /api/v1/auth/login?next=&screen=`               | No              | `oidc`: redirects to the provider to sign in (below)          |
| `GET /api/v1/auth/callback`                          | No              | `oidc`: the provider's return; starts a session, redirects    |
| `POST /api/v1/auth/logout`                           | No              | `oidc`: ends the session, returns the provider's `logout_url` |
| `GET /api/v1/me`                                     | Yes             | The current user, their role and permissions in each project  |
| `PATCH /api/v1/me`                                   | Yes             | Updates the current user's profile; email and roles stay      |
| `GET /api/v1/projects/{id}/members`                  | Yes             | Members by name: job title, role, `joined_at` and `waiting`   |
| `GET /api/v1/projects/{id}/members/search?q=`        | Yes             | Up to 8 members by part of their name; no emails              |
| `POST /api/v1/auth/sign-up`                          | No              | Creates an account that waits for its email to be confirmed   |
| `POST /api/v1/auth/verify-email`                     | No              | Confirms the email from the link's token and starts a session |
| `POST /api/v1/auth/resend-verification`              | No              | Sends a new confirmation link; always the same `202`          |
| `GET /api/v1/invitations/{token}`                    | No              | Who invited the person to which project, as which role        |
| `POST /api/v1/invitations/{token}/sign-up`           | No              | Creates the invited account, joins and starts a session       |
| `POST /api/v1/invitations/{token}/accept`            | Yes             | Joins the project as the signed-in, invited account           |
| `POST /api/v1/projects/{id}/members`                 | Yes             | Invites an email with one role; approver only                 |
| `GET /api/v1/projects/{id}/invitations`              | Yes             | Invitations nobody accepted yet; approver only                |
| `POST /api/v1/projects/{id}/invitations/{inv}/link`  | Yes             | A new link; the old one stops; approver only                  |
| `POST /api/v1/projects/{id}/invitations/{inv}/email` | Yes             | Emails a new link; approver only                              |
| `DELETE /api/v1/projects/{id}/invitations/{inv}`     | Yes             | Cancels an invitation; approver only                          |
| `PUT /api/v1/projects/{id}/members/{user}/role`      | Yes             | Sets a member's one role at their revision; approver only     |
| `DELETE /api/v1/projects/{id}/members/{user}`        | Yes             | Removes a member (approver), or leaves (your own id)          |

- Sign-in returns the same body as `/me`. Every failure is `401 INVALID_CREDENTIALS` with one
  message. Under `AUTH_MODE=local` it is `503 SIGN_IN_DISABLED`.
- A request without a valid session gets `401 UNAUTHENTICATED`, whether the session is missing,
  expired or signed out.
- A profile is a name (1 to 60 characters), a job title (up to 80) and about text (up to
  280), counted after trimming. The name and title are one line; about keeps line breaks.
  Invalid input is `422 PROFILE_INVALID` naming the field. The update carries
  `expected_revision` from `/me`; a stale one is `409 PROFILE_CHANGED`. Sending the stored
  profile again succeeds without a new revision, so a retry is safe without an
  `Idempotency-Key`.
- The member list omits email addresses and gives each member's `revision`, which a role change
  sends back as `expected_revision`. A user who is not a member gets `404`, as for every project
  route.
- The session token exists only in the cookie; `identity_sessions` stores its SHA-256.
  `identity_users.password_hash` holds an Argon2id hash, or null for an account that cannot
  sign in.

## Sign-in through the identity provider

Under `AUTH_MODE=oidc` (ADR 0034) the server runs the OpenID Connect flow and the browser never
holds the provider's tokens. `application/sign_in.py` has the rules and the `IdentityProvider`
port; `infrastructure/oidc.py` is the Authlib adapter over the provider's discovery document;
`infrastructure/login_state.py` signs the pending sign-in cookie; `http/oidc.py` wires them.

- `GET /auth/login` redirects (`303`) to the provider with PKCE, a `state` and a `nonce`, kept with
  `next` in a signed HttpOnly cookie for 15 minutes (`scopesteps_sign_in`, `__Host-` outside
  local). `next` must be a path in the web app, else `/`. `screen=signup` asks Auth0 for its
  sign-up screen, which the invitation page uses.
- `GET /auth/callback` checks the state, exchanges the code and checks the ID token (signature,
  `iss`, `aud`, `exp`, `nonce`). It finds the user by `(idp_issuer, idp_subject)`; otherwise a
  verified email links the account with that email, or creates one while the email has an open
  invitation. Linking clears the account's password, and an unconfirmed account also takes the
  provider's name, so nobody who pre-registered the address keeps a way in. It then starts the same session and cookie as a password sign-in and redirects to
  `next`. A refusal redirects to `/sign-in-problem?reason=<code>&next=<page>` with
  `NOT_INVITED`, `EMAIL_NOT_VERIFIED`, `ACCOUNT_LINKED_ELSEWHERE` or `SIGN_IN_FAILED`, and starts
  no session.
- `POST /auth/logout` ends the session and returns `{"logout_url": ...}`: the provider's
  `end_session_endpoint` with `id_token_hint`, `post_logout_redirect_uri`
  (`<APP_BASE_URL>/signed-out`) and `state`. The ID token is stored in
  `identity_sessions.idp_id_token` only for that hint and never reaches the browser. If the
  provider cannot be reached, the session still ends and `logout_url` is `/signed-out`.
- In other modes these three answer `503 SIGN_IN_DISABLED`. Under `oidc`, password sign-in,
  sign-up, confirmation links and invited sign-up answer `503 SIGN_IN_DISABLED` instead.
- `GET /api/v1/config` (in `apps/api`) gives the web app `auth_mode`.

The settings are `OIDC_ISSUER`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, `OIDC_REDIRECT_URL` and
`OIDC_STATE_SECRET` in `.env.example`, plus `OIDC_SIGN_UP_ALLOWED_EMAILS`: the first people of
an empty server, who may sign up without an invitation. Tests use a fake provider behind the port
(`apps/api/tests/test_oidc_sign_in.py`) and a simulated provider for the adapter
(`tests/test_oidc_provider.py`); none calls a real tenant.

## Sign-up, invitations and members

The rules are in [ADR 0019](../../docs/adr/0019-accounts-invitations-and-project-roles.md). In
short:

- Sign-up and resend always answer `202` with the same body. A weak password is `422`
  (`INVALID_INPUT`, with `min_length` and `max_length`), a malformed email `422 EMAIL_INVALID`,
  and too many attempts `429 RATE_LIMITED`: 5 an hour per client address, 3 per email.
- An unconfirmed account's sign-in with the right password is `403 EMAIL_NOT_VERIFIED`. A
  confirmation link that is unknown, used or older than 24 hours is `404 TOKEN_INVALID`.
- An invitation link that is unknown, used, replaced, cancelled or older than 7 days is
  `404 INVITATION_INVALID`. Accepting it as another account is `403 INVITATION_EMAIL_MISMATCH`.
  Signing up from it when the email has a confirmed account is `409 ACCOUNT_EXISTS`.
- Inviting a member is `409 ALREADY_MEMBER`, and inviting an email with an open invitation is
  `409 ALREADY_INVITED` (`details.invitation_id`). The role must be one of viewer, editor and
  approver (`422`). An approver sends at most 20 invitation emails an hour.
- Only approvers invite, list, re-link, email, cancel, change roles and remove (`403` for others).
  Any member leaves with `DELETE .../members/{their own id}`. The last approver cannot leave, be
  removed or lower their own role: `409 LAST_APPROVER`. A stale role change is `409 MEMBER_CHANGED`.
- Emails are sent after the transaction commits (`application/emails.py`, through the
  `EmailSender` port; `infrastructure/email.py` has the SMTP adapter, the null one bound while
  email is off and an in-memory one for tests). An approver's failed send is `502 EMAIL_FAILED`;
  an invitation whose first email failed returns its link to copy instead (`email_sent: false`).
- While `EMAIL_ENABLED` is false (the default), invitations are shared by copied link. Inviting
  with `send_email: true` and emailing an invitation are `503 EMAIL_DISABLED` before anything is
  created, counted or replaced. Sign-up and confirmation resends are `503 EMAIL_DISABLED` too,
  for every address, rather than saying "check your email" when nothing could arrive; signing up
  from an invitation link still works, since the link proves the address. `GET /api/v1/config`
  (served by `apps/api`) tells the web app, which then hides the email choices.
- Each project action records one event through the `get_member_activity` port, which the
  composition root binds to `audit` (`member.invited`, `invitation.link_created`,
  `invitation.emailed`, `invitation.accepted`, `invitation.cancelled`, `member.roles_changed`,
  `member.removed`, `member.left`), with display and role names only. Refused actions record
  none. Sign-up is logged without the address.
- These routes keep their own state instead of an `Idempotency-Key`: a repeated invitation is
  `409 ALREADY_INVITED`, a repeated role change carries a stale revision, and a repeated removal
  finds no member.

In development the API sends email over SMTP to the local Mailpit inbox (`just mail`, read it at
http://localhost:8025): `.env.example` sets `EMAIL_ENABLED=true`, though the code's default is
off. The other settings are `APP_BASE_URL`, `EMAIL_FROM`, `SMTP_HOST`, `SMTP_PORT`,
`SMTP_USERNAME` and `SMTP_PASSWORD`.

## Accounts

`just seed` creates the Local Reviewer and one account per role on the demo project:
`viewer@scopesteps.local`, `editor@scopesteps.local` and `approver@scopesteps.local`. They get
the password in `SEED_ACCOUNT_PASSWORD`; `just setup` generates one in a local `.env` that has
none (`python -m scopesteps.api.local_env`) and leaves a value you set alone. Change it in `.env`
and re-run `just seed`. Without it the accounts exist but cannot sign in. Seeded accounts count
as confirmed. Anyone else signs up (above). There is no password reset or admin command.

The web app's sign-in screen and sign-out use the two endpoints above; see
`apps/web/src/features/README.md`.

## Not built yet

- **Sign-in and sign-out are not audited.** The audit vocabulary defines `user.signed_in` and
  `user.signed_out`, but nothing emits them. This is an open follow-up that needs a team
  decision, not just wiring: every audit event must name a project (`audit_events.project_id`
  is not nullable) and a sign-in belongs to none, and `audit` already depends on this module's
  client, so identity cannot simply call it.
- **Profile changes are not audited**, for the same reason as sign-in: a profile belongs to no
  project. SSPOC-49 asks for the event once the audit module exists; it waits on the same
  decision.
- Password reset and change, CAPTCHA, and the workspace and integration admin roles
  (ADR 0019). Under `AUTH_MODE=oidc` the provider handles password reset and single sign-on.

## Public interface

Other modules import only `scopesteps.identity.client`. Everything else is internal and
enforced by import-linter.

The client publishes the ids, `Role`, `Permission` and the permission table, `Actor`,
`ProjectAccess`, `MemberEvent` and
`MemberActivity`, and six FastAPI dependencies that the composition root binds:

| Dependency                    | Gives a route                                                            |
| ----------------------------- | ------------------------------------------------------------------------ |
| `get_actor`                   | The signed-in user, for routes that address no project                   |
| `get_project_access`          | The actor's role in the `project_id` of the path                         |
| `get_project_access_resolver` | The same for a project found from another resource                       |
| `get_memberships`             | `Memberships`: a user's role per project, and granting a role            |
| `get_member_activity`         | `MemberActivity`, bound to `audit`'s recorder (it builds on this module) |
| `get_waiting_by_role`         | `WaitingByRole`: what waits per role in a project, counted by `projects` |

A member's `waiting` in the members list is what waits in the project for their role, counted
by the same rules as their home page (`GET /me/work`), so the Team page and the home page never
disagree. Work waits on a role, not on a person: two editors show the same number. `joined_at`
is when the membership was granted; a role change keeps it.

`Memberships` performs no access check and writes in the request's transaction; `projects` uses
it to list a user's projects and to make a project's creator its approver. Each member holds
one role per project, and each role includes the ones below it. Modules never check a role name:
`ProjectAccess.require(Permission.X)` refuses with `403` and the roles that may, and
`PERMISSION_ROLES` is the one table that says which role each permission starts at (ADR 0024).

## Layout

| Path              | Contains                                                     |
| ----------------- | ------------------------------------------------------------ |
| `client.py`       | Published IDs and DTOs other modules use                     |
| `domain/`         | Entities, value objects, invariants and events. Pure Python. |
| `application/`    | Use cases and ports (repository/provider protocols)          |
| `infrastructure/` | SQLAlchemy tables and repositories, external adapters        |
| `http/`           | FastAPI router, request/response schemas, dependencies       |

Tables are prefixed `identity_` (ADR 0003): `identity_users`, `identity_memberships`,
`identity_sessions`, `identity_member_revisions`, `identity_email_tokens`,
`identity_invitations` and `identity_attempts`. `identity_users.idp_issuer` and `idp_subject`
(unique together, null until linked) say who a user is at the provider.
