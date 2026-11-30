import { useMutation } from '@tanstack/react-query';

import { api } from '@/lib/api';
import { toApiError } from '@/lib/apiError';

/**
 * Ends the session on the server when people sign in through the identity provider, then calls
 * `onLoggedOut` with the provider's sign-out address, which the browser should open: the
 * provider signs the person out too and returns them to `/signed-out`.
 */
export function useLogOut(onLoggedOut: (logoutUrl: string) => void) {
  return useMutation({
    mutationFn: async () => {
      const { data, error, response } = await api.POST('/api/v1/auth/logout');
      if (error) {
        throw toApiError(error, response);
      }
      return data.logout_url;
    },
    onSuccess: onLoggedOut,
  });
}
