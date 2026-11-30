import { useQuery } from '@tanstack/react-query';
import type { QueryClient } from '@tanstack/react-query';

import { api } from '@/lib/api';
import { toApiError } from '@/lib/apiError';

const CONFIG_KEY = ['config'] as const;

/** How the server is set up. It changes only when the API restarts. */
export function useAppConfig() {
  return useQuery({
    queryKey: CONFIG_KEY,
    queryFn: async () => {
      const { data, error, response } = await api.GET('/api/v1/config');
      if (error) {
        throw toApiError(error, response);
      }
      return data;
    },
    staleTime: Infinity,
  });
}

/**
 * Whether the server sends email. False until the answer arrives and when it fails, so the app
 * never offers an email the server would refuse.
 */
export function useEmailEnabled(): boolean {
  return useAppConfig().data?.email_enabled === true;
}

export type AuthMode = 'local' | 'session' | 'oidc';

/**
 * How people sign in: `oidc` sends them to the identity provider, `session` shows the app's own
 * sign-in form. Undefined until the API has said. If it cannot say, the form is shown, whose
 * sign-in then explains.
 */
export function useAuthMode(): AuthMode | undefined {
  const { data, isError } = useAppConfig();
  return isError ? 'session' : data?.auth_mode;
}

/**
 * Drops every cached response, so nothing from one person's session reaches the next, except
 * how the server is set up, which belongs to no one.
 */
export function clearSessionData(queryClient: QueryClient): void {
  queryClient.removeQueries({ predicate: (query) => query.queryKey[0] !== CONFIG_KEY[0] });
}
