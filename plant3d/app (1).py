# -*- coding: utf-8 -*-
"""
MomenTrans Gas – Natural Gas Processing Facility
3D Design Review App (Turbo-Expander NGL Recovery Plant)

Fully aligned with:
  * NGP_Engineering_Calculations.xlsx  (Table 6-1 layout data, Task 6 & Task 7 line lists)
  * Figure 1 PFD (process flow / equipment train)
  * Figure 2 Layout & Piping PDF (plot plan, rack tiers +6.0 m / +8.0 m, line list)

Run locally:   streamlit run app.py
Requirements:  streamlit, plotly, pandas, openpyxl
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="MomenTrans Gas – 3D design review", layout="wide")

# =============================================================================
# 1. MASTER DATA  (all values from the Excel workbook / layout PDF / report)
# =============================================================================

# --- Equipment: (name, x, y, base/nozzle elevation m, type, note) ------------
# Coordinates = Table 6-1 (sheet 07_Layout_Data). Elevations = report + PDF.
COLUMNS = {
    # name: (x, y, top_elevation, diameter, note)
    "T-101 Demethanizer":  (40, 66, 33.5, 2.4, "top +33.5 m (PFD)"),
    "T-102 Deethanizer":   (68, 66, 28.0, 2.2, "height approx. (not fixed in workbook)"),
    "T-103 Depropanizer":  (100, 66, 35.0, 2.4, "reflux to tray 1 at +33.0 m (Task 7)"),
    "T-104 Debutanizer":   (132, 66, 28.0, 2.2, "height approx. (not fixed in workbook)"),
}

H_DRUMS = {  # horizontal reflux drums – outlet nozzle at +8.0 m (Task 7 suction Z)
    "V-101 Cold Separator": (78, 33, 3.0),
    "V-102 Reflux Drum (E-104 above)":  (78, 76, 8.0),
    "V-103 Reflux Drum (E-107 above)":  (110, 76, 8.0),
    "V-104 Reflux Drum (E-109 above)":  (142, 76, 8.0),
}

EXCHANGERS = {  # name: (x, y, nozzle/base elevation)
    "E-101 Gas/Gas Exchanger":        (45, 33, 1.5),
    "E-102 Chiller":                  (62, 33, 1.5),
    "E-103 Overhead Condenser":       (33, 66, 30.0),
    "E-104 Overhead Condenser":       (78, 76, 11.0),
    "E-105 Overhead Condenser":       (61, 66, 24.0),
    "E-106 Deprop. Reboiler":         (86, 60, 1.2),
    "E-107 Overhead Condenser":       (110, 76, 11.0),
    "E-108 Overhead Condenser":       (93, 66, 31.0),
    "E-109 Overhead Condenser":       (142, 76, 11.0),
    "E-110 Overhead Condenser":       (125, 66, 24.0),
    "E-111 Debut. Reboiler":          (152, 60, 1.2),
}

PUMPS = {  # name: (x, y, suction elevation)  – A/B pairs
    "P-101 A/B": (77, 58, 0.6),
    "P-102 A/B": (108, 58, 0.6),
    "P-103 A/B": (140, 58, 0.6),
}

MISC = {  # name: (x, y, elevation, kind)
    "PK-101 Inlet Sep. & Dehydration": (20, 28, 1.5, "skid"),
    "X-101 Turbo-Expander":            (92, 32, 1.5, "expander"),
    "C-101 Sales-Gas Compressor":      (118, 28, 2.0, "shelter"),   # shelter 22 x 14 m
    "E-112 Aftercooler (air)":         (145, 30, 5.0, "aircooler"),
    "PK-103 Metering Skid":            (165, 15, 1.0, "skid"),
}

STORAGE = {  # name: (x, y, kind, top-inlet elevation)
    "TK-201 Ethane Sphere":   (50, 160, "sphere_s", 12.0),
    "TK-202 Propane Sphere":  (85, 160, "sphere_l", 14.5),
    "TK-203 LPG Sphere":      (120, 160, "sphere_l", 14.5),
    "TK-204 A Bullet":        (160, 160, "bullet", 0.5),
    "TK-204 B Bullet":        (182, 160, "bullet", 0.5),
}

BATTERY_LIMITS = {
    "NG Feed B.L. (40 bar / 40 °C)": (0, 50, 8.0),
    "Sales Gas to National Grid (≥ 40 bar)": (180, 15, 1.0),
}

# --- Pipe racks (report: two tiers, liquids +6.0 m / gas +8.0 m) -------------
MAIN_RACK    = dict(y=50,  x0=5,   x1=173)   # east–west through process area
BRANCH_RACK  = dict(x=170, y0=50,  y1=125)   # north to storage (pipe bridge over road)
STORAGE_RACK = dict(y=125, x0=35,  x1=173)   # east–west in Unit 200
TIER_LIQ, TIER_GAS = 6.0, 8.0

# --- Line list – Task 6: methane-rich gas (upper tier, +8.0 m) ---------------
# (from layout PDF; design length includes +10 % allowance)
TASK6_LINES = [
    dict(tag="Line 9",  frm="T-101 top (+33.5 m)", to="E-101",
         spec='8" SS Sch 40S', L=77.0,  dz="33.5 → 1.5", elbows=4,
         pts=[(40, 66, 33.5), (40, 66, 8.0), (40, 50, 8.0), (45, 50, 8.0),
              (45, 33, 8.0), (45, 33, 1.5)]),
    dict(tag="Line 10", frm="E-101", to="C-101",
         spec='10" CS Sch 40', L=136.95, dz="1.5 → 2.0", elbows=4,
         pts=[(45, 33, 1.5), (45, 33, 8.0), (45, 50, 8.0), (118, 50, 8.0),
              (118, 28, 8.0), (118, 28, 2.0)]),
    dict(tag="Line 11", frm="C-101", to="E-112",
         spec='10" CS Sch 80', L=85.8,  dz="2.0 → 5.0", elbows=4,
         pts=[(118, 28, 2.0), (118, 28, 8.0), (118, 50, 8.0), (145, 50, 8.0),
              (145, 30, 8.0), (145, 30, 5.0)]),
    dict(tag="Line 12", frm="E-112", to="PK-103 → B.L.",
         spec='10" CS Sch 40', L=110.0, dz="5.0 → 1.0", elbows=5,
         pts=[(145, 30, 5.0), (145, 30, 8.0), (165, 50, 8.0), (165, 15, 8.0),
              (165, 15, 1.0), (180, 15, 1.0)]),
]

# --- Line list – Task 7: depropanizer reflux & propane product (lower tier) --
TASK7_LINES = [
    dict(tag="L19 Suction", frm="V-103 outlet (+8.0 m)", to="P-102 suction (+0.6 m)",
         spec='3" CS Sch 40', L=30.14, dz="8.0 → 0.6", elbows=2,
         pts=[(110, 76, 8.0), (110, 76, 6.0), (110, 58, 6.0), (108, 58, 6.0),
              (108, 58, 0.6)]),
    dict(tag="L19 Discharge", frm="P-102 discharge (+0.6 m)", to="Tee on main rack (+6.0 m)",
         spec='3" CS Sch 40', L=14.74, dz="0.6 → 6.0", elbows=1,
         pts=[(108, 58, 0.6), (108, 58, 6.0), (108, 50, 6.0)]),
    dict(tag="L18 Reflux", frm="Tee (+6.0 m)", to="T-103 tray 1 (+33.0 m)",
         spec='2.5" CS Sch 40', L=56.1, dz="6.0 → 33.0", elbows=3,
         pts=[(108, 50, 6.0), (100, 50, 6.0), (100, 66, 6.0), (100, 66, 33.0)]),
    dict(tag="L17 Product", frm="Tee (+6.0 m)", to="TK-202 top inlet (+14.5 m)",
         spec='1.5" CS Sch 40', L=292.05, dz="6.0 → 14.5", elbows=5,
         pts=[(108, 50, 6.0), (170, 50, 6.0), (170, 125, 6.0), (85, 125, 6.0),
              (85, 160, 6.0), (85, 160, 14.5)]),
]

# =============================================================================
# 2. 3D GEOMETRY HELPERS
# =============================================================================

COL_COLOR   = "#4C72B0"   # columns
DRUM_COLOR  = "#55A868"   # drums
EXCH_COLOR  = "#C44E52"   # exchangers
PUMP_COLOR  = "#8172B2"   # pumps
MISC_COLOR  = "#937860"
STORE_COLOR = "#64B5CD"
RACK_COLOR  = "#8A8A8A"
GAS_COLOR   = "#2E86DE"   # methane-rich gas lines (upper tier)
LIQ_COLOR   = "#E67E22"   # reflux / propane lines (lower tier)


def _mesh(x, y, z, i, j, k, color, name, opacity=1.0, flat=False):
    return go.Mesh3d(x=x, y=y, z=z, i=i, j=j, k=k, color=color, opacity=opacity,
                     name=name, flatshading=True,
                     hovertemplate=name + "<extra></extra>")


def cylinder(name, x0, y0, z0, height, radius, color, n=24):
    """Vertical cylinder from elevation z0 up to z0+height, centred (x0, y0)."""
    th = np.linspace(0, 2 * np.pi, n)
    xs, ys = x0 + radius * np.cos(th), y0 + radius * np.sin(th)
    x, y, z, i, j, k = [], [], [], [], [], []
    zt, zb = z0 + height, z0
    for s in range(n - 1):
        x += [xs[s], xs[s + 1], xs[s + 1], xs[s]]
        y += [ys[s], ys[s + 1], ys[s + 1], ys[s]]
        z += [zb, zb, zt, zt]
        b = 4 * s
        i += [b, b + 1]; j += [b + 1, b + 2]; k += [b + 2, b + 3]
    return _mesh(x, y, z, i, j, k, color, name)


def h_cylinder(name, x0, y0, z0, length, radius, color, n=24, axis="x"):
    """Horizontal cylinder (drum / bullet tank), axis along x or y."""
    th = np.linspace(0, 2 * np.pi, n)
    x, y, z, i, j, k = [], [], [], [], [], []
    for s in range(n - 1):
        c1, c2 = th[s], th[s + 1]
        if axis == "x":
            p = [(x0 - length / 2, y0 + radius * np.cos(c1), z0 + radius * np.sin(c1)),
                 (x0 - length / 2, y0 + radius * np.cos(c2), z0 + radius * np.sin(c2)),
                 (x0 + length / 2, y0 + radius * np.cos(c2), z0 + radius * np.sin(c2)),
                 (x0 + length / 2, y0 + radius * np.cos(c1), z0 + radius * np.sin(c1))]
        else:
            p = [(x0 + radius * np.cos(c1), y0 - length / 2, z0 + radius * np.sin(c1)),
                 (x0 + radius * np.cos(c2), y0 - length / 2, z0 + radius * np.sin(c2)),
                 (x0 + radius * np.cos(c2), y0 + length / 2, z0 + radius * np.sin(c2)),
                 (x0 + radius * np.cos(c1), y0 + length / 2, z0 + radius * np.sin(c1))]
        for pt in p:
            x.append(pt[0]); y.append(pt[1]); z.append(pt[2])
        b = 4 * s
        i += [b, b + 1]; j += [b + 1, b + 2]; k += [b + 2, b + 3]
    return _mesh(x, y, z, i, j, k, color, name)


def box(name, xc, yc, z0, dx, dy, dz, color, opacity=0.85):
    """Axis-aligned box; (xc, yc) centre, z0 bottom, dims dx dy dz."""
    x8 = [xc - dx/2, xc + dx/2, xc + dx/2, xc - dx/2,
          xc - dx/2, xc + dx/2, xc + dx/2, xc - dx/2]
    y8 = [yc - dy/2, yc - dy/2, yc + dy/2, yc + dy/2,
          yc - dy/2, yc - dy/2, yc + dy/2, yc + dy/2]
    z8 = [z0, z0, z0, z0, z0 + dz, z0 + dz, z0 + dz, z0 + dz]
    faces = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 4, 5), (0, 5, 1),
             (3, 2, 6), (3, 6, 7), (0, 3, 7), (0, 7, 4), (1, 5, 6), (1, 6, 2)]
    i = [f[0] for f in faces]; j = [f[1] for f in faces]; k = [f[2] for f in faces]
    return _mesh(x8, y8, z8, i, j, k, color, name, opacity=opacity)


def sphere(name, xc, yc, zc, r, color, n=20, opacity=0.9):
    u = np.linspace(0, 2 * np.pi, n)
    v = np.linspace(0, np.pi, n // 2)
    xs = xc + r * np.outer(np.cos(u), np.sin(v)).flatten()
    ys = yc + r * np.outer(np.sin(u), np.sin(v)).flatten()
    zs = zc + r * np.outer(np.ones(n), np.cos(v)).flatten()
    nn = n * (n // 2)
    i, j, k = [], [], []
    for a in range(n // 2 - 1):
        for b in range(n - 1):
            p1 = a * n + b; p2 = p1 + 1; p3 = p1 + n; p4 = p3 + 1
            i += [p1, p2]; j += [p2, p4]; k += [p3, p3]
    i, j, k = i[: len(xs)], j[: len(xs)], k[: len(xs)]
    return _mesh(xs, ys, zs, i, j, k, color, name, opacity=opacity)


# =============================================================================
# 3. BUILD THE SCENE
# =============================================================================

def build_figure(show_unit100=True, show_unit200=True, show_racks=True,
                 show_task6=True, show_task7=True, show_labels=True):
    fig = go.Figure()

    # ---- ground grid (plot plan 0–190 x, 0–175 y) ---------------------------
    gx = list(range(0, 200, 10))
    for v in gx:
        fig.add_trace(go.Scatter3d(x=[v, v], y=[0, 175], z=[0, 0], mode="lines",
                     line=dict(color="#DDDDDD", width=1), hoverinfo="skip", showlegend=False))
    for w in range(0, 180, 10):
        fig.add_trace(go.Scatter3d(x=[0, 190], y=[w, w], z=[0, 0], mode="lines",
                     line=dict(color="#DDDDDD", width=1), hoverinfo="skip", showlegend=False))

    # Unit boundaries (Figure 2: Unit 100 process area / Unit 200 storage area)
    fig.add_trace(go.Scatter3d(x=[0, 190, 190, 0, 0], y=[90, 90, 0, 0, 90],
                 z=[0]*5, mode="lines", line=dict(color="#BBBBBB", width=3),
                 name="Unit 100 – Process area", hoverinfo="name"))
    fig.add_trace(go.Scatter3d(x=[30, 190, 190, 30, 30], y=[175, 175, 110, 110, 175],
                 z=[0]*5, mode="lines", line=dict(color="#BBBBBB", width=3),
                 name="Unit 200 – Storage area", hoverinfo="name"))
    # main road (branch rack crosses it on the pipe bridge)
    fig.add_trace(go.Scatter3d(x=[0, 190], y=[100, 100], z=[0, 0], mode="lines",
                 line=dict(color="#E0B34D", width=6), hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter3d(x=[95, 95], y=[100, 100], z=[0, 0], mode="markers",
                 marker=dict(size=0.1, opacity=0), hoverinfo="skip", showlegend=False))

    # ---- pipe racks ---------------------------------------------------------
    if show_racks:
        for tier, lbl in [(TIER_LIQ, "lower tier +6.0 m (liquids)"),
                          (TIER_GAS, "upper tier +8.0 m (gas)")]:
            r = MAIN_RACK
            fig.add_trace(go.Scatter3d(x=[r["x0"], r["x1"]], y=[r["y"]]*2, z=[tier]*2,
                         mode="lines", line=dict(color=RACK_COLOR, width=5),
                         name=f"Main rack – {lbl}", hoverinfo="name"))
            r = STORAGE_RACK
            fig.add_trace(go.Scatter3d(x=[r["x0"], r["x1"]], y=[r["y"]]*2, z=[tier]*2,
                         mode="lines", line=dict(color=RACK_COLOR, width=5),
                         showlegend=(tier == TIER_GAS),
                         name=f"Storage rack – {lbl}", hoverinfo="name"))
        r = BRANCH_RACK
        fig.add_trace(go.Scatter3d(x=[r["x"]]*2, y=[r["y0"], r["y1"]], z=[TIER_GAS]*2,
                     mode="lines", line=dict(color=RACK_COLOR, width=5),
                     name="Branch rack +8.0 m (pipe bridge)", hoverinfo="name"))
        fig.add_trace(go.Scatter3d(x=[r["x"]]*2, y=[r["y0"], r["y1"]], z=[TIER_LIQ]*2,
                     mode="lines", line=dict(color=RACK_COLOR, width=5),
                     showlegend=False, hoverinfo="skip"))

    # ---- Unit 100 equipment -------------------------------------------------
    if show_unit100:
        for name, (x, y, top, d, note) in COLUMNS.items():
            fig.add_trace(cylinder(name, x, y, 0, top, d / 2, COL_COLOR))
            for plat in np.arange(4, top, 4):      # platforms / trays hint
                fig.add_trace(go.Scatter3d(x=[x - d/2 - .4, x + d/2 + .4], y=[y, y],
                             z=[plat, plat], mode="lines",
                             line=dict(color="#333", width=2), hoverinfo="skip", showlegend=False))
        for name, (x, y, z) in H_DRUMS.items():
            fig.add_trace(h_cylinder(name, x, y, z, 8, 1.5, DRUM_COLOR))
            for lx in (x - 3, x + 3):              # support legs
                fig.add_trace(go.Scatter3d(x=[lx, lx], y=[y, y], z=[0, z],
                             mode="lines", line=dict(color="#666", width=3),
                             hoverinfo="skip", showlegend=False))
        for name, (x, y, z) in EXCHANGERS.items():
            fig.add_trace(box(name, x, y, z, 4, 2, 1.6, EXCH_COLOR))
        for name, (x, y, z) in PUMPS.items():      # A/B pair
            for dx in (-1.5, 1.5):
                fig.add_trace(cylinder(f"{name} ({'A' if dx<0 else 'B'})", x + dx, y, z, 1.0, 0.7, PUMP_COLOR))
        for name, (x, y, z, kind) in MISC.items():
            if kind == "skid":
                fig.add_trace(box(name, x, y, z, 5, 3, 1.2, MISC_COLOR))
            elif kind == "expander":
                fig.add_trace(cylinder(name, x, y, z, 2.0, 0.9, MISC_COLOR))
            elif kind == "shelter":
                fig.add_trace(box(name, x, y, z, 22, 14, 6, "#B8C4CE", opacity=0.35))
                fig.add_trace(cylinder("C-101 compressor case", x, y, z, 3.0, 1.2, MISC_COLOR))
            elif kind == "aircooler":
                for lx in (x - 3, x + 3):
                    fig.add_trace(go.Scatter3d(x=[lx, lx], y=[y - 2, y - 2], z=[0, z],
                                 mode="lines", line=dict(color="#666", width=3), hoverinfo="skip", showlegend=False))
                fig.add_trace(box(name, x, y, z, 9, 5, 1.0, MISC_COLOR))

    # ---- Unit 200 storage ---------------------------------------------------
    if show_unit200:
        for name, (x, y, kind, zin) in STORAGE.items():
            if kind == "sphere_s":
                fig.add_trace(sphere(name, x, y, 7.0, 6.0, STORE_COLOR))
                for a in np.linspace(0, 2*np.pi, 6, endpoint=False):
                    fig.add_trace(go.Scatter3d(x=[x, x + 4*np.cos(a)], y=[y, y + 4*np.sin(a)],
                                 z=[0, 0], mode="lines", line=dict(color="#666", width=3),
                                 hoverinfo="skip", showlegend=False))
            elif kind == "sphere_l":
                fig.add_trace(sphere(name, x, y, 8.5, 7.5, STORE_COLOR))
                for a in np.linspace(0, 2*np.pi, 6, endpoint=False):
                    fig.add_trace(go.Scatter3d(x=[x, x + 5*np.cos(a)], y=[y, y + 5*np.sin(a)],
                                 z=[0, 0], mode="lines", line=dict(color="#666", width=3),
                                 hoverinfo="skip", showlegend=False))
            else:  # bullet tank, fill nozzle 0.5 m, max liquid level 9.0 m
                fig.add_trace(h_cylinder(name, x, y, 2.5, 25, 2.0, STORE_COLOR, axis="y"))

    # ---- battery limits -----------------------------------------------------
    for name, (x, y, z) in BATTERY_LIMITS.items():
        fig.add_trace(go.Scatter3d(x=[x], y=[y], z=[z], mode="markers+text",
                     marker=dict(size=6, color="#222", symbol="square"),
                     text=[name.split(" (")[0]], textposition="top center",
                     name=name, hoverinfo="name"))

    # ---- pipelines ----------------------------------------------------------
    def add_pipe(lines, color, dash=None, leg_name=None):
        first = True
        for ln in lines:
            xs, ys, zs = zip(*ln["pts"])
            fig.add_trace(go.Scatter3d(
                x=xs, y=ys, z=zs, mode="lines",
                line=dict(color=color, width=7, dash=dash or "solid"),
                name=(leg_name if (leg_name and first) else None),
                hovertemplate=(f"<b>{ln['tag']}</b><br>{ln['frm']} → {ln['to']}<br>"
                               f"{ln['spec']}<br>L = {ln['L']:.2f} m (incl. +10 % allowance)"
                               f"<br>ΔZ {ln['dz']} m | {ln['elbows']} elbows<extra></extra>"),
            ))
            # elbow markers
            for px, py, pz in ln["pts"][1:-1]:
                fig.add_trace(go.Scatter3d(x=[px], y=[py], z=[pz], mode="markers",
                             marker=dict(size=3, color=color, symbol="diamond"),
                             hoverinfo="skip", showlegend=False))
            first = False

    if show_task6:
        add_pipe(TASK6_LINES, GAS_COLOR, leg_name="Task 6 – methane-rich gas (upper tier +8.0 m)")
    if show_task7:
        add_pipe(TASK7_LINES, LIQ_COLOR, leg_name="Task 7 – reflux & propane product (lower tier +6.0 m)")

    # ---- equipment labels ---------------------------------------------------
    if show_labels:
        lx, ly, lz, lt = [], [], [], []
        for name, (x, y, top, d, _) in COLUMNS.items():
            lx.append(x); ly.append(y); lz.append(top + 2); lt.append(name.split()[0])
        for name, (x, y, z) in H_DRUMS.items():
            lx.append(x); ly.append(y); lz.append(z + 3); lt.append(name.split()[0])
        for name, (x, y, z) in EXCHANGERS.items():
            lx.append(x); ly.append(y); lz.append(z + 2.5); lt.append(name.split()[0])
        for name, (x, y, z) in PUMPS.items():
            lx.append(x); ly.append(y); lz.append(z + 2); lt.append(name)
        for name, (x, y, z, _) in MISC.items():
            lx.append(x); ly.append(y); lz.append(z + 2.5); lt.append(name.split()[0])
        for name, (x, y, _, _) in STORAGE.items():
            lx.append(x); ly.append(y); lz.append(19); lt.append(name.split()[0])
        fig.add_trace(go.Scatter3d(x=lx, y=ly, z=lz, mode="text", text=lt,
                     textfont=dict(size=10, color="#333"),
                     name="Equipment tags", hoverinfo="skip"))

    fig.update_layout(
        title="MomenTrans Gas – NGP Facility 3D Model (aligned with Excel workbook, PFD & layout PDF)",
        scene=dict(
            xaxis=dict(title="East x (m)", range=[-5, 195]),
            yaxis=dict(title="North y (m)", range=[-5, 180]),
            zaxis=dict(title="Elevation (m)", range=[0, 42]),
            aspectmode="manual", aspectratio=dict(x=2.0, y=1.9, z=0.55),
        ),
        legend=dict(orientation="h", y=-0.05, font=dict(size=10)),
        margin=dict(l=0, r=0, t=40, b=0),
        height=760,
    )
    return fig


# =============================================================================
# 4. STREAMLIT UI
# =============================================================================

st.title("🏭 MomenTrans Gas – 3D design review")
st.caption("Piping & Fluid-Mechanics Design of a Natural Gas Processing Facility "
           "(Turbo-Expander NGL Recovery Plant) – CHEG222 Fall 2026")

with st.sidebar:
    st.header("Layers")
    c1 = st.checkbox("Unit 100 – Process area", True)
    c2 = st.checkbox("Unit 200 – Storage area", True)
    c3 = st.checkbox("Pipe racks (+6.0 / +8.0 m)", True)
    c4 = st.checkbox("Task 6 – methane-rich gas lines", True)
    c5 = st.checkbox("Task 7 – reflux & propane lines", True)
    c6 = st.checkbox("Equipment tags", True)

    st.header("Workbook (optional)")
    wb_file = st.file_uploader("Upload NGP_Engineering_Calculations.xlsx "
                               "to show the stream table", type=["xlsx"])
    if wb_file:
        try:
            streams = pd.read_excel(wb_file, sheet_name="01_Stream_Data", header=None)
            st.session_state["streams"] = streams
            st.success("Workbook loaded ✔")
        except Exception as e:
            st.warning(f"Could not read workbook: {e}")

    st.markdown("---")
    st.markdown("**Data sources**\n"
                "- `07_Layout_Data` – Table 6-1 equipment coordinates\n"
                "- `15_6.2_Routing` / `20_7.1_Pipe_Routing` – line lists\n"
                "- Figure 1 PFD – process configuration\n"
                "- Figure 2 PDF – rack tiers & routing rules")

fig = build_figure(c1, c2, c3, c4, c5, c6)
st.plotly_chart(fig, use_container_width=True)

# ---- line-list tables (exact workbook values) --------------------------------
st.subheader("📋 Line list – as calculated in the workbook")

t6 = pd.DataFrame([{
    "Line": l["tag"], "From": l["frm"], "To": l["to"], "Spec": l["spec"],
    "Design length (m)": l["L"], "ΔZ (m)": l["dz"], "Elbows": l["elbows"],
} for l in TASK6_LINES])
t7 = pd.DataFrame([{
    "Line": l["tag"], "From": l["frm"], "To": l["to"], "Spec": l["spec"],
    "Design length (m)": l["L"], "ΔZ (m)": l["dz"], "Elbows": l["elbows"],
} for l in TASK7_LINES])

col_a, col_b = st.columns(2)
with col_a:
    st.markdown("**Task 6 – Methane-rich gas (upper rack tier, +8.0 m)**")
    st.dataframe(t6, use_container_width=True)
    st.caption("Design length = straight length + 10 % allowance (routing rule).")
with col_b:
    st.markdown("**Task 7 – Depropanizer reflux & propane product (lower tier, +6.0 m)**")
    st.dataframe(t7, use_container_width=True)
    st.caption("Product line follows racks: main (east) → branch (north, pipe bridge) "
               "→ storage (west) → spur to TK-202 top inlet (+14.5 m).")

st.subheader("📐 Equipment coordinates (Table 6-1)")
eq_rows = []
for name, (x, y, top, d, note) in COLUMNS.items():
    eq_rows.append(dict(Equipment=name, x=x, y=y, Elevation=f"top +{top} m", Note=note))
for name, (x, y, z) in H_DRUMS.items():
    eq_rows.append(dict(Equipment=name, x=x, y=y, Elevation=f"outlet +{z} m", Note=""))
for name, (x, y, z) in EXCHANGERS.items():
    eq_rows.append(dict(Equipment=name, x=x, y=y, Elevation=f"+{z} m", Note=""))
for name, (x, y, z) in PUMPS.items():
    eq_rows.append(dict(Equipment=name, x=x, y=y, Elevation=f"suction +{z} m", Note="A/B pair"))
for name, (x, y, z, k) in MISC.items():
    extra = "shelter 22 × 14 m" if k == "shelter" else ""
    eq_rows.append(dict(Equipment=name, x=x, y=y, Elevation=f"+{z} m", Note=extra))
for name, (x, y, _, zi) in STORAGE.items():
    eq_rows.append(dict(Equipment=name, x=x, y=y, Elevation=f" inlet +{zi} m", Note=""))
eq_rows.append(dict(Equipment="Main pipe rack", x="5→173", y=50, Elevation="+6.0 / +8.0 m", Note="two tiers"))
eq_rows.append(dict(Equipment="Branch rack", x=170, y="50→125", Elevation="+6.0 / +8.0 m", Note="pipe bridge over road"))
eq_rows.append(dict(Equipment="Storage rack", x="35→173", y=125, Elevation="+6.0 m", Note="Unit 200"))
st.dataframe(pd.DataFrame(eq_rows), use_container_width=True)

if "streams" in st.session_state:
    st.subheader("🧪 Stream table (from uploaded workbook – sheet 01_Stream_Data)")
    st.dataframe(st.session_state["streams"], use_container_width=True)

st.info("**Routing rules applied (MomenTrans practice):** pipes avoid ground level except short "
        "runs at pumps/nozzles • interconnecting lines run on the pipe racks • liquids on the "
        "lower tier (+6.0 m), gas & refrigerant on the upper tier (+8.0 m) • a line leaving a "
        "nozzle rises/drops vertically to the tier, runs along the rack, then drops to the "
        "receiving nozzle • +10 % allowance covers fittings & vertical bends.")
st.caption("Figure 1 – Preliminary PFD, Unit 100 NGP Facility (not to scale) • "
           "Figure 2 – Preliminary plot plan & piping line summary • 3D model generated from "
           "the same data for design review.")
