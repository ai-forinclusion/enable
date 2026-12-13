import { useState } from 'react'

// Demo page with PLANTED accessibility barriers (see README "Planted barriers").
export default function Inscription() {
  const [nom, setNom] = useState('')
  const [cin, setCin] = useState('')
  const [faculte, setFaculte] = useState('')
  const [message, setMessage] = useState('')

  function envoyer() {
    if (!nom.trim() || !/^\d{8}$/.test(cin) || !faculte) {
      setMessage('Veuillez remplir tous les champs (CIN : 8 chiffres).')
      return
    }
    setMessage(`Inscription enregistrée — N° 2026-${cin.slice(-4)}`)
  }

  return (
    <main className="card">
      <header className="brand">
        <img src="/img/logo.svg" className="logo" alt="Logo de l’Université El Amal" />
        <div>
          <h1>Inscription universitaire 2026-2027</h1>
          <p className="sub">Université El Amal — site de démonstration</p>
        </div>
      </header>

      {/* PLANTED barrier: the ticker scrolls forever, even when the user asks to reduce motion (WCAG 2.2.2) */}
      <p className="ticker"><span>Nouveau : les inscriptions ferment le 30 septembre · Résultats du bac en ligne · Bourses 2026-2027 ouvertes</span></p>

      <form className="form" onSubmit={(e) => e.preventDefault()}>
        <label htmlFor="nom">Nom et prénom</label>
        <input id="nom" value={nom} onChange={(e) => setNom(e.target.value)} autoComplete="name" />

        <label className="lbl" htmlFor="numero-de-cin">Numéro de CIN</label>
        <input id="numero-de-cin" value={cin} onChange={(e) => setCin(e.target.value)} inputMode="numeric" maxLength={8} />
        <p className="hint">8 chiffres, tels qu'ils figurent au recto de la carte.</p>

        <label htmlFor="faculte">Faculté</label>
        <select id="faculte" value={faculte} onChange={(e) => setFaculte(e.target.value)}>
          <option value="">—</option>
          <option value="fst">Faculté des sciences</option>
          <option value="fdsp">Faculté de droit</option>
          <option value="flsh">Faculté des lettres</option>
        </select>

        {/* PLANTED barrier: justified fine print with tight line spacing, hard to read with dyslexia.
            PLANTED (advice only): a 40-word administrative sentence the simplifier should flag, never rewrite in code */}
        <p className="notice">Conformément aux dispositions réglementaires en vigueur relatives à l'organisation des études universitaires, toute inscription dont les informations s'avéreraient inexactes ou incomplètes après vérification par les services compétents de l'établissement sera considérée comme nulle et non avenue, sans préjudice d'éventuelles poursuites. Les données sont traitées par l'université pour la seule gestion de votre dossier.</p>

        <button type="button" className="btn" onClick={envoyer}>Valider l'inscription</button>
      </form>

      <p role="status" className="resultat">{message}</p>
    </main>
  )
}
