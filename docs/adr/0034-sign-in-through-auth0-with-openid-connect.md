# 0034. Sign-in through Auth0 with OpenID Connect

- Status: Accepted
- Date: 2026-11-30

## Context

ScopeSteps is about to be hosted for a few invited people. The password sign-in of
[ADR 0007](0007-password-sign-in-and-server-side-sessions.md) is not ready for that: nothing limits
guesses, there is no password reset, MFA or passkeys, and we would own password storage and the
confirmation emails. ADR 0007 left single sign-on for later; open sign-up
([ADR 0019](0019-accounts-invitations-and-project-roles.md)) also lets anyone in, while the hosted
trial is for invited people only.

What is good in the current design should stay: every module route checks the actor, every
project action checks permissions, the session is a server-side row named by an HttpOnly
`__Host-` cookie, and the cross-site guard refuses forged posts.

We compared Auth0 and WorkOS on their vendor pages (2026-11-28). Both have a free tier large
enough. Auth0's normal path for a web app's own login is standard OpenID Connect, with PKCE and
RP-initiated logout (`end_session_endpoint` in discovery). WorkOS's documented path is its own
SDK. Standard OIDC keeps the provider replaceable by settings.

For a browser app, the OAuth 2.0 for Browser-Based Applications BCP (RFC 10017, section 6.1)
describes a backend-for-frontend: the server runs the flow and keeps the tokens, the browser
keeps only an HttpOnly cookie. An SDK in React would put tokens in browser JavaScript and need
JWT checks on every request. Posting our own password form to the provider is not allowed: RFC
9700 says the resource owner password credentials grant "MUST NOT be used".

## Decision

**Auth0, through standard OpenID Connect, with our backend as the backend-for-frontend.**

- A third `AUTH_MODE`, `oidc`, beside `session` and `local`. Its settings are `OIDC_ISSUER`,
  `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, `OIDC_REDIRECT_URL` and `OIDC_STATE_SECRET`, all
  required in that mode; the API refuses to start without them, and its errors never repeat a
  value. The Auth0 application is a Regular Web Application: a confidential client with a client
  secret, the Authorization Code grant only, RS256, OIDC Conformant. Login is Auth0's hosted page;
  there is no Auth0 SDK in the web app.
- The flow: `GET /api/v1/auth/login?next=<page>` redirects to the provider with Authorization
  Code + PKCE (S256), a `state` and a `nonce`. These three, and `next`, travel in a short-lived
  (15 minutes) HMAC-signed, HttpOnly, `SameSite=Lax` cookie, not in a server-side store. `next`
  must be a path in the web app; anything else becomes `/`, so the login cannot be used as an
  open redirect. `GET /api/v1/auth/callback` checks the state against the cookie, exchanges the
  code with the verifier, and checks the ID token: its RS256 signature against the provider's
  published keys, `iss`, `aud`, `exp` and `nonce`. Authlib checks the claims and computes the
  PKCE challenge; joserfc, Authlib's JOSE library, checks the signature. Discovery is read at
  the first sign-in, so the API starts while the provider is down.
- **After the callback, nothing about sessions changes.** The callback creates the same
  server-side session and cookie as a password sign-in (ADR 0007), so `get_current_actor`, roles,
  permissions and the cross-site guard are unchanged. The provider's access and refresh tokens are
  not kept.
- **People are found by `(iss, sub)`, never by email** (`identity_users.idp_issuer` and
  `idp_subject`, unique together). On a person's first sign-in through the provider, an email the
  provider has verified (`email_verified` is JSON `true`) links the existing account with that
  email, unless that account is already linked to another subject. The local accounts are
  synthetic, so no passwords move. Linking clears the account's password, so it signs in only
  through the provider; an account whose email nobody had confirmed also takes the provider's
  name, so whoever pre-registered that address keeps no password or name on it.
- **Invite-only.** A verified email with no account is let in only while some project has an open
  invitation for it; the callback then creates the account, already confirmed. Anyone else is
  refused, so a sign-up at Auth0 alone never reaches the app. Auth0 sign-ups stay on, since
  invited people create their account there. The invitation page sends a person without an
  account to login with `screen_hint=signup`, and back to the invitation, which they then accept
  as today. Auth0 lets people sign in before they confirm their email, so the backend checks
  `email_verified` itself.
- **The first people.** An empty server has nobody to invite anyone, so the emails in
  `OIDC_SIGN_UP_ALLOWED_EMAILS` may also sign up without an invitation (still with a verified
  email). They start with no projects and create their own, becoming its Approver; everyone else
  comes by invitation. The list is personal data, so it is set in the host, never committed.
- A refused callback redirects to the web app's `/sign-in-problem?reason=<code>&next=<page>`,
  with one of `NOT_INVITED`, `EMAIL_NOT_VERIFIED`, `ACCOUNT_LINKED_ELSEWHERE` and
  `SIGN_IN_FAILED`. The last covers a stale or forged callback, a refusal by the provider and a
  token that fails a check; its cause is logged, never shown.
- **No "Continue" button.** On a `401` the web app sends the browser straight to the login route,
  which returns to the page asked for. `GET /api/v1/config` tells the web app the mode
  (`auth_mode`) before anyone signs in.
- **Sign-out.** `POST /api/v1/auth/logout` ends our session, clears the cookie and returns
  `logout_url`: the provider's `end_session_endpoint` with `id_token_hint`,
  `post_logout_redirect_uri` (`<APP_BASE_URL>/signed-out`) and a `state`. The browser goes
  there, and the provider returns it to the web app's `/signed-out` page. Auth0's logout
  confirmation stays on. RP-Initiated Logout 1.0 lets the provider skip asking the person only
  when it receives a hint; turning confirmation off would let any link sign a person out.
  `logout_hint` would also work at Auth0 but is left to each provider to define. So the ID token
  from the sign-in is kept in a nullable `identity_sessions.idp_id_token` column, used for
  nothing else, never sent to the browser, and deleted with the session row.
- While `AUTH_MODE=oidc`, password sign-in, sign-up, confirmation links and invited sign-up
  answer `503 SIGN_IN_DISABLED`, since they would bypass the provider and the invitation gate.
  They stay in the code and work as before under `AUTH_MODE=session`, until a later change
  removes them. `local` stays for the test suite.

## Consequences

- Guess limits, password reset, MFA (if the free plan includes it), passkeys, password storage and the
  verification emails move to Auth0. Before real people join, Auth0 needs its own SMTP provider
  and our own Google keys; its built-in ones are for testing.
- Sessions, roles and permissions need no change; every check that reads the actor keeps working.
- The provider is replaceable by settings with any conformant OIDC provider that publishes an
  `end_session_endpoint`. `screen_hint=signup` is Auth0's; others ignore it.
- Signing out also needs a round trip to the provider. When the provider cannot be reached, our
  session still ends and `logout_url` is `/signed-out` itself, but the provider's own session
  stays, so the next login may not ask for a password.
- Concurrent logins in two tabs of one browser share the one pending sign-in cookie: the earlier
  tab's callback fails with `SIGN_IN_FAILED`, and trying again works.
- The local database is reset, or accounts link by verified email at their first sign-in.
- Hosting must still add security headers and trusted-proxy settings; that is the hosting work,
  not this decision.
- Out of scope, unchanged from ADR 0007: audit events for sign-in and sign-out, and ending a
  person's other sessions.

## Note (2026-12-01): signed out lands on the landing page

The provider still returns people to `/signed-out`, so the registered logout URL does not change.
That page now drops everything cached and goes on to the public landing page at `/`, where a
toast says "You have signed out of ScopeSteps." Before, it was a card with a "Sign in again" button, and
nothing else to do. Returning to the home page after sign-out is what most web products do.
Every page outside the app also links its ScopeSteps brand to `/`.
