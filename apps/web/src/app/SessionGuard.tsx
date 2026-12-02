import { useQueryClient } from '@tanstack/react-query';
import { useEffect } from 'react';
import { Navigate, Outlet, useLocation, useNavigate } from 'react-router';

import { LandingPage } from '@/app/landing/LandingPage';
import { LeavingForSignIn } from '@/app/LeavingForSignIn';
import { signInPath } from '@/app/paths';
import type { SignInState } from '@/app/SignInPage';
import { useAuthMode } from '@/features/config';
import { CURRENT_USER_KEY, useCurrentUser } from '@/features/identity';
import { ApiError } from '@/lib/apiError';
import { onSessionEnded } from '@/lib/sessionEvents';

/**
 * Keeps the app to signed-in users. At `/` a visitor with no session sees the landing page, and
 * a signed-in user their home page at the same address. Elsewhere, when `/me` finds no session,
 * it sends the user to sign in:
 * straight to the identity provider when the server uses one, otherwise to the sign-in form.
 * Either returns them here afterwards. When a later request finds the session gone, it opens
 * sign-in, which drops every cached response (and goes on to the provider when there is one).
 * While `/me` is loading the shell shows its loading states, never data; another error from
 * `/me` (the API is down) leaves the app in view, whose pages say what failed.
 */
export function SessionGuard() {
  const { error, isPending } = useCurrentUser();
  const mode = useAuthMode();
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const { pathname, search, hash } = useLocation();
  const here = `${pathname}${search}${hash}`;
  const atLanding = pathname === '/';

  useEffect(
    () =>
      onSessionEnded(() => {
        const wasSignedIn = queryClient.getQueryData(CURRENT_USER_KEY) !== undefined;
        if (atLanding && !wasSignedIn) {
          return;
        }
        const state: SignInState | null = wasSignedIn ? { sessionEnded: true } : null;
        void navigate(signInPath(here), { replace: true, state });
      }),
    [atLanding, here, navigate, queryClient],
  );

  if (atLanding && isPending) {
    // Neither the shell nor the landing page, so neither flashes before `/me` decides.
    return null;
  }
  if (error instanceof ApiError && error.status === 401) {
    if (atLanding) {
      return <LandingPage />;
    }
    if (mode === undefined) {
      return null;
    }
    return mode === 'oidc' ? (
      <LeavingForSignIn returnTo={here} />
    ) : (
      <Navigate to={signInPath(here)} replace />
    );
  }
  return <Outlet />;
}
