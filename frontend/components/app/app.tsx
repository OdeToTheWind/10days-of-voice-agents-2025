'use client';

import { RoomAudioRenderer, StartAudio } from '@livekit/components-react';
import type { AppConfig } from '@/app-config';
import { SessionProvider } from '@/components/app/session-provider';
import { ViewController } from '@/components/app/view-controller';
import { Toaster } from '@/components/livekit/toaster';
import { type VoiceAgentInfo, agentStyle } from '@/lib/voice-agents';

interface AppProps {
  appConfig: AppConfig;
  agent: VoiceAgentInfo;
}

/** One agent's page: its intro, then the call with live transcript. */
export function App({ appConfig, agent }: AppProps) {
  return (
    <SessionProvider appConfig={appConfig}>
      <main className="agent-theme grid min-h-svh grid-cols-1" style={agentStyle(agent)}>
        <ViewController agent={agent} />
      </main>
      <StartAudio label="Start Audio" />
      <RoomAudioRenderer />
      <Toaster />
    </SessionProvider>
  );
}
