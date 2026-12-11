// Optional LLM (Claude) for the two fixes that need judgement: image descriptions and missing labels.
// Without ANTHROPIC_API_KEY the agent still runs: it falls back to rules and flags the text for review.
const KEY = process.env.ANTHROPIC_API_KEY;
const MODEL = process.env.A11Y_MODEL || 'claude-sonnet-5-5';

export const llmEnabled = () => !!KEY;
export const llmModel = () => (KEY ? MODEL : null);

export async function ask(content, maxTokens = 300) {
  const res = await fetch((process.env.ANTHROPIC_BASE_URL || 'https://api.anthropic.com') + '/v1/messages', {
    method: 'POST',
    headers: { 'x-api-key': KEY, 'anthropic-version': '2023-06-01', 'content-type': 'application/json' },
    body: JSON.stringify({ model: MODEL, max_tokens: maxTokens, messages: [{ role: 'user', content }] }),
  });
  if (!res.ok) throw new Error(`LLM ${res.status}: ${(await res.text()).slice(0, 200)}`);
  const j = await res.json();
  return j.content.map(c => c.text || '').join('').trim();
}

function parseJson(text) {
  const m = text.match(/\{[\s\S]*\}/);
  return m ? JSON.parse(m[0]) : null;
}

/**
 * Describe an image for a blind user, in Arabic and French.
 * Returns { decorative, ar, fr } or null when the LLM is off or fails.
 */
export async function describeImage({ pngBase64, context, pageLang }) {
  if (!KEY) return null;
  const prompt = `You write alt text for a public-service web page used in Tunisia (page language: ${pageLang}).
Context around the image on the page: """${context}"""
Rules:
- If the image is purely decorative or repeats adjacent text, answer {"decorative": true}.
- Otherwise describe its PURPOSE for a blind user filling this page, not its pixels. Max 120 characters per language.
- Do not start with "image of" / "صورة لـ". Use Modern Standard Arabic for "ar" and French for "fr".
Answer only JSON: {"decorative": false, "ar": "...", "fr": "..."}`;
  try {
    return parseJson(await ask([
      { type: 'image', source: { type: 'base64', media_type: 'image/png', data: pngBase64 } },
      { type: 'text', text: prompt },
    ]));
  } catch (e) { console.warn('[llm] describeImage:', e.message); return null; }
}

/** Propose a short bilingual accessible name for a form control with no visible label. */
export async function nameControl({ html, context, pageLang }) {
  if (!KEY) return null;
  const prompt = `A form control on a Tunisian public-service page (language: ${pageLang}) has no label.
Control HTML: ${html}
Nearby text: """${context}"""
Propose its accessible name, as a sighted user would understand it, max 40 characters per language.
Answer only JSON: {"ar": "...", "fr": "..."}`;
  try { return parseJson(await ask([{ type: 'text', text: prompt }], 150)); }
  catch (e) { console.warn('[llm] nameControl:', e.message); return null; }
}
