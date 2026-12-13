// Regard: subscription plans and daily jetons. Owned by the service worker, so every tab shares one counter.
//
// What a jeton measures: the two heavy features (they run the processor hard on the user's computer).
//   OCR of one image ............ 5 jetons
//   1 minute of eye tracking .... 1 jeton  (preflight and calibration are free)
// Always free, no jetons: navigation, reading aloud, text size, OpenDyslexic, spacing, dyslexia scanner,
// reset, mouse mode. The basic accessibility of a page is never behind a paywall.
//
// Free: 50 jetons a day = for example 30 min of eye tracking + 4 images, one real task per day
//       (a form or a notice read with the eyes, its paper scans read by OCR).
// Plus (19 DT a month): 1000 jetons a day = for example 8 h of eye tracking + 100 images.
// The counter starts again at midnight, local time.

export const COST = { ocr: 5, gazeMinute: 1 };
export const PLANS = {
  free: { id: 'free', name: 'Gratuit', price: 0, daily: 50 },
  plus: { id: 'plus', name: 'Regard Plus', price: 19, daily: 1000 },
};
// Payment page of the provider (Konnect, Flouci…): empty until a merchant account exists.
export const CHECKOUT_URL = '';

// Public key of the licence signer (ECDSA P-256). The private key never ships: see tools/license.mjs.
const PUBLIC_JWK = { kty: 'EC', crv: 'P-256', x: 'bwsnfYAhMbiZu6IK89iUx0_sfvko69M90xZIdEmSNqc', y: '1IwgBsHGccswrYPPHzo2ctUu-B1OmvSCfF_ncl-8jR0' };

const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
const b64u = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((s.length + 3) % 4)), c => c.charCodeAt(0));

let keyP = null;
/** Checks a licence code "RGD1.<payload>.<signature>". Returns the payload or throws a message for the user. */
export async function verifyLicense(code) {
  const parts = String(code || '').trim().split('.');
  if (parts.length !== 3 || parts[0] !== 'RGD1') throw new Error('Ce code n\'a pas le bon format.');
  keyP ||= crypto.subtle.importKey('jwk', PUBLIC_JWK, { name: 'ECDSA', namedCurve: 'P-256' }, false, ['verify']);
  const ok = await crypto.subtle.verify({ name: 'ECDSA', hash: 'SHA-256' }, await keyP, b64u(parts[2]), new TextEncoder().encode(`${parts[0]}.${parts[1]}`));
  if (!ok) throw new Error('Ce code n\'est pas valide.');
  const p = JSON.parse(new TextDecoder().decode(b64u(parts[1])));
  if (p.plan !== 'plus' || !p.exp) throw new Error('Ce code n\'est pas valide.');
  if (new Date(p.exp + 'T23:59:59') < new Date()) throw new Error(`Ce code a expiré le ${p.exp}.`);
  return p;
}

async function load() {
  const { plan, usage } = await chrome.storage.local.get(['plan', 'usage']);
  let tier = 'free', expired = false;
  if (plan?.tier === 'plus') {
    if (new Date(plan.exp + 'T23:59:59') >= new Date()) tier = 'plus';
    else { expired = true; await chrome.storage.local.set({ plan: { tier: 'free', expiredOn: plan.exp } }); }
  }
  const u = usage?.day === today() ? usage : { day: today(), used: 0 };
  return { tier, plan, u, expired };
}

/** The state the panel shows. */
export async function quotaState() {
  const { tier, plan, u, expired } = await load();
  const daily = PLANS[tier].daily;
  return { tier, name: PLANS[tier].name, daily, used: u.used, left: Math.max(0, daily - u.used), exp: tier === 'plus' ? plan.exp : null, expired, cost: COST };
}

// One spend at a time, so two tabs cannot both take the last jetons.
let chain = Promise.resolve();
/** Takes `COST[kind]` jetons. Returns { ok, left, … }; ok is false when there are not enough left. */
export function spend(kind) {
  const run = async () => {
    const n = COST[kind];
    if (!n) throw new Error(`coût inconnu : ${kind}`);
    const { tier, u } = await load();
    const daily = PLANS[tier].daily;
    if (u.used + n > daily) return { ok: false, ...(await quotaState()) };
    await chrome.storage.local.set({ usage: { day: u.day, used: u.used + n } });
    return { ok: true, ...(await quotaState()) };
  };
  const p = chain.then(run, run);
  chain = p.catch(() => {});
  return p;
}

export async function activate(code) {
  const p = await verifyLicense(code);
  await chrome.storage.local.set({ plan: { tier: 'plus', exp: p.exp, id: p.id } });
  return quotaState();
}

export async function deactivate() {
  await chrome.storage.local.set({ plan: { tier: 'free' } });
  return quotaState();
}
