import { useState } from 'react'
import Modal from '../components/Modal'

// Demo page with PLANTED accessibility barriers: the page never sets lang="ar" / dir="rtl"
// (right-to-left only comes from CSS), and see Modal.tsx for the keyboard trap.
export default function Facture() {
  const [reference, setReference] = useState('')
  const [montant, setMontant] = useState('')
  const [accord, setAccord] = useState(false)
  const [ouvert, setOuvert] = useState(false)
  const [message, setMessage] = useState('')

  function payer() {
    if (!/^\d{12}$/.test(reference) || !montant || !accord) {
      setMessage('أكمل المرجع (12 رقم) والمبلغ ووافق على الشروط.')
      return
    }
    setMessage(`تم الدفع ✓ رقم العملية ${reference.slice(-4)}`)
  }

  return (
    <main lang="ar" dir="rtl" className="card rtl">
      <h1>دفع فاتورة الكهرباء والغاز</h1>
      <p className="sub">ادفع فاتورتك من غير ما تتنقل.</p>

      <img src="/img/facture-steg.svg" className="facture" alt="نماذج دفع فواتير الكهرباء والغاز" />

      <form className="form" onSubmit={(e) => { e.preventDefault(); payer() }}>
        <label htmlFor="reference">مرجع الفاتورة</label>
        <input id="reference" value={reference} onChange={(e) => setReference(e.target.value)} inputMode="numeric" maxLength={12} />

        <label className="lbl" htmlFor="facture-33">المبلغ (د.ت)</label>
        <input id="facture-33" value={montant} onChange={(e) => setMontant(e.target.value)} inputMode="decimal" />

        <button type="button" className="link" onClick={() => setOuvert(true)}>اقرأ شروط الدفع</button>
        <p className="hint">{accord ? 'وافقت على الشروط ✓' : 'لازم توافق على الشروط قبل الدفع.'}</p>

        <button type="submit" className="btn">ادفع</button>
      </form>

      <p role="status" className="resultat">{message}</p>

      {ouvert && (
        <Modal title="شروط الدفع" onClose={() => setOuvert(false)}>
          <p>الدفع نهائي. يتم إرسال وصل إلى بريدك الإلكتروني.</p>
          <label className="check">
            <input type="checkbox" checked={accord} onChange={(e) => setAccord(e.target.checked)} />
            نوافق على الشروط
          </label>
        </Modal>
      )}
    </main>
  )
}
