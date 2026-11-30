"""Shared look for every page: dark sidebar, page headers, rows, pills."""
import html

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');

:root {
  --ink: #101828; --muted: #667085; --line: #E4E7EC; --bg: #F6F7FB; --panel: #FFFFFF;
  --accent: #4F46E5; --accent-dark: #4338CA; --accent-soft: #EEF0FF;
  --done: #067647; --done-soft: #E3F5EC; --warn: #8A5A00; --warn-soft: #FFF3DC;
  --bad: #B42318; --bad-soft: #FDECEA; --planned: #475467; --planned-soft: #EEF0F4;
  --side: #0E1526; --side-text: #AEB8CC; --side-hover: #18223A;
}

.stApp, .stApp * { font-family: 'Manrope', system-ui, sans-serif; }
[data-testid="stIconMaterial"], .material-symbols-rounded { font-family: 'Material Symbols Rounded' !important; }
.stApp { background: var(--bg); color: var(--ink); }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 3.2rem; max-width: 1080px; }
h1, h2, h3, h4 { color: var(--ink); letter-spacing: -0.01em; }

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] { background: var(--side); border-right: none; }
[data-testid="stSidebar"] * { color: var(--side-text); }
[data-testid="stSidebar"] [data-testid="stSidebarHeader"] { display: none; }
.brand { display: flex; align-items: center; gap: .75rem; padding: .2rem .4rem 1.2rem .4rem; }
.brand .logo { width: 38px; height: 38px; border-radius: 10px; background: var(--accent);
               display: flex; align-items: center; justify-content: center; font-weight: 800; }
.brand .logo, .brand .logo * { color: #fff !important; }
.brand .t1 { color: #fff !important; font-weight: 700; font-size: .95rem; line-height: 1.2; }
.brand .t2 { font-size: .62rem; letter-spacing: .12em; font-weight: 600; }
.navlabel { font-size: .68rem; letter-spacing: .14em; font-weight: 700; padding: 1rem .6rem .35rem .6rem; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] { border-radius: 8px; padding: .5rem .7rem; margin-bottom: 2px; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover { background: var(--side-hover); }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover * { color: #fff; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] { background: var(--accent); }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] * { color: #fff; font-weight: 600; }
[data-testid="stSidebar"] [data-baseweb="input"], [data-testid="stSidebar"] [data-baseweb="base-input"] {
  background: #FFFFFF; border-color: #26314A; }
[data-testid="stSidebar"] input { color: #101828; -webkit-text-fill-color: #101828; caret-color: #101828; }
.sidefoot { font-size: .72rem; padding: 1rem .6rem; }

/* ---------- page header ---------- */
.pagehead { margin-bottom: 1.4rem; }
.eyebrow { color: var(--accent); font-size: .72rem; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; }
.pagehead h1 { font-size: 2rem; font-weight: 800; margin: .3rem 0 .4rem 0; padding: 0; }
.pagehead p { color: var(--muted); margin: 0; font-size: .95rem; max-width: 70ch; line-height: 1.5; }

/* ---------- panels, upload ---------- */
[data-testid="stVerticalBlockBorderWrapper"] { background: var(--panel); border-color: var(--line);
  border-radius: 12px; }
[data-testid="stFileUploaderDropzone"] { border: 1.5px dashed #C4CCDF; border-radius: 12px; background: #FAFBFE;
  padding: 2.4rem 1rem; flex-direction: column; text-align: center; gap: .8rem; }
[data-testid="stFileUploaderDropzoneInstructions"] { flex-direction: column; align-items: center; }
.fmt { display: inline-block; background: var(--planned-soft); color: var(--planned); font-size: .72rem;
       font-weight: 700; padding: .15rem .5rem; border-radius: 4px; margin: 0 .3rem .3rem 0; letter-spacing: .04em; }
.subhead { font-weight: 700; margin: 1rem 0 .4rem 0; }
.note { color: var(--muted); font-size: .82rem; }

/* ---------- buttons ---------- */
.stButton > button[kind="primary"], button[data-testid="stBaseButton-primary"] {
  background: var(--accent); border: 1px solid var(--accent); color: #fff; font-weight: 600; border-radius: 8px; }
.stButton > button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover {
  background: var(--accent-dark); border-color: var(--accent-dark); }
.stButton > button:focus-visible { outline: 3px solid var(--accent-soft); outline-offset: 2px; }

/* ---------- pills, rows ---------- */
.pill { display: inline-block; padding: .18rem .65rem; border-radius: 999px; font-size: .78rem; font-weight: 600; white-space: nowrap; }
.pill-done { background: var(--done-soft); color: var(--done); }
.pill-planned { background: var(--planned-soft); color: var(--planned); }
.pill-warn { background: var(--warn-soft); color: var(--warn); }
.pill-bad { background: var(--bad-soft); color: var(--bad); }
.pill-info { background: var(--accent-soft); color: var(--accent); }
.row { display: flex; justify-content: space-between; align-items: center; gap: 1rem; background: var(--panel);
       border: 1px solid var(--line); border-left: 4px solid var(--line); border-radius: 8px; padding: .7rem 1rem; margin-bottom: .5rem; }
.row-done { border-left-color: var(--done); } .row-planned { border-left-color: #B8C0CF; } .row-bad { border-left-color: var(--bad); }
.row .name { font-weight: 600; } .row .detail { color: var(--muted); font-size: .85rem; margin-top: .1rem; }
.bar { background: var(--line); border-radius: 99px; height: 8px; overflow: hidden; margin: .4rem 0 1.2rem 0; }
.bar > span { display: block; height: 100%; background: var(--accent); }
.bar-label { color: var(--muted); font-size: .9rem; } .bar-label b { color: var(--ink); }

/* ---------- search hits ---------- */
.hit { background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: .9rem 1.1rem; margin-bottom: .8rem; }
.hit-best { border-color: var(--accent); }
.hit-top { display: flex; justify-content: space-between; align-items: center; gap: 1rem; margin-bottom: .3rem; }
.hit-file { font-weight: 700; }
.hit-meta { color: var(--muted); font-size: .8rem; display: flex; gap: .9rem; margin-bottom: .5rem; }
.hit-text { white-space: pre-wrap; line-height: 1.55; font-size: .93rem; max-width: 80ch; }

/* ---------- collapsible findings ---------- */
.find { background: var(--panel); border: 1px solid var(--line); border-left: 4px solid var(--line); border-radius: 8px; margin-bottom: .5rem; }
.find summary { cursor: pointer; padding: .7rem 1rem; display: flex; justify-content: space-between; align-items: center;
                gap: 1rem; font-weight: 600; list-style: none; }
.find summary::-webkit-details-marker { display: none; }
.find summary:focus-visible { outline: 3px solid var(--accent-soft); outline-offset: -3px; }
.find[open] summary { border-bottom: 1px solid var(--line); }
.find-body { padding: .2rem 1rem .9rem 1rem; font-size: .9rem; line-height: 1.55; }
.find-body p { margin: .65rem 0 0 0; max-width: 80ch; }
.find-body .label { display: block; color: var(--muted); font-size: .8rem; font-weight: 600; }
.find-bad { border-left-color: var(--bad); } .find-warn { border-left-color: #D9A441; }
.find-done { border-left-color: var(--done); } .find-planned { border-left-color: #B8C0CF; } .find-info { border-left-color: var(--accent); }

/* ---------- banner, chips ---------- */
.banner { background: var(--panel); border: 1px solid var(--line); border-left: 6px solid var(--line); border-radius: 10px;
          padding: 1rem 1.3rem; margin-bottom: 1.2rem; }
.banner-bad { border-left-color: var(--bad); } .banner-warn { border-left-color: #D9A441; } .banner-done { border-left-color: var(--done); }
.banner .head { display: flex; align-items: center; gap: .8rem; font-weight: 700; font-size: 1.1rem; }
.banner p { margin: .5rem 0 0 0; color: var(--muted); line-height: 1.55; max-width: 80ch; }
.chip { display: inline-block; background: var(--accent-soft); color: var(--accent); border-radius: 6px; padding: .25rem .65rem;
        margin: 0 .4rem .4rem 0; font-weight: 600; font-size: .88rem; }

/* ---------- health score ---------- */
.score { display: flex; align-items: center; gap: 1.6rem; background: var(--panel); border: 1px solid var(--line);
         border-radius: 12px; padding: 1.3rem 1.6rem; margin-bottom: 1.2rem; }
.score .num { font-size: 3.2rem; font-weight: 800; line-height: 1; }
.score .num small { font-size: 1rem; color: var(--muted); font-weight: 600; }
.score-title { font-weight: 700; margin-bottom: .3rem; }
.k-done { color: var(--done); } .k-warn { color: var(--warn); } .k-bad { color: var(--bad); } .k-planned { color: var(--planned); }
.dim { background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: .9rem 1.2rem; margin-bottom: .7rem; }
.dim-top { display: flex; justify-content: space-between; align-items: center; gap: 1rem; }
.dim-name { font-weight: 700; }
.dim-list { margin: .2rem 0 0 1.1rem; padding: 0; color: var(--muted); font-size: .86rem; line-height: 1.6; }
.bar.k-done > span { background: var(--done); } .bar.k-warn > span { background: #D9A441; }
.bar.k-bad > span { background: var(--bad); } .bar.k-planned > span { background: #B8C0CF; }
.bar.k-done, .bar.k-warn, .bar.k-bad, .bar.k-planned { margin-bottom: .5rem; }
</style>
"""


def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)


def page_header(eyebrow, title, subtitle=""):
    sub = f"<p>{html.escape(subtitle)}</p>" if subtitle else ""
    st.markdown(
        f'<div class="pagehead"><div class="eyebrow">{html.escape(eyebrow)}</div>'
        f"<h1>{html.escape(title)}</h1>{sub}</div>",
        unsafe_allow_html=True,
    )


def pill(text, kind="planned"):
    """kind: done | planned | warn | bad | info"""
    return f'<span class="pill pill-{kind}">{html.escape(str(text))}</span>'


def progress_bar(done, total, label):
    pct = int(100 * done / total) if total else 0
    st.markdown(
        f'<div class="bar-label"><b>{done} of {total}</b> {html.escape(label)}</div>'
        f'<div class="bar"><span style="width:{pct}%"></span></div>',
        unsafe_allow_html=True,
    )


def finding(title, kind="planned", tag="", fields=None):
    """HTML for one collapsible row. fields is a list of (label, text); empty texts are skipped."""
    body = "".join(
        f'<p><span class="label">{html.escape(label)}</span>{html.escape(str(text))}</p>'
        for label, text in (fields or [])
        if text
    )
    tag_html = pill(tag, kind) if tag else ""
    return (
        f'<details class="find find-{kind}"><summary><span>{html.escape(str(title))}</span>{tag_html}</summary>'
        f'<div class="find-body">{body}</div></details>'
    )


def banner(title, text, kind="planned"):
    label = {"bad": "Needs attention", "warn": "Watch closely", "done": "Healthy"}.get(kind, "Status")
    st.markdown(
        f'<div class="banner banner-{kind}"><div class="head">{html.escape(title)}{pill(label, kind)}</div>'
        f"<p>{html.escape(text)}</p></div>",
        unsafe_allow_html=True,
    )


def chips(items):
    return "".join(f'<span class="chip">{html.escape(str(i))}</span>' for i in items)


def formats(items):
    return "".join(f'<span class="fmt">{html.escape(str(i))}</span>' for i in items)
