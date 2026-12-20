'use client';

import React from 'react';
import { motion } from 'motion/react';
import { type AgentState, BarVisualizer, useVoiceAssistant } from '@livekit/components-react';
import type { AppConfig } from '@/app-config';
import { LiveTranscript } from '@/components/app/live-transcript';
import { AgentMonogram } from '@/components/home/agent-monogram';
import {
  AgentControlBar,
  type ControlBarControls,
} from '@/components/livekit/agent-control-bar/agent-control-bar';
import { useChatMessages } from '@/hooks/useChatMessages';
import { useConnectionTimeout } from '@/hooks/useConnectionTimout';
import { useDebugMode } from '@/hooks/useDebug';
import { cn } from '@/lib/utils';
import { type VoiceAgentInfo } from '@/lib/voice-agents';

const IN_DEVELOPMENT = process.env.NODE_ENV !== 'production';

const STATE_LABELS: Partial<Record<AgentState, string>> = {
  connecting: 'Connecting…',
  initializing: 'Getting ready…',
  listening: 'Listening',
  thinking: 'Thinking…',
  speaking: 'Speaking',
};

interface SessionViewProps {
  appConfig: AppConfig;
  agent: VoiceAgentInfo;
}

export const SessionView = ({
  appConfig,
  agent,
  ...props
}: React.ComponentProps<'section'> & SessionViewProps) => {
  useConnectionTimeout(200_000);
  useDebugMode({ enabled: IN_DEVELOPMENT });

  const messages = useChatMessages();
  const { state: agentState, audioTrack } = useVoiceAssistant();
  const stateLabel = STATE_LABELS[agentState] ?? 'Connecting…';

  const controls: ControlBarControls = {
    leave: true,
    microphone: true,
    chat: appConfig.supportsChatInput,
    camera: appConfig.supportsVideoInput,
    screenShare: appConfig.supportsScreenShare,
  };

  return (
    <section
      className="relative z-10 mx-auto flex h-svh w-full max-w-6xl flex-col gap-3 px-3 pt-16 pb-3 md:gap-4 md:px-6 md:pt-20 md:pb-6"
      {...props}
    >
      {/* Agent header */}
      <header className="flex items-center gap-3">
        <AgentMonogram agent={agent} className="size-10 text-sm" />
        <div className="min-w-0 flex-1">
          <p className="font-mono text-[11px] font-bold tracking-wider text-[var(--a-text)] uppercase">
            Day {String(agent.day).padStart(2, '0')} · {agent.role}
          </p>
          <h1 className="text-foreground truncate text-lg leading-tight font-semibold">
            {agent.name}
          </h1>
        </div>
        <span
          className={cn(
            'rounded-full border px-3 py-1 font-mono text-[11px] font-bold tracking-wider uppercase',
            agentState === 'speaking'
              ? 'border-transparent bg-[var(--a-badge-bg)] text-[var(--a-badge-fg)]'
              : 'border-border text-foreground bg-card'
          )}
          aria-live="polite"
        >
          {stateLabel}
        </span>
      </header>

      <div className="grid min-h-0 flex-1 grid-rows-[auto_1fr] gap-3 md:gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)] lg:grid-rows-1">
        {/* Voice visual */}
        <div className="border-border flex flex-col items-center justify-center gap-4 rounded-3xl border bg-[var(--a-tint)] p-4 lg:p-8">
          <BarVisualizer
            barCount={7}
            state={agentState}
            options={{ minHeight: 8 }}
            trackRef={audioTrack}
            className="flex h-20 w-full max-w-xs items-center justify-center gap-2 lg:h-48"
          >
            <span
              className={cn(
                'min-h-2 w-4 rounded-full bg-[var(--a-visual)] opacity-40 transition-all duration-150 lg:w-6',
                'data-[lk-highlighted=true]:opacity-100'
              )}
            />
          </BarVisualizer>
          <div className="hidden text-center lg:block">
            <p className="text-foreground text-sm font-semibold">Try saying</p>
            <ul className="mt-2 flex flex-wrap justify-center gap-2">
              {agent.prompts.map((p) => (
                <li
                  key={p}
                  className="bg-card text-foreground rounded-full border border-[var(--a-tint-strong)] px-3 py-1 text-xs"
                >
                  “{p}”
                </li>
              ))}
            </ul>
            {agent.note && <p className="text-muted-foreground mt-3 text-xs">{agent.note}</p>}
          </div>
        </div>

        {/* Live speech-to-text */}
        <LiveTranscript
          messages={messages}
          agentName={agent.name}
          className="bg-card border-border overflow-hidden rounded-3xl border"
        />
      </div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3, delay: 0.3 }}
      >
        <AgentControlBar controls={controls} className="mx-auto max-w-2xl" />
      </motion.div>
    </section>
  );
};
