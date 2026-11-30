# Features

One folder per backend module, named in kebab-case: `projects/`, `sources/`, `evidence/`,
`backlog/`, `change-control/`, `agent-runs/`, `activity/` (the audit feed), `discussions/`,
`notifications/` (the bell and email choices), `jira/` (`jira_integration`). Create a folder when its first screen is built.

Today: `agent-runs/` (the chat: the project's stored conversation paged by cursor, with user
messages, cited replies, questions answered or changed from the composer, decisions and run
events; the composer with the API's length limit, the Talk it through and Request a change choice (once a baseline is approved) and Stop; messages
not yet stored kept per tab in session storage to retry with the same `Idempotency-Key`; and the
run details; after a change request, the agent's analysis, the change run's questions, the
candidate's scope-decision cards and, once an approver decides, the `change.approved` or
`change.rejected` event, the one place the thread tells the outcome; a run that stops working
reloads the project's scope state and versions before its new state shows; a question skipped
in the chat and answered on the backlog shows that answer; a draft written in steps shows its
outline step and "Writing epic N of M" in the chat and on the Backlog; and the coverage panel the
Backlog shows for a version an initial run wrote: confirmed requirements covered by a story, and
each uncovered one with its quotes, which open the evidence sheet), `backlog/` (a version with
its evidence sheet and the version selector over the project's whole history; epics that
collapse and expand with their story counts, and a search over story, epic and task text; each
story's tasks in order, labelled "Suggested by AI" where the agent wrote them, with a flagged
task's reason in plain words; on a draft, editing, suggestion review, decision answers and the
approve modal, and for an editor, Suggest tasks on a story and Suggest tasks for all stories,
which start a task-suggestion run the Backlog page advances and reloads the draft after each
batch, accepting or deleting each suggested task, and adding, rewording, reordering and
deleting tasks as one edit; on an approved version, who
approved it and when, and the export modal; on a change candidate in review, its stable ids,
added, changed and removed tags from the server's change set, the Changes only filter, the
exclusion removed if reversed, the scope-decision card an approver answers, and Reject and
Approve as vN, which reuses the approve modal with a "Scope decision made" check, stays disabled
until the scope decision is made and leaves only Reject after a keep; an approver's answers to the candidate's other open
decisions, while everyone else sees who must answer; a rejected candidate named as one and linked to its change request; and the
comparison
of two approved versions that the Change requests page shows), `change-control/` (the project's
change requests, paged by cursor, each with its status, requester, base version, summary and
outcome (an approved one names its version), the change set and request behind a candidate, and
the impact panel: the server's before-and-after figures as a summary, a chart and text, shown on
each change request, on the Backlog for a candidate in review and, as the summary, in the chat), `sources/` (the sources table, source viewer with
removal, Upload new version (a file the same as the current version changes nothing and says so), the
source's versions newest first, earlier ones opened read-only, the Add a source modal and its several-file picker, which New project step 2 reuses and
which takes dropped files and shows a server refusal next to the file it names, and the cited
passages other features show with their PDF page or transcript time), `identity/` (the user, their role and what it allows, the
names of the project's members, which name every reviewer, the Profile settings form that saves
name, job title and about text to `PATCH /me` and keeps nothing in browser storage, the sign-in
and sign-up forms, confirmation resends, sign-out, the invitation queries and the member and
invitation commands), `projects/` (the project list and detail; the Dashboard page: the server's figures as tiles
that open the page behind each, with a meter for requirement coverage, who things wait on, the
questions waiting longest, change requests by status and the approved versions in order, and
what to do first on a project with no sources; the switcher menu, the New
project modal and Project settings with its limits and its Members panel: approvers invite by
email or link with one role, copy, re-send or cancel pending invitations, change a member's role
and remove members; everyone sees the role tags and may leave; the server judges every action,
keeping at least one approver; the same list is the Team page, which also gives each role's
plain explanation, when each member joined and what waits on their role), and the
People page: the people the sources name with their corrections, confirmed rights and evidence
sheet), `discussions/` (threads on an epic or story, opened from the speech bubble with its open
count on each backlog row, and the Discussion page with General discussion and every thread,
filtered Open, Resolved or All: start a thread, reply, edit or delete your own comment after
confirming, resolve and reopen where the role allows; each thread shows the initials of the people in it
(who wrote, was mentioned or follows) and a "People in this discussion" list with what each did,
"Left the project" for former members, and your own follow and stop-following switch; comments are plain text with links, an
unsent comment is kept per tab, and a 409 offers a reload), `jira/` (the Jira section of Project
settings: connect, reconnect, test and disconnect for an Approver, with why to use a separate
Jira account, an optional token expiry date, "Connected as" and a warning 14 days before the
token expires or a stop message with Reconnect once it expired or Jira refused it; automatic
publishing and who may publish; on the current approved version, Publish to Jira with the
server's preview of what is created, updated and closed, the publish's progress while the
server sends it, and its failed items with a retry; the "Also publish to Jira" checkbox the
approve modal shows while Jira is connected; and each published epic, story and task's Jira
key, linking to the issue), `health/` and `config/` (how the server is set up, from `GET /config`: while it sends no email, the email notification choices, the "Email the invitation" box and Resend email are hidden and invitations are shared by link).

Each feature exposes its public components and hooks through `index.ts`. Other features and
`app/` import only from that file; ESLint enforces this.

## What a feature builds on

- **The shell** (`src/app/shell/`) frames every page: sidebar, top bar with the page title, the
  status chip and the "next step" pill. A feature renders the content of a page, never its own
  page chrome, `<main>` or `<h1>`; start at `<h2>`. A page wraps its features in `PageBody`,
  except the chat, which fills the page so its composer stays at the bottom.
- **Shared components** (`src/components/`): `Button`, `ButtonLink`, `IconButton`, `Tag`,
  `DiffTag` (added, changed, removed), `Badge`, `CitationChip`, `Card`, `Banner`, `EmptyState`,
  `SegmentedControl`, `Select`, `Modal`, `SideSheet`, `ToastProvider` with `useToast`, `Avatar`,
  `Icon`. Extend one rather than restyling a copy.
- **Design tokens** (`src/index.css`): colours exist only as token classes such as
  `bg-surface`, `text-muted` and `border-line`. The Tailwind palette is switched off, so
  `text-gray-600` produces nothing.

A new screen joins the sidebar (`src/app/shell/ProjectNav.tsx`) and the routes
(`src/app/routes.ts`) in the pull request that delivers its API, not before.

The project in view is the id in the URL (`/projects/{id}/...`), never browser storage, so a
refresh or a shared link opens the same project. The switcher keeps the page and drops its query
string, which names a run or version of the project being left. Anyone signed in may create a
project and becomes its approver, so New project is offered to viewers too; renaming needs the
`rename_project` permission, and Project settings is read-only for anyone else.

Every control appears only when the user's role in that project allows it, read with
`useCan(projectId, permission)` from `identity/` from the permissions `GET /me` reports
([ADR 0024](../../../../docs/adr/0024-one-ordered-role-per-project-member.md)); the app never
decides from a role name. Uploading or removing a source needs `manage_sources`; starting,
answering, skipping or stopping a run `use_agent`; editing a draft and answering its decisions
`edit_backlog`; correcting a person or confirming their rights `manage_people`; approving a
draft, or approving or rejecting a change candidate, `decide_versions`. An approver holds every
permission an editor does. A
change candidate's scope decision is answered only by an approver
([ADR 0011](../../../../docs/adr/0011-change-requests-and-stable-id-change-sets.md)); everyone
else sees that it waits for an Approver.
Exporting an approved version, reading the version history and comparing two versions are open
to every member, viewers included. A comparison is always the server's, by stable ids; the page
never compares two versions itself. The API still checks
every request, and a refusal is shown as an error.

Every page except sign-in, sign-up (`/sign-up`), email confirmation (`/verify-email/:token`),
the invitation page (`/invite/:token`), `/signed-out` and `/sign-in-problem` needs a session
(`app/SessionGuard.tsx`). The
invitation page reads the session itself: it offers Join to the invited account, asks another
account to switch, sends a signed-out person with an account to sign in (email prefilled) and
back, and lets someone new create their account and land in the project. A `401` from any request
other than sign-in sends the user to sign-in with the page to come back to, and the sign-in page
drops every cached response; a feature never handles a `401` itself. The session is an HttpOnly
cookie the browser sends by itself: nothing in the app reads, stores or logs a credential.

When `GET /config` says `auth_mode: "oidc"` (ADR 0034), there is no sign-in form: the guard and
the sign-in page send the browser to the API's `/api/v1/auth/login?next=<page>`
(`useAuthMode`, `providerLoginUrl` and `app/LeavingForSignIn.tsx`), which goes to Auth0 and back.
Signing out posts `/auth/logout` and opens the `logout_url` it returns, which ends on
`/signed-out`. A refused sign-in lands on `/sign-in-problem`, which explains the `reason` and
offers to try again or to use another account. The invitation page sends a signed-out person to
the provider (its sign-up screen when they have no account) and back to join. Full-page
navigations go through `lib/browserLocation.ts`, which tests replace with a spy.

The People badge counts the people whose decision rights no source states and nobody has
confirmed. Confirming Unknown takes a person off the count: it records that someone looked and
could not say (see `modules/projects/README.md`).

Edits, answers, approvals and changes to a person send the revision on screen. A `409` saying the
draft or person changed is never retried: the page says so and offers a reload, then the
reviewer looks again
([ADR 0008](../../../../docs/adr/0008-atomic-baseline-approval.md)).

How screens look and behave is in the `design-system` skill; code rules are in the
`typescript-react` skill.
