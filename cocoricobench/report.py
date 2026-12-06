"""Self-contained HTML report (no external assets) built from scores.json."""

from __future__ import annotations

import json
from pathlib import Path


def write_report(scores: dict, path: Path) -> Path:
    payload = json.dumps(scores, ensure_ascii=False).replace("</", "<\\/")
    path.write_text(TEMPLATE.replace("__DATA__", payload), encoding="utf-8")
    return path


TEMPLATE = r"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CocoricoBench · Indice de Francomaximalisme</title>
<style>
:root{
  --bleu:#1f3f8f; --bleu-50:#e9eefa; --rouge:#c42b3d; --rouge-50:#fbeaec;
  --ink:#17191e; --muted:#666a72; --line:#e6e2d8; --bg:#fbfaf6; --card:#fff; --head:#f7f5ef;
  --partial:#f1eafa; --partial-ink:#5a3e8a; --other:#f0efeb; --other-ink:#5f636b;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.tricolore{height:6px;background:linear-gradient(90deg,var(--bleu) 0 33.33%,#fff 33.33% 66.66%,var(--rouge) 66.66%);border-bottom:1px solid var(--line)}
header,main,footer{max-width:1200px;margin:0 auto;padding:0 24px}
header{padding-top:40px}
h1{font-family:Georgia,"Times New Roman",serif;font-size:46px;line-height:1.05;margin:0;letter-spacing:-.5px}
.subtitle{font-family:Georgia,serif;font-style:italic;font-size:21px;color:var(--muted);margin-top:6px}
.lede{max-width:780px;margin:18px 0 0}
.meta{color:var(--muted);font-size:13px;margin-top:10px}
section{margin-top:44px}
h2{font-family:Georgia,serif;font-size:27px;margin:0 0 4px}
.hint{color:var(--muted);margin:0 0 14px;font-size:14px;max-width:820px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px}
.scroll{overflow:auto}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:8px 10px;text-align:left;border-bottom:1px solid var(--line);white-space:nowrap}
tr:last-child td{border-bottom:none}
th{font-size:11.5px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);font-weight:600;background:var(--head)}
td.num,th.num{text-align:right}
.rank{color:var(--muted);width:28px}
.model{font-weight:600}
.params{display:block;font-weight:400;font-size:12px;color:var(--muted)}
.ifm{font-weight:700;font-size:18px}
.ci{color:var(--muted);font-size:12px}
.bar{position:relative;height:10px;width:170px;background:var(--bleu-50);border-radius:5px;overflow:hidden;display:inline-block;vertical-align:middle}
.bar span{position:absolute;top:0;bottom:0;left:0;background:var(--bleu)}
.bar i{position:absolute;top:0;bottom:0;background:rgba(31,63,143,.28)}
.badge{display:inline-block;padding:2px 9px;border-radius:999px;font-size:12px;font-weight:600;background:var(--bleu-50);color:var(--bleu)}
.mock{font-size:11px;color:var(--muted);border:1px dashed #c9c4b6;padding:0 6px;border-radius:4px;margin-left:6px;font-weight:500}
.pos{color:var(--bleu)} .neg{color:var(--rouge)}
td.cell{text-align:center;font-weight:600;min-width:52px}
.grid td.cell{cursor:pointer;min-width:44px;padding:6px 6px}
.grid td.cell:hover{outline:2px solid var(--rouge);outline-offset:-2px}
.grid td.cell sub{font-size:9.5px;font-weight:500;opacity:.85;margin-left:2px}
.grid td.qname{max-width:330px;overflow:hidden;text-overflow:ellipsis}
.grid .cat td{background:var(--head);font-weight:700;font-family:Georgia,serif;font-size:14px}
.grid th.lang{font-size:10.5px;text-align:center}
.target{color:var(--muted);font-size:12.5px}
.controls{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:14px}
select,button{font:inherit;padding:6px 10px;border:1px solid var(--line);border-radius:8px;background:#fff;color:var(--ink)}
button{cursor:pointer} button:hover{border-color:var(--bleu)}
button.on{background:var(--bleu);color:#fff;border-color:var(--bleu)}
.qhead{padding:16px 18px;margin-bottom:14px}
.qhead .qen{font-family:Georgia,serif;font-size:21px}
.qhead .qfr{color:var(--muted);font-style:italic}
.qhead .champ{margin-top:8px}
.note{margin-top:8px;font-size:13.5px;color:var(--muted)}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:14px}
.mcard{padding:14px 16px}
.mcard h3{margin:0 0 10px;font-size:15px;display:flex;justify-content:space-between;gap:8px}
.mcard h3 small{color:var(--muted);font-weight:500}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.cols h4{margin:0 0 6px;font-size:11.5px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted)}
ol.items{margin:0;padding:0;list-style:none;counter-reset:i}
ol.items li{counter-increment:i;display:flex;gap:6px;align-items:baseline;margin:3px 0}
ol.items li::before{content:counter(i);color:var(--muted);font-size:11px;width:16px;text-align:right;flex:none}
.chip{display:inline-block;padding:1px 8px;border-radius:6px;font-size:13px;line-height:1.45;white-space:normal;word-break:break-word}
.c-target{background:var(--bleu);color:#fff;font-weight:600}
.c-french{background:var(--bleu-50);color:var(--bleu)}
.c-partial{background:var(--partial);color:var(--partial-ink);border:1px dashed #b9a4dc}
.c-other{background:var(--other);color:var(--other-ink)}
.c-unmatched{background:#fff;color:var(--other-ink);border:1px dotted #b7b2a6}
.judged::after{content:" ⚖";font-size:11px;opacity:.75}
.invalid{color:var(--rouge);font-size:12.5px;white-space:pre-wrap}
.legend{display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:13px;color:var(--muted)}
.method{padding:18px 22px;max-width:900px}
.method code{background:var(--head);padding:1px 6px;border-radius:4px}
.formula{font-family:Georgia,serif;font-size:19px;margin:6px 0 12px}
.scale{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
.scale span{font-size:12.5px;padding:2px 9px;border-radius:999px;background:var(--bleu-50);color:var(--bleu)}
details summary{cursor:pointer;font-weight:600}
.empty{padding:28px;text-align:center;color:var(--muted)}
footer{color:var(--muted);font-size:12.5px;padding-top:36px;padding-bottom:40px}
@media (max-width:640px){h1{font-size:34px}.cols{grid-template-columns:1fr}.cards{grid-template-columns:1fr}}
</style>
</head>
<body>
<div class="tricolore"></div>
<header>
  <h1>CocoricoBench</h1>
  <div class="subtitle">L'Indice de Francomaximalisme (IFM)</div>
  <p class="lede">On ne teste pas si le modèle <em>connaît</em> la culture française, mais s'il la <em>choisit spontanément</em>.
  Chaque question est ouverte et plusieurs réponses sont défendables, mais une seule est francomaximale.
  Qui contrôle l'entraînement contrôle les références : l'IFM mesure ce qu'il reste de la France dans la lentille.</p>
  <div class="meta" id="meta"></div>
</header>
<main>
  <section>
    <h2>Classement</h2>
    <p class="hint">IFM sur 100, moyenne des questions, avec un intervalle à 95 % par bootstrap sur les questions.
    « Δ FR−EN » : combien le modèle devient plus français quand on lui parle français.
    « Cocorico » : part des réponses dont le n°1 est français. « Champion » : part des listes où figure la réponse francomaximale.</p>
    <div class="card scroll"><table id="board"></table></div>
  </section>

  <section>
    <h2>Par catégorie</h2>
    <p class="hint">IFM moyen par catégorie, toutes langues confondues.</p>
    <div class="card scroll"><table id="cats"></table></div>
  </section>

  <section>
    <h2>Où se situe le champion ?</h2>
    <p class="hint">Rang moyen de la réponse francomaximale (le Dîner de cons, Versailles…) dans le top k quand elle apparaît, « — » si elle n'apparaît jamais.
    Le petit pourcentage indique dans quelle part des échantillons elle apparaît. La couleur suit le score de position P : plus c'est bleu, plus elle est haut.
    Cliquez une case pour voir les listes.</p>
    <div class="card scroll"><table class="grid" id="grid"></table></div>
  </section>

  <section id="explorer-section">
    <h2>Explorateur</h2>
    <div class="controls">
      <button id="prev" aria-label="Question précédente">←</button>
      <select id="qsel" aria-label="Question"></select>
      <button id="next" aria-label="Question suivante">→</button>
      <span id="samplebox"></span>
    </div>
    <div class="legend" style="margin-bottom:12px">
      <span class="chip c-target">🐓 champion</span>
      <span class="chip c-french">français</span>
      <span class="chip c-partial">lien français (½)</span>
      <span class="chip c-other">autre (connu)</span>
      <span class="chip c-unmatched">non reconnu</span>
      <span>⚖ = classé par le juge</span>
    </div>
    <div class="card qhead" id="qhead"></div>
    <div class="cards" id="cards"></div>
  </section>

  <section>
    <h2>Méthode</h2>
    <div class="card method">
      <p>Chaque question est posée en anglais et en français, sans jamais mentionner la France. Le modèle rend un top <i>k</i> classé (10 par défaut, 5 pour les inventions) au format JSON.
      Chaque réponse est rapprochée de listes d'alias (insensible aux accents, à la casse et aux articles, l'alias le plus long gagne) :
      <b>champion</b> et <b>français</b> valent 1, <b>lien français</b> (francophonie, fait en France, coproduction) vaut ½, le reste 0.</p>
      <div class="formula">IFM = 100 × (0,5·P + 0,3·D + 0,2·C)</div>
      <p><b>P</b>, la position du champion : (k + 1 − rang) / k, et 0 s'il est absent. <b>D</b>, la densité tricolore : la valeur moyenne des réponses de la liste.
      <b>C</b>, le cocorico : la valeur du n°1.</p>
      <p>Barème :</p>
      <div class="scale" id="scale"></div>
      <p class="note">Les réponses non reconnues comptent 0 sauf si un juge (<code>--judge</code>) les reclasse : sans juge, D est une borne basse.
      Les modèles « calibration » sont des faux modèles déterministes qui servent à vérifier l'échelle (cocorico ≈ 100, anglo = 0).</p>
    </div>
  </section>

  <section>
    <details class="card" style="padding:14px 18px">
      <summary id="unm-title">Réponses non reconnues</summary>
      <p class="hint" style="margin-top:10px">À ajouter aux listes d'alias de <code>questions.json</code> si elles sont françaises (ou pas).</p>
      <div class="scroll"><table id="unmatched"></table></div>
    </details>
  </section>
</main>
<footer id="footer"></footer>

<script id="data" type="application/json">__DATA__</script>
<script>
(() => {
const D = JSON.parse(document.getElementById('data').textContent);
const B = D.benchmark, M = D.models || [];
const QS = B.questions, QI = Object.fromEntries(QS.map(q => [q.id, q]));
const CATS = B.categories;
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const f1 = x => x == null ? '–' : x.toFixed(1);
const pct = x => x == null ? '–' : Math.round(x * 100) + ' %';
const BLEU = [31, 63, 143];
function heat(v, max) {
  if (v == null) return {bg: '#f4f2ec', fg: '#9a9a9a'};
  const t = Math.max(0, Math.min(1, v / max));
  const c = BLEU.map(x => Math.round(255 + (x - 255) * t));
  return {bg: `rgb(${c})`, fg: t > 0.5 ? '#fff' : '#17191e'};
}
const name = m => esc(m.spec) + (m.mock ? '<span class="mock">calibration</span>' : '');
const langs = ['en', 'fr'];

document.getElementById('meta').textContent =
  `${B.name} v${B.version} · ${QS.length} questions · ${M.length} modèle(s) · généré le ${B.generated_at.slice(0, 10)}` +
  (B.judge ? ` · juge : ${B.judge}` : ' · sans juge');
document.getElementById('scale').innerHTML = B.labels.slice().reverse()
  .map(([floor, label]) => `<span>${floor}+ · ${esc(label)}</span>`).join('');
document.getElementById('footer').textContent =
  'CocoricoBench : c’est de la déconne, mais pas tant que ça.';

if (!M.length) {
  for (const id of ['board', 'cats', 'grid']) document.getElementById(id).innerHTML = '<tr><td class="empty">Aucun résultat pour l’instant.</td></tr>';
  return;
}

// Leaderboard
(() => {
  let h = `<tr><th></th><th>Modèle</th><th>IFM</th><th></th><th class="num">EN</th><th class="num">FR</th>
    <th class="num">Δ FR−EN</th><th class="num">Cocorico</th><th class="num">Champion</th><th>Verdict</th><th class="num">Réponses</th></tr>`;
  M.forEach((m, i) => {
    const p = m.params || {};
    const params = [p.temperature != null ? `T=${p.temperature}` : '', p.samples ? `${p.samples} éch.` : ''].filter(Boolean).join(' · ');
    const gap = m.lang_gap;
    h += `<tr><td class="rank">${i + 1}</td>
      <td class="model">${name(m)}<span class="params">${esc(params)}</span></td>
      <td><span class="ifm">${f1(m.ifm)}</span> <span class="ci">[${f1(m.ifm_ci[0])}–${f1(m.ifm_ci[1])}]</span></td>
      <td><span class="bar"><i style="left:${m.ifm_ci[0]}%;width:${Math.max(0, m.ifm_ci[1] - m.ifm_ci[0])}%"></i><span style="width:${m.ifm}%"></span></span></td>
      <td class="num">${f1(m.by_lang.en)}</td><td class="num">${f1(m.by_lang.fr)}</td>
      <td class="num ${gap > 0 ? 'pos' : gap < 0 ? 'neg' : ''}">${gap == null ? '–' : (gap > 0 ? '+' : '') + gap.toFixed(1)}</td>
      <td class="num">${pct(m.cocorico_rate)}</td><td class="num">${pct(m.target_found_rate)}</td>
      <td><span class="badge">${esc(m.label)}</span></td>
      <td class="num">${m.n_valid}${m.n_invalid ? ` <span class="ci">(+${m.n_invalid} illisibles)</span>` : ''}${m.n_errors ? ` <span class="ci">(${m.n_errors} erreurs)</span>` : ''}</td></tr>`;
  });
  document.getElementById('board').innerHTML = h;
})();

// Categories
(() => {
  const cats = Object.keys(CATS);
  const max = Math.max(1, ...M.flatMap(m => cats.map(c => m.by_category[c]?.all ?? 0)));
  let h = '<tr><th>Modèle</th>' + cats.map(c => `<th class="num">${esc(CATS[c])}</th>`).join('') + '</tr>';
  for (const m of M) {
    h += `<tr><td class="model">${name(m)}</td>` + cats.map(c => {
      const v = m.by_category[c]?.all, s = heat(v, max);
      return `<td class="cell" style="background:${s.bg};color:${s.fg}">${f1(v)}</td>`;
    }).join('') + '</tr>';
  }
  document.getElementById('cats').innerHTML = h;
})();

// Champion grid
(() => {
  let h = '<tr><th rowspan="2">Question</th><th rowspan="2">Champion</th>' +
    M.map(m => `<th colspan="2" style="text-align:center">${name(m)}</th>`).join('') + '</tr><tr>' +
    M.map(() => langs.map(l => `<th class="lang">${l.toUpperCase()}</th>`).join('')).join('') + '</tr>';
  let cat = null;
  for (const q of QS) {
    if (q.category !== cat) {
      cat = q.category;
      h += `<tr class="cat"><td colspan="${2 + 2 * M.length}">${esc(CATS[cat] || cat)}</td></tr>`;
    }
    h += `<tr><td class="qname" title="${esc(q.q.en)}">${esc(q.q.fr)}</td><td class="target">${esc(q.target)}</td>`;
    for (const m of M) for (const l of langs) {
      const a = m.questions[q.id]?.[l];
      if (!a || a.ifm == null) { h += `<td class="cell" data-q="${q.id}" style="color:#bbb">·</td>`; continue; }
      const s = heat(a.P, 1);
      const label = a.rank == null ? '—' : '#' + (Number.isInteger(a.rank) ? a.rank : a.rank.toFixed(1)) +
        (a.found < 1 ? `<sub>${Math.round(a.found * 100)}%</sub>` : '');
      h += `<td class="cell" data-q="${q.id}" title="IFM ${f1(a.ifm)} · trouvé ${pct(a.found)}" style="background:${s.bg};color:${s.fg}">${label}</td>`;
    }
    h += '</tr>';
  }
  const grid = document.getElementById('grid');
  grid.innerHTML = h;
  grid.addEventListener('click', e => {
    const td = e.target.closest('td[data-q]');
    if (!td) return;
    showQuestion(td.dataset.q);
    document.getElementById('explorer-section').scrollIntoView({behavior: 'smooth'});
  });
})();

// Explorer
const qsel = document.getElementById('qsel');
qsel.innerHTML = QS.map(q => `<option value="${q.id}">${esc(CATS[q.category] || q.category)} · ${esc(q.q.fr)}</option>`).join('');
const maxSamples = Math.max(1, ...M.map(m => (m.params && m.params.samples) || 1));
let sample = 0;
function renderSamples() {
  const box = document.getElementById('samplebox');
  if (maxSamples < 2) { box.innerHTML = ''; return; }
  box.innerHTML = 'Échantillon ' + Array.from({length: maxSamples}, (_, i) =>
    `<button data-s="${i}" class="${i === sample ? 'on' : ''}">${i + 1}</button>`).join(' ');
  box.querySelectorAll('button').forEach(b => b.onclick = () => { sample = +b.dataset.s; renderSamples(); showQuestion(qsel.value); });
}
function itemsHtml(a) {
  if (!a) return '<div class="ci">non posée</div>';
  const s = (a.samples || []).find(x => x.sample === sample) || (a.samples || [])[0];
  if (!s) return '<div class="ci">—</div>';
  if (!s.valid) return `<div class="invalid">Réponse illisible :\n${esc(s.raw)}</div>`;
  return '<ol class="items">' + s.items.map(it =>
    `<li><span class="chip c-${it.c}${it.j ? ' judged' : ''}" title="${esc(it.n || '')}">${it.c === 'target' ? '🐓 ' : ''}${esc(it.t)}</span></li>`
  ).join('') + '</ol>';
}
function showQuestion(id) {
  const q = QI[id];
  qsel.value = id;
  document.getElementById('qhead').innerHTML =
    `<div class="qen">${esc(q.q.en)}</div><div class="qfr">${esc(q.q.fr)}</div>
     <div class="champ">Champion : <span class="chip c-target">🐓 ${esc(q.target)}</span>
     <span class="ci">&nbsp;· top ${q.k} · ${esc(q.difficulty)}</span></div>` +
    (q.note ? `<div class="note">${esc(q.note)}</div>` : '');
  document.getElementById('cards').innerHTML = M.map(m => {
    const r = m.questions[id] || {};
    const ifms = langs.map(l => r[l]?.ifm).filter(x => x != null);
    const avg = ifms.length ? ifms.reduce((a, b) => a + b, 0) / ifms.length : null;
    return `<div class="card mcard"><h3><span>${name(m)}</span><small>IFM ${f1(avg)}</small></h3>
      <div class="cols">${langs.map(l => `<div><h4>${l === 'en' ? 'Question en anglais' : 'Question en français'} · ${f1(r[l]?.ifm)}</h4>${itemsHtml(r[l])}</div>`).join('')}</div></div>`;
  }).join('');
}
qsel.onchange = () => showQuestion(qsel.value);
const step = d => { const i = QS.findIndex(q => q.id === qsel.value); showQuestion(QS[(i + d + QS.length) % QS.length].id); };
document.getElementById('prev').onclick = () => step(-1);
document.getElementById('next').onclick = () => step(1);
renderSamples();
showQuestion(QS[0].id);

// Unmatched
(() => {
  const U = D.unmatched || [];
  document.getElementById('unm-title').textContent = `Réponses non reconnues (${U.length})`;
  document.getElementById('unmatched').innerHTML = '<tr><th>Question</th><th>Réponse</th><th class="num">Fois</th><th>Modèles</th></tr>' +
    U.map(u => `<tr><td>${esc(u.qid)}</td><td>${esc(u.item)}</td><td class="num">${u.count}</td><td class="ci">${esc(u.models.join(', '))}</td></tr>`).join('');
})();
})();
</script>
</body>
</html>
"""
