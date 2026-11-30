import { useQuery } from '@tanstack/react-query';

import { api } from '@/lib/api';
import { toApiError } from '@/lib/apiError';

/** How the server is set up. It changes only when the API restarts. */
export function useAppConfig() {
  return useQuery({
    queryKey: ['config'],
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
