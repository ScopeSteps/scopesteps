import { useQuery } from '@tanstack/react-query';
import type { QueryClient } from '@tanstack/react-query';

import { api, apiUrl } from '@/lib/api';
import { toApiError } from '@/lib/apiError';

export type AuthMode = 'local' | 'session' | 'oidc';

const AUTH_CONFIG_KEY = ['identity', 'config'] as const;

/**
 * How people sign in on this server: `oidc` sends them to the identity provider, `session`
 * shows the app's own sign-in form. Undefined until the API has said; it does not change while
 * the page is open. If the API cannot say, the form is shown, whose sign-in then explains.
 */
export function useAuthMode(): AuthMode | undefined {
  const { data, isError } = useQuery({
    queryKey: AUTH_CONFIG_KEY,
    queryFn: async () => {
      const { data, error, response } = await api.GET('/api/v1/config');
      if (error) {
        throw toApiError(error, response);
      }
      return data;
    },
    staleTime: Infinity,
  });
  return isError ? 'session' : data?.auth_mode;
}

/**
 * Drops every cached response, so nothing from one person's session reaches the next, except
 * how this server signs people in, which belongs to no one.
 */
export function clearSessionData(queryClient: QueryClient): void {
  queryClient.removeQueries({
    predicate: (query) =>
      query.queryKey.length !== AUTH_CONFIG_KEY.length ||
      query.queryKey.some((part, index) => part !== AUTH_CONFIG_KEY[index]),
  });
}

/**
 * The API route that sends the browser to the identity provider and back to `returnTo`, which
 * must already be a safe path in this app. `signUp` opens the provider's sign-up screen.
 */
export function providerLoginUrl(returnTo: string, { signUp = false } = {}): string {
  const query = new URLSearchParams();
  if (returnTo !== '/') {
    query.set('next', returnTo);
  }
  if (signUp) {
    query.set('screen', 'signup');
  }
  const search = query.toString();
  return apiUrl(`/api/v1/auth/login${search ? `?${search}` : ''}`);
}
