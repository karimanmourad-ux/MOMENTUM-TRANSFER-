"""
extract_from_excel.py
---------------------
Reads the team workbook (NGP_Engineering_Calculations.xlsx) and returns ONE dictionary with
every number the app needs (stream table, stream properties, Task 1-7 results).

 - Run it directly to (re)generate data/results.json:
        python extract_from_excel.py NGP_Engineering_Calculations.xlsx
 - Or import `extract(path_or_file_object)` (the Streamlit app does this when you upload a new workbook).

Nothing is invented here: a value that is missing, text, or an Excel error (#VALUE!, #REF! ...) becomes None
and is listed in results["warnings"] so the app can show it as "pending" instead of a wrong number.
"""
import json
import sys
from pathlib import Path

import openpyxl

ERR = ("#VALUE", "#REF", "#DIV", "#NAME", "#N/A", "#NUM", "#NULL")


def _clean(v):
    """Excel error / blank text -> None ; everything else unchanged."""
    if v is None:
        return None
    if isinstance(v, str):
        s = v.strip().replace("\xa0", "")
        if s == "" or s.startswith(ERR):
            return None
        return s
    return v


def _num(v):
    v = _clean(v)
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        try:
            return float(v.replace(",", ""))
        except ValueError:
            return None
    return None


def _table(ws, header_row, first, last, min_col=1):
    """Return list of dicts keyed by the header text of `header_row`."""
    heads = {}
    for c in range(min_col, ws.max_column + 1):
        h = ws.cell(header_row, c).value
        if h is not None:
            heads[c] = str(h).strip()
    rows = []
    for r in range(first, last + 1):
        row = {h: _clean(ws.cell(r, c).value) for c, h in heads.items()}
        if any(v is not None for v in row.values()):
            rows.append(row)
    return rows


def _find_row(ws, text, col=None, start=1):
    """First row (>= start) whose cell contains `text` (case-insensitive)."""
    t = text.lower()
    for row in ws.iter_rows(min_row=start):
        for c in row:
            if col and c.column != col:
                continue
            if isinstance(c.value, str) and t in c.value.lower():
                return c.row, c.column
    return None, None


def _nums_right(ws, label, nth=0, start=1):
    """Numeric cells to the right of the first cell containing `label`; return the nth one."""
    r, c = _find_row(ws, label, start=start)
    if r is None:
        return None
    vals = []
    for cc in range(c + 1, ws.max_column + 1):
        v = ws.cell(r, cc).value
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            vals.append(float(v))
    return vals[nth] if len(vals) > nth else None


def extract(source):
    wb = openpyxl.load_workbook(source, data_only=True)
    out, warn = {}, []

    # Support both workbook revisions used by the project team.  The uploaded
    # workbook has newer numbered sheet names; the bundled template uses the
    # shorter legacy names.  Resolve aliases without changing any cell data.
    SHEET_ALIASES = {
        "10_Task_1": ("09_Task_1",),
        "11_Task_2": ("10_Task_2",),
        "12_Task_3": ("11_Task_3",),
        "13_Task_4": ("12_Task_4",),
        "14_Task_5": ("13_Task_5",),
        "6-2_Routing": ("15_6.2_Routing",),
        "6-4_Hydraulic": ("16_6.3_Hydraulic",),
        "7-2_Hydraulic_Calculations": ("21_7.2_Hydraulic_Calculations",),
        "7-3_Energy_Balance": ("22_7.3_Energy_Balance",),
        "7-4_NPSH": ("23_7.4_NPSH",),
    }

    def sheet(name):
        candidates = (name,) + SHEET_ALIASES.get(name, ())
        for candidate in candidates:
            if candidate in wb.sheetnames:
                return wb[candidate]
        warn.append(f"Sheet '{name}' (or supported aliases {SHEET_ALIASES.get(name, ())}) not found")
        return None

    # ---------------- Table 3-3 : streams -----------------------------------------------------
    ws = sheet("01_Stream_Data")
    streams = {}
    if ws:
        for r in range(6, 40):
            sid = ws.cell(r, 2).value
            if sid is None:
                continue
            sid = str(sid).strip()
            streams[sid] = dict(
                id=sid,
                description=_clean(ws.cell(r, 3).value),
                route=_clean(ws.cell(r, 4).value),
                phase=_clean(ws.cell(r, 5).value),
                kmol_h=_num(ws.cell(r, 6).value),
                kg_h=_num(ws.cell(r, 7).value),
                mw=_num(ws.cell(r, 8).value),
                p_text=_clean(ws.cell(r, 9).value),
                t_text=_clean(ws.cell(r, 10).value),
                p_bar=_num(ws.cell(r, 9).value),
                t_c=_num(ws.cell(r, 10).value),
            )
    out["streams"] = streams

    # ---------------- Table 3-5 : properties ---------------------------------------------------
    ws = sheet("05_Stream_Properties")
    props = {}
    if ws:
        for r in range(6, 40):
            sid = ws.cell(r, 2).value
            if sid is None:
                continue
            sid = str(sid).strip()
            props[sid] = dict(
                treat_as=_clean(ws.cell(r, 3).value),
                z=_num(ws.cell(r, 4).value),
                rho_text=_clean(ws.cell(r, 5).value),
                rho=_num(ws.cell(r, 5).value),
                mu_cp=_num(ws.cell(r, 6).value),
                eps_text=_clean(ws.cell(r, 7).value),
                eps_mm=_num(ws.cell(r, 7).value),
            )
    out["props"] = props

    # ---------------- Task 1 --------------------------------------------------------------------
    t1 = {}
    ws = sheet("10_Task_1")
    if ws:
        t1["products"] = []
        for r in range(6, 13):
            sid = ws.cell(r, 1).value
            if sid is None:
                continue
            t1["products"].append(dict(stream=str(sid), description=_clean(ws.cell(r, 2).value),
                                       kmol_h=_num(ws.cell(r, 3).value), kg_h=_num(ws.cell(r, 4).value),
                                       t_day=_num(ws.cell(r, 5).value), role=_clean(ws.cell(r, 6).value)))
        t1["closure_error_pct"] = _nums_right(ws, "Mass balance closure error")
        t1["columns"] = []
        for r in range(24, 28):
            if ws.cell(r, 1).value:
                t1["columns"].append(dict(column=_clean(ws.cell(r, 1).value), feed=_clean(ws.cell(r, 2).value),
                                          products=_clean(ws.cell(r, 5).value),
                                          mass_error_pct=_num(ws.cell(r, 9).value)))
    out["task1"] = t1

    # ---------------- Task 3 : expander ---------------------------------------------------------
    t3 = {}
    ws = sheet("12_Task_3")
    if ws:
        t3 = dict(
            pressure_ratio_exp=_nums_right(ws, "Expansion Ratio"),
            isentropic_kw=_nums_right(ws, "Isentropic Power (Magnitude)"),
            actual_fluid_kw=_nums_right(ws, "Actual Fluid Power Produced"),
            shaft_kw=_nums_right(ws, "Net Mechanical / Shaft Power"),
            t_out_c=_nums_right(ws, "Actual Outlet Temperature (Celsius)"),
            dt_vs_process=_nums_right(ws, "Temp Difference vs. Process Team"),
            isothermal_kw=_nums_right(ws, "Isothermal Expansion Power"),
        )
        r0, _ = _find_row(ws, "Isentropic Efficiency, η")
        sens = []
        if r0:
            for r in range(r0 + 1, r0 + 7):
                e = _num(ws.cell(r, 1).value)
                if e is not None:
                    sens.append(dict(eta=e, actual_kw=_num(ws.cell(r, 2).value), shaft_kw=_num(ws.cell(r, 3).value),
                                     t2_c=_num(ws.cell(r, 5).value)))
        t3["sensitivity"] = sens
    out["task3"] = t3

    # ---------------- Task 4 : compressor -------------------------------------------------------
    t4 = {}
    ws = sheet("13_Task_4")
    if ws:
        t4 = dict(
            isentropic_kw=_nums_right(ws, "Isentropic Power", 1),
            actual_kw=_nums_right(ws, "Actual Power", 1),
            t_discharge_c=_nums_right(ws, "Actual  outlet (discharge) Temperature", 1),
            motor_kw=_nums_right(ws, "Electric power drawn by the motor", 0),
            coverage_pct=_nums_right(ws, "Coverage"),
            saving_kwh=_nums_right(ws, "Annual saving (kWh)"),
            saving_egp=_nums_right(ws, "Annual saving (EGP)"),
        )
    out["task4"] = t4

    # ---------------- Task 5 : pipe sizing ------------------------------------------------------
    t5 = {}
    ws = sheet("14_Task_5")
    if ws:
        for row in _table(ws, 3, 4, 12):
            ln = row.get("LINE")
            if ln is None:
                continue
            t5[str(int(float(ln)))] = dict(
                q_m3h=_num(row.get("DESIGN VOLUMETRIC  FLOW (m^3/h)")),
                d_theo_mm=_num(row.get("THEORETICAL DIAMETER (mm)")),
                nps=_num(row.get("NPS(inch)")), sch=str(row.get("Schedule")), material=row.get("MATERIAL"),
                od_mm=_num(row.get("OD(mm)")), wall_mm=_num(row.get("Wall Thickness(mm)")),
                id_mm=_num(row.get("ID(mm)")), v_ms=_num(row.get("ACTUAL VELOCITY(m/s)")),
                re=_num(row.get("Reynolds Number")), source="Task 5")
    out["task5"] = t5

    # ---------------- Task 6 : methane-rich gas lines 9-12 --------------------------------------
    t6 = {}
    ws = sheet("6-4_Hydraulic")
    wr = sheet("6-2_Routing")
    if ws:
        hyd = {str(int(r["Line"])): r for r in _table(ws, 5, 6, 9) if r.get("Line") is not None}
        siz = {str(int(r["LINE"])): r for r in _table(ws, 12, 13, 16) if r.get("LINE") is not None}
        for ln in hyd:
            h, s = hyd[ln], siz.get(ln, {})
            t6[ln] = dict(
                nps=_num(s.get("NPS(inch)")), sch=str(s.get("Schedule")), material=s.get("MATERIAL"),
                od_mm=_num(s.get("OD(mm)")), wall_mm=_num(s.get("Wall Thickness(mm)")), id_mm=_num(s.get("ID(mm)")),
                v_ms=_num(h.get("Velocity (m/s)")), re=_num(h.get("Re (-)")), f=_num(h.get("Darcy f (-)")),
                l_design_m=_num(h.get("L design (m)")), sum_k=_num(h.get("ΣK (-)")),
                dp_major_bar=_num(h.get("ΔP major (bar)")), dp_minor_bar=_num(h.get("ΔP minor (bar)")),
                dp_total_bar=_num(h.get("ΔP total (bar)")), source="Task 6")
    if wr:
        for r in range(29, 40):
            ln = wr.cell(r, 1).value
            if isinstance(ln, (int, float)):
                d = t6.setdefault(str(int(ln)), {})
                d.update(l_straight_m=_num(wr.cell(r, 2).value), l_design_m=_num(wr.cell(r, 4).value) or d.get("l_design_m"),
                         elbows=_num(wr.cell(r, 5).value), dz_m=_num(wr.cell(r, 6).value))
    out["task6"] = t6

    # ---------------- Task 7 : P-102 A/B --------------------------------------------------------
    t7 = {"lines": {}}
    ws = sheet("7-2_Hydraulic_Calculations")
    if ws:
        for row in _table(ws, 5, 6, 9):
            nm = row.get("Line section")
            t7["lines"][nm] = dict(
                stream=row.get("Stream"), q_m3h=_num(row.get("Vol. flow (m³/h)")), nps=_num(row.get("NPS (in)")),
                sch=_num(row.get("Sch.")), od_mm=_num(row.get("OD (mm)")), wall_mm=_num(row.get("Wall (mm)")),
                id_mm=_num(row.get("ID (mm)")), v_ms=_num(row.get("Velocity (m/s)")), re=_num(row.get("Reynolds no. (–)")),
                f=_num(row.get("Darcy f (–)")), l_design_m=_num(row.get("Design length (m)")), sum_k=_num(row.get("ΣK (–)")),
                dp_major_bar=_num(row.get("ΔP major (bar)")), dp_minor_bar=_num(row.get("ΔP minor (bar)")),
                dp_total_bar=_num(row.get("ΔP total (bar)")))
    ws = sheet("7-3_Energy_Balance")
    if ws:
        t7.update(
            ps_bar=_nums_right(ws, "Pump suction pressure"),
            pd_reflux_bar=_nums_right(ws, "Required pump discharge pressure", 0),
            pd_product_bar=_nums_right(ws, "Required pump discharge pressure", 1),
            pd_design_bar=_nums_right(ws, "Pump discharge pressure (design)"),
            cv_extra_reflux_bar=_nums_right(ws, "EXTRA ΔP", 0), cv_extra_product_bar=_nums_right(ws, "EXTRA ΔP", 1),
            cv_actual_product_bar=_nums_right(ws, "Actual control-valve", 1),
            dp_pump_bar=_nums_right(ws, "Differential pressure  ΔP_pump"),
            head_m=_nums_right(ws, "Pump head"), q_m3h=_nums_right(ws, "Design volumetric flow", 1),
            hydraulic_kw=_nums_right(ws, "Hydraulic power"), shaft_kw=_nums_right(ws, "Shaft power"),
            motor_kw=_nums_right(ws, "Motor (electrical) power"))
    ws = sheet("7-4_NPSH")
    if ws:
        t7.update(npsha_m=_nums_right(ws, "NPSH available"), npshr_m=_nums_right(ws, "NPSH required"),
                  npsh_margin_m=_nums_right(ws, "Actual margin"),
                  h_min_m=_nums_right(ws, "Minimum liquid height above pump"),
                  level_min_m=_nums_right(ws, "Minimum liquid level elevation"))
    out["task7"] = t7

    # ---------------- data-quality flags --------------------------------------------------------
    ws = sheet("07_Layout_Data")
    if ws:
        r, _ = _find_row(ws, "V-101")
        if r and _num(ws.cell(r, 2).value) not in (None, 78.0):
            warn.append(f"07_Layout_Data: V-101 X = {ws.cell(r, 2).value} but Table 6-1 says x = 78 (the app uses 78).")
    for ln, d in t6.items():
        if d.get("dp_minor_bar") is None:
            warn.append(f"Task 6 line {ln}: minor / total pressure drop is empty or an Excel error -> shown as 'pending'.")
    ws = sheet("11_Task_2")
    if ws is not None and ws.max_row <= 1 and ws.max_column <= 1:
        warn.append("11_Task_2 (flow devices) is empty in the workbook -> devices come from data/devices.csv (PFD photo + brief).")
    ws = sheet("17_Final_Summary")
    if ws is not None and ws.max_row <= 1 and ws.max_column <= 1:
        warn.append("17_Final_Summary is empty in the workbook -> the app's Summary tab is built from the task sheets.")
    out["warnings"] = warn
    return out


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "NGP_Engineering_Calculations.xlsx"
    res = extract(src)
    dst = Path(__file__).parent / "data" / "results.json"
    dst.parent.mkdir(exist_ok=True)
    dst.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print("saved", dst, "| streams:", len(res["streams"]), "| warnings:", len(res["warnings"]))
    for w in res["warnings"]:
        print(" -", w)
