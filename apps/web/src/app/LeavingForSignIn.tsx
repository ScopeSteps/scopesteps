import { useEffect } from 'react';

import { AuthLayout } from '@/app/AuthLayout';
import { safeReturnPath } from '@/app/paths';
import { providerLoginUrl } from '@/features/identity';
import { browserLocation } from '@/lib/browserLocation';

/**
 * Sends the browser to the identity provider's sign-in, which returns to `returnTo` afterwards
 * (ADR 0034). It is a full navigation, so nothing cached survives for whoever signs in. It
 * replaces this page in the history, so Back from the provider returns to the page before.
 */
export function LeavingForSignIn({ returnTo }: { returnTo: string }) {
  useEffect(() => {
    browserLocation.replace(providerLoginUrl(safeReturnPath(returnTo)));
  }, [returnTo]);

  return (
    <AuthLayout title="Sign in">
      <p role="status" className="text-muted">
        Taking you to sign in…
      </p>
    </AuthLayout>
  );
}
