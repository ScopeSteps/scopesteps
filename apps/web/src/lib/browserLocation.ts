let leaving = false;

// A page restored from the back-forward cache is a fresh start.
window.addEventListener('pageshow', () => {
  leaving = false;
});

/**
 * Leaves the app by a full navigation: to the API's provider login, or to the provider's
 * sign-out. Only the first call counts until the page is shown again, so a request that finds
 * the session ended while sign-out is leaving cannot send the browser to sign-in instead. An
 * object, so tests can replace `assign` with a spy (jsdom cannot navigate).
 */
export const browserLocation = {
  assign(url: string): void {
    if (leaving) {
      return;
    }
    leaving = true;
    window.location.assign(url);
  },
};
