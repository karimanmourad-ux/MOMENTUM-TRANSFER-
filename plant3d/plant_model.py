"""
plant_model.py – merges  geometry (plant_layout.py)  +  results (Excel)  +  devices (CSV)  into the scene
dictionary that the three.js viewer draws.  No result is invented: a value that does not exist in the
workbook is simply shown as "not provided / pending".
"""
import math
import re

import plant_layout as L

R_GAS = 8314.0  # J/(kmol K)  – value given in Section 3.4 of the brief


# ------------------------------------------------------------------------------------------------
def first_float(txt):
    """'−1 → −30 (after E-106)' -> -1.0 ; '≥ 40.0 ▲ calc' -> 40.0 ; numbers pass through."""
    if txt is None:
        return None
    if isinstance(txt, (int, float)):
        return float(txt)
    m = re.search(r"-?\d+(?:\.\d+)?", str(txt).replace("−", "-").replace("–", "-").replace(",", ""))
    return float(m.group()) if m else None


def fmt(v, d=2, unit=""):
    if v is None:
        return "pending"
    if isinstance(v, str):
        return v
    s = f"{v:,.{d}f}"
    return f"{s} {unit}".strip()


def sci(v):
    if v is None:
        return "pending"
    return f"{v:.3g}" if v < 1e4 else f"{v:.2e}"


def point_on(leg, d):
    """Position + unit direction at distance d along a polyline; nudged away from corners."""
    segs = [(leg[i], leg[i + 1], math.dist(leg[i], leg[i + 1])) for i in range(len(leg) - 1)]
    total = sum(s[2] for s in segs)
    if d < 0:
        d = total + d
    d = max(0.0, min(total, d))
    acc = 0.0
    for a, b, ln in segs:
        if ln < 1e-9:
            continue
        if d <= acc + ln + 1e-9:
            t = d - acc
            if ln > 1.8:
                t = max(0.9, min(ln - 0.9, t))
            else:
                t = ln / 2
            u = [(b[k] - a[k]) / ln for k in range(3)]
            return [a[k] + u[k] * t for k in range(3)], u
        acc += ln
    a, b = leg[-2], leg[-1]
    ln = math.dist(a, b) or 1
    return list(b), [(b[k] - a[k]) / ln for k in range(3)]


# ------------------------------------------------------------------------------------------------
def build_scene(results, devices):
    S, P = results["streams"], results["props"]
    t3, t4, t5, t6, t7 = results["task3"], results["task4"], results["task5"], results["task6"], results["task7"]

    # ---------- streams ----------------------------------------------------------------------
    streams = []
    dev_by_stream = {}
    for dv in devices:
        dev_by_stream.setdefault(str(dv.get("stream") or ""), []).append(dv)

    for sid, r in L.ROUTES.items():
        legs = L.apply_lanes(r)
        length = sum(L.path_length(l) for l in legs)
        base = sid if sid in S else ("17" if sid == "17C" else None)
        st = S.get(base) if base else None
        pr = P.get(base) if base else None
        unnum = bool(r.get("unnumbered"))
        # ---- sizing (which task sized it)
        size, src = None, None
        if sid in t5:
            size, src = t5[sid], "Task 5"
        if sid in t6 and t6[sid].get("id_mm"):
            size, src = t6[sid], "Task 6"
        if sid in ("17", "17C", "18", "19"):
            key = {"17": "Suction", "17C": "Common discharge", "18": "Reflux branch", "19": "Product branch"}[sid]
            if key in t7["lines"]:
                size, src = t7["lines"][key], "Task 7"
        # ---- phase / category
        phase = (st or {}).get("phase") or ("Vapour" if sid.startswith("OH") else "Liquid")
        ph = phase.lower()
        if sid.startswith("R-"):
            cat = "refrigerant"
        elif sid == "2":
            cat = "water"
        elif "liq" in ph and "vap" not in ph:
            cat = "liquid"
        elif "vap" in ph and "liq" in ph:
            cat = "twophase"
        else:
            cat = "gas"
        t_c = first_float((st or {}).get("t_text")) if st else None
        if st and st.get("t_c") is not None:
            t_c = st["t_c"]
        if sid == "8" and t3.get("t_out_c") is not None:
            t_c = t3["t_out_c"]
        if sid == "17C":
            t_c = 45.0
        p_bar = first_float((st or {}).get("p_text")) if st else None
        leg_t = r.get("leg_t")
        # ---- density / actual flow
        rho = None
        rho_note = ""
        if pr and pr.get("rho") is not None:
            rho, rho_note = pr["rho"], "given (Table 3-5)"
        elif pr and pr.get("z") and p_bar and t_c is not None and st and st.get("mw"):
            rho = p_bar * 1e5 * st["mw"] / (pr["z"] * R_GAS * (t_c + 273.15))
            rho_note = "calculated ρ = PM/(ZRT) (Table 3-5 Z)"
        if sid == "17C" and rho is None:
            rho = P["17"]["rho"]
        kgh = (st or {}).get("kg_h")
        if sid == "17C":
            kgh = S["17"]["kg_h"]
        q_act = (kgh / rho) if (kgh and rho) else None
        # ---- stainless rule (brief: lines colder than -29 °C)
        tmin = min([x for x in (leg_t or [t_c]) if x is not None], default=None)
        need_ss = tmin is not None and tmin < -29
        mat_rule = ("Stainless steel (T < −29 °C)" if need_ss else "Carbon steel") if tmin is not None else "n/a"
        # ---- information rows
        rows = []
        add = lambda k, v: rows.append([k, v])
        add("Description", "Common discharge of P-102 A/B (suction line = stream 17)" if sid == "17C" else ((st or {}).get("description") or r["note"]))
        if st:
            add("From → To", "P-102 A/B discharge → tee on the main rack" if sid == "17C" else st.get("route"))
            add("Phase", st.get("phase"))
            add("Flow", f"{fmt(st['kmol_h'], 1)} kmol/h  |  {fmt(kgh, 0)} kg/h  |  {fmt(kgh * 24 / 1000 if kgh else None, 1)} t/day")
            add("Molar mass", fmt(st.get("mw"), 2, "kg/kmol"))
            ptxt = str(st.get('p_text')).replace('▲ calc', '(grid requirement)')
            add("Pressure", f"{ptxt} bar(a)")
            ttxt = str(st.get('t_text'))
            if 'calc' in ttxt and t_c is not None:
                ttxt = f"{t_c:.2f} (Task 3 result)"
            add("Temperature", f"{ttxt} °C")
        elif sid == "17C":
            add("From → To", "P-102 A/B discharge → tee on the main rack")
            add("Flow", f"{fmt(kgh, 0)} kg/h (= stream 17) | design 1.1× = {fmt(kgh * 1.1 if kgh else None, 0)} kg/h")
        else:
            add("Status", "Line shown on the brief's PFD but NOT numbered and NOT given process data")
        if pr:
            if pr.get("z") is not None:
                add("Z (compressibility)", fmt(pr["z"], 3))
            if rho is not None:
                add("Density", f"{fmt(rho, 2, 'kg/m³')}  ({rho_note})")
            if pr.get("mu_cp") is not None:
                add("Viscosity", fmt(pr["mu_cp"], 4, "mPa·s"))
            add("Roughness ε", f"{pr.get('eps_text')} mm")
        if q_act:
            add("Actual volumetric flow", fmt(q_act, 1, "m³/h"))
        if size and size.get("id_mm"):
            sch = size.get('sch')
            sch = f"{sch:g}" if isinstance(sch, float) else sch
            add(f"Selected pipe ({src})", f"NPS {size['nps']:g}  Sch {sch}  |  ID {size['id_mm']:.2f} mm"
                + (f"  |  {size['material']}" if size.get("material") else ""))
            add("Velocity / Reynolds", f"{fmt(size.get('v_ms'), 2, 'm/s')}  |  Re = {sci(size.get('re'))}")
            if size.get("l_design_m") is not None:
                add("Design length (incl. +10 %)", fmt(size["l_design_m"], 1, "m"))
            if size.get("dp_major_bar") is not None or size.get("dp_minor_bar") is not None:
                add("Pressure drop (major / minor / total)",
                    f"{fmt(size.get('dp_major_bar'), 4)} / {fmt(size.get('dp_minor_bar'), 4)} / {fmt(size.get('dp_total_bar'), 4)} bar")
        else:
            add("Pipe size", "not sized in Tasks 5-7 (not requested in the brief)")
        add("Material rule", mat_rule)
        add("3-D model route length", f"{length:.1f} m (centre-line incl. rack side-step; no +10 % allowance)")
        if r["note"] != rows[0][1]:
            add("Routing", r["note"])
        # ---- visual / animation parameters
        od = (size or {}).get("od_mm")
        vel = (size or {}).get("v_ms")
        if vel is None:
            vel = 10.0 if cat == "gas" else 1.5
        tip = [["Description", rows[0][1]]]
        if st:
            tip.append(["Flow", rows[3][1].split("|")[1].strip() + "  |  " + rows[3][1].split("|")[2].strip()])
            tip.append(["P / T", f"{ptxt} bar(a)  /  {ttxt} °C"])
        if size and size.get("id_mm"):
            tip.append(["Pipe", f"NPS {size['nps']:g} Sch {sch} – v = {fmt(size.get('v_ms'), 2)} m/s"])
        else:
            tip.append(["Pipe", "not sized"])
        streams.append(dict(
            id=sid, label=sid if not unnum else "", unnumbered=unnum, cat=cat, t_c=t_c, p_bar=p_bar, leg_t=leg_t,
            od_mm=od, v_ms=vel, sized=bool(size and size.get("id_mm")), legs=[[list(p) for p in lg] for lg in legs],
            length_m=round(length, 1), rows=rows, tip=tip, mat_ss=need_ss, task=src or "",
            title=f"Stream {sid}" if not unnum else f"Line {sid}",
            lane=r.get("lane", 0.0)))

    # ---------- devices (placed on the finished polylines) -----------------------------------------
    sid_idx = {s["id"]: s for s in streams}
    placed = []
    for dv in devices:
        sid = str(dv.get("stream") or "")
        typ = str(dv["type"]).strip()
        if sid:
            s = sid_idx.get(sid)
            if not s:
                continue
            li = int(float(dv.get("leg") or 0))
            if li >= len(s["legs"]):
                continue
            pos, direction = point_on([tuple(p) for p in s["legs"][li]], float(dv["d_m"]))
            owner = f"Stream {sid}"
        else:
            pos, direction, owner = [float(dv["x"]), float(dv["y"]), float(dv["z"])], [0, 0, 1], "Vessel"
        placed.append(dict(tag=dv["tag"], type=typ, stream=sid, owner=owner, pos=pos, dir=direction, note=dv.get("note", ""),
                           source=dv.get("source", ""), conf=dv.get("confidence", "")))
    for s in streams:
        mine = [d for d in placed if d["stream"] == s["id"]]
        if mine:
            s["rows"].append(["Flow devices", ", ".join(f"{d['tag']} ({d['type']})" for d in mine)])

    # ---------- equipment -----------------------------------------------------------------------------
    eq_out = []
    for e in L.EQUIPMENT:
        rows = [["Tag", e["id"]], ["Name", e["name"]], ["Type", e["kind"]], ["Plot-plan centre (x, y)", f"({e['x']}, {e['y']}) m"]]
        rows += [[k, v] for k, v in e["info"].items()]
        key = e["id"].replace("TK-204A", "TK-204").replace("TK-204B", "TK-204")
        touching = [s["id"] for s in streams if not s["unnumbered"] and (S.get(s["id"], {}).get("route") or "").find(key) >= 0]
        if touching:
            rows.append(["Connected streams", ", ".join(touching)])
        # results from tasks ------------------------------------------------------------------------
        if e["id"] == "X-101" and t3:
            rows += [["— Task 3 results —", ""], ["Pressure ratio P1/P2", fmt(t3.get("pressure_ratio_exp"), 3)],
                     ["Isentropic power", fmt(t3.get("isentropic_kw"), 1, "kW")], ["Actual fluid power", fmt(t3.get("actual_fluid_kw"), 1, "kW")],
                     ["Shaft power (η_mech 0.97)", fmt(t3.get("shaft_kw"), 1, "kW")], ["Outlet temperature", fmt(t3.get("t_out_c"), 2, "°C")],
                     ["Process team value", "≈ −57 °C"], ["Isothermal power (upper bound)", fmt(t3.get("isothermal_kw"), 1, "kW")]]
        if e["id"] == "C-101" and t4:
            rows += [["— Task 4 results —", ""], ["Isentropic power", fmt(t4.get("isentropic_kw"), 1, "kW")], ["Actual (shaft) power", fmt(t4.get("actual_kw"), 1, "kW")],
                     ["Discharge temperature", fmt(t4.get("t_discharge_c"), 1, "°C")], ["Motor electrical power", fmt(t4.get("motor_kw"), 1, "kW")],
                     ["Expander could supply", fmt(t4.get("coverage_pct"), 1, "% of compressor power")],
                     ["Annual saving if on one shaft", f"{fmt(t4.get('saving_kwh'), 0, 'kWh')}  =  {fmt(t4.get('saving_egp'), 0, 'EGP')}"]]
        if e["id"] == "P-102" and t7:
            rows += [["— Task 7 results —", ""], ["Design flow", fmt(t7.get("q_m3h"), 2, "m³/h")], ["Pump differential pressure", fmt(t7.get("dp_pump_bar"), 3, "bar")],
                     ["Head", fmt(t7.get("head_m"), 1, "m of liquid")], ["Hydraulic / shaft / motor power",
                     f"{fmt(t7.get('hydraulic_kw'), 2)} / {fmt(t7.get('shaft_kw'), 2)} / {fmt(t7.get('motor_kw'), 2)} kW"],
                     ["Governing branch", "Reflux (to T-103 tray 1)"], ["Extra ΔP on product LV", fmt(t7.get("cv_extra_product_bar"), 2, "bar")],
                     ["NPSH available / required", f"{fmt(t7.get('npsha_m'), 2)} / {fmt(t7.get('npshr_m'), 1)} m"],
                     ["Min. liquid level above pump (1 m margin)", fmt(t7.get("h_min_m"), 2, "m")], ["Selected pump type", "Single-stage centrifugal (A operating, B spare)"]]
        if e.get("vol_m3"):
            tk_stream = {"TK-201": "14", "TK-202": "19", "TK-203": "21", "TK-204A": "23", "TK-204B": "23"}[e["id"]]
            rho_t = {"14": 460.0, "19": 458.0, "21": 537.0, "23": 620.0}[tk_stream]
            kg = S[tk_stream]["kg_h"] / (2 if tk_stream == "23" else 1)
            days = e["vol_m3"] * 0.85 / (kg / rho_t) / 24
            rows += [["— Hold-up (calculated here) —", ""], ["85 % fill ÷ product rate", f"≈ {days:.1f} days  (stream {tk_stream}{', shared by A and B' if tk_stream == '23' else ''})"]]
        rows += [["— Geometry —", ""], ["Given in the brief", e["given"]], ["Assumed for drawing", e["assumed"]]]
        eq_out.append(dict(id=e["id"], name=e["name"], kind=e["kind"], x=e["x"], y=e["y"], color=e["color"], shape=e["shape"], rows=rows,
                           tip=[["Type", e["kind"]]] + [[k, v] for k, v in list(e["info"].items())[:3]]))

    return dict(equipment=eq_out, streams=streams, devices=placed, racks=L.RACKS, site=L.SITE, tour=L.TOUR_ORDER,
                warnings=results.get("warnings", []))
