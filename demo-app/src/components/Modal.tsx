import { useEffect, useRef, type ReactNode } from 'react'

// PLANTED barrier: focus is trapped inside the dialog, Escape does nothing,
// and the only way out is a clickable <div> that the keyboard cannot reach.
export default function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const box = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const first = box.current?.querySelector<HTMLElement>('input, button, select, a[href]')
    first?.focus()
  }, [])

  function trap(e: React.KeyboardEvent) {
    if (e.key !== 'Tab') return
    const items = box.current?.querySelectorAll<HTMLElement>('input, button, select, a[href]') ?? []
    if (!items.length) return
    e.preventDefault()
    const i = Array.from(items).indexOf(document.activeElement as HTMLElement)
    const next = (i + (e.shiftKey ? -1 : 1) + items.length) % items.length
    items[next].focus()
  }

  return (
    <div className="overlay">
      <div className="modal" ref={box} onKeyDown={(e) => { if (e.key === 'Escape') onClose(); else trap(e) }}>
        <button type="button" className="close" onClick={onClose} aria-label="إغلاق">×</button>
        <h2>{title}</h2>
        {children}
      </div>
    </div>
  )
}
