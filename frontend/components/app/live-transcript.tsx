'use client';

import { useEffect, useRef } from 'react';
import {
  type ReceivedChatMessage,
  useIsSpeaking,
  useLocalParticipant,
} from '@livekit/components-react';
import { cn } from '@/lib/utils';

interface LiveTranscriptProps {
  messages: ReceivedChatMessage[];
  agentName: string;
  className?: string;
}

function SpeakingDots() {
  return (
    <span className="inline-flex gap-1" aria-hidden>
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          className="size-1.5 animate-bounce rounded-full bg-current"
          style={{ animationDelay: `${i * 120}ms` }}
        />
      ))}
    </span>
  );
}

/**
 * The conversation as live text. Speech-to-text for the user and the agent's spoken words
 * stream in as they happen: LiveKit sends partial transcripts that update in place.
 */
export function LiveTranscript({ messages, agentName, className }: LiveTranscriptProps) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const { localParticipant } = useLocalParticipant();
  const userSpeaking = useIsSpeaking(localParticipant);

  // Keep the newest words in view while text streams in.
  const lastText = messages.at(-1)?.message;
  useEffect(() => {
    const el = scrollRef.current;
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' });
  }, [messages.length, lastText, userSpeaking]);

  return (
    <div className={cn('flex min-h-0 flex-col', className)}>
      <div className="border-border flex items-center justify-between border-b px-4 py-3">
        <h2 className="text-foreground text-sm font-semibold">Live transcript</h2>
        <span className="text-muted-foreground flex items-center gap-2 font-mono text-[11px] font-bold tracking-wider uppercase">
          <span className="relative flex size-2">
            <span className="absolute inline-flex size-full animate-ping rounded-full bg-[var(--a-visual)] opacity-75" />
            <span className="relative inline-flex size-2 rounded-full bg-[var(--a-visual)]" />
          </span>
          Speech to text
        </span>
      </div>

      <div
        ref={scrollRef}
        className="min-h-0 flex-1 space-y-3 overflow-y-auto px-4 py-4"
        aria-live="polite"
        aria-label="Conversation transcript"
      >
        {messages.length === 0 && (
          <p className="text-muted-foreground py-8 text-center text-sm">
            Say hello. Your words and {agentName}’s replies will appear here as you speak.
          </p>
        )}

        {messages.map((m) => {
          const isUser = m.from?.isLocal === true;
          return (
            <div key={m.id} className={cn('flex flex-col', isUser ? 'items-end' : 'items-start')}>
              <span className="text-muted-foreground mb-1 px-1 text-[11px] font-semibold">
                {isUser ? 'You' : agentName}
              </span>
              <p
                className={cn(
                  'max-w-[85%] rounded-2xl px-4 py-2 text-[15px] leading-6 whitespace-pre-wrap',
                  isUser
                    ? 'bg-primary text-primary-foreground rounded-br-md'
                    : 'text-foreground rounded-bl-md bg-[var(--a-tint)]'
                )}
              >
                {m.message}
              </p>
            </div>
          );
        })}

        {userSpeaking && (
          <div className="flex justify-end">
            <span className="text-primary flex items-center gap-2 px-1 text-xs font-semibold">
              Listening <SpeakingDots />
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
