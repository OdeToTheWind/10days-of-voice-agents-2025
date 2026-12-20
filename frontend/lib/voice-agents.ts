// The ten voice agents. `key` must match AGENTS in backend/src/voice_agents/__init__.py:
// each agent's page lives at /agents/<key>, its call room is named `va-<key>-<random>`,
// and the backend starts the matching agent.

// Each agent uses one column of the green palette (see styles/globals.css):
// `strong` for text and badges on light backgrounds, `mid` for visuals and for text on
// dark backgrounds, `soft` for tinted backgrounds.
type Shade = 'olive' | 'green' | 'teal';
type Row = 1 | 2 | 3;

export interface VoiceAgentInfo {
  key: string;
  day: number;
  name: string;
  role: string;
  description: string;
  prompts: string[];
  note?: string;
  shade: Shade;
  strongRow: Row;
}

export const VOICE_AGENTS: VoiceAgentInfo[] = [
  {
    key: 'day01-assistant',
    day: 1,
    name: 'Voice Assistant',
    role: 'General helper',
    description: 'A friendly all-purpose assistant. Ask it anything and get short spoken answers.',
    prompts: ['Explain how rainbows form.', 'Give me a quick dinner idea.', 'Tell me a fun fact.'],
    shade: 'green',
    strongRow: 2,
  },
  {
    key: 'day02-barista',
    day: 2,
    name: 'Brew Haven Barista',
    role: 'Coffee orders',
    description:
      'Takes your coffee order one question at a time (drink, size, milk, extras and name), then saves it.',
    prompts: [
      "I'd like a large oat milk latte.",
      'Add an extra shot and vanilla syrup.',
      "That's all. My name is Sam.",
    ],
    shade: 'olive',
    strongRow: 2,
  },
  {
    key: 'day03-wellness',
    day: 3,
    name: 'Wellness Companion',
    role: 'Daily check-in',
    description:
      'A calm daily check-in on mood, energy and small goals. It remembers how your last check-in went.',
    prompts: [
      "I'm a bit tired today.",
      'Work has been stressful this week.',
      'I want to go for a walk and sleep early.',
    ],
    note: 'Not medical advice.',
    shade: 'teal',
    strongRow: 2,
  },
  {
    key: 'day04-tutor',
    day: 4,
    name: 'Teach-the-Tutor',
    role: 'Geography tutor',
    description:
      'Learn, quiz and teach-back modes for geography topics. Each mode speaks with its own voice.',
    prompts: [
      "Let's learn about continents.",
      'Now quiz me on it.',
      'Let me teach it back to you.',
    ],
    shade: 'green',
    strongRow: 3,
  },
  {
    key: 'day05-sdr',
    day: 5,
    name: 'Razorpay SDR',
    role: 'Sales rep',
    description:
      'Answers questions from the Razorpay FAQ and collects your details as a sales lead.',
    prompts: [
      'How long do settlements take?',
      'Do you support international payments?',
      "I run a small online store, that's all for now.",
    ],
    shade: 'teal',
    strongRow: 3,
  },
  {
    key: 'day06-fraud',
    day: 6,
    name: 'Fraud Alert Desk',
    role: 'Bank security call',
    description:
      'A demo bank calls about a suspicious card payment, checks who you are, then marks it safe or fraud.',
    prompts: ['This is John.', 'The answer is 2345.', "No, I didn't make that purchase."],
    note: 'Demo customer: John. Security answer: 2345. All data is fictional.',
    shade: 'olive',
    strongRow: 1,
  },
  {
    key: 'day07-grocery',
    day: 7,
    name: 'Blink Basket',
    role: 'Grocery ordering',
    description:
      'Browse groceries, build a cart, add the ingredients for a dish and place the order by voice.',
    prompts: [
      'What fruits do you have?',
      'Add what I need for cheese toast.',
      "What's in my cart? Place the order.",
    ],
    shade: 'green',
    strongRow: 1,
  },
  {
    key: 'day08-game-master',
    day: 8,
    name: 'Moon Nexus Game Master',
    role: 'Fantasy adventure',
    description:
      'Lujanne narrates a short choose-your-path fantasy adventure and keeps track of your journal and items.',
    prompts: ['My name is Rayla.', 'Pick up the cracked opal.', 'Show my journal.'],
    shade: 'teal',
    strongRow: 1,
  },
  {
    key: 'day09-ecommerce',
    day: 9,
    name: 'NovaCart Shopper',
    role: 'Online shopping',
    description:
      'Search a clothing and gadgets catalog by price, colour and size, then check out an order.',
    prompts: [
      'Show me hoodies under 40 dollars.',
      'Add the first one in black, size M.',
      "What's my total? Check out.",
    ],
    shade: 'olive',
    strongRow: 3,
  },
  {
    key: 'day10-improv',
    day: 10,
    name: 'Improv Battle',
    role: 'Game show host',
    description:
      'A TV improv host gives you absurd scenes to act out, reacts to each one and recaps your style.',
    prompts: ["I'm ready, my name is Sam.", 'End scene.', 'Next scene, please.'],
    shade: 'green',
    strongRow: 2,
  },
];

export const VOICE_AGENT_KEYS = VOICE_AGENTS.map((a) => a.key);

export function getVoiceAgent(key: string | undefined): VoiceAgentInfo | undefined {
  return VOICE_AGENTS.find((a) => a.key === key);
}

export function agentPath(agent: VoiceAgentInfo): string {
  return `/agents/${agent.key}`;
}

export function neighbours(agent: VoiceAgentInfo) {
  const i = VOICE_AGENTS.findIndex((a) => a.key === agent.key);
  return {
    previous: i > 0 ? VOICE_AGENTS[i - 1] : undefined,
    next: i < VOICE_AGENTS.length - 1 ? VOICE_AGENTS[i + 1] : undefined,
  };
}

/**
 * CSS variables for one agent's colours. `.agent-theme` in globals.css swaps them for dark mode.
 */
export function agentStyle(agent: VoiceAgentInfo): React.CSSProperties {
  const s = agent.shade;
  return {
    '--agent-strong': `var(--g-${s}-${agent.strongRow})`,
    '--agent-mid': `var(--g-${s}-4)`,
    '--agent-soft': `var(--g-${s}-6)`,
    '--agent-light': `var(--g-${s}-5)`,
  } as React.CSSProperties;
}
