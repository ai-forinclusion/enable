// Asks for the camera once, for the extension itself (chrome-extension:// origin), so the offscreen engine can use it on every site.
const msg = document.getElementById('msg');
const done = () => {
  msg.className = 'ok';
  msg.textContent = 'Caméra autorisée. Retour à votre page…';
  chrome.runtime.sendMessage({ type: 'cam-granted' });
};
document.getElementById('allow').onclick = async () => {
  msg.className = ''; msg.textContent = 'Répondez à la demande du navigateur, en haut de la page.';
  try {
    const s = await navigator.mediaDevices.getUserMedia({ video: true });
    s.getTracks().forEach(t => t.stop());
    done();
  } catch (e) {
    msg.className = 'bad';
    msg.textContent = e.name === 'NotAllowedError'
      ? 'Accès refusé. Cliquez sur l\'icône caméra dans la barre d\'adresse pour l\'autoriser, puis réessayez.'
      : e.name === 'NotFoundError' ? 'Aucune caméra trouvée sur cet ordinateur.'
      : e.name === 'NotReadableError' ? 'La caméra est utilisée par une autre application (Teams, Zoom…). Fermez-la et réessayez.'
      : 'Erreur : ' + e.message;
  }
};
navigator.permissions.query({ name: 'camera' }).then(p => { if (p.state === 'granted') done(); }).catch(() => {});
document.getElementById('allow').focus();
