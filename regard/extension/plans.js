// Regard: plans page. Shows today's jetons, the two plans, and activates a Regard Plus code.
import { PLANS, COST, CHECKOUT_URL } from './quota.js';

const $ = id => document.getElementById(id);
const fmtDate = iso => iso.split('-').reverse().join('/');
const ex = daily => {   // a concrete example of what a daily budget covers
  const imgs = daily >= 500 ? 100 : 4, mins = daily - imgs * COST.ocr;
  return `par exemple ${mins >= 120 ? `${Math.floor(mins / 60)} h` : `${mins} min`} de suivi du regard et ${imgs} images`;
};

$('freeDaily').textContent = PLANS.free.daily; $('plusDaily').textContent = PLANS.plus.daily;
$('freeEx').textContent = ex(PLANS.free.daily); $('plusEx').textContent = ex(PLANS.plus.daily);
$('cOcr').textContent = `${COST.ocr} jetons`; $('cGaze').textContent = `${COST.gazeMinute} jeton`;

function render(q) {
  if (!q || q.error) { $('today').textContent = 'Le compteur de jetons est indisponible.'; return; }
  $('free').classList.toggle('current', q.tier === 'free');
  $('plus').classList.toggle('current', q.tier === 'plus');
  $('freeBtn').hidden = q.tier !== 'plus';
  $('buy').hidden = q.tier === 'plus';
  $('today').textContent = `${q.name} : ${q.used} jetons utilisés sur ${q.daily}, il en reste ${q.left}.`
    + (q.tier === 'plus' ? ` Abonnement valable jusqu'au ${fmtDate(q.exp)}.` : '')
    + (q.expired ? ' Votre abonnement Plus a expiré : vous êtes revenu à l\'offre gratuite.' : '');
  $('meterFill').style.width = Math.min(100, q.used / q.daily * 100) + '%';
  const m = $('meter'); m.setAttribute('aria-valuemax', q.daily); m.setAttribute('aria-valuenow', q.used);
  m.setAttribute('aria-valuetext', `${q.left} jetons restants sur ${q.daily}`);
}
const refresh = () => chrome.runtime.sendMessage({ type: 'quota' }).then(render);
refresh();
chrome.storage.onChanged.addListener((ch, area) => { if (area === 'local' && (ch.usage || ch.plan)) refresh(); });

if (!CHECKOUT_URL) { $('buy').disabled = true; $('buyNote').hidden = false; }
$('buy').onclick = () => { if (CHECKOUT_URL) location.href = CHECKOUT_URL; };

$('form').onsubmit = async e => {
  e.preventDefault();
  const msg = $('msg'); msg.className = ''; msg.textContent = 'Vérification…';
  const r = await chrome.runtime.sendMessage({ type: 'activate', code: $('code').value });
  if (r?.error) { msg.className = 'bad'; msg.textContent = r.error; $('code').focus(); return; }
  msg.className = 'ok'; msg.textContent = `Regard Plus est actif jusqu'au ${fmtDate(r.exp)} : ${r.daily} jetons par jour.`;
  $('code').value = ''; render(r);
};
$('freeBtn').onclick = async () => {
  if (!confirm('Revenir à l\'offre gratuite ? Votre code Plus ne sera plus utilisé sur ce navigateur.')) return;
  render(await chrome.runtime.sendMessage({ type: 'deactivate' }));
  $('msg').className = ''; $('msg').textContent = 'Vous êtes sur l\'offre gratuite.';
};
