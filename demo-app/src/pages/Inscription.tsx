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
        <img src="/img/logo.svg" className="logo" alt="Logo de l'Université El Amal" />
        <div>
          <h1>Inscription universitaire 2026-2027</h1>
          <p className="sub">Université El Amal — site de démonstration</p>
        </div>
      </header>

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

        <button type="button" className="btn" onClick={envoyer}>Valider l'inscription</button>
      </form>

      <p role="status" className="resultat">{message}</p>
    </main>
  )
}
