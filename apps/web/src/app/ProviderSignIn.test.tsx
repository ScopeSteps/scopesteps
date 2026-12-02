import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { MockInstance } from 'vitest';

import { browserLocation } from '@/lib/browserLocation';
import { expectNoAccessibilityViolations } from '@/test/axe';
import { BRIEF, PROJECT_ID, REVIEWER } from '@/test/fixtures';
import { API } from '@/test/handlers';
import { renderApp } from '@/test/renderApp';
import { server } from '@/test/server';
import { mockProviderSession, PROVIDER_LOGOUT_URL } from '@/test/session';

const SOURCES_URL = `/projects/${PROJECT_ID}/sources`;
const TOKEN = 'a-synthetic-link-token-for-tests-only';

function loginUrl(query = ''): string {
  return `${window.location.origin}/api/v1/auth/login${query}`;
}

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

describe('Signing in through the identity provider', () => {
  it('sends a signed-out visitor straight to the provider, returning to the page asked for', async () => {
    mockProviderSession();
    const deepLink = `${SOURCES_URL}?source=${BRIEF.id}#top`;
    renderApp(deepLink);

    await waitFor(() => {
      expect(replace).toHaveBeenCalledWith(
        loginUrl(`?${new URLSearchParams({ next: deepLink }).toString()}`),
      );
    });
    expect(screen.queryByRole('textbox', { name: 'Email' })).not.toBeInTheDocument();
    expect(screen.getByText('Taking you to sign in…')).toBeVisible();
  });

  it('goes back to the provider when the session ends, keeping the page', async () => {
    const session = mockProviderSession({ signedIn: true });
    renderApp(SOURCES_URL);
    expect(await screen.findAllByText(BRIEF.filename)).not.toHaveLength(0);

    session.signedIn = false;
    await userEvent.click(screen.getByRole('link', { name: 'Activity' }));

    await waitFor(() => {
      expect(replace).toHaveBeenCalledWith(
        loginUrl(`?next=${encodeURIComponent(`/projects/${PROJECT_ID}/activity`)}`),
      );
    });
  });

  it('opens the provider from the sign-in page instead of showing the form', async () => {
    mockProviderSession();
    renderApp('/sign-in?next=//evil.example');

    await waitFor(() => {
      expect(replace).toHaveBeenCalledWith(loginUrl());
    });
    expect(screen.queryByRole('button', { name: 'Sign in' })).not.toBeInTheDocument();
  });

  it('signs out here and at the provider from the account menu', async () => {
    const session = mockProviderSession({ signedIn: true });
    renderApp(SOURCES_URL);

    await userEvent.click(await screen.findByRole('button', { name: /Local Reviewer/ }));
    await userEvent.click(screen.getByRole('menuitem', { name: 'Sign out' }));

    await waitFor(() => {
      expect(assign).toHaveBeenCalledWith(PROVIDER_LOGOUT_URL);
    });
    expect(session.logOuts).toBe(1);
  });
});

describe('The signed-out page', () => {
  it('goes on to the landing page and confirms the sign-out with a toast, once', async () => {
    mockProviderSession();
    const router = renderApp('/signed-out');

    expect(await screen.findByText('You have signed out of ScopeSteps.')).toBeVisible();
    expect(router.state.location.pathname).toBe('/');
    // Cleared, so a reload does not say it again.
    await waitFor(() => {
      expect(router.state.location.state).toBeNull();
    });
    expect(screen.getByRole('heading', { level: 1, name: /asks before it guesses/ })).toBeVisible();
    await expectNoAccessibilityViolations();
    expect(assign).not.toHaveBeenCalled();
    expect(replace).not.toHaveBeenCalled();
  });
});

describe('The sign-in problem page', () => {
  it.each([
    ['NOT_INVITED', 'You need an invitation', ['Use another account']],
    ['EMAIL_NOT_VERIFIED', 'Confirm your email first', ['Try again', 'Use another account']],
    ['ACCOUNT_LINKED_ELSEWHERE', 'This email signs in another way', ['Use another account']],
    ['SIGN_IN_FAILED', 'Sign-in did not complete', ['Try again']],
    ['SOMETHING_NEW', 'Sign-in did not complete', ['Try again']],
  ])('explains %s and offers what helps', async (reason, title, actions) => {
    mockProviderSession();
    renderApp(`/sign-in-problem?reason=${reason}&next=/invite/${TOKEN}`);

    expect(await screen.findByRole('heading', { name: title })).toBeVisible();
    const offered = [...screen.getByRole('main').querySelectorAll('a, button')].map(
      (control) => control.textContent,
    );
    expect(offered).toEqual(actions);
    await expectNoAccessibilityViolations();
  });

  it('tries again through the provider, returning to the same page', async () => {
    mockProviderSession();
    renderApp(`/sign-in-problem?reason=EMAIL_NOT_VERIFIED&next=/invite/${TOKEN}`);

    const retry = await screen.findByRole('link', { name: 'Try again' });

    expect(retry).toHaveAttribute('href', loginUrl(`?next=%2Finvite%2F${TOKEN}`));
  });

  it('signs out at the provider to use another account', async () => {
    const session = mockProviderSession();
    renderApp('/sign-in-problem?reason=NOT_INVITED');

    await userEvent.click(await screen.findByRole('button', { name: 'Use another account' }));

    await waitFor(() => {
      expect(assign).toHaveBeenCalledWith(PROVIDER_LOGOUT_URL);
    });
    expect(session.logOuts).toBe(1);
  });
});

describe('Opening an invitation through the identity provider', () => {
  const offer = {
    project_id: PROJECT_ID,
    project_name: 'Study Room Booking',
    invited_by_name: 'Ann Approver',
    email: 'new.person@example.test',
    role: 'editor',
    expires_at: '2026-11-03T09:00:00Z',
  };

  it.each([
    [false, 'Create account to join', `?next=%2Finvite%2F${TOKEN}&screen=signup`],
    [true, 'Sign in to join', `?next=%2Finvite%2F${TOKEN}`],
  ])(
    'sends a signed-out person (has an account: %s) to the provider, then back here',
    async (hasAccount, action, query) => {
      mockProviderSession();
      server.use(
        http.get(`${API}/invitations/${TOKEN}`, () =>
          HttpResponse.json({ ...offer, has_account: hasAccount }),
        ),
      );
      renderApp(`/invite/${TOKEN}`);

      const link = await screen.findByRole('link', { name: action });

      expect(link).toHaveAttribute('href', loginUrl(query));
      expect(screen.queryByRole('textbox', { name: 'Name' })).not.toBeInTheDocument();
    },
  );

  it('asks someone signed in as another person to sign out at the provider', async () => {
    mockProviderSession({ signedIn: true });
    server.use(
      http.get(`${API}/invitations/${TOKEN}`, () =>
        HttpResponse.json({ ...offer, has_account: true }),
      ),
    );
    renderApp(`/invite/${TOKEN}`);

    expect(await screen.findByText(REVIEWER.email)).toBeVisible();
    await userEvent.click(screen.getByRole('button', { name: 'Sign out' }));

    await waitFor(() => {
      expect(assign).toHaveBeenCalledWith(PROVIDER_LOGOUT_URL);
    });
  });
});
