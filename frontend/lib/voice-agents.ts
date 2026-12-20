// The ten voice agents. `key` must match AGENTS in backend/src/voice_agents/__init__.py:
// the room is named `va-<key>-<random>` and the backend starts the matching agent.

export interface VoiceAgentInfo {
  key: string;
  day: number;
  name: string;
  role: string;
  description: string;
  tryThis: string;
  accent: string;
  logo?: string;
}

export const VOICE_AGENTS: VoiceAgentInfo[] = [
  {
    key: 'day01-assistant',
    day: 1,
    name: 'Voice Assistant',
    role: 'General helper',
    description: 'A friendly all-purpose assistant: ask it anything and get short spoken answers.',
    tryThis: 'Explain how rainbows form.',
    accent: '#2563eb',
  },
  {
    key: 'day02-barista',
    day: 2,
    name: 'Brew Haven Barista',
    role: 'Coffee orders',
    description:
      'Takes your coffee order one question at a time (drink, size, milk, extras, name) and saves it.',
    tryThis: "I'd like a large oat milk latte.",
    accent: '#92400e',
  },
  {
    key: 'day03-wellness',
    day: 3,
    name: 'Wellness Companion',
    role: 'Daily check-in',
    description:
      'A calm daily check-in on mood, energy and small goals, remembering how your last one went.',
    tryThis: "I'm a bit tired today.",
    accent: '#0f766e',
  },
  {
    key: 'day04-tutor',
    day: 4,
    name: 'Teach-the-Tutor',
    role: 'Geography tutor',
    description: 'Learn, quiz and teach-back modes for geography topics, each with its own voice.',
    tryThis: "Let's learn about continents, then quiz me.",
    accent: '#7c3aed',
  },
  {
    key: 'day05-sdr',
    day: 5,
    name: 'Razorpay SDR',
    role: 'Sales rep',
    description:
      'Answers questions from the Razorpay FAQ and collects your details as a sales lead.',
    tryThis: 'How long do settlements take?',
    accent: '#1d4ed8',
  },
  {
    key: 'day06-fraud',
    day: 6,
    name: 'Fraud Alert Desk',
    role: 'Bank security call',
    description:
      'A demo bank calls about a suspicious card payment, verifies you, then marks it safe or fraud.',
    tryThis: 'This is John. (Security answer: 2345)',
    accent: '#b91c1c',
  },
  {
    key: 'day07-grocery',
    day: 7,
    name: 'Blink Basket',
    role: 'Grocery ordering',
    description:
      'Browse groceries, build a cart, add ingredients for a dish and place the order by voice.',
    tryThis: 'Add what I need for cheese toast.',
    accent: '#16a34a',
    logo: '/agents/blink-basket.png',
  },
  {
    key: 'day08-game-master',
    day: 8,
    name: 'Moon Nexus Game Master',
    role: 'Fantasy adventure',
    description:
      'Lujanne narrates a short choose-your-path fantasy adventure, tracking your journal and items.',
    tryThis: 'Pick up the cracked opal.',
    accent: '#4338ca',
    logo: '/agents/dragon-prince.png',
  },
  {
    key: 'day09-ecommerce',
    day: 9,
    name: 'NovaCart Shopper',
    role: 'Online shopping',
    description:
      'Search a clothing and gadgets catalog by price, colour and size, then check out an order.',
    tryThis: 'Show me hoodies under 40 dollars.',
    accent: '#c2410c',
  },
  {
    key: 'day10-improv',
    day: 10,
    name: 'Improv Battle',
    role: 'Game show host',
    description:
      'A TV improv host gives you absurd scenes to perform, reacts to each one and recaps your style.',
    tryThis: "I'm ready, my name is Sam.",
    accent: '#db2777',
    logo: '/agents/improv-battle.png',
  },
];

export const VOICE_AGENT_KEYS = VOICE_AGENTS.map((a) => a.key);

export function getVoiceAgent(key: string | undefined): VoiceAgentInfo | undefined {
  return VOICE_AGENTS.find((a) => a.key === key);
}
