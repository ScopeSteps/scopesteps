import { http, HttpResponse } from 'msw';

import { errorBody, REVIEWER } from '@/test/fixtures';
import { API, projectHandlers } from '@/test/handlers';
import { server } from '@/test/server';

/** The one password the mocked server accepts. Synthetic, like every fixture. */
export const PASSPHRASE = 'synthetic passphrase for tests';

export interface MockSession {
  signedIn: boolean;
  /** Every body sent to sign-in, in order. */
  signIns: unknown[];
  signOuts: number;
}

function isCredentials(body: unknown): body is { email: string; password: string } {
  return (
    typeof body === 'object' &&
    body !== null &&
    'email' in body &&
    typeof body.email === 'string' &&
    'password' in body &&
    typeof body.password === 'string'
  );
}

/**
 * A server with session sign-in over `projectHandlers()`: sign-in with `PASSPHRASE` starts the
 * session, sign-out ends it, and without one every other API route answers 401 as the API does.
 * Set `signedIn` to false to end the session behind the page's back.
 */
export function mockSession({ signedIn = false } = {}): MockSession {
  const session: MockSession = { signedIn, signIns: [], signOuts: 0 };
  server.use(
    http.post(`${API}/auth/sign-in`, async ({ request }) => {
      const body = await request.json();
      session.signIns.push(body);
      if (!isCredentials(body) || body.password !== PASSPHRASE) {
        return HttpResponse.json(
          errorBody('INVALID_CREDENTIALS', 'Email or password is incorrect'),
          { status: 401 },
        );
      }
      session.signedIn = true;
      return HttpResponse.json(REVIEWER);
    }),
    http.post(`${API}/auth/sign-out`, () => {
      session.signOuts += 1;
      session.signedIn = false;
      return new HttpResponse(null, { status: 204 });
    }),
    http.get(`${API}/config`, () =>
      HttpResponse.json({ auth_mode: 'session', email_enabled: true }),
    ),
    unauthenticatedWithout(session),
    ...projectHandlers(),
  );
  return session;
}

/** A sign-out address the mocked identity provider gives, as the API returns it. */
export const PROVIDER_LOGOUT_URL =
  'https://sample-tenant.us.auth0.com/oidc/logout?post_logout_redirect_uri=http%3A%2F%2Flocalhost%3A5173%2Fsigned-out&state=s';

export interface MockProviderSession {
  signedIn: boolean;
  logOuts: number;
}

/**
 * A server that signs people in through the identity provider (`AUTH_MODE=oidc`) over
 * `projectHandlers()`: the browser leaves for `/api/v1/auth/login`, so there is no sign-in route
 * to answer. Logging out ends the session and returns `PROVIDER_LOGOUT_URL`.
 */
export function mockProviderSession({ signedIn = false } = {}): MockProviderSession {
  const session: MockProviderSession = { signedIn, logOuts: 0 };
  server.use(
    http.get(`${API}/config`, () => HttpResponse.json({ auth_mode: 'oidc', email_enabled: true })),
    http.post(`${API}/auth/logout`, () => {
      session.logOuts += 1;
      session.signedIn = false;
      return HttpResponse.json({ logout_url: PROVIDER_LOGOUT_URL });
    }),
    unauthenticatedWithout(session),
    ...projectHandlers(),
  );
  return session;
}

function unauthenticatedWithout(session: { signedIn: boolean }) {
  return http.all(`${API}/*`, () =>
    session.signedIn
      ? undefined
      : HttpResponse.json(errorBody('UNAUTHENTICATED', 'Sign in to continue'), {
          status: 401,
        }),
  );
}
