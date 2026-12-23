import csv
import re
import webbrowser
from decimal import Decimal
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LABELS = {"ALL": "All claims", "APPROVED": "Approved", "MANUAL_REVIEW": "Manual review", "REJECTED": "Rejected"}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def summary(rows):
    cards = []
    for key, label in LABELS.items():
        group = [r for r in rows if key == "ALL" or r["decision"] == key]
        total = sum(Decimal(r["amount_eur"]) for r in group)
        cards.append(f'<button class="{key}" data-filter="{key}" aria-pressed="{str(key == "ALL").lower()}">'
                     f'<span>{label}</span><strong>{len(group)}</strong>€{total:,.2f}</button>')
    return "".join(cards)


def render_row(row, claim):
    number = escape(row["id"])
    status = row["decision"]
    category = escape(row["category"].title())
    title = escape(claim.get("description") or f"Claim {number}")
    pdf = claim.get("document", "")
    if re.fullmatch(r"document_\d+\.pdf", pdf) and (ROOT / "documents" / pdf).is_file():
        title = f'<a href="../documents/{pdf}" target="_blank" rel="noopener" title="Open receipt PDF">{title}</a>'
    return f"""
    <tr data-status="{status}" data-category="{category}">
      <td>#{number}</td><td>{title}</td><td>{category}</td>
      <td>€{Decimal(row["amount_eur"]):,.2f}</td>
      <td><span class="{status}">{LABELS[status]}</span></td>
      <td>{escape(row["reasoning"])}</td>
    </tr>"""


def main():
    if not (ROOT / "results.csv").is_file():
        raise SystemExit("Run python main.py first to generate results.csv.")
    rows = read_csv(ROOT / "results.csv")
    source = ROOT / "claims.csv"
    claims = {r["id"]: r for r in read_csv(source)} if source.is_file() else {}
    categories = sorted({r["category"].title() for r in rows})
    options = "".join(f"<option>{escape(c)}</option>" for c in categories)
    body = "".join(render_row(r, claims.get(r["id"], {})) for r in rows)
    output = ROOT / ".cache" / "dashboard.html"
    output.parent.mkdir(exist_ok=True)
    output.write_text(HEADER + f"""
    <header><h1>Expense review</h1><a href="../results.csv" download>↓ Download CSV</a></header>
    <section aria-label="Filter by decision">{summary(rows)}</section>
    <main>
      <div class="tools">
        <input type="search" placeholder="Search claims or reasoning…" aria-label="Search claims">
        <select aria-label="Category"><option value="">All categories</option>{options}</select>
        <output aria-live="polite"></output>
      </div>
      <div class="table"><table>
        <thead><tr><th>ID</th><th>Claim description</th><th>Category</th>
          <th>Amount</th><th>Decision</th><th>Reasoning</th></tr></thead>
        <tbody>{body}</tbody>
      </table></div>
      <p hidden>No matching claims. Try another search or filter.</p>
    </main>""" + FOOTER, encoding="utf-8")
    print(f"Dashboard: {output}")
    webbrowser.open(output.as_uri())


HEADER = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Expense review</title>
<style>
*{box-sizing:border-box}
body{max-width:1370px;margin:44px auto;padding:0 4%;background:#f5f7fa;color:#16283d;font:14px/1.5 "Segoe UI",Arial,sans-serif}
header,section,.tools{display:flex;gap:14px;align-items:center}
header{justify-content:space-between}
h1{font-size:30px;margin:0;letter-spacing:-1px}
a{color:#195ba7;text-decoration:none;font-weight:600}
a:hover{text-decoration:underline}
td a::after{content:"";display:inline-block;width:11px;height:11px;margin-left:5px;background:center/contain no-repeat url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='none' stroke='%23195ba7' stroke-width='1.7'%3E%3Cpath d='M6 3H2v11h11v-4M8 2h6v6M14 2 6 10'/%3E%3C/svg%3E")}
header a{background:#153756;color:white;border-radius:9px;padding:10px 16px}
section{margin:24px 0}
main,button{border:1px solid #dce4ed;border-radius:14px;background:white;box-shadow:0 2px 4px #16314f05}
main{overflow:hidden}
button,input,select{font:inherit;color:inherit}
button{flex:1;cursor:pointer;padding:18px 20px;text-align:left;color:#607086;font-variant-numeric:tabular-nums}
button:hover,button[aria-pressed=true]{border-color:var(--ink);box-shadow:inset 0 0 0 1px var(--ink)}
button[aria-pressed=true]{background:var(--bg)}
strong{display:block;font-size:32px;line-height:1.3;color:#142a41;margin:5px 0}
.ALL{--ink:#225db0;--bg:#eaf2ff}
.APPROVED{--ink:#087458;--bg:#e0f6ec}
.REJECTED{--ink:#b12842;--bg:#ffe8ed}
.MANUAL_REVIEW{--ink:#905310;--bg:#fff2d5}
span{color:var(--ink);font-weight:600;white-space:nowrap}
span:before{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;background:currentColor;margin-right:7px;vertical-align:2px}
td span{background:var(--bg);padding:5px 10px;border-radius:20px;font-size:13px}
.tools{padding:18px;flex-wrap:wrap}
input,select{padding:10px 12px;border:1px solid #ced9e5;border-radius:8px;background:white}
input{width:min(320px,100%)}
output{margin-left:auto;color:#54677c}
.table{overflow:auto}
table{width:100%;min-width:940px;border-collapse:collapse;text-align:left}
th,td{padding:15px;border-top:1px solid #e7edf3}
th{background:#f8fafc;color:#52657c;font-size:12px;text-transform:uppercase;letter-spacing:.04em}
td:first-child,td:last-child{color:#52657c}
td:nth-child(2){width:21%}
td:last-child{width:35%}
td:nth-child(4),th:nth-child(4){text-align:right;font-weight:600;font-variant-numeric:tabular-nums}
tbody tr:hover{background:#f8fbff}
p{text-align:center;padding:24px}
@media(max-width:1030px){
body{margin:20px auto}
h1{font-size:22px}
header a{font-size:12px;padding:8px}
section{display:grid;grid-template-columns:1fr 1fr;gap:10px}
button{padding:12px;font-size:13px}
strong{font-size:25px}
input{width:100%}
table,tbody{display:block;min-width:0}
thead{position:absolute;clip-path:inset(50%);width:1px;height:1px;overflow:hidden}
tbody tr:not([hidden]){display:grid;grid-template-columns:auto 1fr auto;padding:14px;gap:10px;border-top:1px solid #dce4ed}
tbody td{border:0;padding:0}
tbody td:nth-child(2),tbody td:last-child{width:auto;grid-column:1/-1;overflow-wrap:anywhere}
td:nth-child(2){grid-row:2}
td:nth-child(3){grid-row:1;grid-column:2}
td:nth-child(4){grid-row:1;grid-column:3}
td:nth-child(5){grid-column:1/-1;grid-row:3}
}
</style>
<body>"""

FOOTER = """
<script>
const search = document.querySelector('input');
const category = document.querySelector('select');
const cards = document.querySelectorAll('button');
const rows = document.querySelectorAll('tbody tr');
function filter() {
  const decision = document.querySelector('[aria-pressed="true"]').dataset.filter;
  const query = search.value.trim().toLowerCase();
  let count = 0;
  for (const row of rows) {
    row.hidden = (decision !== 'ALL' && row.dataset.status !== decision)
      || (category.value && row.dataset.category !== category.value)
      || !row.textContent.toLowerCase().includes(query);
    if (!row.hidden) count++;
  }
  document.querySelector('output').textContent = count + ' of ' + rows.length + ' claims';
  document.querySelector('p').hidden = count !== 0;
}
for (const card of cards) {
  card.onclick = () => {
    for (const button of cards) button.setAttribute('aria-pressed', button === card);
    filter();
  };
}
search.oninput = filter;
category.onchange = filter;
filter();
</script>
</body></html>"""


if __name__ == "__main__":
    main()
