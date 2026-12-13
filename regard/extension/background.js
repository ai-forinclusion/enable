// Regard: service worker. Opens Regard on the clicked tab, owns the offscreen document (camera + OCR),
// takes screenshots for image OCR, relays the camera permission page, and counts the daily jetons.
import { quotaState, spend, activate, deactivate } from './quota.js';

const OFFSCREEN = 'offscreen.html';
let creating = null;

async function ensureOffscreen() {
  if (await chrome.offscreen.hasDocument()) return;
  creating ||= chrome.offscreen.createDocument({
    url: OFFSCREEN,
    reasons: ['USER_MEDIA', 'WORKERS'],
    justification: 'Suivi du regard par webcam (MediaPipe) et lecture du texte des images (Tesseract), sur cet ordinateur.',
  }).finally(() => { creating = null; });
  await creating;
}

async function flash(tabId, text) {
  await chrome.action.setBadgeBackgroundColor({ tabId, color: '#C4271B' });
  await chrome.action.setBadgeText({ tabId, text });
  await chrome.action.setTitle({ tabId, title: 'Regard ne peut pas s\'ouvrir sur cette page (pages du navigateur, boutique d\'extensions, lecteur PDF).' });
  setTimeout(() => chrome.action.setBadgeText({ tabId, text: '' }).catch(() => {}), 4000);
}

/** Opens Regard on the tab, or closes it if it is already open. Returns false if the page forbids extensions. */
async function openOn(tabId, { toggle = true } = {}) {
  try {
    const [{ result: present }] = await chrome.scripting.executeScript({ target: { tabId }, func: () => !!window.__regard });
    if (present) {
      if (toggle) await chrome.scripting.executeScript({ target: { tabId }, func: () => window.__regard.toggle() });
      return true;
    }
    await chrome.scripting.insertCSS({ target: { tabId }, files: ['page.css'] });
    await chrome.scripting.executeScript({ target: { tabId }, files: ['content.js'] });
    return true;
  } catch (e) {
    console.warn('Regard: injection impossible', e);
    flash(tabId, '×');
    return false;
  }
}

chrome.action.onClicked.addListener(tab => openOn(tab.id));

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({ id: 'regard-ocr', title: 'Lire cette image avec Regard', contexts: ['image'] });
    chrome.contextMenus.create({ id: 'regard-say', title: 'Lire la sélection à voix haute (Regard)', contexts: ['selection'] });
  });
});

chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  if (!tab?.id) return;
  if (!(await openOn(tab.id, { toggle: false }))) return;
  const msg = info.menuItemId === 'regard-ocr' ? { type: 'ocr-image', srcUrl: info.srcUrl } : { type: 'say-selection', text: info.selectionText };
  // The panel may still be starting: retry for a moment.
  for (let i = 0; i < 20; i++) {
    try { await chrome.tabs.sendMessage(tab.id, msg); return; } catch { await new Promise(r => setTimeout(r, 100)); }
  }
});

let permissionOpener = null;
chrome.runtime.onMessage.addListener((msg, sender, reply) => {
  const answer = p => { p.then(r => reply(r), e => reply({ error: e.message || String(e) })); return true; };
  if (msg.type === 'quota') return answer(quotaState());
  if (msg.type === 'spend') return answer(spend(msg.kind));
  if (msg.type === 'activate') return answer(activate(msg.code));
  if (msg.type === 'deactivate') return answer(deactivate());
  if (msg.type === 'open-plans') {
    chrome.tabs.create({ url: chrome.runtime.getURL('plans.html'), index: (sender.tab?.index ?? 0) + 1 });
    return;
  }
  if (msg.type === 'ensure-offscreen') {
    ensureOffscreen().then(() => reply({ ok: true }), e => reply({ ok: false, error: String(e) }));
    return true;
  }
  if (msg.type === 'capture') {            // screenshot of the visible tab, for image OCR when the image cannot be downloaded
    chrome.tabs.captureVisibleTab(sender.tab.windowId, { format: 'png' })
      .then(dataUrl => reply({ dataUrl }), e => reply({ error: String(e) }));
    return true;
  }
  if (msg.type === 'open-permission') {
    permissionOpener = sender.tab?.id ?? null;
    chrome.tabs.create({ url: chrome.runtime.getURL('permission.html'), index: (sender.tab?.index ?? 0) + 1 });
    return;
  }
  if (msg.type === 'cam-granted') {
    const opener = permissionOpener; permissionOpener = null;
    if (sender.tab?.id) setTimeout(() => chrome.tabs.remove(sender.tab.id).catch(() => {}), 1200);
    if (opener !== null) {
      chrome.tabs.update(opener, { active: true }).catch(() => {});
      chrome.tabs.sendMessage(opener, { type: 'cam-granted' }).catch(() => {});
    }
  }
});
