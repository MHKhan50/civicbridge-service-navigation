"""Two pages from one screening: a phone page for the household (large text, big buttons, reads aloud) and a case
page for an advice worker (facts used, every reason, what is missing, things to check, a notes box to print).

Both are single HTML files that work offline. Neither is a decision: an adviser or the office decides."""

from __future__ import annotations

import html
from dataclasses import asdict

ADVICE = {
    "england": ("Citizens Advice", "https://www.citizensadvice.org.uk"),
    "wales": ("Citizens Advice Cymru", "https://www.citizensadvice.org.uk/wales/"),
    "scotland": ("Citizens Advice Scotland", "https://www.cas.org.uk"),
    "northern_ireland": ("Advice NI", "https://www.adviceni.net"),
    "pakistan": ("BISP (helpline 0800-26477)", "https://bisp.gov.pk"),
}
COLOUR = {"likely": "#5BAE5B", "maybe": "#F2B705"}
WORDS = {"en": {"title": "Help you may be able to get", "likely": "Likely", "maybe": "Maybe",
                "unlikely": "A person should check", "bring": "What to bring", "advice": "Free advice near you",
                "read": "▶ Read aloud", "note": "This is a first check, not a decision. An adviser or the office decides."},
         "ur-roman": {"title": "Aap ko kaun si madad mil sakti hai", "likely": "Shayad mil jaye", "maybe": "Ho sakta hai",
                      "unlikely": "Kisi se check karwayein", "bring": "Kya kaagzat saath layein", "advice":
                      "Muft mashwara", "read": "▶ Sun lein", "note": "Yeh pehli jaanch hai, faisla nahi. Faisla "
                      "adviser ya daftar karta hai."}}

STYLE = """body{font-family:system-ui,-apple-system,sans-serif;margin:0;color:#111;background:#fff}
main{max-width:820px;margin:auto;padding:18px}h1{color:#1F5AA6}h2{color:#1F5AA6;border-bottom:3px solid #F2B705}
.card{border-radius:12px;padding:14px 16px;margin:12px 0;border-left:10px solid #bbb;background:#f7f8fb}
.tag{display:inline-block;padding:2px 10px;border-radius:20px;font-weight:700;color:#111}
button,a.btn{display:inline-block;font-size:1em;padding:14px 18px;border:0;border-radius:10px;background:#1F5AA6;
color:#fff;text-decoration:none;margin:6px 6px 6px 0}.check{background:#fde8e8;border-left:8px solid #D62828;
padding:12px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccd;padding:6px;text-align:left}
textarea{width:100%;min-height:120px;font-size:16px}.small{color:#555;font-size:.9em}
@media print{button,.noprint{display:none}}"""


def _status_key(s: str) -> str:
    return "likely" if s == "likely" else "maybe" if s == "maybe" else "unlikely"


def household_page(person, res: dict, lang: str = "en") -> str:
    w = WORDS.get(lang, WORDS["en"])
    cards = []
    for r in res["results"]:
        k = _status_key(r["status"])
        value = f" · about £{r['estimate_gbp_year']:,.0f} a year" if r["estimate_gbp_year"] else ""
        bring = "".join(f"<li>{html.escape(m)}</li>" for m in r["missing"])
        cards.append(f'<div class="card" style="border-left-color:{COLOUR.get(k, "#D62828")}">'
                     f'<span class="tag" style="background:{COLOUR.get(k, "#f4b3b3")}">{w[k]}</span> '
                     f"<b>{html.escape(r['name'])}</b>{value}"
                     + (f"<p>{w['bring']}:</p><ul>{bring}</ul>" if bring else "")
                     + (f'<p class="small">{html.escape(r["apply"])}</p>' if r["apply"] else "") + "</div>")
    name, url = ADVICE.get(person.nation, ADVICE["england"])
    return f"""<!doctype html><html lang="{'ur' if lang == 'ur-roman' else 'en'}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{w['title']}</title>
<style>{STYLE}body{{font-size:21px;line-height:1.55}}</style></head><body><main>
<h1>{w['title']}</h1><button class="noprint" onclick="speak()">{w['read']}</button>
<div id="t">{''.join(cards)}</div>
<h2>{w['advice']}</h2><a class="btn" href="{url}">{html.escape(name)}</a>
<p class="small">{w['note']} Rules checked on {html.escape(res['checked_on'])}.</p>
</main><script>function speak(){{const s=speechSynthesis;s.cancel();
const u=new SpeechSynthesisUtterance(document.getElementById('t').innerText);u.rate=0.9;s.speak(u);}}</script>
</body></html>"""


def case_page(person, res: dict) -> str:
    facts = "".join(f"<tr><th>{html.escape(k.replace('_', ' '))}</th><td>{html.escape(str(v))}</td></tr>"
                    for k, v in asdict(person).items() if v not in (None, [], "", 0.0) or k == "age")
    rows = []
    for r in res["results"]:
        reasons = "".join(f"<li>{html.escape(x)}</li>" for x in r["reasons"])
        missing = ", ".join(html.escape(m) for m in r["missing"]) or "nothing listed"
        src = " ".join(f'<a href="{html.escape(s)}">source</a>' for s in r["sources"] if s.startswith("http"))
        rows.append(f"<tr><td><b>{html.escape(r['name'])}</b><br><span class='small'>{html.escape(r['status'])}"
                    f"</span></td><td><ul>{reasons}</ul></td><td>{missing}</td><td>{src}</td></tr>")
    checks = "".join(f'<div class="check">For a person to check: {html.escape(c)}</div>' for c in res["conflicts"])
    name, url = ADVICE.get(person.nation, ADVICE["england"])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Case screening</title>
<style>{STYLE}body{{font-size:16px}}</style></head><body><main>
<h1>Case screening</h1><p class="small">No names or identity numbers are kept in this page. Rules checked on
{html.escape(res['checked_on'])}. {html.escape(res['note'])}</p>{checks}
<h2>Facts used</h2><table>{facts}</table>
<h2>Programmes</h2><table><tr><th>Programme</th><th>Reasons</th><th>Evidence still needed</th><th>Rules</th></tr>
{''.join(rows)}</table>
<h2>Adviser notes</h2><textarea placeholder="What you checked, what you told the household, next steps"></textarea>
<p class="small">Referral: {html.escape(name)} · {html.escape(url)}. A screening is never a refusal: the office
decides.</p><button onclick="window.print()">Print or save as PDF</button></main></body></html>"""
