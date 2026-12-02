import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { MockInstance } from 'vitest';

import { browserLocation } from '@/lib/browserLocation';
import { expectNoAccessibilityViolations } from '@/test/axe';
import { renderApp } from '@/test/renderApp';
import { mockProviderSession, mockSession } from '@/test/session';

let assign: MockInstance<(url: string) => void>;
let replace: MockInstance<(url: string) => void>;

beforeEach(() => {
  window.localStorage.clear();
  assign = vi.spyOn(browserLocation, 'assign').mockImplementation(() => undefined);
  replace = vi.spyOn(browserLocation, 'replace').mockImplementation(() => undefined);
});

afterEach(() => {
  assign.mockRestore();
  replace.mockRestore();
});

function landingHeading() {
  return screen.findByRole('heading', { level: 1, name: /asks before it guesses/ });
}

describe('LandingPage', () => {
  it('shows a signed-out visitor at / the landing page, not sign-in', async () => {
    mockProviderSession();
    const router = renderApp('/');

    expect(await landingHeading()).toBeInTheDocument();
    expect(router.state.location.pathname).toBe('/');
    expect(assign).not.toHaveBeenCalled();
    expect(replace).not.toHaveBeenCalled();
    await expectNoAccessibilityViolations();
  });

  it('shows a signed-in user their home page at /, not the landing page', async () => {
    mockSession({ signedIn: true });
    renderApp('/');

    expect(await screen.findByRole('button', { name: /Local Reviewer/ })).toBeInTheDocument();
    expect(
      screen.queryByRole('heading', { name: /asks before it guesses/ }),
    ).not.toBeInTheDocument();
  });

  it('sends Sign in to the identity provider', async () => {
    mockProviderSession();
    renderApp('/');
    const nav = within(await screen.findByRole('navigation', { name: 'Main' }));

    await userEvent.click(nav.getByRole('link', { name: 'Sign in' }));

    await waitFor(() => {
      expect(replace).toHaveBeenCalledWith(`${window.location.origin}/api/v1/auth/login`);
    });
  });

  it('loads a YouTube player only when the visitor plays a video', async () => {
    mockProviderSession();
    renderApp('/');
    await landingHeading();
    expect(document.querySelector('iframe')).toBeNull();

    await userEvent.click(screen.getByRole('button', { name: 'Play The overview, 3:13' }));

    const player = screen.getByTitle('ScopeSteps video: The overview');
    expect(player).toHaveAttribute(
      'src',
      'https://www.youtube-nocookie.com/embed/i5LjT_S3FWo?autoplay=1&rel=0',
    );
  });

  it('moves between the steps with the arrow keys', async () => {
    mockProviderSession();
    renderApp('/');
    await landingHeading();
    const first = screen.getByRole('tab', { name: /Add your sources/ });

    first.focus();
    await userEvent.keyboard('{ArrowDown}');

    const second = screen.getByRole('tab', { name: /Say who is who/ });
    expect(second).toHaveAttribute('aria-selected', 'true');
    expect(second).toHaveFocus();
    expect(screen.getByRole('tabpanel')).toHaveTextContent(/match each speaker/);
  });
});
