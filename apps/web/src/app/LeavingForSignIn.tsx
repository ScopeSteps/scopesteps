import { useEffect } from 'react';

import { AuthLayout } from '@/app/AuthLayout';
import { safeReturnPath } from '@/app/paths';
import { providerLoginUrl } from '@/features/identity';
import { browserLocation } from '@/lib/browserLocation';

/**
 * Sends the browser to the identity provider's sign-in, which returns to `returnTo` afterwards
 * (ADR 0033). It is a full navigation, so nothing cached survives for whoever signs in.
 */
export function LeavingForSignIn({ returnTo }: { returnTo: string }) {
  useEffect(() => {
    browserLocation.assign(providerLoginUrl(safeReturnPath(returnTo)));
  }, [returnTo]);

  return (
    <AuthLayout title="Sign in">
      <p role="status" className="text-muted">
        Taking you to sign in…
      </p>
    </AuthLayout>
  );
}
