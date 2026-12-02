/**
 * The words, screenshots and videos of the public landing page. The screenshots are the real app,
 * captured from a recorded run of a synthetic demo project, and served from `public/landing/`.
 */

// TODO(landing): a YouTube playlist id has 34 characters; confirm this one before release.
export const PLAYLIST_ID = 'PLD9D5nZ7WCxs';
export const PLAYLIST_URL = `https://www.youtube.com/playlist?list=${PLAYLIST_ID}`;
export const GITHUB_URL = 'https://github.com/ScopeSteps/scopesteps';
export const NIU_URL = 'https://www.niu.edu/';

export type Screenshot =
  | 'activity'
  | 'approve'
  | 'bring-back'
  | 'dashboard'
  | 'draft'
  | 'evidence'
  | 'export'
  | 'found'
  | 'new-chat'
  | 'people'
  | 'proposed'
  | 'questions'
  | 'sources'
  | 'whos-who';

export function screenshotUrl(name: Screenshot): string {
  return `/landing/${name}.webp`;
}

export interface Video {
  youtubeId: string;
  /** As YouTube shows it, such as `3:13`. */
  duration: string;
  title: string;
  summary: string;
  poster: Screenshot;
}

export const VIDEOS = {
  overview: {
    youtubeId: 'i5LjT_S3FWo',
    duration: '3:13',
    title: 'The overview',
    summary: 'Why scope goes wrong, and how ScopeSteps keeps every item traceable.',
    poster: 'evidence',
  },
  setup: {
    youtubeId: 'IMgpI87yriY',
    duration: '1:00',
    title: 'Set up a project',
    summary: 'Add a brief and a meeting transcript, say who is who, and start the agent.',
    poster: 'new-chat',
  },
  ask: {
    youtubeId: 'SbdiZqk5JZM',
    duration: '0:40',
    title: 'The agent asks first',
    summary: 'Conflicts and missing decisions come back as questions. Answers become evidence.',
    poster: 'questions',
  },
  team: {
    youtubeId: 'VHhbSeU4Tlw',
    duration: '0:44',
    title: 'Bring in your team',
    summary: 'Invite people as a Viewer, Editor or Approver, and see who they are in the sources.',
    poster: 'people',
  },
  change: {
    youtubeId: 'vfH19qUhfCg',
    duration: '2:22',
    title: 'Control a scope change',
    summary:
      'A change request becomes a proposed version. Only an Approver can bring ruled-out work back.',
    poster: 'bring-back',
  },
  export: {
    youtubeId: '_XGjzyAEqJ8',
    duration: '0:18',
    title: 'Export for Jira',
    summary: 'Download an approved version as a CSV for the Jira importer.',
    poster: 'export',
  },
  dashboard: {
    youtubeId: 'T3G7XtzBvMY',
    duration: '0:25',
    title: 'Dashboard and activity',
    summary: 'Approved versions, open questions and every decision, with the person who made it.',
    poster: 'dashboard',
  },
} as const satisfies Record<string, Video>;

export type VideoKey = keyof typeof VIDEOS;

export function watchUrl(video: Video): string {
  return `https://www.youtube.com/watch?v=${video.youtubeId}&list=${PLAYLIST_ID}`;
}

export interface Step {
  title: string;
  hint: string;
  screenshot: Screenshot;
  /** The window title over the screenshot. */
  screen: string;
  video: VideoKey;
  text: string;
}

export const STEPS: [Step, ...Step[]] = [
  {
    title: 'Add your sources',
    hint: 'Briefs, documents and transcripts',
    screenshot: 'sources',
    screen: 'Chat · Add a source',
    video: 'setup',
    text: 'Upload a project brief and a meeting transcript: text, Markdown, Word, PDF, or a Teams or Zoom transcript. Each source gets an id such as SRC-1 and numbered paragraphs. Every citation points to these.',
  },
  {
    title: 'Say who is who',
    hint: 'People confirm speakers',
    screenshot: 'whos-who',
    screen: 'Chat · Who’s who in SRC-2',
    video: 'setup',
    text: 'Transcripts often have only first names. You match each speaker to a person and their meeting role. The model never guesses who said what.',
  },
  {
    title: 'The agent asks',
    hint: 'Questions instead of guesses',
    screenshot: 'questions',
    screen: 'Chat · Agent run',
    video: 'ask',
    text: 'The agent reads the sources and asks about conflicts and missing decisions before it drafts. An answer becomes evidence. A skipped question stays open and blocks the stories it affects.',
  },
  {
    title: 'Review the cited draft',
    hint: 'Epics, stories, criteria, evidence',
    screenshot: 'draft',
    screen: 'Backlog · Draft',
    video: 'ask',
    text: 'The draft shows what is in scope, what was ruled out and why. Every criterion links to a passage or an answer. Anything the agent added itself is a suggestion that a person must review.',
  },
  {
    title: 'Approve v1',
    hint: 'Server checks, then a person',
    screenshot: 'approve',
    screen: 'Backlog · Approve as v1',
    video: 'change',
    text: 'The application checks the version first: valid structure, every citation resolves, every suggestion reviewed, no open decision. Then an Approver approves it. Approved v1 is read-only.',
  },
  {
    title: 'Change, export, track',
    hint: 'Proposed versions and a full record',
    screenshot: 'proposed',
    screen: 'Backlog · Proposed v2 (in review)',
    video: 'change',
    text: 'A new request becomes a proposed version that shows what it adds, changes and removes. Reject it and v1 stays as it was. Approve it and v2 is ready to export for Jira.',
  },
];

export interface Feature {
  screenshot: Screenshot;
  title: string;
  text: string;
}

export const FEATURES: Feature[] = [
  {
    screenshot: 'evidence',
    title: 'Evidence on every item',
    text: 'A citation chip opens the exact passage in the source. Anyone can check a requirement in one click.',
  },
  {
    screenshot: 'questions',
    title: 'Questions, not assumptions',
    text: 'Conflicts and missing decisions are asked, answered and recorded with the person who answered.',
  },
  {
    screenshot: 'found',
    title: 'Decisions, suggestions, exclusions',
    text: 'The agent sorts what it found: decided, proposed, ruled out, in conflict or still unknown.',
  },
  {
    screenshot: 'approve',
    title: 'Approval the model cannot give',
    text: 'Approval runs the application’s checks and needs an Approver. No model tool can approve or change permissions.',
  },
  {
    screenshot: 'bring-back',
    title: 'Controlled scope changes',
    text: 'Ruled-out work keeps the reason it was excluded. Only an Approver can bring it back.',
  },
  {
    screenshot: 'proposed',
    title: 'Impact before you approve',
    text: 'See how many epics, stories and criteria a change adds, changes or removes.',
  },
  {
    screenshot: 'export',
    title: 'Ready for Jira',
    text: 'Only approved versions export, as a CSV for the Jira importer.',
  },
  {
    screenshot: 'dashboard',
    title: 'A dashboard for the project',
    text: 'The approved version, open questions, change requests and who things wait on.',
  },
  {
    screenshot: 'activity',
    title: 'A record of every decision',
    text: 'Who answered, approved, rejected or brought work back, and when.',
  },
];

export const PAINS = [
  {
    title: 'Missed requirements',
    text: 'Things people asked for in the meeting never get on the list.',
  },
  { title: 'Guesses', text: 'Gaps in the brief get filled with assumptions that look like facts.' },
  {
    title: 'Unclear decisions',
    text: 'Something that was only discussed gets treated as decided.',
  },
  {
    title: 'Untracked changes',
    text: 'No one can tell what changed in scope, or who approved it.',
  },
];

export interface Audience {
  role: string;
  title: string;
  text: string;
  can: string[];
}

export const AUDIENCES: Audience[] = [
  {
    role: 'Editor',
    title: 'Product owners and project leads',
    text: 'Turn a pile of notes into a structured backlog without a blank page.',
    can: [
      'Add briefs, Word, PDF and Teams or Zoom transcripts',
      'Answer the agent’s questions once, as evidence',
      'Review a cited draft and send change requests',
    ],
  },
  {
    role: 'Approver',
    title: 'Sponsors and decision owners',
    text: 'Approve exactly what you read, with the server’s checks shown first.',
    can: [
      'Approve versions and decide open questions',
      'Bring ruled-out work back, or keep it out',
      'See what a change adds, changes and removes',
    ],
  },
  {
    role: 'Editor or Viewer',
    title: 'Developers and engineers',
    text: 'Build from stories whose criteria point to what people actually said.',
    can: [
      'Check any criterion against its source',
      'Export an approved version as a CSV for Jira',
      'Discuss an item with mentions and notifications',
    ],
  },
  {
    role: 'Viewer',
    title: 'Stakeholders and reviewers',
    text: 'Read everything and join discussions, with no risk of changing anything.',
    can: [
      'Follow the dashboard and who things wait on',
      'Read the full activity record',
      'Compare approved versions over time',
    ],
  },
];

/** What matters, the usual way, and with ScopeSteps. */
export const COMPARISON: [string, string, string][] = [
  [
    'Where a requirement came from',
    'Lost in notes, or not recorded',
    'A citation to the exact paragraph, or to an answer with its author',
  ],
  [
    'Gaps and conflicts',
    'Filled in by whoever writes the story',
    'Asked as questions. Open ones block approval',
  ],
  [
    'Who approves scope',
    'Implied in a meeting or a message',
    'An Approver approves an exact version after automated checks',
  ],
  [
    'Changes after sign-off',
    'Edited in place, with no history',
    'A proposed version with a clear diff. The approved one never changes',
  ],
  [
    'Things ruled out',
    'Forgotten, then requested again',
    'Kept with the reason. Only an Approver can bring them back',
  ],
  [
    'Handing off to delivery',
    'Copying stories into Jira by hand',
    'Export an approved version for Jira',
  ],
];

export const RESULTS = [
  { figure: '25 of 25', text: 'needed decisions asked about by the agent on held-out test packs' },
  {
    figure: '0',
    text: 'unsupported commitments in the agent’s drafts, against 2 for a single-pass draft',
  },
  { figure: '5 of 5', text: 'instructions hidden in source files ignored' },
  { figure: 'v1 intact', text: 'after every rejected change, checked byte for byte' },
];
