import { useQueryClient } from '@tanstack/react-query';
import { useEffect } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router';

import { AuthLayout } from '@/app/AuthLayout';
import { LeavingForSignIn } from '@/app/LeavingForSignIn';
import { returnPathParam, SIGN_UP_ROUTE } from '@/app/paths';
import { Banner } from '@/components/Banner';
import { clearSessionData, useAuthMode } from '@/features/config';
import { SignInForm } from '@/features/identity';

/** Navigation state set when a request found the session gone, to say why sign-in is back. */
export interface SignInState {
  sessionEnded: true;
}

function isSignInState(state: unknown): state is SignInState {
  return typeof state === 'object' && state !== null && 'sessionEnded' in state;
}

/**
 * The page a signed-out visitor sees. It stands outside the shell: nothing to navigate yet.
 * When the server signs people in through the identity provider, it sends them there instead.
 */
export function SignInPage() {
  const [search] = useSearchParams();
  const mode = useAuthMode();
  const returnTo = returnPathParam(search);

  if (mode === undefined) {
    return (
      <AuthLayout title="Sign in">
        <p role="status" className="text-muted">
          Loading…
        </p>
      </AuthLayout>
    );
  }
  if (mode === 'oidc') {
    return <LeavingForSignIn returnTo={returnTo} />;
  }
  return <PasswordSignIn returnTo={returnTo} initialEmail={search.get('email') ?? ''} />;
}

function PasswordSignIn({ returnTo, initialEmail }: { returnTo: string; initialEmail: string }) {
  const navigationState: unknown = useLocation().state;
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  // Whoever arrives here, by signing out, an ended session or a link, leaves nothing behind for
  // the next user. The signed-in pages are gone by now, so nothing asks for it again.
  useEffect(() => {
    clearSessionData(queryClient);
  }, [queryClient]);

  return (
    <AuthLayout
      title="Sign in"
      intro="Scope projects with an agent whose work you can check."
      footer={
        <>
          New to ScopeSteps?{' '}
          <Link className="font-semibold text-accent-ink underline" to={SIGN_UP_ROUTE}>
            Create an account
          </Link>
        </>
      }
    >
      {isSignInState(navigationState) && (
        <Banner tone="warn" role="status">
          Your session has ended. Sign in again to continue.
        </Banner>
      )}
      <SignInForm
        initialEmail={initialEmail}
        onSignedIn={() => {
          void navigate(returnTo, { replace: true });
        }}
      />
    </AuthLayout>
  );
}
