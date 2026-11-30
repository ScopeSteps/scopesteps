import { apiUrl } from '@/lib/api';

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
