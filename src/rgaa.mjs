// Map what the agents MEASURED to RGAA 4.1 criteria. Anything not measured stays "à auditer".
export const RGAA_TOTAL = 106;

const rule = ids => r => !r.axe.some(v => ids.includes(v.id));
const rtl = ids => r => !r.rtl.issues.some(i => ids.includes(i.id));

export const MEASURED = [
  { id: '1.1', title: 'Chaque image porteuse d\'information a-t-elle une alternative textuelle ?', how: 'axe image-alt, svg-img-alt, role-img-alt',
    test: rule(['image-alt', 'svg-img-alt', 'role-img-alt', 'input-image-alt', 'area-alt', 'object-alt']) },
  { id: '3.2', title: 'Le contraste entre la couleur du texte et son arrière-plan est-il suffisant ?', how: 'axe color-contrast',
    test: rule(['color-contrast']) },
  { id: '7.1', title: 'Chaque script est-il compatible avec les technologies d\'assistance ?', how: 'tâche réelle + éléments cliquables non exposés + axe aria-*',
    test: r => r.clickables.length === 0 && !r.axe.some(v => /^aria-|button-name/.test(v.id)) && r.task.steps.every(s => s.blocker !== 'introuvable' || s.role !== 'button') },
  { id: '7.3', title: 'Chaque script est-il contrôlable par le clavier et par tout dispositif de pointage ?', how: 'tâche réalisée au clavier seul (Tab, Entrée, Espace)',
    test: r => r.task.success && r.clickables.length === 0 },
  { id: '7.5', title: 'Les messages de statut sont-ils correctement restitués par les technologies d\'assistance ?', how: 'confirmation dans une zone role="status"/aria-live',
    test: r => r.task.expect.announced },
  { id: '8.3', title: 'Dans chaque page web, la langue par défaut est-elle présente ?', how: 'axe html-has-lang + contrôle AR/FR',
    test: r => rule(['html-has-lang'])(r) && rtl(['lang-missing'])(r) },
  { id: '8.4', title: 'La langue par défaut est-elle pertinente ?', how: 'axe html-lang-valid + détection arabe/français',
    test: r => rule(['html-lang-valid'])(r) && rtl(['lang-mismatch', 'lang-missing'])(r) },
  { id: '8.5', title: 'Chaque page web a-t-elle un titre de page ?', how: 'axe document-title', test: rule(['document-title']) },
  { id: '8.10', title: 'Les changements du sens de lecture sont-ils signalés ?', how: 'dir="rtl" pour une page en arabe',
    test: rtl(['dir-missing']) },
  { id: '11.1', title: 'Chaque champ de formulaire a-t-il une étiquette ?', how: 'axe label, select-name + nom accessible lu par l\'agent',
    test: r => rule(['label', 'select-name'])(r) && r.transcript.every(s => s.name) },
  { id: '11.13', title: 'La finalité d\'un champ peut-elle être déduite ?', how: 'axe autocomplete-valid', test: rule(['autocomplete-valid']) },
];

export const MANUAL = [
  ['1.2', 'Images de décoration correctement ignorées'], ['1.3', 'Alternatives textuelles pertinentes (textes proposés par l\'IA à valider)'],
  ['3.1', 'Information non donnée uniquement par la couleur'], ['8.7', 'Changements de langue (passages français marqués automatiquement, à confirmer)'],
  ['10.7', 'Prise de focus visible'], ['11.2', 'Étiquettes pertinentes'], ['11.10', 'Contrôle de saisie et messages d\'erreur'],
  ['12.8', 'Ordre de tabulation cohérent'], ['13.x', 'Consultation (délais, documents bureautiques…)'],
];

export function status(result) {
  return MEASURED.map(c => ({ id: c.id, title: c.title, how: c.how, ok: !!c.test(result) }));
}

export function declaration({ site, task, before, after, date, llm }) {
  const sb = status(before), sa = status(after);
  const c = sa.filter(x => x.ok).length;
  const lines = [];
  lines.push(`# Déclaration d'accessibilité — BROUILLON`, '');
  lines.push(`> ⚠️ Projet généré par **A11y Agent** le ${date}. Il n'a **aucune valeur** de déclaration officielle tant qu'un auditeur humain n'a pas évalué les ${RGAA_TOTAL - sa.length} autres critères RGAA et validé les textes proposés par l'IA.`, '');
  lines.push(`**Site :** ${site} · **Référentiel :** RGAA 4.1 (WCAG 2.1 AA / EN 301 549) · **Parcours testé :** ${task.title}`, '');
  lines.push(`## État de conformité`, '');
  lines.push(`Non déterminé. Sur les **${sa.length} critères mesurés automatiquement**, ${c} sont respectés et ${sa.length - c} ne le sont pas. ${RGAA_TOTAL - sa.length} critères restent à auditer.`, '');
  lines.push(`## Critères mesurés`, '', `| Critère | Intitulé | Avant | Après | Mesure |`, `|---|---|---|---|---|`);
  for (let i = 0; i < sa.length; i++) lines.push(`| ${sa[i].id} | ${sa[i].title} | ${sb[i].ok ? '✅ C' : '❌ NC'} | ${sa[i].ok ? '✅ C' : '❌ NC'} | ${sa[i].how} |`);
  lines.push('', `## À évaluer par un auditeur humain`, '');
  for (const [id, t] of MANUAL) lines.push(`- [ ] **${id}** — ${t}`);
  lines.push(`- [ ] Les autres critères du référentiel (${RGAA_TOTAL - sa.length - MANUAL.length} environ)`, '');
  lines.push(`## Contenus non accessibles`, '');
  const nc = sa.filter(x => !x.ok);
  if (nc.length) for (const x of nc) lines.push(`- Critère ${x.id} non respecté (${x.how}).`); else lines.push('- Aucun parmi les critères mesurés.');
  lines.push('', `## Établissement de cette déclaration`, '',
    `- Technologies : HTML, CSS, JavaScript.`,
    `- Environnement de test : Chromium (Playwright), parcours au clavier seul et arbre d'accessibilité (rôle + nom accessible, comme NVDA/JAWS).`,
    `- Outils : axe-core, A11y Agent (agent de tâche, correcteur, vérificateur indépendant)${llm ? `, modèle de langage ${llm} pour les textes alternatifs AR/FR` : ''}.`,
    '', `## Retour d'information et contact`, '', `_À compléter par l'organisme : adresse, formulaire, téléphone._`, '');
  return lines.join('\n');
}
