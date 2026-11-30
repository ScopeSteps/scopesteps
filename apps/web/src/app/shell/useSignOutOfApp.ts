import { useNavigate } from 'react-router';

import { SIGN_IN_ROUTE } from '@/app/paths';
import { useAuthMode } from '@/features/config';
import { useLogOut, useSignOut } from '@/features/identity';
import { browserLocation } from '@/lib/browserLocation';

/**
 * Signs out with no page to return to: the user chose to leave. With the app's own sign-in it
 * opens sign-in; with the identity provider it signs out there too, by a full navigation that
 * leaves nothing cached, and ends on `/signed-out`.
 */
export function useSignOutOfApp() {
  const navigate = useNavigate();
  const mode = useAuthMode();
  const signOut = useSignOut(() => {
    void navigate(SIGN_IN_ROUTE, { replace: true });
  });
  const logOut = useLogOut((logoutUrl) => {
    browserLocation.assign(logoutUrl);
  });
  return mode === 'oidc' ? logOut : signOut;
}
