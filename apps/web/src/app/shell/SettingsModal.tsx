import { useState } from 'react';

import { Icon } from '@/components/Icon';
import type { IconName } from '@/components/Icon';
import { Modal } from '@/components/Modal';
import { useEmailEnabled } from '@/features/config';
import { ProfileSettings } from '@/features/identity';
import { NotificationPreferences } from '@/features/notifications';
import { cx } from '@/lib/cx';

import { AccountSettings } from './AccountSettings';
import { AppearanceSettings } from './AppearanceSettings';

type Section = 'profile' | 'appearance' | 'account';

const SECTIONS: readonly { value: Section; label: string; icon: IconName }[] = [
  { value: 'profile', label: 'Profile', icon: 'people' },
  { value: 'appearance', label: 'Appearance', icon: 'sun' },
  { value: 'account', label: 'Account', icon: 'settings' },
];

interface SettingsModalProps {
  /** The project in view, or null on a page that belongs to no project. */
  projectId: string | null;
  onClose: () => void;
}

/** The user's own settings. A section is added to the navigation by the work that delivers it. */
export function SettingsModal({ projectId, onClose }: SettingsModalProps) {
  const [section, setSection] = useState<Section>('profile');
  const emailEnabled = useEmailEnabled();

  return (
    <Modal title="Your settings" onClose={onClose} wide flush>
      <div className="grid min-h-0 flex-1 grid-cols-[180px_minmax(0,1fr)] max-wide:grid-cols-[minmax(0,1fr)] max-wide:grid-rows-[auto_minmax(0,1fr)]">
        <nav
          aria-label="Settings sections"
          className="flex flex-col gap-0.5 rounded-bl-[14px] border-r border-line bg-surface-2 p-2.5 max-wide:flex-row max-wide:overflow-x-auto max-wide:rounded-none max-wide:border-r-0 max-wide:border-b"
        >
          {SECTIONS.map((option) => {
            const current = option.value === section;
            return (
              <button
                key={option.value}
                type="button"
                aria-current={current ? 'page' : undefined}
                onClick={() => {
                  setSection(option.value);
                }}
                className={cx(
                  'flex min-h-9 cursor-pointer items-center gap-2.5 rounded-lg border px-2.5 text-left',
                  current
                    ? 'border-line bg-surface font-semibold text-fg'
                    : 'border-transparent font-medium text-muted hover:bg-hover hover:text-fg',
                )}
              >
                <Icon name={option.icon} size={16} />
                {option.label}
              </button>
            );
          })}
        </nav>
        <div className="flex flex-col gap-4 overflow-auto px-[22px] py-5">
          {section === 'profile' && (
            <>
              <ProfileSettings />
              {emailEnabled && <NotificationPreferences />}
            </>
          )}
          {section === 'appearance' && <AppearanceSettings />}
          {section === 'account' && <AccountSettings projectId={projectId} />}
        </div>
      </div>
    </Modal>
  );
}
