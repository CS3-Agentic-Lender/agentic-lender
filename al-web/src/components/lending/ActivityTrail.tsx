import type { ActivityLine } from '../../services/committeeService';

function time(at: Date | null) {
  return at?.toLocaleTimeString('en-IE', { hour: '2-digit', minute: '2-digit', second: '2-digit' }) ?? '--:--:--';
}

// What an agent's step has really done so far, one line per event al-ai stored. While the step runs, its newest line
// carries a pulsing marker; under reduced motion the marker holds still and the words "in progress" carry the state.
export function ActivityTrail({ label, lines, pending }: { label: string; lines: ActivityLine[]; pending: boolean }) {
  if (lines.length === 0) return null;
  return (
    <ol aria-label={`${label} activity`} aria-live={pending ? 'polite' : undefined} className="space-y-1.5 border-l border-line pl-4 text-sm">
      {lines.map((line, index) => {
        const newest = pending && index === lines.length - 1;
        return (
          <li className="relative grid grid-cols-[auto_minmax(0,1fr)] gap-x-3" key={`${index}-${line.text}`}>
            <span
              aria-hidden="true"
              className={`absolute top-1.5 -left-[21px] h-2 w-2 rounded-full ${newest ? 'animate-pulse bg-brass' : 'bg-line'}`}
            />
            <time className="font-mono text-muted tabular-nums" dateTime={line.at?.toISOString()}>{time(line.at)}</time>
            <span className={`break-words ${newest ? 'font-medium text-ink' : ''}`}>
              {line.text}
              {newest ? <span className="sr-only">, in progress</span> : null}
            </span>
          </li>
        );
      })}
    </ol>
  );
}
