import { useQueryClient } from '@tanstack/react-query';
import { useEffect } from 'react';
import { useNavigate } from 'react-router';

import type { SignedOutState } from '@/app/signedOutState';
import { clearSessionData } from '@/features/config';

/**
 * Where the identity provider sends people once they have signed out there and here (ADR 0034).
 * It drops everything cached for them and goes on to the landing page, which says so.
 */
export function SignedOutPage() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();

  useEffect(() => {
    clearSessionData(queryClient);
    const state: SignedOutState = { signedOut: true };
    void navigate('/', { replace: true, state });
  }, [navigate, queryClient]);

  return null;
}
