import type { Session } from "@/lib/types";

type Props = {
  sessions: Session[];
  onNew: () => void;
  onOpen: (id: string) => void;
  onDelete: (id: string) => void;
};

export function HistoryPanel({ sessions, onNew, onOpen, onDelete }: Props) {

  return (
    <aside className="overflow-y-auto bg-surface p-4">
      <button type="button" className="button w-full" onClick={onNew}>New chat</button>
      <h2 className="mt-5 mb-2 text-xs text-muted">History</h2>
      <ul>
        {sessions.map((session) => (
          <li key={session.id} className="mb-1 flex gap-1">
            <button
              type="button"
              className="flex-1 truncate rounded-lg px-2 py-1 text-left hover:bg-line"
              onClick={() => onOpen(session.id)}
            >
              {session.title}
            </button>
            <button
              type="button"
              className="rounded-lg px-2 text-muted hover:bg-line"
              aria-label={`Delete ${session.title}`}
              onClick={() => onDelete(session.id)}
            >
              x
            </button>
          </li>
        ))}
      </ul>
    </aside>
  );
}
