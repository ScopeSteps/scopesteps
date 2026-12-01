export const CHAT_ROUTE = '/projects/:projectId/chat';
export const BACKLOG_ROUTE = '/projects/:projectId/backlog';
export const CHANGES_ROUTE = '/projects/:projectId/changes';
export const SOURCES_ROUTE = '/projects/:projectId/sources';
export const PEOPLE_ROUTE = '/projects/:projectId/people';
export const TEAM_ROUTE = '/projects/:projectId/team';
export const DASHBOARD_ROUTE = '/projects/:projectId/dashboard';
export const ACTIVITY_ROUTE = '/projects/:projectId/activity';
export const DISCUSSION_ROUTE = '/projects/:projectId/discussion';

export function chatPath(projectId: string): string {
  return `/projects/${projectId}/chat`;
}

export function backlogPath(projectId: string): string {
  return `/projects/${projectId}/backlog`;
}

export function sourcesPath(projectId: string): string {
  return `/projects/${projectId}/sources`;
}

export function activityPath(projectId: string): string {
  return `/projects/${projectId}/activity`;
}

export function discussionPath(projectId: string): string {
  return `/projects/${projectId}/discussion`;
}

/** Opens Project settings over the page; its value names the section to show first. */
export const PROJECT_SETTINGS_PARAM = 'project-settings';

/** The Backlog page with Project settings open at the Jira connection. */
export function jiraSettingsPath(projectId: string): string {
  return `${backlogPath(projectId)}?${PROJECT_SETTINGS_PARAM}=jira`;
}

export const THREAD_PARAM = 'thread';
export const COMMENT_PARAM = 'comment';

/** The Discussion page with one thread opened, and one comment in it highlighted if given. */
export function threadPath(projectId: string, threadId: string, commentId?: string): string {
  const query = new URLSearchParams({ [THREAD_PARAM]: threadId });
  if (commentId) {
    query.set(COMMENT_PARAM, commentId);
  }
  return `${discussionPath(projectId)}?${query.toString()}`;
}

export const DISCUSSION_PARAM = 'discussion';

/** The chat with its change request box filled from a discussion. */
export function requestChangePath(projectId: string, threadId: string): string {
  return `${chatPath(projectId)}?${new URLSearchParams({ [DISCUSSION_PARAM]: threadId }).toString()}`;
}

export function changesPath(projectId: string): string {
  return `/projects/${projectId}/changes`;
}

export const CHANGE_REQUEST_PARAM = 'request';

/** The Change requests page with one request brought into view. */
export function changeRequestPath(projectId: string, changeRequestId: string): string {
  return `${changesPath(projectId)}?${new URLSearchParams({ [CHANGE_REQUEST_PARAM]: changeRequestId }).toString()}`;
}

const PROJECT_PAGE = /^\/projects\/[^/]+\/([^/]+)/;

/**
 * The same page in another project, or its chat when the page belongs to no project. The query
 * string is dropped: the run or version it names belongs to the project being left.
 */
export function switchProjectPath(pathname: string, projectId: string): string {
  const page = PROJECT_PAGE.exec(pathname)?.[1];
  return page ? `/projects/${projectId}/${page}` : chatPath(projectId);
}

export const SIGN_IN_ROUTE = '/sign-in';
export const SIGN_UP_ROUTE = '/sign-up';
export const VERIFY_EMAIL_ROUTE = '/verify-email/:token';
export const INVITE_ROUTE = '/invite/:token';
// Where the identity provider returns people after signing out, and where a sign-in through it
// ends when it cannot complete. The API names both (ADR 0034).
export const SIGNED_OUT_ROUTE = '/signed-out';
export const SIGN_IN_PROBLEM_ROUTE = '/sign-in-problem';
const NOT_A_RETURN_PATH = [SIGN_IN_ROUTE, SIGN_UP_ROUTE, SIGNED_OUT_ROUTE, SIGN_IN_PROBLEM_ROUTE];

export function invitePath(token: string): string {
  return `/invite/${token}`;
}

const RETURN_PARAM = 'next';
// Only for parsing: a return path must resolve to this origin to be followed.
const PARSE_ORIGIN = 'https://scopesteps.invalid';

/** The sign-in page, remembering the page to return to afterwards. */
export function signInPath(returnTo?: string): string {
  if (returnTo === undefined || safeReturnPath(returnTo) === '/') {
    return SIGN_IN_ROUTE;
  }
  return `${SIGN_IN_ROUTE}?${new URLSearchParams({ [RETURN_PARAM]: returnTo }).toString()}`;
}

export function returnPathParam(search: URLSearchParams): string {
  return safeReturnPath(search.get(RETURN_PARAM));
}

/**
 * A path in this app, or `/` for anything else, so a crafted sign-in link cannot send the user
 * to another site (`//evil.example`, `https://…`) or back to a sign-in or sign-out page.
 */
export function safeReturnPath(raw: string | null): string {
  if (raw?.startsWith('/') !== true) {
    return '/';
  }
  let url: URL;
  try {
    url = new URL(raw, PARSE_ORIGIN);
  } catch {
    return '/';
  }
  if (url.origin !== PARSE_ORIGIN || NOT_A_RETURN_PATH.includes(url.pathname)) {
    return '/';
  }
  return `${url.pathname}${url.search}${url.hash}`;
}

export function peoplePath(projectId: string): string {
  return `/projects/${projectId}/people`;
}

export function dashboardPath(projectId: string): string {
  return `/projects/${projectId}/dashboard`;
}

export function teamPath(projectId: string): string {
  return `/projects/${projectId}/team`;
}

/** Sign-in for a known address, returning to `returnTo` afterwards. */
export function signInFor(email: string, returnTo: string): string {
  return `${SIGN_IN_ROUTE}?${new URLSearchParams({ [RETURN_PARAM]: returnTo, email }).toString()}`;
}
