import Link from 'next/link';

interface LayoutProps {
  children: React.ReactNode;
}

export default function Layout({ children }: LayoutProps) {
  return (
    <>
      <header className="pointer-events-none fixed top-0 left-0 z-50 flex w-full flex-row items-center justify-between px-4 py-4 md:px-6">
        <Link
          href="/"
          className="text-foreground pointer-events-auto flex items-center gap-2 font-mono text-xs font-bold tracking-wider uppercase"
        >
          <span aria-hidden className="flex items-end gap-0.5">
            {['h-2', 'h-3.5', 'h-2.5'].map((h, i) => (
              <span key={i} className={`bg-primary w-1 rounded-full ${h}`} />
            ))}
          </span>
          10 Days of Voice Agents
        </Link>
        <span className="text-muted-foreground hidden font-mono text-xs font-bold tracking-wider uppercase md:inline">
          Built with{' '}
          <a
            target="_blank"
            rel="noopener noreferrer"
            href="https://docs.livekit.io/agents"
            className="pointer-events-auto underline underline-offset-4"
          >
            LiveKit Agents
          </a>{' '}
          · Murf Falcon
        </span>
      </header>

      {children}
    </>
  );
}
