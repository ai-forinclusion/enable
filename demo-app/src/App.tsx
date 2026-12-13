import { Link, Navigate, Route, Routes } from 'react-router-dom'
import Inscription from './pages/Inscription'
import Facture from './pages/Facture'

export default function App() {
  return (
    <>
      <nav className="topnav">
        <Link to="/inscription">Inscription universitaire</Link>
        <Link to="/facture">دفع فاتورة</Link>
        {/* PLANTED barrier: icon-only button with no accessible name */}
        <button type="button" className="icon-btn" aria-label="Notifications" onClick={() => alert('Aucune notification')}>
          <svg width="22" height="22" viewBox="0 0 24 24" fill="#fff"><path d="M12 22a2.5 2.5 0 0 0 2.5-2.5h-5A2.5 2.5 0 0 0 12 22Zm7-6V11a7 7 0 0 0-5.5-6.84V3a1.5 1.5 0 0 0-3 0v1.16A7 7 0 0 0 5 11v5l-2 2v1h18v-1Z"/></svg>
        </button>
      </nav>
      <Routes>
        <Route path="/" element={<Navigate to="/inscription" replace />} />
        <Route path="/inscription" element={<Inscription />} />
        <Route path="/facture" element={<Facture />} />
      </Routes>
    </>
  )
}
