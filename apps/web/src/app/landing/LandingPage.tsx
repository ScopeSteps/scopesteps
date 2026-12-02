import { useEffect, useRef } from 'react';
import type { ReactNode } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';

import {
  AUDIENCES,
  COMPARISON,
  FEATURES,
  GITHUB_URL,
  NIU_URL,
  PAINS,
  PLAYLIST_URL,
  RESULTS,
  screenshotUrl,
  VIDEOS,
} from '@/app/landing/content';
import { ScreenFrame } from '@/app/landing/ScreenFrame';
import { StepTour } from '@/app/landing/StepTour';
import { VideoFacade } from '@/app/landing/VideoFacade';
import { SIGN_IN_ROUTE } from '@/app/paths';
import { isSignedOutState } from '@/app/signedOutState';
import { BrandMark } from '@/components/BrandMark';
import { ButtonLink } from '@/components/ButtonLink';
import { buttonClasses } from '@/components/buttonClasses';
import { useToast } from '@/components/toastContext';
import { cx } from '@/lib/cx';

const SECTIONS = [
  { id: 'problem', label: 'Problem' },
  { id: 'how', label: 'How it works' },
  { id: 'features', label: 'Features' },
  { id: 'demos', label: 'Demos' },
  { id: 'who', label: 'Who it’s for' },
  { id: 'why', label: 'Why ScopeSteps' },
] as const;

/** What a signed-out visitor sees at `/`: what ScopeSteps is, its demos, and the way to sign in. */
export function LandingPage() {
  useSignedOutToast();
  return (
    <div className="min-h-full scroll-smooth bg-surface text-base leading-relaxed motion-reduce:scroll-auto">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:rounded-lg focus:bg-surface focus:p-3"
      >
        Skip to content
      </a>
      <header className="sticky top-0 z-20 border-b border-line bg-surface/90 backdrop-blur">
        <nav aria-label="Main" className="flex items-center gap-5 px-[max(5vw,16px)] py-3">
          <a href="#main" className="mr-auto flex items-center gap-2 text-lg font-extrabold">
            <BrandMark size={26} />
            ScopeSteps
          </a>
          <ul className="hidden gap-5 lg:flex">
            {SECTIONS.map((s) => (
              <li key={s.id}>
                <a href={`#${s.id}`} className="text-sm font-medium text-muted hover:text-fg">
                  {s.label}
                </a>
              </li>
            ))}
          </ul>
          {/* The standard size beside the links; 44px on phones, where it is a touch target. */}
          <Link to={SIGN_IN_ROUTE} className={buttonClasses('primary', 'md', 'max-sm:min-h-11')}>
            Sign in
          </Link>
        </nav>
      </header>

      <main id="main" className="scroll-mt-20">
        <Hero />
        <Problem />
        <Band id="how" title="From a meeting transcript to an approved backlog, in six steps" alt>
          <p className="mt-3.5 max-w-[62ch] text-lg text-muted">
            Choose a step to see the real screen, captured from a run of a synthetic demo project.
          </p>
          <StepTour />
        </Band>
        <Features />
        <Band id="demos" title="See ScopeSteps in action" alt>
          <p className="mt-3.5 max-w-[62ch] text-lg text-muted">
            Seven short recordings of the real platform. Start with the overview, or go to the part
            you care about. A video loads from YouTube only when you play it.
          </p>
          <div className="mt-9 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {Object.entries(VIDEOS).map(([key, video], index) => (
              <VideoFacade key={key} video={video} featured={index === 0} />
            ))}
          </div>
          <p className="mt-6 text-muted">
            Prefer one sitting?{' '}
            <a className="font-semibold text-accent-ink underline" href={PLAYLIST_URL}>
              Play the whole demo playlist
            </a>
            , about nine minutes.
          </p>
        </Band>
        <Audiences />
        <Why />
        <CallToAction />
      </main>

      <footer className="border-t border-line bg-surface-2 px-[max(5vw,16px)] py-10 text-muted">
        <div className="mx-auto flex max-w-[1240px] flex-wrap items-center justify-between gap-x-10 gap-y-5">
          <p className="flex items-center gap-2 font-extrabold text-fg">
            <BrandMark size={24} />
            ScopeSteps
          </p>
          <p>
            Created by Sara Petrovska as an Honors capstone at{' '}
            <a className="text-accent-ink underline" href={NIU_URL}>
              Northern Illinois University
            </a>
            .
          </p>
          <p>
            <a className="text-accent-ink underline" href={GITHUB_URL}>
              GitHub
            </a>{' '}
            ·{' '}
            <a className="text-accent-ink underline" href={PLAYLIST_URL}>
              Demo videos
            </a>
          </p>
        </div>
      </footer>
    </div>
  );
}

/**
 * Confirms a sign-out with a toast, the design system's confirmation of an action that already
 * happened. The navigation state is then cleared, so a reload does not say it again.
 */
function useSignedOutToast() {
  const location = useLocation();
  const state: unknown = location.state;
  const { pathname, hash } = location;
  const navigate = useNavigate();
  const showToast = useToast();
  const shown = useRef(false);

  useEffect(() => {
    if (!isSignedOutState(state) || shown.current) {
      return;
    }
    shown.current = true;
    showToast('You have signed out of ScopeSteps.');
    void navigate({ pathname, hash }, { replace: true, state: null });
  }, [state, pathname, hash, navigate, showToast]);
}

interface BandProps {
  id?: string;
  title: string;
  alt?: boolean;
  children: ReactNode;
}

function Band({ id, title, alt = false, children }: BandProps) {
  const headingId = `h-${id ?? title}`;
  return (
    <section
      id={id}
      aria-labelledby={headingId}
      className={cx('scroll-mt-20 px-[max(5vw,16px)] py-[clamp(56px,7vw,104px)]', alt && 'bg-bg')}
    >
      <div className="mx-auto max-w-[1240px]">
        <h2
          id={headingId}
          className="text-[clamp(30px,4vw,44px)] leading-[1.08] font-extrabold tracking-[-0.02em] text-balance"
        >
          {title}
        </h2>
        {children}
      </div>
    </section>
  );
}

function Hero() {
  return (
    <section
      aria-labelledby="h-hero"
      className="px-[max(5vw,16px)] pt-[clamp(48px,6vw,88px)] pb-[clamp(40px,5vw,72px)]"
    >
      <div className="mx-auto max-w-[1240px]">
        <div className="mb-[clamp(32px,4vw,52px)] grid items-end gap-[clamp(24px,4vw,64px)] lg:grid-cols-[1.25fr_1fr]">
          <h1
            id="h-hero"
            className="text-[clamp(38px,6vw,64px)] leading-[1.08] font-extrabold tracking-[-0.02em] text-balance"
          >
            Project scope that asks before it guesses, and{' '}
            <span className="text-accent">shows where every item came from.</span>
          </h1>
          <div>
            <p className="mb-7 max-w-[62ch] text-lg text-muted">
              ScopeSteps is an AI agent that reads your meeting transcripts and project documents,
              asks about anything unclear, and drafts a backlog where every story links to its
              source. Nothing is final until a person approves it.
            </p>
            <div className="flex flex-wrap gap-3">
              <ButtonLink to={SIGN_IN_ROUTE} variant="primary" size="lg">
                Sign in
              </ButtonLink>
              <a href="#demos" className={buttonClasses('default', 'lg')}>
                Watch the demo
              </a>
            </div>
          </div>
        </div>
        <ScreenFrame
          title="ScopeSteps · Backlog"
          src={screenshotUrl('evidence')}
          alt="The ScopeSteps backlog with the Evidence panel open, showing the transcript paragraphs that ruled an item out of scope"
          eager
        />
        <ul className="mt-6 grid gap-4 md:grid-cols-3">
          <Fact title="Evidence on every item">
            Stories and criteria link to a source passage or an answer with its author.
          </Fact>
          <Fact title="People approve, not the model">
            Only an Approver can approve a version or bring work back into scope.
          </Fact>
          <Fact title="Changes are proposals">
            A new request becomes a version to review, never a silent edit.
          </Fact>
        </ul>
      </div>
    </section>
  );
}

function Fact({ title, children }: { title: string; children: ReactNode }) {
  return (
    <li className="rounded-xl border border-line bg-bg p-4 text-muted">
      <b className="block text-fg">{title}</b>
      {children}
    </li>
  );
}

function Problem() {
  return (
    <Band id="problem" title="Scope gets lost between the meeting and the backlog">
      <div className="mt-6 grid items-start gap-[clamp(28px,5vw,72px)] lg:grid-cols-[1fr_1.1fr]">
        <div className="flex flex-col gap-4">
          <p className="max-w-[62ch] text-lg text-muted">
            Requirements live in briefs, meeting notes and hallway decisions. Someone turns them
            into user stories by hand, or asks an AI to do it. Either way, assumptions fill the
            gaps. Weeks later, nobody can say where a requirement came from or who agreed to a
            change.
          </p>
          <p className="text-muted">
            The idea came from real project work: user stories drafted with AI looked complete, but
            the work on them showed gaps that no one could trace to a source.
          </p>
        </div>
        <div className="grid gap-3.5 sm:grid-cols-2">
          {PAINS.map((pain) => (
            <div key={pain.title} className="rounded-xl border border-line bg-surface p-5">
              <h3 className="mb-1.5 text-lg font-bold">{pain.title}</h3>
              <p className="text-muted">{pain.text}</p>
            </div>
          ))}
          <div className="rounded-xl bg-accent-soft p-5 sm:col-span-2">
            <h3 className="mb-1.5 text-lg font-bold text-accent-ink">What ScopeSteps changes</h3>
            <p>
              Discussion is not commitment. The agent proposes and people decide. An approved
              version never changes, and the agent invents no requirement to fill a gap: missing
              input becomes an open question.
            </p>
          </div>
        </div>
      </div>
    </Band>
  );
}

function Features() {
  return (
    <Band id="features" title="Everything a team needs to agree on scope, and keep it agreed">
      <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURES.map((feature) => (
          <article
            key={feature.title}
            className="flex flex-col overflow-hidden rounded-2xl border border-line bg-surface"
          >
            <img
              src={screenshotUrl(feature.screenshot)}
              alt=""
              width={1440}
              height={900}
              loading="lazy"
              decoding="async"
              className="aspect-video w-full border-b border-line object-cover object-top-left"
            />
            <div className="p-5">
              <h3 className="mb-1.5 text-lg font-bold">{feature.title}</h3>
              <p className="text-muted">{feature.text}</p>
            </div>
          </article>
        ))}
      </div>
    </Band>
  );
}

function Audiences() {
  return (
    <Band id="who" title="Built for everyone who touches scope">
      <p className="mt-3.5 max-w-[62ch] text-lg text-muted">
        Each person has one role per project: Viewer, Editor or Approver. Each role can do all that
        the one before it can. Knowing a subject and having the authority to approve scope are kept
        separate.
      </p>
      <div className="mt-10 grid grid-cols-[repeat(auto-fit,minmax(min(100%,270px),1fr))] gap-4">
        {AUDIENCES.map((a) => (
          <article key={a.title} className="rounded-2xl border border-line bg-surface p-6">
            <span className="mb-3 inline-block rounded-full bg-accent-soft px-2.5 py-0.5 text-[13px] font-bold text-accent-ink">
              {a.role}
            </span>
            <h3 className="mb-2 text-lg font-bold">{a.title}</h3>
            <p className="text-muted">{a.text}</p>
            <ul className="mt-3 list-disc space-y-1 pl-5">
              {a.can.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </article>
        ))}
      </div>
    </Band>
  );
}

function Why() {
  return (
    <Band id="why" title="Why ScopeSteps over a document and a chatbot" alt>
      <p className="mt-3.5 mb-7 max-w-[62ch] text-lg text-muted">
        A general AI assistant writes user stories in seconds. ScopeSteps is for the part that comes
        after: knowing which ones you can trust.
      </p>
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left">
          <thead>
            <tr className="text-sm text-muted">
              <th scope="col" className="border-b border-line p-3.5 font-semibold">
                What matters
              </th>
              <th scope="col" className="border-b border-line p-3.5 font-semibold">
                The usual way
              </th>
              <th scope="col" className="border-b border-line p-3.5 font-semibold">
                With ScopeSteps
              </th>
            </tr>
          </thead>
          <tbody>
            {COMPARISON.map(([what, usual, ours]) => (
              <tr key={what} className="align-top">
                <th scope="row" className="w-[22%] border-b border-line p-3.5 font-semibold">
                  {what}
                </th>
                <td className="border-b border-line p-3.5 text-muted">{usual}</td>
                <td className="border-b border-line p-3.5">{ours}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <ul className="mt-9 grid grid-cols-[repeat(auto-fit,minmax(min(100%,210px),1fr))] gap-3.5">
        {RESULTS.map((r) => (
          <li key={r.figure} className="rounded-xl bg-accent-soft p-5">
            <b className="mb-1.5 block text-[clamp(28px,3.4vw,38px)] leading-[1.1] font-extrabold text-accent-ink tabular-nums">
              {r.figure}
            </b>
            {r.text}
          </li>
        ))}
      </ul>
      <p className="mt-3.5 max-w-[80ch] text-sm text-muted">
        From the proof-of-concept evaluation: two held-out packs written by the team, ten runs each,
        synthetic data. These results are about that benchmark, not about real projects. Requirement
        coverage was similar to a single-pass draft. The gain comes from asking instead of guessing.
      </p>
    </Band>
  );
}

function CallToAction() {
  return (
    <section
      aria-labelledby="h-cta"
      className="bg-accent px-[max(5vw,16px)] py-[clamp(56px,7vw,104px)] text-center text-accent-fg"
    >
      <h2
        id="h-cta"
        className="mx-auto mb-3.5 max-w-[20ch] text-[clamp(30px,4vw,44px)] leading-[1.08] font-extrabold tracking-[-0.02em] text-balance"
      >
        See your next project’s scope with its sources attached
      </h2>
      <p className="mx-auto mb-8 max-w-[56ch] text-lg">
        Sign in to start a project, or open the code and run the demo project yourself.
      </p>
      <div className="flex flex-wrap justify-center gap-3">
        <ButtonLink to={SIGN_IN_ROUTE} variant="on-accent" size="lg">
          Sign in
        </ButtonLink>
        <a href={GITHUB_URL} className={buttonClasses('on-accent-outline', 'lg')}>
          View ScopeSteps on GitHub
        </a>
      </div>
    </section>
  );
}
