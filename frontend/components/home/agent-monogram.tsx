import { cn } from '@/lib/utils';
import { type VoiceAgentInfo } from '@/lib/voice-agents';

export function agentInitials(agent: VoiceAgentInfo) {
  return agent.name
    .split(/[\s-]+/)
    .slice(0, 2)
    .map((w) => w[0])
    .join('')
    .toUpperCase();
}

/** Square badge with the agent's initials, in the agent's green. Needs an `.agent-theme` parent. */
export function AgentMonogram({ agent, className }: { agent: VoiceAgentInfo; className?: string }) {
  return (
    <span
      aria-hidden
      className={cn(
        'flex size-12 shrink-0 items-center justify-center rounded-xl bg-[var(--a-badge-bg)] font-mono text-lg font-bold text-[var(--a-badge-fg)]',
        className
      )}
    >
      {agentInitials(agent)}
    </span>
  );
}
