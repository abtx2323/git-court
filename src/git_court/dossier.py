"""Self-contained interactive HTML Case File ("Courtroom Dossier") generator."""

from __future__ import annotations

import html
import json
from typing import List

from .models import TrialVerdict
from .mugshots import render_svg_mugshot

DAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def _severity_class(sev: str) -> str:
    return {
        "WAR CRIME": "sev-war-crime",
        "FELONY": "sev-felony",
        "MISDEMEANOR": "sev-misdemeanor",
        "INFRACTION": "sev-infraction",
    }.get(sev, "sev-infraction")


def _render_crime_clock_svg(clock: List[List[int]]) -> str:
    max_val = max((v for row in clock for v in row), default=0)
    cell_w, cell_h, gap = 22, 22, 4
    left_pad, top_pad = 44, 24
    width = left_pad + 24 * (cell_w + gap) + 12
    height = top_pad + 7 * (cell_h + gap) + 26

    parts: List[str] = [
        f'<svg viewBox="0 0 {width} {height}" class="clock-svg" role="img" '
        'aria-label="7 by 24 hour commit activity heatmap">'
    ]

    # Witching hour shaded column header (00h-04h)
    witch_w = 5 * (cell_w + gap) - gap
    parts.append(
        f'<rect x="{left_pad - 2}" y="{top_pad - 2}" width="{witch_w + 4}" '
        f'height="{7 * (cell_h + gap) + 2}" rx="6" fill="rgba(239, 68, 68, 0.09)" '
        'stroke="rgba(239, 68, 68, 0.28)" stroke-dasharray="4 3"/>'
    )

    for hr in range(0, 24, 2):
        x = left_pad + hr * (cell_w + gap) + cell_w / 2
        parts.append(
            f'<text x="{x}" y="14" text-anchor="middle" class="clock-axis">{hr:02d}h</text>'
        )

    for day_idx, row in enumerate(clock):
        y = top_pad + day_idx * (cell_h + gap)
        parts.append(
            f'<text x="{left_pad - 8}" y="{y + 15}" text-anchor="end" class="clock-axis">{DAY_LABELS[day_idx]}</text>'
        )
        for hr, count in enumerate(row):
            x = left_pad + hr * (cell_w + gap)
            is_cursed = (0 <= hr < 5) or (day_idx == 4 and hr >= 16)
            if count == 0:
                fill = "var(--cell-empty)"
            else:
                ratio = count / max(1, max_val)
                if is_cursed:
                    alpha = round(0.35 + ratio * 0.65, 2)
                    fill = f"rgba(239, 68, 68, {alpha})"
                else:
                    alpha = round(0.28 + ratio * 0.72, 2)
                    fill = f"rgba(234, 179, 8, {alpha})"
            tip = f"{DAY_LABELS[day_idx]} {hr:02d}:00 — {count} commit(s)"
            if is_cursed and count > 0:
                tip += " (SUSPICIOUS HOURS)"
            parts.append(
                f'<rect x="{x}" y="{y}" width="{cell_w}" height="{cell_h}" rx="4" '
                f'fill="{fill}" class="clock-cell"><title>{_esc(tip)}</title></rect>'
            )

    parts.append(
        f'<text x="{left_pad}" y="{height - 6}" class="clock-axis">'
        "Red cells = Witching Hours (00:00–04:59) or Friday Deploy Roulette (Fri 16:00+)</text>"
    )
    parts.append("</svg>")
    return "".join(parts)


def render_dossier_html(verdict: TrialVerdict) -> str:
    """Generate a single-file, offline-ready, interactive HTML Courtroom Case File."""
    f = verdict.forensics

    # Safe JSON payload for download / modal inspection (escape `</` to prevent script breakout)
    raw_json = json.dumps(verdict.to_dict(), indent=2).replace("</", "<\\/")

    # Build charges HTML
    if verdict.charges:
        charges_html_parts = []
        for idx, ch in enumerate(verdict.charges, start=1):
            exhibits_html = "".join(
                f"<li><span class='exhibit-tag'>{_esc(ex.label)}</span> "
                f"<strong>{_esc(ex.title)}</strong> — {_esc(ex.detail)}</li>"
                for ex in ch.exhibits
            )
            charges_html_parts.append(
                f"""
                <article class="charge-card {_severity_class(ch.severity)}">
                  <div class="charge-head">
                    <span class="sev-pill {_severity_class(ch.severity)}">{_esc(ch.severity)}</span>
                    <span class="charge-code">{_esc(ch.code)} · -{ch.penalty} pts</span>
                  </div>
                  <h3>Count {idx}: {_esc(ch.title)}</h3>
                  <p class="charge-summary">{_esc(ch.summary)}</p>
                  <div class="banter-grid">
                    <div class="banter prosecutor">
                      <span class="banter-role">PROSECUTION</span>
                      <p>&ldquo;{_esc(ch.prosecutor_line)}&rdquo;</p>
                    </div>
                    <div class="banter defense">
                      <span class="banter-role">DEFENSE COUNSEL</span>
                      <p>&ldquo;{_esc(ch.defense_line)}&rdquo;</p>
                    </div>
                  </div>
                  {f'<ul class="exhibit-list">{exhibits_html}</ul>' if exhibits_html else ''}
                </article>
                """
            )
        charges_html = "\n".join(charges_html_parts)
    else:
        charges_html = (
            '<div class="empty-state">✨ Zero criminal charges filed! '
            "This repository is suspiciously well-behaved.</div>"
        )

    # Build Most Wanted rows
    if f.most_wanted_files:
        mw_rows = "\n".join(
            f"""
            <tr>
              <th scope="row" data-value="{_esc(mf.path)}"><code>{_esc(mf.path)}</code></th>
              <td data-value="{mf.emotional_damage:.2f}"><span class="dmg-val">{mf.emotional_damage:.1f}</span></td>
              <td data-value="{mf.commits}">{mf.commits}</td>
              <td data-value="{mf.bugfix_commits}">{mf.bugfix_commits}</td>
              <td data-value="{mf.churn}">{mf.churn:,}</td>
              <td data-value="{mf.top_author_share:.3f}">{_esc(mf.top_author)} ({int(mf.top_author_share * 100)}%)</td>
            </tr>
            """
            for mf in f.most_wanted_files
        )
    else:
        mw_rows = '<tr><td colspan="6" class="muted">No tracked file offense history yet.</td></tr>'

    # Build Suspect Mugshots HTML
    if f.suspects:
        mugshots_html = "\n".join(
            f"""
            <article class="mugshot-card">
              <div class="mugshot-art">{render_svg_mugshot(s)}</div>
              <div class="mugshot-body">
                <div class="mugshot-top">
                  <h3>{_esc(s.display_name)}</h3>
                  <span class="archetype-pill">{_esc(s.archetype_badge)}</span>
                </div>
                <p class="codename">aka {_esc(s.codename)} · <strong>{_esc(s.archetype)}</strong></p>
                <p class="mugshot-desc">{_esc(s.archetype_desc)}</p>
                <dl class="stat-pills">
                  <div><dt>Commits</dt><dd>{s.commits}</dd></div>
                  <div><dt>Lines</dt><dd>+{s.insertions:,} / -{s.deletions:,}</dd></div>
                  <div><dt>Avg Msg</dt><dd>{s.avg_msg_len} ch</dd></div>
                  <div><dt>Night</dt><dd>{s.night_commits}</dd></div>
                </dl>
                <ul class="rap-list">
                  {''.join(f'<li>{_esc(item)}</li>' for item in s.rap_sheet[:4])}
                </ul>
              </div>
            </article>
            """
            for s in f.suspects
        )
    else:
        mugshots_html = '<div class="empty-state">No suspects booked in this repository yet.</div>'

    # Build Archaeology HTML
    if f.ancient_artifacts:
        arch_rows = "\n".join(
            f"""
            <tr>
              <th scope="row"><span class="tag-pill">{_esc(a.tag)}</span></th>
              <td><code>{_esc(a.path)}:{a.line}</code></td>
              <td data-value="{a.age_days}">{f"{a.age_days / 365.25:.1f} yrs" if a.age_days >= 365 else f"{a.age_days} days"}</td>
              <td>{_esc(a.commit_date)}</td>
              <td>{_esc(a.author)}</td>
              <td class="artifact-text">{_esc(a.text)}</td>
            </tr>
            """
            for a in f.ancient_artifacts
        )
    else:
        arch_rows = '<tr><td colspan="6" class="muted">Zero unresolved TODO/FIXME/HACK fossils excavated.</td></tr>'

    # Build Sentencing HTML
    sentences_html = "\n".join(
        f"""
        <li class="sentence-item prio-{_esc(order.priority.lower())}">
          <label>
            <input type="checkbox" class="sentence-check">
            <span>
              <span class="prio-badge prio-{_esc(order.priority.lower())}">{_esc(order.priority)}</span>
              <strong>{_esc(order.humorous_order)}</strong>
              <span class="sentence-fix">→ {_esc(order.actionable_fix)}</span>
            </span>
          </label>
        </li>
        """
        for order in verdict.sentences
    )

    score_tone = "score-good" if verdict.score >= 80 else ("score-warn" if verdict.score >= 55 else "score-bad")
    clock_svg = _render_crime_clock_svg(f.crime_clock)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="dark light">
  <title>{_esc(verdict.case_number)} — {_esc(f.repo_name)} | git-court Dossier</title>
  <style>
    :root {{
      --bg-dark: #0b0d14;
      --bg-light: #f6f3eb;
      --surface-dark: #141826;
      --surface-light: #ffffff;
      --surface-2-dark: #1b2134;
      --surface-2-light: #f0ebe0;
      --border-dark: #2a324d;
      --border-light: #d6cdb9;
      --text-dark: #edf2ff;
      --text-light: #1a1d26;
      --muted-dark: #94a3b8;
      --muted-light: #576075;
      --gold-dark: #facc15;
      --gold-light: #9a6700;
      --red-dark: #f87171;
      --red-light: #c81e1e;
      --green-dark: #4ade80;
      --green-light: #15803d;
      --purple-dark: #c084fc;
      --purple-light: #7e22ce;
      --cell-empty-dark: #1f263b;
      --cell-empty-light: #e7e1d4;

      --bg: var(--bg-dark);
      --surface: var(--surface-dark);
      --surface-2: var(--surface-2-dark);
      --border: var(--border-dark);
      --text: var(--text-dark);
      --muted: var(--muted-dark);
      --gold: var(--gold-dark);
      --red: var(--red-dark);
      --green: var(--green-dark);
      --purple: var(--purple-dark);
      --cell-empty: var(--cell-empty-dark);

      color-scheme: dark light;
      accent-color: var(--gold);
    }}

    @media (prefers-color-scheme: light) {{
      :root:not([data-theme="dark"]) {{
        --bg: var(--bg-light);
        --surface: var(--surface-light);
        --surface-2: var(--surface-2-light);
        --border: var(--border-light);
        --text: var(--text-light);
        --muted: var(--muted-light);
        --gold: var(--gold-light);
        --red: var(--red-light);
        --green: var(--green-light);
        --purple: var(--purple-light);
        --cell-empty: var(--cell-empty-light);
      }}
    }}

    @supports (color: light-dark(white, black)) {{
      :root {{
        --bg: light-dark(var(--bg-light), var(--bg-dark));
        --surface: light-dark(var(--surface-light), var(--surface-dark));
        --surface-2: light-dark(var(--surface-2-light), var(--surface-2-dark));
        --border: light-dark(var(--border-light), var(--border-dark));
        --text: light-dark(var(--text-light), var(--text-dark));
        --muted: light-dark(var(--muted-light), var(--muted-dark));
        --gold: light-dark(var(--gold-light), var(--gold-dark));
        --red: light-dark(var(--red-light), var(--red-dark));
        --green: light-dark(var(--green-light), var(--green-dark));
        --purple: light-dark(var(--purple-light), var(--purple-dark));
        --cell-empty: light-dark(var(--cell-empty-light), var(--cell-empty-dark));
      }}
      :root[data-theme="dark"] {{ color-scheme: dark; }}
      :root[data-theme="light"] {{ color-scheme: light; }}
    }}

    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.55;
    }}
    code {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 0.9em;
      background: var(--surface-2);
      padding: 0.12rem 0.38rem;
      border-radius: 5px;
    }}
    .container {{
      max-width: 1120px;
      margin: 0 auto;
      padding: 2rem 1.25rem 4rem;
    }}
    .hero {{
      position: relative;
      background: var(--surface);
      border: 1px solid var(--border);
      border-top: 4px solid var(--gold);
      border-radius: 14px;
      padding: 1.75rem;
      overflow: hidden;
      margin-bottom: 1.5rem;
    }}
    .hero-top {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-start;
      gap: 1rem;
    }}
    .case-kicker {{
      font-family: ui-monospace, monospace;
      font-size: 0.85rem;
      letter-spacing: 0.08em;
      color: var(--gold);
      text-transform: uppercase;
      font-weight: 700;
    }}
    h1 {{
      margin: 0.25rem 0 0.4rem;
      font-size: clamp(1.6rem, 3vw, 2.35rem);
      line-height: 1.15;
    }}
    .hero-meta {{
      color: var(--muted);
      font-size: 0.95rem;
      margin: 0;
    }}
    .hero-actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem;
    }}
    .btn {{
      appearance: none;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      font: inherit;
      font-size: 0.88rem;
      font-weight: 600;
      padding: 0.5rem 0.9rem;
      border-radius: 8px;
      cursor: pointer;
      min-height: 36px;
    }}
    .btn:hover {{ border-color: var(--gold); }}
    .btn:focus-visible {{ outline: 2px solid var(--gold); outline-offset: 2px; }}
    .btn-primary {{
      background: var(--gold);
      color: #111318;
      border-color: var(--gold);
    }}

    .verdict-banner {{
      margin-top: 1.25rem;
      padding: 1.15rem 1.25rem;
      border-radius: 10px;
      background: var(--surface-2);
      border-left: 5px solid var(--gold);
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 1rem;
    }}
    .verdict-banner.score-good {{ border-left-color: var(--green); }}
    .verdict-banner.score-bad {{ border-left-color: var(--red); }}

    .stamp {{
      font-family: ui-monospace, monospace;
      font-weight: 900;
      letter-spacing: 0.09em;
      font-size: 1.05rem;
      padding: 0.4rem 0.85rem;
      border: 3px solid currentColor;
      border-radius: 6px;
      transform: rotate(-2.5deg);
      display: inline-block;
      transition: transform 0.15s ease;
    }}
    .stamp.slammed {{ transform: rotate(-6deg) scale(1.12); }}
    .score-good .stamp {{ color: var(--green); }}
    .score-warn .stamp {{ color: var(--gold); }}
    .score-bad .stamp {{ color: var(--red); }}

    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(155px, 1fr));
      gap: 0.85rem;
      margin-top: 1.25rem;
    }}
    .kpi {{
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 0.85rem 1rem;
    }}
    .kpi-label {{
      font-size: 0.78rem;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--muted);
    }}
    .kpi-val {{
      font-size: 1.55rem;
      font-weight: 800;
      margin-top: 0.15rem;
    }}

    .tabs {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.45rem;
      margin-bottom: 1.25rem;
      border-bottom: 1px solid var(--border);
      padding-bottom: 0.75rem;
    }}
    .tab-btn {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      padding: 0.5rem 0.95rem;
      border-radius: 8px;
      cursor: pointer;
      font: inherit;
      font-weight: 600;
      font-size: 0.9rem;
    }}
    .tab-btn[aria-selected="true"] {{
      background: var(--gold);
      color: #111318;
      border-color: var(--gold);
    }}
    .tab-btn:focus-visible {{ outline: 2px solid var(--gold); outline-offset: 2px; }}
    .tab-panel[hidden] {{ display: none; }}

    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 1.35rem;
      margin-bottom: 1.25rem;
    }}
    .card h2 {{
      margin-top: 0;
      font-size: 1.25rem;
      display: flex;
      align-items: center;
      gap: 0.5rem;
    }}

    .charge-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-left: 4px solid var(--gold);
      border-radius: 12px;
      padding: 1.25rem;
      margin-bottom: 1rem;
    }}
    .charge-card.sev-war-crime, .charge-card.sev-felony {{ border-left-color: var(--red); }}
    .charge-head {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 0.5rem;
      margin-bottom: 0.45rem;
    }}
    .sev-pill {{
      font-family: ui-monospace, monospace;
      font-size: 0.75rem;
      font-weight: 800;
      padding: 0.2rem 0.55rem;
      border-radius: 999px;
      background: var(--surface-2);
    }}
    .sev-pill.sev-war-crime {{ background: #991b1b; color: #fff; }}
    .sev-pill.sev-felony {{ background: rgba(239, 68, 68, 0.2); color: var(--red); }}
    .sev-pill.sev-misdemeanor {{ background: rgba(234, 179, 8, 0.2); color: var(--gold); }}
    .charge-code {{ font-family: ui-monospace, monospace; font-size: 0.82rem; color: var(--muted); }}
    .charge-card h3 {{ margin: 0.2rem 0 0.4rem; font-size: 1.12rem; }}
    .charge-summary {{ margin: 0 0 0.85rem; color: var(--muted); }}

    .banter-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
      gap: 0.75rem;
      margin-bottom: 0.85rem;
    }}
    .banter {{
      background: var(--surface-2);
      border-radius: 8px;
      padding: 0.7rem 0.9rem;
      font-size: 0.92rem;
    }}
    .banter p {{ margin: 0.25rem 0 0; font-style: italic; }}
    .banter-role {{
      font-family: ui-monospace, monospace;
      font-size: 0.72rem;
      font-weight: 800;
      letter-spacing: 0.06em;
    }}
    .banter.prosecutor .banter-role {{ color: var(--red); }}
    .banter.defense .banter-role {{ color: var(--purple); }}

    .exhibit-list {{
      margin: 0;
      padding-left: 1.1rem;
      font-size: 0.9rem;
    }}
    .exhibit-list li {{ margin-bottom: 0.35rem; }}
    .exhibit-tag {{
      font-family: ui-monospace, monospace;
      font-weight: 700;
      color: var(--gold);
    }}

    /* Responsive + Sortable Table (Modern Web Guidance) */
    .table-wrapper {{
      overflow: auto;
      max-inline-size: 100%;
      max-block-size: min(560px, 75vh);
      container-type: inline-size;
      border: 1px solid var(--border);
      border-radius: 10px;
    }}
    .table-wrapper:focus-visible {{ outline: 2px solid var(--gold); outline-offset: 2px; }}
    table {{
      width: 100%;
      min-inline-size: 620px;
      border-collapse: separate;
      border-spacing: 0;
      font-size: 0.92rem;
    }}
    caption {{
      text-align: left;
      padding: 0.75rem 1rem;
      font-weight: 700;
      color: var(--muted);
      background: var(--surface-2);
      border-bottom: 1px solid var(--border);
    }}
    thead {{
      position: sticky;
      inset-block-start: 0;
      z-index: 2;
      background: var(--surface-2);
    }}
    th, td {{
      text-align: left;
      padding: 0.65rem 0.85rem;
      border-bottom: 1px solid var(--border);
    }}
    thead th:has(> button) {{ padding: 0; }}
    thead th > button {{
      width: 100%;
      min-height: 38px;
      padding: 0.65rem 0.85rem;
      background: transparent;
      border: 0;
      color: inherit;
      font: inherit;
      font-weight: 700;
      text-align: left;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.35rem;
    }}
    thead th > button:focus-visible {{ outline: 2px solid var(--gold); outline-offset: -2px; }}
    thead th > button .sort-icon::after {{ content: "⇅"; opacity: 0.4; font-size: 0.8em; }}
    thead th[aria-sort="ascending"] > button .sort-icon::after {{ content: "▲"; opacity: 1; color: var(--gold); }}
    thead th[aria-sort="descending"] > button .sort-icon::after {{ content: "▼"; opacity: 1; color: var(--gold); }}
    tbody th {{
      position: sticky;
      inset-inline-start: 0;
      background: var(--surface);
      font-weight: 600;
      z-index: 1;
    }}
    .dmg-val {{ font-weight: 800; color: var(--red); }}

    .sr-only {{
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
      white-space: nowrap;
    }}

    /* Mugshots grid */
    .mugshots-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
      gap: 1rem;
    }}
    .mugshot-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 1rem;
      display: flex;
      gap: 1rem;
      align-items: flex-start;
    }}
    .mugshot-art {{ flex: 0 0 auto; }}
    .mugshot-body {{ flex: 1; min-width: 0; }}
    .mugshot-top {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.4rem; }}
    .mugshot-top h3 {{ margin: 0; font-size: 1.05rem; overflow-wrap: anywhere; }}
    .archetype-pill {{
      font-family: ui-monospace, monospace;
      font-size: 0.72rem;
      font-weight: 800;
      padding: 0.18rem 0.5rem;
      border-radius: 6px;
      background: rgba(234, 179, 8, 0.16);
      color: var(--gold);
    }}
    .codename {{ margin: 0.25rem 0; font-size: 0.88rem; color: var(--muted); }}
    .mugshot-desc {{ margin: 0.35rem 0 0.65rem; font-size: 0.9rem; }}
    .stat-pills {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 0.35rem;
      margin: 0 0 0.6rem;
    }}
    .stat-pills div {{
      background: var(--surface-2);
      border-radius: 6px;
      padding: 0.3rem 0.5rem;
    }}
    .stat-pills dt {{ font-size: 0.7rem; color: var(--muted); text-transform: uppercase; }}
    .stat-pills dd {{ margin: 0; font-size: 0.85rem; font-weight: 700; }}
    .rap-list {{ margin: 0; padding-left: 1rem; font-size: 0.84rem; color: var(--muted); }}

    .clock-svg {{ width: 100%; max-width: 700px; height: auto; display: block; margin: 0 auto; }}
    .clock-axis {{ fill: var(--muted); font-family: ui-monospace, monospace; font-size: 10px; }}
    .tag-pill {{
      font-family: ui-monospace, monospace;
      font-size: 0.75rem;
      font-weight: 800;
      padding: 0.18rem 0.45rem;
      border-radius: 5px;
      background: rgba(234, 179, 8, 0.18);
      color: var(--gold);
    }}
    .artifact-text {{ max-width: 340px; overflow-wrap: anywhere; }}

    .sentence-list {{ list-style: none; padding: 0; margin: 0; display: grid; gap: 0.65rem; }}
    .sentence-item label {{
      display: flex;
      align-items: flex-start;
      gap: 0.7rem;
      padding: 0.8rem 1rem;
      background: var(--surface-2);
      border-radius: 10px;
      cursor: pointer;
    }}
    .sentence-check {{ margin-top: 0.25rem; width: 18px; height: 18px; flex: 0 0 auto; }}
    .sentence-check:checked + span {{ opacity: 0.55; text-decoration: line-through; }}
    .sentence-fix {{ display: block; color: var(--muted); font-size: 0.9rem; margin-top: 0.15rem; }}
    .prio-badge {{
      font-family: ui-monospace, monospace;
      font-size: 0.72rem;
      font-weight: 800;
      padding: 0.15rem 0.45rem;
      border-radius: 4px;
      margin-right: 0.35rem;
    }}
    .prio-high {{ background: rgba(239, 68, 68, 0.22); color: var(--red); }}
    .prio-medium {{ background: rgba(234, 179, 8, 0.22); color: var(--gold); }}
    .prio-low {{ background: rgba(74, 222, 128, 0.18); color: var(--green); }}

    /* Native Modal Dialog (Modern Web Guidance) */
    dialog {{
      max-width: min(720px, 92vw);
      width: 100%;
      background: var(--surface);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 1.5rem;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.55);
    }}
    dialog:modal {{ overscroll-behavior: contain; }}
    dialog::backdrop {{
      background: rgba(5, 7, 13, 0.72);
      backdrop-filter: blur(4px);
      overflow: hidden;
      overscroll-behavior: contain;
    }}
    dialog h1 {{ font-size: 1.3rem; margin-top: 0; }}
    .json-box {{
      max-height: 45vh;
      overflow: auto;
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0.85rem;
      font-family: ui-monospace, monospace;
      font-size: 0.8rem;
      white-space: pre;
    }}
    .dialog-actions {{
      display: flex;
      justify-content: flex-end;
      gap: 0.6rem;
      margin-top: 1rem;
    }}
    .empty-state {{
      padding: 2rem;
      text-align: center;
      color: var(--muted);
      background: var(--surface);
      border: 1px dashed var(--border);
      border-radius: 12px;
    }}
    .muted {{ color: var(--muted); }}
    footer {{
      margin-top: 2.5rem;
      text-align: center;
      font-size: 0.85rem;
      color: var(--muted);
    }}
    @media print {{
      .hero-actions, .tabs {{ display: none; }}
      .tab-panel[hidden] {{ display: block !important; }}
    }}
  </style>
</head>
<body>
  <main class="container">
    <header class="hero">
      <div class="hero-top">
        <div>
          <div class="case-kicker">⚖️ Supreme Git Tribunal · {_esc(verdict.case_number)}</div>
          <h1>The People vs. <code>{_esc(f.repo_name)}</code></h1>
          <p class="hero-meta">
            Presiding: <strong>{_esc(verdict.judge_name)}</strong> ({_esc(verdict.judge_title)}) ·
            Branch <code>{_esc(f.branch)}</code> @ <code>{_esc(f.head_sha)}</code> ·
            Span: {_esc(f.first_commit_date)} → {_esc(f.last_commit_date)}
            {" · 🛡️ Anonymized" if f.anonymized else ""}
          </p>
        </div>
        <div class="hero-actions">
          <button type="button" class="btn btn-primary" id="gavel-btn">🔨 Bang Gavel</button>
          <button type="button" class="btn" id="theme-btn">🌓 Toggle Theme</button>
          <button type="button" class="btn" id="evidence-btn">📦 Raw Evidence JSON</button>
          <button type="button" class="btn" id="print-btn">🖨️ Print Brief</button>
        </div>
      </div>

      <div class="verdict-banner {score_tone}">
        <div>
          <div class="case-kicker">Final Ruling</div>
          <p style="margin:0.25rem 0 0; max-width:66ch;">{_esc(verdict.closing_ruling)}</p>
        </div>
        <div class="stamp" id="verdict-stamp">{_esc(verdict.verdict_title)}</div>
      </div>

      <section class="kpi-grid" aria-label="Case Summary Metrics">
        <div class="kpi"><div class="kpi-label">Innocence Score</div><div class="kpi-val">{verdict.score}/100 ({_esc(verdict.grade)})</div></div>
        <div class="kpi"><div class="kpi-label">Charges Filed</div><div class="kpi-val">{len(verdict.charges)}</div></div>
        <div class="kpi"><div class="kpi-label">Commits Examined</div><div class="kpi-val">{f.total_commits_analyzed:,}</div></div>
        <div class="kpi"><div class="kpi-label">Bus Factor</div><div class="kpi-val">{f.bus_factor}</div></div>
        <div class="kpi"><div class="kpi-label">Witching Hr Commits</div><div class="kpi-val">{len(f.night_commits)}</div></div>
        <div class="kpi"><div class="kpi-label">Ancient TODOs</div><div class="kpi-val">{len(f.ancient_artifacts)}</div></div>
      </section>
    </header>

    <nav class="tabs" role="tablist" aria-label="Case File Sections">
      <button type="button" class="tab-btn" role="tab" aria-selected="true" aria-controls="panel-indictment" id="tab-indictment">📜 Indictment ({len(verdict.charges)})</button>
      <button type="button" class="tab-btn" role="tab" aria-selected="false" aria-controls="panel-wanted" id="tab-wanted">🎯 Most Wanted ({len(f.most_wanted_files)})</button>
      <button type="button" class="tab-btn" role="tab" aria-selected="false" aria-controls="panel-mugshots" id="tab-mugshots">📸 Suspects ({len(f.suspects)})</button>
      <button type="button" class="tab-btn" role="tab" aria-selected="false" aria-controls="panel-clock" id="tab-clock">⏰ Crime Clock</button>
      <button type="button" class="tab-btn" role="tab" aria-selected="false" aria-controls="panel-arch" id="tab-arch">🏺 Archaeology ({len(f.ancient_artifacts)})</button>
      <button type="button" class="tab-btn" role="tab" aria-selected="false" aria-controls="panel-sentence" id="tab-sentence">📋 Sentencing ({len(verdict.sentences)})</button>
    </nav>

    <section class="tab-panel" id="panel-indictment" role="tabpanel" aria-labelledby="tab-indictment">
      <div class="card">
        <h2>🔨 Opening Statements</h2>
        <div class="banter-grid">
          <div class="banter prosecutor">
            <span class="banter-role">THE BENCH ({_esc(verdict.judge_name.upper())})</span>
            <p>{_esc(verdict.opening_statement)}</p>
          </div>
          <div class="banter defense">
            <span class="banter-role">DEFENSE COUNSEL</span>
            <p>{_esc(verdict.defense_opening)}</p>
          </div>
        </div>
      </div>
      {charges_html}
    </section>

    <section class="tab-panel" id="panel-wanted" role="tabpanel" aria-labelledby="tab-wanted" hidden>
      <div class="card">
        <h2>🎯 Most Wanted Files — Emotional Damage Leaderboard</h2>
        <p class="muted">Click any column header to sort. Combines code churn, bugfix commits, reverts, and author hot-potato factor.</p>
        <div id="sort-status" role="status" class="sr-only"></div>
        <div tabindex="0" role="region" aria-labelledby="most-wanted-caption" class="table-wrapper">
          <table id="most-wanted-table">
            <caption id="most-wanted-caption">Most Wanted Repository Hotspots</caption>
            <thead>
              <tr>
                <th scope="col" data-type="text"><button type="button" commandfor="most-wanted-table" command="--sort" aria-description="Sortable">File <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="number" aria-sort="descending"><button type="button" commandfor="most-wanted-table" command="--sort" aria-description="Sortable">Emotional Damage <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="number"><button type="button" commandfor="most-wanted-table" command="--sort" aria-description="Sortable">Commits <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="number"><button type="button" commandfor="most-wanted-table" command="--sort" aria-description="Sortable">Bugfixes <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="number"><button type="button" commandfor="most-wanted-table" command="--sort" aria-description="Sortable">Lines Churned <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="number"><button type="button" commandfor="most-wanted-table" command="--sort" aria-description="Sortable">Top Owner Share <span class="sort-icon" aria-hidden="true"></span></button></th>
              </tr>
            </thead>
            <tbody>
              {mw_rows}
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="tab-panel" id="panel-mugshots" role="tabpanel" aria-labelledby="tab-mugshots" hidden>
      <div class="mugshots-grid">
        {mugshots_html}
      </div>
    </section>

    <section class="tab-panel" id="panel-clock" role="tabpanel" aria-labelledby="tab-clock" hidden>
      <div class="card">
        <h2>⏰ 7×24 Commit Crime Clock (Author Local Time)</h2>
        <p class="muted">Hover any cell to inspect exact commit counts. Red cells mark witching hours (00:00–04:59) or Friday deploy roulette (Fri 16:00+).</p>
        {clock_svg}
      </div>
    </section>

    <section class="tab-panel" id="panel-arch" role="tabpanel" aria-labelledby="tab-arch" hidden>
      <div class="card">
        <h2>🏺 Codebase Archaeology Museum</h2>
        <p class="muted">Unresolved TODO, FIXME, HACK, and XXX artifacts ranked by git-blame age.</p>
        <div tabindex="0" role="region" aria-labelledby="arch-caption" class="table-wrapper">
          <table>
            <caption id="arch-caption">Excavated Technical Debt Fossils</caption>
            <thead>
              <tr>
                <th scope="col">Tag</th>
                <th scope="col">Location</th>
                <th scope="col">Age</th>
                <th scope="col">Introduced</th>
                <th scope="col">Author</th>
                <th scope="col">Inscription</th>
              </tr>
            </thead>
            <tbody>
              {arch_rows}
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="tab-panel" id="panel-sentence" role="tabpanel" aria-labelledby="tab-sentence" hidden>
      <div class="card">
        <h2>📋 Court-Ordered Rehabilitation Checklist</h2>
        <p class="muted">Check off sentences as your team resolves them. Zero data leaves your browser.</p>
        <ul class="sentence-list">
          {sentences_html}
        </ul>
      </div>
    </section>

    <footer>
      Generated locally by <strong>⚖️ git-court</strong> · Zero telemetry · 100% offline forensic Case File
    </footer>
  </main>

  <dialog id="evidence-dialog" closedby="any" aria-labelledby="evidence-title">
    <h1 id="evidence-title">📦 Evidence Locker — Raw Forensic JSON</h1>
    <p class="muted">Complete machine-readable verdict payload for CI pipelines, dashboards, or appeals.</p>
    <pre class="json-box" id="json-preview"></pre>
    <form method="dialog" class="dialog-actions">
      <button type="button" class="btn btn-primary" id="download-json-btn">⬇️ Download JSON</button>
      <button value="close" class="btn" autofocus>Close</button>
    </form>
  </dialog>

  <script id="court-evidence" type="application/json">{raw_json}</script>
  <script>
    (() => {{
      const evidenceText = document.getElementById("court-evidence").textContent;

      // Tabs
      const tabs = [...document.querySelectorAll('[role="tab"]')];
      const panels = [...document.querySelectorAll('[role="tabpanel"]')];
      for (const tab of tabs) {{
        tab.addEventListener("click", () => {{
          for (const t of tabs) t.setAttribute("aria-selected", String(t === tab));
          for (const p of panels) p.hidden = p.id !== tab.getAttribute("aria-controls");
        }});
      }}

      // Theme override toggle
      const root = document.documentElement;
      document.getElementById("theme-btn").addEventListener("click", () => {{
        const current = root.getAttribute("data-theme");
        if (current === "light") root.setAttribute("data-theme", "dark");
        else if (current === "dark") root.setAttribute("data-theme", "light");
        else {{
          const prefersLight = window.matchMedia("(prefers-color-scheme: light)").matches;
          root.setAttribute("data-theme", prefersLight ? "dark" : "light");
        }}
      }});

      // Dramatic gavel slam animation
      const stamp = document.getElementById("verdict-stamp");
      document.getElementById("gavel-btn").addEventListener("click", () => {{
        stamp.classList.remove("slammed");
        void stamp.offsetWidth;
        stamp.classList.add("slammed");
        setTimeout(() => stamp.classList.remove("slammed"), 320);
      }});

      // Print
      document.getElementById("print-btn").addEventListener("click", () => window.print());

      // Native <dialog> Evidence Locker
      const dialog = document.getElementById("evidence-dialog");
      const jsonPreview = document.getElementById("json-preview");
      document.getElementById("evidence-btn").addEventListener("click", () => {{
        jsonPreview.textContent = evidenceText;
        dialog.showModal();
      }});
      dialog.addEventListener("close", () => {{ dialog.returnValue = ""; }});

      // Fallback light-dismiss for browsers without `closedby="any"`
      if (!("closedBy" in HTMLDialogElement.prototype)) {{
        const outside = (e) => {{
          const r = dialog.getBoundingClientRect();
          return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
        }};
        let pressedOutside = false;
        dialog.addEventListener("pointerdown", (e) => {{ pressedOutside = outside(e); }});
        dialog.addEventListener("pointerup", (e) => {{ if (pressedOutside && outside(e)) dialog.close(); }});
      }}

      document.getElementById("download-json-btn").addEventListener("click", () => {{
        const blob = new Blob([evidenceText], {{ type: "application/json" }});
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "git-court-evidence.json";
        a.click();
        URL.revokeObjectURL(url);
      }});

      // Sortable Most Wanted Table (Invoker Commands + click fallback)
      const table = document.getElementById("most-wanted-table");
      const status = document.getElementById("sort-status");
      if (table && table.tBodies[0]) {{
        const tbody = table.tBodies[0];
        const collator = new Intl.Collator(undefined, {{ numeric: true, sensitivity: "base" }});
        const sortBy = (button) => {{
          const th = button.closest("th");
          const idx = th.cellIndex;
          const type = th.dataset.type || "text";
          const dir = th.getAttribute("aria-sort") === "ascending" ? "descending" : "ascending";
          for (const header of table.tHead.rows[0].cells) header.removeAttribute("aria-sort");
          th.setAttribute("aria-sort", dir);
          const factor = dir === "ascending" ? 1 : -1;
          const rows = [...tbody.rows].filter((r) => r.cells.length > idx);
          const val = (row) => row.cells[idx].dataset.value ?? row.cells[idx].textContent.trim();
          rows.sort((a, b) =>
            factor * (type === "number" ? Number(val(a)) - Number(val(b)) : collator.compare(val(a), val(b)))
          );
          const move = (row) => ("moveBefore" in tbody ? tbody.moveBefore(row, null) : tbody.appendChild(row));
          for (const row of rows) move(row);
          status.textContent = `Sorted by ${{button.textContent.trim()}}, ${{dir}}, ${{rows.length}} rows`;
        }};

        table.addEventListener("command", (event) => {{
          if (event.command === "--sort" && event.source) sortBy(event.source);
        }});
        if (!("commandForElement" in HTMLButtonElement.prototype)) {{
          for (const btn of table.tHead.querySelectorAll('button[command="--sort"]')) {{
            btn.addEventListener("click", () => sortBy(btn));
          }}
        }}
      }}
    }})();
  </script>
</body>
</html>
"""
