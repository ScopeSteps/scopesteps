import { useSearchParams } from 'react-router';

import { AuthLayout } from '@/app/AuthLayout';
import { returnPathParam } from '@/app/paths';
import { Button } from '@/components/Button';
import { buttonClasses } from '@/components/buttonClasses';
import { providerLoginUrl, useLogOut } from '@/features/identity';
import { describeError } from '@/lib/apiError';
import { browserLocation } from '@/lib/browserLocation';

type Remedy = 'try-again' | 'another-account';

interface Problem {
  title: string;
  explanation: string;
  /** The first is the main action. */
  remedies: Remedy[];
}

// Keyed by the error code the API puts in `reason` (ADR 0033).
const PROBLEMS: Record<string, Problem> = {
  NOT_INVITED: {
    title: 'You need an invitation',
    explanation:
      'ScopeSteps is by invitation only. Ask a project approver to invite your email address, then open the link in the invitation. Signed in with the wrong account? Use another one.',
    remedies: ['another-account'],
  },
  EMAIL_NOT_VERIFIED: {
    title: 'Confirm your email first',
    explanation:
      'Open the link in the email the sign-in service sent you to confirm your address, then try again.',
    remedies: ['try-again', 'another-account'],
  },
  ACCOUNT_LINKED_ELSEWHERE: {
    title: 'This email signs in another way',
    explanation:
      'Your ScopeSteps account for this email uses a different sign-in, such as a Google account or a password. Sign in the way you did before.',
    remedies: ['another-account'],
  },
};

const DID_NOT_COMPLETE: Problem = {
  title: 'Sign-in did not complete',
  explanation: 'It may have been cancelled, or taken too long. Try again.',
  remedies: ['try-again'],
};

/** Where a sign-in through the identity provider ends when it cannot let the person in. */
export function SignInProblemPage() {
  const [search] = useSearchParams();
  const problem = PROBLEMS[search.get('reason') ?? ''] ?? DID_NOT_COMPLETE;
  const returnTo = returnPathParam(search);

  return (
    <AuthLayout title={problem.title}>
      <p className="text-muted">{problem.explanation}</p>
      <div className="flex flex-col gap-3">
        {problem.remedies.map((remedy, index) =>
          remedy === 'try-again' ? (
            <a
              key={remedy}
              className={buttonClasses(index === 0 ? 'primary' : 'default', 'md', 'min-h-[42px]')}
              href={providerLoginUrl(returnTo)}
            >
              Try again
            </a>
          ) : (
            <UseAnotherAccount key={remedy} primary={index === 0} />
          ),
        )}
      </div>
    </AuthLayout>
  );
}

/**
 * Signs out at the provider, whose sign-in would otherwise pick the same account again, and
 * ends on `/signed-out`, from where the person signs in afresh.
 */
function UseAnotherAccount({ primary }: { primary: boolean }) {
  const logOut = useLogOut((logoutUrl) => {
    browserLocation.assign(logoutUrl);
  });
  return (
    <>
      <Button
        variant={primary ? 'primary' : 'default'}
        className="min-h-[42px]"
        disabled={logOut.isPending}
        onClick={() => {
          logOut.mutate();
        }}
      >
        {logOut.isPending ? 'Signing out…' : 'Use another account'}
      </Button>
      {logOut.error && (
        <p role="alert" className="text-[13px] text-bad-ink">
          Could not sign out. {describeError(logOut.error)}
        </p>
      )}
    </>
  );
}
