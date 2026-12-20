import type { Metadata } from 'next';
import { headers } from 'next/headers';
import { notFound } from 'next/navigation';
import { App } from '@/components/app/app';
import { getAppConfig } from '@/lib/utils';
import { VOICE_AGENTS, getVoiceAgent } from '@/lib/voice-agents';

interface AgentPageProps {
  params: Promise<{ key: string }>;
}

export function generateStaticParams() {
  return VOICE_AGENTS.map((a) => ({ key: a.key }));
}

export async function generateMetadata({ params }: AgentPageProps): Promise<Metadata> {
  const agent = getVoiceAgent((await params).key);
  if (!agent) return {};
  return {
    title: `Day ${agent.day}: ${agent.name} · 10 Days of Voice Agents`,
    description: agent.description,
  };
}

export default async function AgentPage({ params }: AgentPageProps) {
  const agent = getVoiceAgent((await params).key);
  if (!agent) notFound();

  const appConfig = await getAppConfig(await headers());
  return <App appConfig={appConfig} agent={agent} />;
}
