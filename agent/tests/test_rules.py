"""Rule fixes work on ordinary markup, not only on the demo app's exact patterns, and pass the guardrails."""
from a11y_agent import guardrails
from a11y_agent.fixer import apply_edits, rule_edits
from a11y_agent.models import Finding

F = "demo-app/src/pages/X.tsx"


def fix(rule: str, line: int, src: str, **data) -> str:
    edits = rule_edits(Finding(id="f", rule=rule, source="axe", file=F, line=line, data=data), src)
    assert isinstance(edits, list), edits
    out, errs = apply_edits(src, edits)
    assert not errs, errs
    verdict = guardrails.check(F, src, out)
    assert verdict["ok"], verdict["problems"]
    return out


def wrap(body: str) -> str:
    return "export const X = () => (\n  <form>\n" + body + "  </form>\n);\n"


def test_multiline_div_with_arrow_handler_becomes_button():
    src = wrap('    <div className="cta" onClick={() => go(a > b)}>\n      <b>Payer</b> maintenant\n    </div>\n')
    out = fix("clickable-not-focusable", 3, src)
    assert '<button type="button" className="cta" onClick={() => go(a > b)}>' in out
    assert out.count("</button>") == 1 and "</div>" not in out


def test_nested_divs_close_on_the_right_tag():
    src = wrap('    <div className="card" onClick={open}>\n      <div className="t">Titre</div>\n    </div>\n')
    out = fix("clickable-not-focusable", 3, src)
    assert '<div className="t">Titre</div>\n    </button>' in out


def test_symbol_close_gets_a_name_in_page_language():
    out = fix("clickable-not-focusable", 3, wrap('    <span className="x" onClick={close}>×</span>\n'), page_lang="ar")
    assert '<button type="button" className="x" onClick={close} aria-label="إغلاق">×</button>' in out


def test_span_label_with_any_class_becomes_label():
    src = wrap('    <span className="field-title">Ville</span>\n    <input type="text" />\n')
    out = fix("label", 4, src)
    assert '<label className="field-title" htmlFor="ville">Ville</label>' in out and '<input id="ville" type="text" />' in out


def test_paragraph_label_uses_aria_labelledby():
    src = wrap('    <p className="hint">Numéro de téléphone</p>\n    <input type="tel" />\n')
    out = fix("label", 4, src)
    assert '<p className="hint" id="numero-de-telephone-label">' in out
    assert '<input aria-labelledby="numero-de-telephone-label" type="tel" />' in out


def test_label_search_stops_at_the_previous_field():
    src = wrap('    <div>Nom</div>\n    <input id="nom" />\n    <input type="text" />\n')
    r = rule_edits(Finding(id="f", rule="label", source="axe", file=F, line=5), src)
    assert isinstance(r, str)



MODAL = """export default function M({ onClose }: { onClose: () => void }) {
  function trap(e: React.KeyboardEvent) { if (e.key !== 'Tab') return }
  return (
    <div className="modal" onKeyDown={trap}>
      <button type="button" onClick={onClose}>x</button>
    </div>
  )
}
"""


def test_keyboard_trap_escape_calls_existing_close():
    out = fix("keyboard-trap", 4, MODAL)
    assert "onKeyDown={(e) => { if (e.key === 'Escape') onClose(); else trap(e) }}" in out


def test_other_handler_changes_still_rejected():
    for bad in ("onKeyDown={(e) => { if (e.key === 'Escape') submit(); else trap(e) }}",   # not a close function
                "onKeyDown={(e) => { if (e.key === 'Escape') onClose(); else trap(e); fetch('/x') }}",
                "onKeyDown={trap} onFocus={onClose}"):
        r = guardrails.check(F, MODAL, MODAL.replace("onKeyDown={trap}", bad))
        assert not r["ok"], bad


# --- plain HTML and Angular templates ---------------------------------------------------
H = "demo-app/src/app/form.component.html"


def fix_html(rule: str, line: int, src: str, **data) -> str:
    edits = rule_edits(Finding(id="f", rule=rule, source="axe", file=H, line=line, data=data), src)
    assert isinstance(edits, list), edits
    out, errs = apply_edits(src, edits)
    assert not errs, errs
    verdict = guardrails.check(H, src, out)
    assert verdict["ok"], verdict["problems"]
    return out


ANGULAR = """<form [formGroup]="form" (ngSubmit)="save()">
  <span class="field-title">Numéro de CIN</span>
  <input formControlName="cin" type="text">
  <div class="btn" (click)="save()">
    Valider {{ step }}
  </div>
  @if (done) { <p class="ok">Inscription enregistrée</p> }
</form>
"""


def test_angular_label_uses_for_not_htmlfor():
    out = fix_html("label", 3, ANGULAR)
    assert '<label class="field-title" for="numero-de-cin">' in out and '<input id="numero-de-cin" formControlName="cin"' in out


def test_angular_clickable_div_keeps_click_binding():
    out = fix_html("clickable-not-focusable", 4, ANGULAR)
    assert '<button type="button" class="btn" (click)="save()">\n    Valider {{ step }}\n  </button>' in out


def test_plain_html_lang_on_html_element():
    out = fix_html("lang-mismatch", 2, "<!doctype html>\n<html lang=\"fr\">\n<body><p>نص</p></body>\n</html>\n", content_lang="ar")
    assert '<html lang="ar" dir="rtl">' in out and out.count("lang=") == 1


def test_html_guardrails_reject_logic_changes():
    for name, bad in (("handler", ANGULAR.replace('(click)="save()"', '(click)="delete()"')),
                      ("binding", ANGULAR.replace('[formGroup]="form"', '[formGroup]="other"')),
                      ("text", ANGULAR.replace("Valider", "Envoyer")),
                      ("element", ANGULAR.replace('<p class="ok">', '<p class="ok"><b>!</b>')),
                      ("control flow", ANGULAR.replace("@if (done)", "@if (!done)")),
                      ("aria-hidden", ANGULAR.replace('type="text"', 'type="text" aria-hidden="true"')),
                      ("script", "<p>x</p><script>a()</script>".replace("a()", "b()"))):
        before = "<p>x</p><script>a()</script>" if name == "script" else ANGULAR
        assert not guardrails.check(H, before, bad)["ok"], name
    assert guardrails.check(H, ANGULAR, ANGULAR.replace('type="text"', 'type="text" aria-label="CIN"'))["ok"]
