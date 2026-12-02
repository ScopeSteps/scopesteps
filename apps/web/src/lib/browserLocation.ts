let leaving = false;

// A page restored from the back-forward cache is a fresh start.
window.addEventListener('pageshow', () => {
  leaving = false;
});

function leave(go: () => void): void {
  if (leaving) {
    return;
  }
  leaving = true;
  go();
}

/**
 * Leaves the app by a full navigation: to the API's provider login, or to the provider's
 * sign-out. Only the first call counts until the page is shown again, so a request that finds
 * the session ended while sign-out is leaving cannot send the browser to sign-in instead. An
 * object, so tests can replace its methods with spies (jsdom cannot navigate).
 */
export const browserLocation = {
  /** Adds the next page to the history: Back returns here. */
  assign(url: string): void {
    leave(() => {
      window.location.assign(url);
    });
  },
  /**
   * Replaces this page in the history. For a page that only redirects, so Back from the next
   * page skips it instead of landing on it and being sent forward again.
   */
  replace(url: string): void {
    leave(() => {
      window.location.replace(url);
    });
  },
};
