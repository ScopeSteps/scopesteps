import { useQueryClient } from '@tanstack/react-query';
import { useEffect } from 'react';

import { AuthLayout } from '@/app/AuthLayout';
import { SIGN_IN_ROUTE } from '@/app/paths';
import { ButtonLink } from '@/components/ButtonLink';
import { clearSessionData } from '@/features/identity';

/**
 * Where the identity provider sends people once they have signed out there and here (ADR 0033).
 * Sign-in goes on to the provider by itself.
 */
export function SignedOutPage() {
  const queryClient = useQueryClient();

  useEffect(() => {
    clearSessionData(queryClient);
  }, [queryClient]);

  return (
    <AuthLayout title="You have signed out" intro="You are signed out of ScopeSteps.">
      <ButtonLink variant="primary" to={SIGN_IN_ROUTE}>
        Sign in again
      </ButtonLink>
    </AuthLayout>
  );
}
