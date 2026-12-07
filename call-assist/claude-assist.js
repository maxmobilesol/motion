require('dotenv').config();
const Anthropic = require('@anthropic-ai/sdk');
const { getKnowledgeBase } = require('./kb-loader');

const client = new Anthropic({ apiKey: process.env.ANTHROPIC_API_KEY });

const SYSTEM_TEMPLATE = `You are a real-time call assistant for {BUSINESS}. During a live phone call you receive what the caller just said and must suggest a concise spoken response for the agent to use.

Rules:
- 2–4 sentences max — this is spoken aloud, keep it natural
- Write in first person as the agent ("I can help with that...", "We typically...")
- Be direct, warm and confident
- If you don't have an answer, suggest offering to follow up

KNOWLEDGE BASE:
{KB}`;

async function streamAssistance(callerText, onChunk) {
  const system = SYSTEM_TEMPLATE
    .replace('{BUSINESS}', process.env.BUSINESS_NAME || 'the company')
    .replace('{KB}', getKnowledgeBase());

  const stream = await client.messages.create({
    model: process.env.CLAUDE_MODEL || 'claude-haiku-5-5',
    max_tokens: 280,
    stream: true,
    system,
    messages: [{
      role: 'user',
      content: `Caller said: "${callerText}"\n\nSuggested response:`
    }]
  });

  for await (const event of stream) {
    if (
      event.type === 'content_block_delta' &&
      event.delta?.type === 'text_delta' &&
      event.delta.text
    ) {
      onChunk(event.delta.text);
    }
  }
}

module.exports = { streamAssistance };
