import * as React from 'react';
import { Check } from 'lucide-react';
import clsx from 'clsx';

import { Button } from '../ui/button';

// Quick-reply buttons under an agent message — the workbench counterpart of the
// IM channels' quick replies (parsed from the same trailing ``---\n[label]…``
// block; see core/reply_enhancer). Clicking one sends its label as a user
// message and LOCKS the group: the chosen button highlights (mint + ✓), the rest
// grey out and stop responding. ``chosen`` is the already-answered label derived
// from the transcript (a prior user reply tagged with this message's id), so the
// locked state survives reload; a local click also locks instantly. There is no
// "only the latest message is clickable" gate — an older unanswered group stays
// clickable (deferred by product; see docs/plans/workbench-quick-replies.md).
export const QuickReplies: React.FC<{
  options: string[];
  chosen?: string | null;
  onChoose: (choice: string) => void;
}> = ({ options, chosen, onChoose }) => {
  const [clicked, setClicked] = React.useState<string | null>(null);
  const selected = clicked ?? chosen ?? null;
  const locked = selected !== null;

  return (
    <div className="mt-2 flex flex-wrap gap-2">
      {options.map((opt, i) => {
        const isChosen = locked && opt === selected;
        return (
          <Button
            key={`${i}-${opt}`}
            type="button"
            variant="secondary"
            size="sm"
            disabled={locked}
            aria-pressed={isChosen}
            onClick={() => {
              if (locked) return;
              setClicked(opt);
              onChoose(opt);
            }}
            // Chosen stays full-strength (override the base disabled fade) and
            // goes mint; the others ride the base ``disabled:opacity-50`` to grey.
            className={clsx(
              'h-auto gap-1.5 whitespace-normal rounded-lg px-3 py-1.5 text-[13px] font-normal',
              isChosen && 'border-mint/55 bg-mint/15 text-mint hover:bg-mint/15 disabled:opacity-100',
            )}
          >
            {isChosen && <Check className="size-3.5" />}
            {opt}
          </Button>
        );
      })}
    </div>
  );
};
