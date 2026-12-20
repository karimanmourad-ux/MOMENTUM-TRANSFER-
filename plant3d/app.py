"""
MomenTrans Gas – Unit 100/200 – interactive design review
Run:  streamlit run app.py
Tabs: 📊 Data  |  🏭 3-D plant  |  📋 Final summary & results
"""
import csv
import io
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

import extract_from_excel as xl
import plant_layout as L
from plant_model import build_scene, fmt
from viewer import build_html

BASE = Path(__file__).parent
_v = tuple(int(x) for x in st.__version__.split(".")[:2])
STRETCH = {"width": "stretch"} if _v >= (1, 50) else {"use_container_width": True}


def arrow_safe(df: pd.DataFrame) -> pd.DataFrame:
    """Columns that mix numbers and text (e.g. Sch 40 / '40S') are shown as text."""
    df = df.copy()
    for c in df.columns:
        if df[c].dtype == object:
            df[c] = df[c].apply(lambda v: "" if v is None or (isinstance(v, float) and pd.isna(v)) else (f"{v:g}" if isinstance(v, float) else str(v)))
    return df


def show_html(html: str, height: int):
    """Embed the 3-D page. `st.iframe` replaces `components.html` in recent Streamlit versions."""
    if hasattr(st, "iframe"):
        st.iframe(html, height=height)
    else:
        components.html(html, height=height, scrolling=False)

st.set_page_config(page_title="MomenTrans Gas – 3D design review", page_icon="🏭", layout="wide")

# ----------------------------------------------------------------------------------------------
# data loading (bundled JSON, or a freshly uploaded workbook)
# ----------------------------------------------------------------------------------------------
@st.cache_data(show_spinner="Reading the workbook …")
def results_from_xlsx(data: bytes):
    return xl.extract(io.BytesIO(data))


@st.cache_data
def results_bundled():
    return json.loads((BASE / "data" / "results.json").read_text(encoding="utf-8"))


def default_devices() -> pd.DataFrame:
    return pd.read_csv(BASE / "data" / "devices.csv", dtype={"stream": str}).fillna("")


def clean_devices(df: pd.DataFrame):
    out = []
    for r in df.to_dict("records"):
        r = {k: ("" if (isinstance(v, float) and pd.isna(v)) else v) for k, v in r.items()}
        if not str(r.get("type", "")).strip() or not str(r.get("tag", "")).strip():
            continue
        if str(r.get("stream", "")).strip() == "" and str(r.get("x", "")) == "":
            continue
        r["stream"] = str(r.get("stream", "")).strip()
        out.append(r)
    return out


# ----------------------------------------------------------------------------------------------
# User-supplied project files (no bundled workbook / no sidebar data-check panel)
# ----------------------------------------------------------------------------------------------
with st.sidebar:
    st.header("🏭 MomenTrans Gas")
    st.caption("Project visualization from your own PFD + engineering workbook")
    pfd_up = st.file_uploader(
        "1) Upload process flow diagram (PDF / PNG / JPG)",
        type=["pdf", "png", "jpg", "jpeg"],
        help="Upload the project's PFD. It is shown in the app as the process reference."
    )
    xlsx_up = st.file_uploader(
        "2) Upload engineering workbook (.xlsx)",
        type=["xlsx"],
        help="Workbook must follow the supported project template/sheet structure for automatic extraction."
    )
    if pfd_up:
        st.success(f"PFD loaded: {pfd_up.name}")
    if xlsx_up:
        st.success(f"Workbook loaded: {xlsx_up.name}")

if xlsx_up is None or pfd_up is None:
    st.title("MomenTrans Gas – Natural Gas Processing Facility")
    st.info("Upload both the PFD and the engineering Excel workbook in the sidebar to build the project view.")
    st.markdown("""
    **What the app uses**
    - Excel workbook: stream data, properties, pipe sizing and task calculations.
    - PFD: process reference displayed inside the app.
    - 3-D model: the current project's equipment and routing layout template, combined with workbook values.

    **Workbook compatibility:** automatic extraction currently expects the MomenTrans / NGP workbook sheet names and table layout.
    """)
    st.stop()

RES = results_from_xlsx(xlsx_up.getvalue())
if not RES.get("streams"):
    st.error("Couldn't extract stream data from this workbook. It may not match the supported workbook template. Check sheet names and stream table layout.")
    st.stop()

if "devices_df" not in st.session_state:
    st.session_state.devices_df = default_devices()

devices = clean_devices(st.session_state.devices_df)
SCENE = build_scene(RES, devices)
S, P = RES["streams"], RES["props"]

st.title("MomenTrans Gas – Natural Gas Processing Facility (Unit 100 + Unit 200)")
tab_data, tab_3d, tab_sum, tab_pfd = st.tabs(["📊 Data", "🏭 3D plant", "📋 Final summary & results", "📄 Uploaded PFD"])

# ==============================================================================================
# TAB 1 – DATA
# ==============================================================================================
with tab_data:
    sub = st.radio("Show", ["Streams", "Equipment", "Pipe sizing (Tasks 5–7)", "Flow devices (Task 2)", "Layout & elevations"], horizontal=True)

    if sub == "Streams":
        rows = []
        stream_by_id = {s["id"]: s for s in SCENE["streams"]}
        for sid, s in S.items():
            sc = stream_by_id.get(sid, {})
            pipe = next((r for r in sc.get("rows", []) if r[0].startswith("Selected pipe")), None)
            vel = next((r for r in sc.get("rows", []) if r[0].startswith("Velocity")), None)
            rows.append({"Stream": sid, "Description": s["description"], "From → To": s["route"], "Phase": s["phase"], "kmol/h": s["kmol_h"],
                         "kg/h": s["kg_h"], "t/day": (s["kg_h"] * 24 / 1000) if s["kg_h"] else None, "M (kg/kmol)": s["mw"],
                         "P (bar(a))": s["p_text"], "T (°C)": s["t_text"], "Z": P.get(sid, {}).get("z"), "ρ (kg/m³)": P.get(sid, {}).get("rho_text"),
                         "μ (mPa·s)": P.get(sid, {}).get("mu_cp"), "ε (mm)": P.get(sid, {}).get("eps_text"),
                         "Selected pipe": pipe[1] if pipe else "not sized", "Velocity / Re": vel[1] if vel else ""})
        df = pd.DataFrame(rows)
        for col in ["P (bar(a))", "T (°C)", "ρ (kg/m³)", "ε (mm)", "Z", "μ (mPa·s)"]:
            df[col] = df[col].apply(lambda v: "" if v is None else str(v))
        c1, c2, c3 = st.columns(3)
        phase = c1.multiselect("Phase", sorted(df["Phase"].dropna().unique()))
        q = c2.text_input("Search (stream, description, equipment)")
        sized = c3.checkbox("Only streams that are sized in Tasks 5–7")
        if phase:
            df = df[df["Phase"].isin(phase)]
        if q:
            m = df.apply(lambda r: q.lower() in " ".join(map(str, r.values)).lower(), axis=1)
            df = df[m]
        if sized:
            df = df[df["Selected pipe"] != "not sized"]
        st.dataframe(df, **STRETCH, hide_index=True, height=520)
        st.download_button("⬇ Download as CSV", df.to_csv(index=False).encode("utf-8-sig"), "streams.csv", "text/csv")
        st.caption("Source: Table 3-3 and Table 3-5 of the brief (read from sheets 01_Stream_Data and 05_Stream_Properties) + results of Tasks 5–7.")

    elif sub == "Equipment":
        rows = []
        for e in SCENE["equipment"]:
            d = {k: v for k, v in e["rows"] if v}
            rows.append({"Tag": e["id"], "Name": e["name"], "Type": e["kind"], "x (m)": e["x"], "y (m)": e["y"],
                         "Operating data": d.get("Operating") or d.get("Operating pressure") or d.get("Tube side (feed gas)") or d.get("Service") or d.get("Function") or "",
                         "Given in the brief": d.get("Given in the brief", ""), "Assumed for drawing": d.get("Assumed for drawing", "")})
        df = pd.DataFrame(rows)
        sel = st.selectbox("Open a data sheet", ["—"] + [e["id"] for e in SCENE["equipment"]])
        if sel != "—":
            e = next(x for x in SCENE["equipment"] if x["id"] == sel)
            st.markdown(f"#### {e['id']} – {e['name']}")
            st.table(pd.DataFrame([r for r in e["rows"] if not (r[1] == "" and r[0].startswith("—"))], columns=["Item", "Value"]).set_index("Item"))
        st.dataframe(df, **STRETCH, hide_index=True, height=480)

    elif sub == "Pipe sizing (Tasks 5–7)":
        rows = []
        for k, d in RES["task5"].items():
            rows.append({"Task": 5, "Line": k, "Q design (m³/h)": d["q_m3h"], "D theor. (mm)": d["d_theo_mm"], "NPS": d["nps"], "Sch": d["sch"], "Material": d["material"],
                         "OD (mm)": d["od_mm"], "ID (mm)": d["id_mm"], "v (m/s)": d["v_ms"], "Re": d["re"], "L design (m)": None, "ΔP total (bar)": None})
        for k, d in RES["task6"].items():
            rows.append({"Task": 6, "Line": k, "Q design (m³/h)": None, "D theor. (mm)": None, "NPS": d.get("nps"), "Sch": d.get("sch"), "Material": d.get("material"),
                         "OD (mm)": d.get("od_mm"), "ID (mm)": d.get("id_mm"), "v (m/s)": d.get("v_ms"), "Re": d.get("re"),
                         "L design (m)": d.get("l_design_m"), "ΔP total (bar)": d.get("dp_total_bar")})
        for k, d in RES["task7"]["lines"].items():
            rows.append({"Task": 7, "Line": f"{d.get('stream')} ({k})", "Q design (m³/h)": d.get("q_m3h"), "D theor. (mm)": None, "NPS": d.get("nps"), "Sch": d.get("sch"),
                         "Material": "CS", "OD (mm)": d.get("od_mm"), "ID (mm)": d.get("id_mm"), "v (m/s)": d.get("v_ms"), "Re": d.get("re"),
                         "L design (m)": d.get("l_design_m"), "ΔP total (bar)": d.get("dp_total_bar")})
        df = arrow_safe(pd.DataFrame(rows))
        st.dataframe(df, **STRETCH, hide_index=True, height=520)
        st.caption("Empty cells are values that are not in the workbook (or are Excel errors) – they are not estimated here.")

    elif sub == "Flow devices (Task 2)":
        st.write("Edit the table and open the **3D plant** tab – the model redraws with your devices. "
                 "`confidence`: **given** = on the brief's PFD · **rule** = routing rules 6/7 · **photo-verify** = read from the hand-marked PFD photo (please check) · **recommended** = our suggestion. "
                 "`d_m` is the distance (m) from the start of the stream's leg.")
        edited = st.data_editor(st.session_state.devices_df, num_rows="dynamic", **STRETCH, height=520, key="dev_editor",
                                column_config={"type": st.column_config.SelectboxColumn(options=["gate", "check", "control", "globe", "orifice", "strainer", "PI", "TI", "FI", "FIC", "LIC", "psv"]),
                                               "confidence": st.column_config.SelectboxColumn(options=["given", "rule", "photo-verify", "recommended"])})
        st.session_state.devices_df = edited
        st.download_button("⬇ Download devices.csv", edited.to_csv(index=False).encode("utf-8"), "devices.csv", "text/csv")
        cnt = edited.groupby("type").size().reset_index(name="count")
        st.dataframe(cnt, hide_index=True)

    else:
        rows = [{"Tag": e["id"], "x (m)": e["x"], "y (m)": e["y"], **{k: v for k, v in
                 [("Given", e["given"]), ("Assumed", e["assumed"])]}} for e in L.EQUIPMENT]
        st.dataframe(pd.DataFrame(rows), **STRETCH, hide_index=True, height=420)
        st.markdown("**Pipe racks (centre-lines, Table 6-1):** main rack y = 50 m (x 5→173), branch rack x = 170 m (y 50→125, crosses the road on a pipe bridge), "
                    "storage rack y = 125 m (x 35→173). Tiers: +6.0 m liquid lines, +8.0 m gas and refrigerant lines.")
        rl = pd.DataFrame([{"Line": s["id"], "Model route length (m)": s["length_m"], "Highest point (m)": max(p[2] for lg in s["legs"] for p in lg),
                            "Routing": next((r[1] for r in s["rows"] if r[0] == "Routing"), "")} for s in SCENE["streams"]])
        st.dataframe(rl, **STRETCH, hide_index=True, height=360)
        st.caption("The 3-D route lengths are measured on the drawn centre-lines (they include the 0.5–2 m stand-off from vessels and the lane side-step on the racks), "
                   "so they differ slightly from the Task 6 / Task 7 design lengths, which add the 10 % allowance to the Table 6-1 coordinates.")

# ==============================================================================================
# TAB 2 – 3-D MODEL
# ==============================================================================================
with tab_3d:
    c1, c2, c3, c4 = st.columns([2, 2, 1.3, 1.3])
    focus = c1.selectbox("Start focused on", ["(whole plant)"] + [e["id"] for e in SCENE["equipment"]] + [s["id"] for s in SCENE["streams"] if not s["unnumbered"]])
    view = c2.selectbox("Start view", ["iso", "plan", "south", "process", "storage", "pump"], format_func=lambda k: {
        "iso": "Isometric", "plan": "Plan (top)", "south": "South elevation", "process": "Process area", "storage": "Storage area", "pump": "P-102 system"}[k])
    tour = c3.checkbox("Start process tour")
    height = c4.slider("Height (px)", 500, 1100, 760, 20)
    init = {"view": view}
    if focus != "(whole plant)":
        init["focus"] = focus
    if tour:
        init["tour"] = True
    html = build_html(SCENE, init)
    show_html(html, height)
    st.download_button("⬇ Download this 3-D model as one standalone HTML file (works offline, send it to the doctor)", html.encode("utf-8"),
                       "MomenTrans_Gas_3D_model.html", "text/html")
    with st.expander("How to read the model"):
        st.markdown(
            "- **Hover** over equipment, a pipe or a valve/instrument → its data appears. **Click** → the full data sheet opens on the right.\n"
            "- **Elevations are real**: a column that is 36 m tall is drawn 36 m tall, pipe racks are at +6 m and +8 m, V-103 sits at 8–10 m, TK-202's inlet at 14.5 m.\n"
            "- **Moving dots** show the flow direction; their speed follows the line velocity (sized lines) – use *Flow speed* to slow down or speed up (visual only).\n"
            "- **Process tour** flies along streams 1 → 23 in process order and shows each stream's data.\n"
            "- Pipes are drawn **thicker than real** (slider) so that you can see and hover them; the true outside diameter is in the data sheet.\n"
            "- Sizes that are **not in the brief** (e.g. vessel lengths, skid footprints) are assumptions and are flagged *Assumed for drawing* in each data sheet.")

# ==============================================================================================
# TAB 3 – FINAL SUMMARY
# ==============================================================================================
with tab_sum:
    t1, t3, t4, t5, t6, t7 = RES["task1"], RES["task3"], RES["task4"], RES["task5"], RES["task6"], RES["task7"]
    st.subheader("Plant at a glance")
    total_len = sum(s["length_m"] for s in SCENE["streams"])
    tallest = max(L.EQUIPMENT, key=lambda e: (e["shape"].get("z0", 0) + e["shape"].get("h", 0)))
    k = st.columns(5)
    k[0].metric("Feed", "2,000 kmol/h", "39,678 kg/h")
    k[1].metric("Equipment items", len(L.EQUIPMENT))
    k[2].metric("Process lines modelled", len([s for s in SCENE["streams"]]))
    k[3].metric("Pipe length in model", f"{total_len:,.0f} m")
    k[4].metric("Tallest item", f"{tallest['id']}", f"{tallest['shape']['z0'] + tallest['shape']['h']:.1f} m")

    st.subheader("Task 1 – Mass balance and products")
    if t1.get("products"):
        pdf = pd.DataFrame(t1["products"])
        c1, c2 = st.columns([1.2, 1])
        c1.dataframe(pdf, hide_index=True, **STRETCH)
        fig = go.Figure(go.Bar(x=[f"{r['stream']}  {r['description']}" for r in t1["products"] if r.get("t_day")], y=[r["t_day"] for r in t1["products"] if r.get("t_day")]))
        fig.update_layout(title="Product rates (t/day)", height=330, margin=dict(l=10, r=10, t=40, b=10))
        c2.plotly_chart(fig, **STRETCH)
        if t1.get("closure_error_pct") is not None:
            st.caption(f"Overall mass-balance closure error: {t1['closure_error_pct']:.3g} %")

    st.subheader("Task 3 & 4 – Turbo-expander and sales-gas compressor")
    a, b, c, d = st.columns(4)
    a.metric("Expander shaft power", fmt(t3.get("shaft_kw"), 1, "kW"))
    b.metric("Expander outlet T", fmt(t3.get("t_out_c"), 2, "°C"), "process team: ≈ −57 °C", delta_color="off")
    c.metric("Compressor motor power", fmt(t4.get("motor_kw"), 1, "kW"))
    d.metric("Expander covers", fmt(t4.get("coverage_pct"), 1, "% of C-101"), fmt(t4.get("saving_egp"), 0, "EGP/y saving"), delta_color="off")
    if t3.get("sensitivity"):
        sdf = pd.DataFrame(t3["sensitivity"])
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=sdf["eta"], y=sdf["shaft_kw"], name="Shaft power (kW)", mode="lines+markers"))
        fig.add_trace(go.Scatter(x=sdf["eta"], y=sdf["t2_c"], name="Outlet T (°C)", mode="lines+markers", yaxis="y2"))
        fig.update_layout(title="Expander efficiency sensitivity", height=340, xaxis_title="Isentropic efficiency", yaxis_title="kW",
                          yaxis2=dict(title="°C", overlaying="y", side="right"), margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig, **STRETCH)

    st.subheader("Task 5 / 6 – Line sizing")
    srows = []
    for key, d in list(t5.items()) + list(t6.items()):
        srows.append({"Line": key, "NPS": d.get("nps"), "Sch": d.get("sch"), "Material": d.get("material"), "ID (mm)": d.get("id_mm"),
                      "v (m/s)": d.get("v_ms"), "Re": d.get("re"), "L design (m)": d.get("l_design_m"), "ΔP total (bar)": d.get("dp_total_bar"), "Task": d.get("source")})
    if srows:
        sdf = pd.DataFrame(srows).drop_duplicates("Line", keep="last")
        # Sort numeric stream numbers safely; keep any non-numeric line labels at the end.
        sdf["_line_sort"] = pd.to_numeric(sdf["Line"], errors="coerce")
        sdf = sdf.sort_values("_line_sort", na_position="last").drop(columns="_line_sort")
        st.dataframe(arrow_safe(sdf), hide_index=True, **STRETCH)
        if sdf["ΔP total (bar)"].isna().any():
            st.warning("Task 6: the minor / total pressure drops of lines 9–12 are still empty (or an Excel error) in the workbook – the pressure-balance conclusion cannot be shown yet.")
    else:
        st.warning("No line-sizing rows were extracted. Check that the uploaded workbook contains the Task 5 and Task 6 sheets in a supported project format.")

    st.subheader("Task 7 – Depropanizer reflux and propane product system (P-102 A/B)")
    a, b, c, d, e_ = st.columns(5)
    a.metric("Pump ΔP", fmt(t7.get("dp_pump_bar"), 2, "bar"))
    b.metric("Head", fmt(t7.get("head_m"), 1, "m"))
    c.metric("Motor power", fmt(t7.get("motor_kw"), 2, "kW"))
    d.metric("NPSH available", fmt(t7.get("npsha_m"), 2, "m"), f"required {fmt(t7.get('npshr_m'), 1)} m", delta_color="off")
    e_.metric("Extra ΔP on product LV", fmt(t7.get("cv_extra_product_bar"), 2, "bar"))
    st.markdown("**Governing branch:** reflux to T-103 tray 1 (33 m) · **Selected pump:** single-stage centrifugal, A operating + B spare · "
                "**Recommended additions:** minimum-flow line, thermal relief valve on the 290 m product line.")
    if t7.get("lines"):
        st.dataframe(arrow_safe(pd.DataFrame(t7["lines"]).T.reset_index().rename(columns={"index": "Line"})), hide_index=True, **STRETCH)

    st.subheader("Open items (found automatically)")
    items = list(RES.get("warnings", []))
    pv = [d for d in devices if d.get("confidence") == "photo-verify"]
    if pv:
        items.append(f"{len(pv)} devices come from the hand-marked PFD photo and are flagged 'photo-verify' – check them against the Task 2 table (the photo shows only part of the PFD).")
    items.append("Stream 8 and Stream 12 values marked '▲ calc' in the brief are filled from Task 3 (outlet temperature) and the grid requirement (≥ 40 bar).")
    for it in items:
        st.write("• " + it)


# ==============================================================================================
# TAB 4 – USER-UPLOADED PFD REFERENCE
# ==============================================================================================
with tab_pfd:
    st.subheader(f"Uploaded process flow diagram: {pfd_up.name}")
    if pfd_up.type == "application/pdf" or pfd_up.name.lower().endswith(".pdf"):
        import base64
        pdf_bytes = pfd_up.getvalue()
        encoded = base64.b64encode(pdf_bytes).decode("ascii")
        components.html(
            f'<iframe src="data:application/pdf;base64,{encoded}" width="100%" height="850" '
            f'style="border:1px solid #ddd;border-radius:8px;"></iframe>',
            height=870,
            scrolling=True,
        )
        st.download_button("⬇ Download uploaded PFD", pdf_bytes, pfd_up.name, "application/pdf")
    else:
        st.image(pfd_up, caption=pfd_up.name, use_container_width=True)
        st.download_button("⬇ Download uploaded PFD", pfd_up.getvalue(), pfd_up.name, pfd_up.type)
    st.caption("The uploaded PFD is provided as the process reference. The current 3-D geometry/routing is generated by the project's layout model; the PFD image itself is not automatically interpreted into equipment coordinates.")
