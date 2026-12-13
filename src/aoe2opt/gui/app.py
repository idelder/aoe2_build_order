"""Live AoE2 build order optimiser GUI:  streamlit run app.py"""
import html
import logging
import os
import threading
import time

import pandas as pd
import plotly.express as px
import streamlit as st

from aoe2opt.catalog import build_catalog, civ_names, resolve_targets
from aoe2opt.icons import data_uri, prefetch
from aoe2opt.model import add_map_buildings
from aoe2opt.params import MAPS, Limits, Scenario, builder_time, source_label
from aoe2opt.search import optimize, timeline


class _DropNoContext(logging.Filter):
    """Parallel search workers (spawned on Windows) re-import this script outside a Streamlit session, which
    makes Streamlit log harmless "missing ScriptRunContext" / "Session state does not function" warnings."""

    def filter(self, record):
        msg = record.getMessage()
        return not any(p in msg for p in ("missing ScriptRunContext", "Session state does not function",
                                          "to view a Streamlit app"))


for _name in ("streamlit", "streamlit.runtime.scriptrunner_utils.script_run_context",
              "streamlit.runtime.state.session_state_proxy"):
    logging.getLogger(_name).addFilter(_DropNoContext())

st.set_page_config(page_title="AoE2 Build Order Optimiser", layout="wide")

CAT_COLOURS = {"unit": "#d9534f", "building": "#8d6e63", "tech": "#5b8def", "age": "#e0b030"}


@st.cache_resource(show_spinner="Downloading icons...")
def load_catalog(civ: str):
    cat = build_catalog(civ)
    paths = prefetch(cat)
    tier_of = {it.data_id: it for it in cat.values() if it.kind == "unit"}
    uris = {}
    for k, p in paths.items():
        it = cat[k]
        unit = tier_of.get(it.unit_id) if it.unit_id is not None else it  # upgrade techs -> their unit
        fallback = unit.base if unit is not None and unit.base else None  # tiers fall back to the base unit
        uris[k] = data_uri(p) or (data_uri(paths.get(fallback)) if fallback else None)
    return cat, uris


class Job:
    def __init__(self, sc, beam, stage_ls, final_ls, workers=1, warm=False):
        self.lock = threading.Lock()
        self.stop_flag = threading.Event()
        self.phase, self.fin, self.events, self.partial = "Starting", None, None, True
        self.version, self.error, self.sc = 0, None, sc
        self.started = time.time()
        self.finished = None
        self.thread = threading.Thread(target=self._run, args=(beam, stage_ls, final_ls, workers, warm),
                                       daemon=True)
        self.thread.start()

    def _cb(self, phase, fin, events, partial):
        with self.lock:
            self.phase = phase
            if events is not None:
                self.fin, self.events, self.partial = fin, events, partial
            self.version += 1

    def _run(self, beam, stage_ls, final_ls, workers, warm):
        try:
            res = optimize(self.sc, beam_widths=(beam,), ls_seconds=final_ls, stage_ls_seconds=stage_ls,
                           cb=self._cb, stop=self.stop_flag.is_set, workers=workers,
                           warm_start_staged=warm)
            with self.lock:
                if res.finish_s is None and not self.stop_flag.is_set():
                    self.error = ("No complete build order found - the list shown is only a partial "
                                  "sub-goal. Raise max game time or beam width.")
                self.phase = "Stopped" if self.stop_flag.is_set() else "Done"
                if res.finish_s is not None:
                    self.fin, self.events, self.partial = res.finish_s, res.events, False
                self.version += 1
        except Exception as e:  # surfaced in the UI
            with self.lock:
                self.error = f"{type(e).__name__}: {e}"
        self.finished = time.time()

    def snapshot(self):
        with self.lock:
            return self.phase, self.fin, self.events, self.partial, self.version, self.error

    @property
    def running(self):
        return self.thread.is_alive()


def mmss(s):
    s = int(round(s))
    return f"{s // 60}:{s % 60:02d}"


def build_order_html(events, cat, uris, targets, start_vills=3):
    rows = []
    used = set()  # icons are defined once in CSS, not repeated as base64 in every row
    n_vills = start_vills
    for _, r in events.iterrows():
        k = r.key
        if k in ("move", "lure"):
            rows.append(f"<div class='row dim'><span class='t'>{mmss(r.time_s)}</span>"
                        f"<span class='ic'>↪</span><span>{html.escape(r['item'])}</span></div>")
            continue
        if uris.get(k):
            used.add(k)
            img = f"<span class='icon i-{k}'></span>"
        else:
            img = f"<span class='ph'>{html.escape(cat[k].name[:2])}</span>"
        if k == "villager":
            n_vills = int(r.n_vill)
            label = (f"Villager <b>#{n_vills}</b> <span class='rally'>rally → {html.escape(source_label(str(r.src)))}"
                     f" (walk {r.walk_s:.0f}s)</span>")
            cls = "row dim"
        elif cat[k].kind == "age":
            label = f"<b>{html.escape(cat[k].name)}</b> click <span class='rally'>({n_vills} villagers)</span>"
            cls = "row age"
        else:
            label = html.escape(r["item"])
            cls = "row tgt" if k in targets else "row"
        rows.append(f"<div class='{cls}'><span class='t'>{mmss(r.time_s)}</span>"
                    f"<span class='ic'>{img}</span><span>{label}</span></div>")
    icon_css = "".join(f".i-{k}{{background-image:url('{uris[k]}')}}" for k in sorted(used))
    css = ("<style>.bo{max-height:560px;overflow-y:auto;border:1px solid #444;border-radius:6px;padding:4px}"
           ".icon{display:inline-block;width:28px;height:28px;background-size:contain;background-repeat:no-repeat}"
           + icon_css +
           ".row{display:flex;align-items:center;gap:8px;padding:2px 6px;border-bottom:1px solid #2a2a2a}"
           ".row.dim{opacity:.7}.row.tgt{background:#3a2f12;font-weight:600}"
           ".row.age{background:#2f2a12;border-left:3px solid #e0b030}"
           ".rally{color:#9ab;font-size:12px}"
           ".t{width:46px;font-family:monospace}.ic{width:30px;text-align:center}"
           ".ph{display:inline-block;width:28px;height:28px;line-height:28px;background:#555;border-radius:4px;"
           "font-size:12px}</style>")
    return css + "<div class='bo'>" + "".join(rows) + "</div>"


GANTT_COLOURS = {**CAT_COLOURS, "villager training": "#6fa8dc", "villager walking": "#b6d7a8"}


def gantt(events, cat, start_vills=3):
    g = events[~events.key.isin(["move", "lure"])].copy()
    if g.empty:
        return None
    rows = []
    n_vills = start_vills
    ages = []
    for r in g.itertuples():
        if r.key == "villager":
            n_vills = int(r.n_vill)
            rows.append(dict(name="Villager training", kind="villager training", start=r.time_s,
                             end=r.time_s + r.train_s))
            rows.append(dict(name="Villager walking", kind="villager walking", start=r.time_s + r.train_s,
                             end=r.time_s + r.train_s + r.walk_s))
            continue
        it = cat[r.key]
        n = r.builders if r.builders == r.builders and r.builders else 1  # NaN-safe
        dur = builder_time(it.time, n) if it.kind == "building" else it.time
        start = r.time_s + ((r.walk_s or 0.0) if it.kind == "building" else 0.0)  # construction begins after the walk
        if it.kind == "building" and r.walk_s:
            rows.append(dict(name="Villager walking", kind="villager walking", start=r.time_s, end=start))
        if it.kind == "building" and r.back_s == r.back_s and r.back_s:  # r.back_s is NaN when not set
            rows.append(dict(name="Villager walking", kind="villager walking", start=start + dur,
                             end=start + dur + r.back_s))
        rows.append(dict(name=it.name, kind=it.kind, start=start, end=start + dur))
        if it.kind == "age":
            ages.append((start + dur, it.name, n_vills))
    d = pd.DataFrame(rows)
    d["Start"] = pd.to_datetime(d.start, unit="s")
    d["End"] = pd.to_datetime(d.end, unit="s")
    order = d.groupby("name").start.min().sort_values().index.tolist()
    fig = px.timeline(d, x_start="Start", x_end="End", y="name", color="kind",
                      color_discrete_map=GANTT_COLOURS, category_orders={"name": order})
    fig.update_xaxes(tickformat="%M:%S")
    fig.update_yaxes(autorange="reversed", title=None)
    for t, name, n in ages:  # age-up arrival markers
        x = pd.to_datetime(t, unit="s")
        fig.add_shape(type="line", x0=x, x1=x, y0=0, y1=1, yref="paper",
                      line=dict(color="#e0b030", width=1, dash="dash"))
        fig.add_annotation(x=x, y=1, yref="paper", text=f"{name} {mmss(t)} · {n} vills at click", showarrow=False,
                           yanchor="bottom", font=dict(size=10, color="#e0b030"))
    fig.update_layout(height=max(320, 22 * len(order) + 80), margin=dict(l=0, r=0, t=30, b=0),
                      legend_title_text="")
    return fig


RES_COLOURS = {"Food": "#d9534f", "Wood": "#8d6e63", "Gold": "#e0b030", "Stone": "#9e9e9e"}
# Villager tasks take their resource's colour, one shade per source (food is red, wood brown, gold yellow, stone grey)
TASK_COLOURS = {
    "sheep": "#f4a6a0", "chicken": "#f7c6a3", "deer": "#e8847c", "boar": "#c0392b", "berries": "#e75480",
    "farm": "#d9534f",
    "wood": "#8d6e63", "wood_tc": "#b08968",
    "gold": "#e0b030", "stone": "#9e9e9e",
    "v_walking_building": "#5b7fa6",
}


def eco_chart(tl):
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    x = pd.to_datetime(tl.time_s, unit="s")
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.06,
                        row_heights=[0.5, 0.5],
                        subplot_titles=("Resources: stockpile (solid) and total gathered (dotted)",
                                        "Villagers by task"))
    for r, colour in RES_COLOURS.items():
        fig.add_trace(go.Scatter(x=x, y=tl[f"stock_{r}"].round(0), name=f"{r} stock",
                                 line=dict(color=colour), mode="lines", line_shape="hv"), row=1, col=1)
        fig.add_trace(go.Scatter(x=x, y=tl[f"gathered_{r}"].round(0), name=f"{r} gathered",
                                 line=dict(color=colour, dash="dot"), mode="lines",
                                 line_shape="hv"), row=1, col=1)
    vcols = [c for c in tl.columns if c.startswith("v_")]
    for c in vcols:
        name = ("training / walking / building" if c == "v_walking_building"
                else source_label(c[2:]))
        colour = TASK_COLOURS.get("v_walking_building" if c == "v_walking_building" else c[2:])
        fig.add_trace(go.Scatter(x=x, y=tl[c], name=name, stackgroup="v", mode="lines", hoverinfo="skip",
                                 line_shape="hv", line=dict(width=0.5, color=colour)), row=2, col=1)
        # Hover-only twin: unified hover skips traces with no value, so tasks with 0 villagers are left out
        fig.add_trace(go.Scatter(x=x, y=tl[c].where(tl[c] > 0), name=name, mode="lines", showlegend=False,
                                 line_shape="hv", line=dict(width=0, color=colour), connectgaps=False,
                                 hovertemplate="%{y}"), row=2, col=1)
    fig.add_trace(go.Scatter(x=x, y=tl["total_vills"], name="Total villagers", mode="lines",
                             line_shape="hv", line=dict(color="white", width=2, dash="dot")), row=2, col=1)
    fig.update_xaxes(tickformat="%M:%S", hoverformat="%M:%S", showspikes=True, spikemode="across",
                     spikethickness=1)
    fig.update_layout(hovermode="x unified", height=640, margin=dict(l=0, r=0, t=40, b=0),
                      legend=dict(orientation="h", y=-0.08))
    return fig


def export_html(sc, fin, events, cat, uris) -> str:
    """A standalone page (build order, timeline, economy) to save and share; Plotly is embedded, so it works offline."""
    targets = ", ".join(f"{n}× {cat[k].name}" for k, n in sc.target.items())
    parts = [
        "<!doctype html><html><head><meta charset='utf-8'><title>AoE2 build order</title>"
        "<style>body{font-family:sans-serif;background:#1b1b1b;color:#eee;margin:24px;max-width:1300px}"
        "h1,h2{font-weight:600}.meta{color:#9ab;margin-bottom:18px}.bo{max-height:none!important}</style></head><body>",
        f"<h1>{html.escape(sc.civ)} build order</h1>",
        f"<div class='meta'>Map: {html.escape(sc.map_name)} · Start: {sc.start_vills} villagers, "
        f"{', '.join(f'{v} {r.lower()}' for r, v in sc.start_res.items())}<br>"
        f"Target: {html.escape(targets)}<br>Finish: <b>{mmss(fin)}</b></div>",
        "<h2>Build order</h2>",
        build_order_html(events, cat, uris, resolve_targets(sc.target, cat), sc.start_vills),
    ]
    first = True  # Plotly's JS is embedded once, in the first chart
    gfig = gantt(events, cat, sc.start_vills)
    if gfig is not None:
        gfig.update_layout(template="plotly_dark")
        parts += ["<h2>Timeline</h2>", gfig.to_html(full_html=False, include_plotlyjs=first)]
        first = False
    tl = timeline(sc, events.attrs["genome"], timed=events.attrs.get("timed")) if events.attrs.get("genome") else None
    if tl is not None and not tl.empty:
        efig = eco_chart(tl)
        efig.update_layout(template="plotly_dark")
        parts += ["<h2>Economy</h2>", efig.to_html(full_html=False, include_plotlyjs=first)]
    return "".join(parts) + "</body></html>"


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Starting conditions")
    civ = st.selectbox("Civilisation", civ_names(), index=civ_names().index("Vikings"))
    map_name = st.selectbox("Map", list(MAPS))
    vills = st.number_input("Starting villagers", 1, 10, 3)
    c1, c2 = st.columns(2)
    food = c1.number_input("Food", 0, 2000, 200, step=50)
    wood = c2.number_input("Wood", 0, 2000, 200, step=50)
    gold = c1.number_input("Gold", 0, 2000, 100, step=50)
    stone = c2.number_input("Stone", 0, 2000, 200, step=50)
    horizon = st.number_input("Max game time (s)", 300, 6000, 3000, step=60)
    no_idle = st.checkbox("No idle Town Center", value=True,
                          help="Keeps the TC producing villagers whenever it would otherwise be idle; "
                               "idle seconds are heavily penalised by the optimiser.")
    st.header("Search effort")
    beam = st.slider("Beam width", 10, 100, 30,
                     help="Wider explores more build orders. Raise it (and 'Final refine') if no solution is "
                          "found or the result looks poor.")
    warm = st.checkbox("Also try staged search (warm start)", value=False,
                       help="Experimental: also runs the age-by-age search and keeps the better result after "
                            "refinement. It tends to rush the age-ups and was not consistently better.")
    stage_ls = st.slider("Staged-search per-stage refine (s)", 0, 60, 10, disabled=not warm)
    final_ls = st.slider("Final refine (s)", 0, 900, 120,
                         help="Seconds spent improving the best build order. More time usually finds a faster one.")
    workers = st.slider("Parallel workers (final refine)", 1, 8, 4 if (os.cpu_count() or 1) >= 8 else 1,
                        help="Several seeded searches per round, each continuing from the best build order so far. "
                             "Usually finds a faster build order in the same time; needs one CPU core each.")

cat, uris = load_catalog(civ)
st.title("AoE2 Build Order Optimiser")

# ---------------------------------------------------------------- targets
st.subheader("Target end state")
bar = st.container(height=60, border=False)  # fixed height so the buttons don't push the page when they load
summary = st.empty()
summary.caption("Targets: none selected")  # shown immediately so the picker doesn't shift when a target is chosen
GROUPS = {
    "Units": [k for k, it in cat.items() if it.kind == "unit" and it.base is None],
    "Buildings": [k for k, it in cat.items()
                  if it.kind == "building" and k not in ("house", "farm")],
    "Technologies": [k for k, it in cat.items() if it.kind == "tech"],
    "Ages": [k for k, it in cat.items() if it.kind == "age"],
}
BUILDING_ORDER = ["town_center", "mill", "lumber_camp", "mining_camp", "barracks", "archery_range", "stable",
                  "blacksmith", "market", "siege_workshop", "monastery", "university", "castle"]


def by_building(ks):
    """Group item keys by the building that produces them, in a familiar building order."""
    groups: dict[str, list] = {}
    for k in ks:
        groups.setdefault(cat[k].at or "", []).append(k)
    order = sorted(groups, key=lambda b: (BUILDING_ORDER.index(b) if b in BUILDING_ORDER else 99, b))
    return [(cat[b].name if b in cat else "Other", groups[b]) for b in order]


target = {}


def clamp_count(key: str, top: int, name: str):
    """Number-input callback: an entry above the allowed maximum is cleared and a warning is queued."""
    if st.session_state[key] > top:
        st.session_state[key] = 0
        st.session_state.setdefault("warnings", []).append(
            f"{name}: {top} is the most allowed, so the entry was cleared.")


def count_limit(k: str) -> int:
    limits = Limits()
    return {"villager": limits.max_villagers, "town_center": limits.max_town_centers}.get(
        k, 100 if cat[k].kind == "unit" else 5)


def render_picker(ks):
    cols = st.columns(6)
    for i, k in enumerate(ks):
        with cols[i % 6]:
            uri = uris.get(k)
            img = f"<img src='{uri}' width=36 style='flex:none'>" if uri else ""
            # fixed-height label so names that wrap onto two lines don't push their count box out of line
            st.markdown(f"<div style='display:flex;align-items:center;gap:6px;height:56px'>{img}"
                        f"<span style='font-size:13px;line-height:1.2'>{html.escape(cat[k].name)}</span></div>",
                        unsafe_allow_html=True)
            if cat[k].kind in ("tech", "age"):
                n = int(st.checkbox("Research", key=f"c_{civ}_{k}"))
            else:
                top = count_limit(k)
                key = f"n_{civ}_{k}"
                help_ = {"villager": "Total villagers wanted, including the starting ones",
                         "town_center": "Total Town Centers wanted, including the starting one"}.get(k)
                # No max on the widget itself: the browser would silently reject a larger entry.
                n = st.number_input("count", 0, None, 0, key=key, label_visibility="collapsed", help=help_,
                                    on_change=clamp_count, args=(key, top, cat[k].name))
            if n:
                target[k] = n


for message in st.session_state.pop("warnings", []):
    st.warning(message)


picker = st.expander("Choose targets", expanded=not st.session_state.get("collapse_picker", False))
# let the picker columns wrap onto new rows instead of squeezing in a narrow window
st.markdown("<style>[data-testid='stExpander'] [data-testid='stHorizontalBlock']{flex-wrap:wrap;row-gap:.5rem}"
            "[data-testid='stExpander'] [data-testid='stColumn']{flex:1 1 170px;min-width:170px}</style>",
            unsafe_allow_html=True)
tabs = picker.tabs(list(GROUPS))
for tab, (gname, ks) in zip(tabs, GROUPS.items(), strict=False):
    with tab:
        if gname in ("Units", "Technologies"):
            for bname, bks in by_building(ks):
                st.markdown(f"**{bname}**")
                render_picker(bks)
        else:
            render_picker(ks)

summary.caption("Targets: " + (", ".join(f"{n}× {cat[k].name}" for k, n in target.items()) or "none selected"))

def reset_targets():
    """Clear every target entry (counts and ticks); results already on screen are left alone."""
    st.session_state["collapse_picker"] = False
    for key in list(st.session_state):
        if key.startswith("n_"):
            st.session_state[key] = 0
        elif key.startswith("c_"):
            st.session_state[key] = False


job = st.session_state.get("job")
pending = st.session_state.get("pending_sc")  # a clicked Optimise waiting for the UI to redraw first
running = pending is not None or (job is not None and job.running)
with bar:
    row = st.container(horizontal=True)  # buttons keep their natural width at any window size
    optimise_clicked = row.button("Optimise", type="primary", disabled=not target or running)
    stop_clicked = row.button("Stop", disabled=not running)
    row.button("Reset targets", on_click=reset_targets, disabled=not target)
if optimise_clicked:
    # Redraw first (picker collapsed, buttons greyed out); the search starts on the next run.
    st.session_state["pending_sc"] = Scenario(
        civ=civ, map_name=map_name, start_vills=int(vills), horizon_s=int(horizon), no_idle_tc=no_idle,
        start_res={"Food": food, "Wood": wood, "Gold": gold, "Stone": stone}, target=target)
    st.session_state["collapse_picker"] = True
    st.rerun()
if pending is not None:
    del st.session_state["pending_sc"]
    job = st.session_state["job"] = Job(pending, beam, stage_ls, final_ls, workers, warm)
if stop_clicked and job:
    job.stop_flag.set()

# ---------------------------------------------------------------- live view
if job is not None:
    sc = job.sc
    jcat, juris = load_catalog(sc.civ)
    jcat = dict(jcat)
    add_map_buildings(jcat, None)  # berry/chicken Mills appear in build orders but are not picker targets
    juris = {**juris, **{k: juris.get("mill") for k in jcat if k not in juris}}
    head = st.empty()
    body = st.empty()
    seen, tick = -1, 0
    while True:
        phase, fin, events, partial, version, error = job.snapshot()
        alive = job.running
        elapsed = (job.finished or time.time()) - job.started
        with head.container():
            m1, m2, m3 = st.columns(3)
            m1.metric("Best so far (sub-goal)" if partial else "Best finish time",
                      mmss(fin) if fin is not None else "-")
            m2.metric("Status", phase)
            m3.metric("Elapsed", f"{elapsed:.0f}s")
            if error:
                st.error(error)
        if events is not None and version != seen:
            seen = version
            tick += 1
            with body.container():
                left, right = st.columns([2, 3])
                with left:
                    st.markdown("**Build order**")
                    st.markdown(build_order_html(events, jcat, juris, resolve_targets(sc.target, jcat),
                                                 sc.start_vills),
                                unsafe_allow_html=True)
                with right:
                    st.markdown("**Timeline**")
                    fig = gantt(events, jcat, sc.start_vills)
                    if fig is not None:
                        st.plotly_chart(fig, width="stretch", key=f"g{tick}")
                genome = events.attrs.get("genome")
                if genome is not None:
                    tl = timeline(sc, genome, timed=events.attrs.get("timed"))
                    if not tl.empty:
                        st.markdown("**Economy** - move the mouse along the timeline")
                        st.plotly_chart(eco_chart(tl), width="stretch", key=f"e{tick}")
        if not alive:
            break
        time.sleep(0.6)

    if events is not None and not partial and not error:
        cache = st.session_state.setdefault("export", {})
        if cache.get("key") != (id(job), version):  # build the page once per finished result
            cache.update(key=(id(job), version), html=export_html(sc, fin, events, jcat, juris))
        slug = "_".join([sc.civ, *sc.target]).lower().replace(" ", "_")[:80]
        st.download_button("Export HTML", cache["html"], file_name=f"{slug}.html", mime="text/html")
