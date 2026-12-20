import Image from 'next/image';
import { Button } from '@/components/livekit/button';
import { VOICE_AGENTS, type VoiceAgentInfo } from '@/lib/voice-agents';

interface WelcomeViewProps {
  onStartCall: (agentKey: string) => void;
}

function AgentBadge({ agent }: { agent: VoiceAgentInfo }) {
  if (agent.logo) {
    return (
      <Image
        src={agent.logo}
        alt=""
        width={48}
        height={48}
        className="size-12 rounded-xl bg-white object-contain p-1 shadow-sm"
      />
    );
  }
  return (
    <span
      aria-hidden
      className="flex size-12 items-center justify-center rounded-xl font-mono text-lg font-bold text-white shadow-sm"
      style={{ backgroundColor: agent.accent }}
    >
      {agent.name
        .split(' ')
        .slice(0, 2)
        .map((w) => w[0])
        .join('')}
    </span>
  );
}

function AgentCard({
  agent,
  onStart,
}: {
  agent: VoiceAgentInfo;
  onStart: (agentKey: string) => void;
}) {
  return (
    <li
      className="bg-background group border-border relative flex flex-col overflow-hidden rounded-2xl border p-5 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"
      style={{ borderTopColor: agent.accent, borderTopWidth: 4 }}
    >
      <div className="flex items-start gap-3">
        <AgentBadge agent={agent} />
        <div className="min-w-0">
          <p
            className="font-mono text-xs font-bold tracking-wider uppercase"
            style={{ color: agent.accent }}
          >
            Day {String(agent.day).padStart(2, '0')} · {agent.role}
          </p>
          <h2 className="text-foreground text-base leading-tight font-semibold text-balance">
            {agent.name}
          </h2>
        </div>
      </div>

      <p className="text-muted-foreground mt-3 flex-1 text-sm leading-6">{agent.description}</p>

      <p className="text-foreground mt-3 rounded-lg bg-black/5 px-3 py-2 text-xs leading-5 dark:bg-white/10">
        <span className="text-muted-foreground">Try: </span>“{agent.tryThis}”
      </p>

      <Button
        variant="primary"
        size="lg"
        onClick={() => onStart(agent.key)}
        className="mt-4 w-full font-mono"
        aria-label={`Talk to ${agent.name}`}
      >
        Start talking
      </Button>
    </li>
  );
}

export const WelcomeView = ({
  onStartCall,
  ref,
}: React.ComponentProps<'div'> & WelcomeViewProps) => {
  return (
    <div ref={ref} className="w-full">
      <section className="mx-auto w-full max-w-7xl px-4 pt-20 pb-16 md:px-8 md:pt-24">
        <header className="mx-auto max-w-3xl text-center">
          <p className="text-muted-foreground font-mono text-xs font-bold tracking-wider uppercase">
            10 Days of Voice Agents · Murf Falcon TTS × LiveKit
          </p>
          <h1 className="text-foreground mt-3 text-3xl font-semibold tracking-tight text-balance md:text-5xl">
            Ten voice agents, one place
          </h1>
          <p className="text-muted-foreground mt-4 text-base leading-7 text-pretty md:text-lg">
            Pick an agent and start talking. Each one was built on a different day of the challenge,
            from a coffee barista to an improv show host. Allow microphone access when your browser
            asks.
          </p>
        </header>

        <ul className="mt-10 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
          {VOICE_AGENTS.map((agent) => (
            <AgentCard key={agent.key} agent={agent} onStart={onStartCall} />
          ))}
        </ul>

        <p className="text-muted-foreground mt-10 text-center text-xs leading-5 md:text-sm">
          Every conversation runs on the same backend worker, which picks the agent from the room
          you join. Need help getting set up? See the{' '}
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
};
