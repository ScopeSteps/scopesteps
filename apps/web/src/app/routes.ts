import type { RouteObject } from 'react-router';

import { ActivityPage } from '@/app/ActivityPage';
import { BacklogPage } from '@/app/BacklogPage';
import { ChangeRequestsPage } from '@/app/ChangeRequestsPage';
import { ChatPage } from '@/app/ChatPage';
import { DashboardPage } from '@/app/DashboardPage';
import { DiscussionPage } from '@/app/DiscussionPage';
import { HomePage } from '@/app/HomePage';
import { InvitePage } from '@/app/InvitePage';
import { NotFoundPage } from '@/app/NotFoundPage';
import {
  ACTIVITY_ROUTE,
  BACKLOG_ROUTE,
  CHANGES_ROUTE,
  CHAT_ROUTE,
  DISCUSSION_ROUTE,
  INVITE_ROUTE,
  PEOPLE_ROUTE,
  SIGN_IN_PROBLEM_ROUTE,
  SIGN_IN_ROUTE,
  SIGN_UP_ROUTE,
  SIGNED_OUT_ROUTE,
  SOURCES_ROUTE,
  TEAM_ROUTE,
  DASHBOARD_ROUTE,
  VERIFY_EMAIL_ROUTE,
} from '@/app/paths';
import { PeoplePage } from '@/app/PeoplePage';
import { TeamPage } from '@/app/TeamPage';
import { SessionGuard } from '@/app/SessionGuard';
import { AppShell } from '@/app/shell/AppShell';
import { SignedOutPage } from '@/app/SignedOutPage';
import { SignInPage } from '@/app/SignInPage';
import { SignInProblemPage } from '@/app/SignInProblemPage';
import { SignUpPage } from '@/app/SignUpPage';
import { SourcesPage } from '@/app/SourcesPage';
import { VerifyEmailPage } from '@/app/VerifyEmailPage';

/**
 * Signing in, creating an account, confirming its email, opening an invitation and the pages a
 * sign-in through the identity provider ends on stand alone, without a session; every other page
 * needs one and renders inside the shell. `handle.title` is the heading in the top bar.
 */
export const routes: RouteObject[] = [
  { path: SIGN_IN_ROUTE, Component: SignInPage },
  { path: SIGN_UP_ROUTE, Component: SignUpPage },
  { path: VERIFY_EMAIL_ROUTE, Component: VerifyEmailPage },
  { path: INVITE_ROUTE, Component: InvitePage },
  { path: SIGNED_OUT_ROUTE, Component: SignedOutPage },
  { path: SIGN_IN_PROBLEM_ROUTE, Component: SignInProblemPage },
  {
    Component: SessionGuard,
    children: [
      {
        Component: AppShell,
        children: [
          { path: '/', Component: HomePage, handle: { title: 'ScopeSteps' } },
          { path: CHAT_ROUTE, Component: ChatPage, handle: { title: 'Chat' } },
          {
            path: BACKLOG_ROUTE,
            Component: BacklogPage,
            handle: { title: 'Backlog' },
          },
          {
            path: CHANGES_ROUTE,
            Component: ChangeRequestsPage,
            handle: { title: 'Change requests' },
          },
          {
            path: DISCUSSION_ROUTE,
            Component: DiscussionPage,
            handle: { title: 'Discussion' },
          },
          {
            path: SOURCES_ROUTE,
            Component: SourcesPage,
            handle: { title: 'Sources' },
          },
          {
            path: PEOPLE_ROUTE,
            Component: PeoplePage,
            handle: { title: 'People' },
          },
          {
            path: DASHBOARD_ROUTE,
            Component: DashboardPage,
            handle: { title: 'Dashboard' },
          },
          {
            path: TEAM_ROUTE,
            Component: TeamPage,
            handle: { title: 'Team' },
          },
          {
            path: ACTIVITY_ROUTE,
            Component: ActivityPage,
            handle: { title: 'Activity' },
          },
          { path: '*', Component: NotFoundPage, handle: { title: 'Page not found' } },
        ],
      },
    ],
  },
];
