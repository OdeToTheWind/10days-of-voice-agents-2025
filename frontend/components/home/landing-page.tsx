import Link from 'next/link';
import { AgentMonogram } from '@/components/home/agent-monogram';
import { VOICE_AGENTS, type VoiceAgentInfo, agentPath, agentStyle } from '@/lib/voice-agents';

function AgentCard({ agent }: { agent: VoiceAgentInfo }) {
  return (
    <li className="agent-theme" style={agentStyle(agent)}>
      <Link
        href={agentPath(agent)}
        className="group bg-card border-border focus-visible:ring-ring/60 flex h-full flex-col rounded-2xl border border-t-4 border-t-[var(--a-badge-bg)] p-5 transition outline-none hover:-translate-y-0.5 hover:shadow-md focus-visible:ring-[3px]"
      >
        <div className="flex items-start gap-3">
          <AgentMonogram agent={agent} />
          <div className="min-w-0">
            <p className="font-mono text-xs font-bold tracking-wider text-[var(--a-text)] uppercase">
              Day {String(agent.day).padStart(2, '0')} · {agent.role}
            </p>
            <h2 className="text-foreground text-base leading-tight font-semibold text-balance">
              {agent.name}
            </h2>
          </div>
        </div>

        <p className="text-foreground/80 mt-3 flex-1 text-sm leading-6">{agent.description}</p>

        <p className="text-foreground mt-3 rounded-lg bg-[var(--a-tint)] px-3 py-2 text-xs leading-5">
          <span className="font-semibold">Try: </span>“{agent.prompts[0]}”
        </p>

        <span className="bg-primary text-primary-foreground mt-4 inline-flex h-10 items-center justify-center rounded-full font-mono text-xs font-bold tracking-wider uppercase transition-colors group-hover:bg-[var(--primary-hover)]">
          Open agent page →
        </span>
      </Link>
    </li>
  );
}

export function LandingPage() {
  return (
    <div className="w-full">
      <section className="mx-auto w-full max-w-7xl px-4 pt-24 pb-16 md:px-8">
        <header className="mx-auto max-w-3xl text-center">
          <p className="text-muted-foreground font-mono text-xs font-bold tracking-wider uppercase">
            10 Days of Voice Agents · Murf Falcon TTS × LiveKit
          </p>
          <h1 className="text-foreground mt-3 text-3xl font-semibold tracking-tight text-balance md:text-5xl">
            Ten voice agents, one place
          </h1>
          <p className="text-foreground/80 mt-4 text-base leading-7 text-pretty md:text-lg">
            Each agent was built on a different day of the challenge and has its own page. Open one,
            start a call, and watch the conversation appear as live text while you talk.
          </p>
        </header>

        <ul className="mt-10 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
          {VOICE_AGENTS.map((agent) => (
            <AgentCard key={agent.key} agent={agent} />
          ))}
        </ul>

        <p className="text-muted-foreground mt-10 text-center text-xs leading-5 md:text-sm">
          All ten agents run on the same backend worker, which picks the agent from the room you
          join. Need help getting set up? See the{' '}
          <a
            target="_blank"
            rel="noopener noreferrer"
            href="https://docs.livekit.io/agents/start/voice-ai/"
            className="underline"
          >
            Voice AI quickstart
          </a>
          .
        </p>
      </section>
    </div>
  );
}
