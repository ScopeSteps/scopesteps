import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

/**
 * Network mock for tests. Add per-test handlers with `server.use(...)`. The shell asks which
 * model the agent uses on every page; by default it is a live one. People sign in with the app's
 * own form unless a test says otherwise (`mockProviderSession`), and the server sends email
 * unless a test answers `/config` with `email_enabled: false`.
 */
export const server = setupServer(
  http.get('*/api/v1/agent/model', () =>
    HttpResponse.json({
      profile_id: 'claude-mix-v1',
      profile_hash: 'test-hash',
      models: [],
      model_id: null,
      replay: false,
    }),
  ),
  http.get('*/api/v1/config', () =>
    HttpResponse.json({ auth_mode: 'session', email_enabled: true }),
  ),
);
