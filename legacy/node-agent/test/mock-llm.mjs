// Scripted stand-in for the Claude API, so the agentic mode is tested offline and deterministically.
import http from 'node:http';
// Scripted "LLM": reads the heard stops from the prompt, acts like a sensible blind user.
http.createServer((req, res) => { let b=''; req.on('data', d => b += d); req.on('end', () => {
  const p = JSON.parse(b).messages[0].content.at(-1).text;
  if (!p.includes('élément par élément')) {
    const logo = p.includes('logo') || p.includes('Université El Amal —');
    return res.end(JSON.stringify({ content: [{ type: 'text', text: JSON.stringify(logo ? { decorative: false, ar: 'شعار جامعة الأمل', fr: "Logo de l'Université El Amal" } : { decorative: false, ar: 'مثال لبطاقة التعريف الوطنية: الرقم من 8 أرقام', fr: 'Exemple de carte d\'identité : le N° CIN a 8 chiffres' }) }] }));
  }
  const heard = p.split('Tab, élément par élément :\n')[1].split('\nMessages')[0].split('\n');
  const done = p.split('Actions déjà faites : ')[1].split('\n')[0];
  const want = [['Nom','fill','Ben Salah'],['Prénom','fill','Amira'],['CIN','fill','09876543'],['mail','fill','amira.bensalah@example.tn'],['Facult','select','Faculté des sciences'],['conditions','check'],['Valider','press']];
  let a = { do: 'stuck', reason: 'Les champs sont annoncés sans nom : impossible de savoir lequel est le nom ou le CIN.' };
  if (/Inscription enregistrée/.test(p)) a = { do: 'done', reason: 'Confirmation entendue.' };
  else for (const [k, d, v] of want) {
    const i = heard.findIndex(h => h.includes(k) && !/(valeur|coché)/.test(h));
    if (i >= 0 && !done.includes(`${d} ${i} `)) { a = { do: d, stop: i, value: v, reason: `J'entends « ${k} » : ${d}.` }; break; }
  }
  res.end(JSON.stringify({ content: [{ type: 'text', text: JSON.stringify(a) }] }));
}); }).listen(Number(process.env.PORT || 8787));
