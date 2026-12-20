'use client';

import Link from 'next/link';
import { PhoneIcon } from '@phosphor-icons/react/dist/ssr';
import { AgentMonogram } from '@/components/home/agent-monogram';
import { Button } from '@/components/livekit/button';
import { type VoiceAgentInfo, agentPath, neighbours } from '@/lib/voice-agents';

interface AgentIntroProps {
  agent: VoiceAgentInfo;
  onStartCall: () => void;
}

/** An agent's page before the call starts. */
export const AgentIntro = ({
  agent,
  onStartCall,
  ref,
}: React.ComponentProps<'div'> & AgentIntroProps) => {
  const { previous, next } = neighbours(agent);

  return (
    <div ref={ref} className="w-full">
      <section className="mx-auto flex w-full max-w-3xl flex-col px-4 pt-20 pb-16 md:pt-24">
        <Link
          href="/"
          className="text-muted-foreground hover:text-foreground self-start font-mono text-xs font-bold tracking-wider uppercase"
        >
          ← All agents
        </Link>

        <div className="bg-card border-border mt-6 overflow-hidden rounded-3xl border">
          <div className="bg-[var(--a-tint)] px-6 py-8 md:px-10 md:py-10">
            <div className="flex items-center gap-4">
              <AgentMonogram agent={agent} className="size-16 rounded-2xl text-2xl" />
              <div>
                <p className="font-mono text-xs font-bold tracking-wider text-[var(--a-text)] uppercase">
                  Day {String(agent.day).padStart(2, '0')} · {agent.role}
                </p>
                <h1 className="text-foreground text-2xl font-semibold tracking-tight md:text-4xl">
                  {agent.name}
                </h1>
              </div>
            </div>
            <p className="text-foreground/85 mt-5 max-w-prose text-base leading-7 md:text-lg">
              {agent.description}
            </p>
          </div>

          <div className="px-6 py-8 md:px-10">
            <h2 className="text-foreground text-sm font-semibold">Things to say</h2>
            <ul className="mt-3 flex flex-wrap gap-2">
              {agent.prompts.map((p) => (
                <li
                  key={p}
                  className="text-foreground rounded-full border border-[var(--a-tint-strong)] bg-[var(--a-tint)] px-3 py-1.5 text-sm"
                >
                  “{p}”
                </li>
              ))}
            </ul>
            {agent.note && <p className="text-muted-foreground mt-4 text-sm">{agent.note}</p>}

            <Button
              variant="primary"
              size="lg"
              onClick={onStartCall}
              className="mt-8 h-12 w-full font-mono md:w-auto md:px-10"
            >
              <PhoneIcon weight="bold" />
              Start call
            </Button>
            <p className="text-muted-foreground mt-3 text-xs">
              Your browser will ask for microphone access. Everything you and the agent say appears
              as live text during the call.
            </p>
          </div>
        </div>

        <nav className="mt-6 flex justify-between gap-4 text-sm" aria-label="Other agents">
          {previous ? (
            <Link
              href={agentPath(previous)}
              className="text-muted-foreground hover:text-foreground"
            >
              ← Day {previous.day}: {previous.name}
            </Link>
          ) : (
            <span />
          )}
          {next && (
            <Link
              href={agentPath(next)}
              className="text-muted-foreground hover:text-foreground text-right"
            >
              Day {next.day}: {next.name} →
            </Link>
          )}
        </nav>
      </section>
    </div>
  );
};
