"""
plant_layout.py  –  GEOMETRY ONLY (no results here)
===================================================
Everything in this file comes from the project brief (Table 6-1 coordinates, Part 4 elevations, Figure 2/3,
routing rules 1-7).  Whenever a dimension is NOT given in the brief it is flagged `assumed=True`, so the
3-D model never pretends to be more exact than the data.

Coordinates: x = east (m), y = north (m), z = elevation above grade (m).
"""
import math

# ----------------------------------------------------------------------------------------------
# helper : nozzle on the SOUTH face of a vertical vessel (so pipes never cross the shell)
# ----------------------------------------------------------------------------------------------
def south(cx, cy, r, dx=0.0):
    return (cx + dx, cy - math.sqrt(max(r * r - dx * dx, 0.0)))


# ----------------------------------------------------------------------------------------------
# EQUIPMENT  (shape = how it is drawn;  'assumed' lists the dimensions that are NOT in the brief)
# ----------------------------------------------------------------------------------------------
COL = dict(
    column="#9fb4c7", vessel="#b7c4cf", hx="#c7a27c", skid="#8d99ae", rotating="#d35f5f",
    pump="#4f7cac", tank="#dfe6ec", air="#7aa5a1", build="#b8b8b8",
)

EQUIPMENT = [
    # ---- gas cooling & expansion ---------------------------------------------------------------
    dict(id="PK-101", name="Inlet separation & dehydration package", kind="Package", x=20, y=28, color=COL["skid"],
         shape=dict(type="box", sx=20, sy=24, sz=4.0, z0=0),
         given="Nozzles 1.5 m above grade; centre (20, 28) – Table 6-1, Part 4",
         assumed="Footprint 20 × 24 m and height 4 m (only the plot-plan box is given)",
         info={"Function": "Filter-separator + 2 molecular-sieve adsorbers (one adsorbing, one regenerating)",
               "Operating pressure": "39.9 in / 38.9 out bar(a)", "Pressure drop": "1.0 bar", "Temperature": "30 °C",
               "Water outlet spec": "< 1 ppm", "Nozzle elevation": "1.5 m"}),
    dict(id="E-101", name="Gas/gas exchanger", kind="Heat exchanger", x=45, y=33, color=COL["hx"],
         shape=dict(type="hcyl", r=0.8, len=10, axis="x", zc=1.5),
         given="Horizontal shell & tube; nozzle centre-line 1.5 m; centre (45, 33)",
         assumed="Shell diameter 1.6 m and length 10 m (scaled from the plot plan)",
         info={"Tube side (feed gas)": "38.8 → 38.3 bar(a),  30 → −20 °C", "Shell side (stream 9→10)": "21.9 → 21.4 bar(a),  −58 → +10 °C",
               "Pressure drop": "0.5 bar each side", "Nozzle elevation": "1.5 m"}),
    dict(id="E-102", name="Feed-gas chiller (kettle)", kind="Heat exchanger", x=62, y=33, color=COL["hx"],
         shape=dict(type="hcyl", r=0.9, len=10, axis="x", zc=1.5),
         given="Horizontal kettle; nozzle 1.5 m; centre (62, 33)", assumed="Shell diameter 1.8 m, length 10 m",
         info={"Gas side": "38.2 → 37.7 bar(a),  −20 → −35 °C", "Refrigerant": "Propane boiling at 1.2 bar(a), −38 °C",
               "Duty": "≈ 0.80 MW (Table 3-3, note 3)", "Pressure drop (gas)": "0.5 bar", "Nozzle elevation": "1.5 m"}),
    dict(id="PK-102", name="Propane refrigeration package", kind="Package", x=62, y=13, color=COL["skid"],
         shape=dict(type="box", sx=12, sy=10, sz=3.0, z0=0),
         given="Nozzles 1.0 m; centre (62, 13)", assumed="Footprint 12 × 10 m, height 3 m",
         info={"Supplies": "Liquid propane R-1: 5.0 bar(a), 0 °C", "Takes back": "Vapour R-2: 1.2 bar(a), −38 °C",
               "Circulation to E-102": "9,000 kg/h", "Also serves": "E-104 and E-106 (not studied)", "Nozzle elevation": "1.0 m"}),
    dict(id="V-101", name="Cold separator", kind="Vessel (vertical)", x=78, y=33, color=COL["vessel"],
         shape=dict(type="vcyl", r=1.0, h=6.3, z0=0.3),
         given="Inlet 3.0 m, vapour outlet 5.0 m, liquid outlet 0.8 m, NLL 1.5 m; centre (78, 33)",
         assumed="Diameter 2.0 m and shell height 6.3 m",
         info={"Operating": "37.5 bar(a),  −35 °C", "Pressure drop": "0.1 bar", "Inlet nozzle": "3.0 m", "Vapour outlet": "5.0 m",
               "Liquid outlet": "0.8 m", "Normal liquid level": "1.5 m", "Internals": "Mist-eliminator pad"}),
    dict(id="X-101", name="Turbo-expander", kind="Rotating machine", x=92, y=32, color=COL["rotating"],
         shape=dict(type="expander", sx=3.0, sy=2.0, zc=1.5),
         given="Radial turbine, nozzles 1.5 m; centre (92, 32)", assumed="Casing size 3 × 2 m",
         info={"Inlet → outlet": "37.4 → 22.3 bar(a);  −35 °C → ≈ −57 °C", "Speed": "≈ 20,000 rpm", "Isentropic efficiency": "0.82",
               "Nozzle elevation": "1.5 m"}),
    dict(id="T-101", name="Demethanizer", kind="Column", x=40, y=66, color=COL["column"],
         shape=dict(type="vcyl", r=1.0, h=34.0, z0=1.0, trays=True, skirt=True),
         given="D ≈ 2.0 m; top feed (S8) 28.0 m; liquid feed (S7) 18.0 m; overhead outlet 33.5 m; bottoms outlet 2.0 m; NLL 4.0 m",
         assumed="Height 35 m (outlet + 1.5 m) and 1 m skirt",
         info={"Operating": "22.0 top / 22.3 bottom bar(a)", "Column pressure drop": "0.3 bar", "Diameter": "≈ 2.0 m",
               "Feeds": "S8 top 28.0 m (expander outlet, acts as reflux), S7 at 18.0 m",
               "Overhead outlet": "33.5 m (S9, −58 °C)", "Bottoms": "S13, 26 °C, outlet 2.0 m", "Reboiler": "E-103 (lps)", "Condenser": "none"}),
    dict(id="E-103", name="Demethanizer reboiler", kind="Heat exchanger", x=33, y=66, color=COL["hx"],
         shape=dict(type="hcyl", r=0.5, len=4, axis="x", zc=3.0),
         given="Thermosiphon, lps 4.5 bar(a); centre (33, 66)", assumed="Size 1 × 4 m and elevation 3 m",
         info={"Service": "Boils bottoms at ≈ 26 °C", "Heating medium": "Low-pressure steam, 4.5 bar(a)", "Pressure drop": "neglected (Table 3-6)"}),
    # ---- recompression -----------------------------------------------------------------------------
    dict(id="C-101", name="Sales-gas compressor", kind="Rotating machine", x=118, y=28, color=COL["rotating"],
         shape=dict(type="compressor", sx=22, sy=14, sz=6.5, zc=2.0),
         given="Shelter 22 × 14 m; suction & discharge nozzles 2.0 m; centre (118, 28)", assumed="Shelter height 6.5 m",
         info={"Suction": "21.3 bar(a), 10 °C", "Discharge": "42.0 bar(a)", "Isentropic efficiency": "0.75", "k = cp/cv": "1.30",
               "Driver": "Electric motor (η = 0.95)", "Nozzle elevation": "2.0 m"}),
    dict(id="E-112", name="Compressor aftercooler (fin-fan)", kind="Heat exchanger (air)", x=145, y=30, color=COL["air"],
         shape=dict(type="aircooler", sx=12, sy=6, zc=5.0, fans=2),
         given="Nozzles 5.0 m above grade; centre (145, 30)", assumed="Bundle 12 × 6 m on a steel structure",
         info={"Service": "74 °C → 45 °C", "Pressure": "41.9 → 41.4 bar(a)", "Pressure drop": "0.5 bar", "Nozzle elevation": "5.0 m"}),
    dict(id="PK-103", name="Sales-gas metering skid", kind="Package", x=165, y=15, color=COL["skid"],
         shape=dict(type="box", sx=8, sy=6, sz=3.0, z0=0),
         given="Nozzles 1.0 m; centre (165, 15)", assumed="Footprint 8 × 6 m, height 3 m",
         info={"Function": "Ultrasonic fiscal metering + filters + pressure/flow control valve", "Pressure drop": "0.5 bar",
               "Requirement": "≥ 40.0 bar(a) at the battery limit", "Nozzle elevation": "1.0 m"}),
    # ---- fractionation ------------------------------------------------------------------------------
    dict(id="T-102", name="Deethanizer", kind="Column", x=68, y=66, color=COL["column"],
         shape=dict(type="vcyl", r=0.9, h=35.0, z0=1.0, trays=True, skirt=True),
         given="D ≈ 1.8 m; feed 16.0 m; reflux 31.5 m; overhead 34.5 m; bottoms outlet 2.0 m; NLL 4.0 m",
         assumed="Height 36 m (outlet + 1.5 m) and 1 m skirt",
         info={"Operating": "25.0 top / 25.3 bottom bar(a)", "Temperatures": "−1 °C top / 91 °C bottom", "Column pressure drop": "0.3 bar",
               "Feed (S13)": "16.0 m", "Reflux": "31.5 m", "Overhead outlet": "34.5 m", "Reboiler": "E-105 (lps)", "Condenser": "E-104 (propane)"}),
    dict(id="E-105", name="Deethanizer reboiler", kind="Heat exchanger", x=61, y=66, color=COL["hx"],
         shape=dict(type="hcyl", r=0.5, len=4, axis="x", zc=3.0), given="lps thermosiphon; centre (61, 66)",
         assumed="Size 1 × 4 m and elevation 3 m", info={"Heating medium": "lps", "Pressure drop": "neglected (Table 3-6)"}),
    dict(id="E-104", name="Deethanizer condenser", kind="Heat exchanger", x=78, y=76, color=COL["hx"],
         shape=dict(type="hcyl", r=0.6, len=5, axis="x", zc=14.0), given="Above V-102 on a structure; propane refrigerant",
         assumed="Size 1.2 × 5 m and elevation 14 m (same as E-107)",
         info={"Service": "Condenses overhead at ≈ −1 °C (propane refrigerant)", "Pressure drop (incl. vapour line)": "0.2 bar"}),
    dict(id="V-102", name="Deethanizer reflux drum", kind="Vessel (horizontal)", x=78, y=76, color=COL["vessel"],
         shape=dict(type="hcyl", r=1.0, len=6, axis="x", zc=8.0, frame=dict(h_top=13.4)),
         given="NLL 8.0 m; outlet nozzle 7.0 m; centre (78, 76)", assumed="Diameter 2.0 m and length 6 m",
         info={"Operating": "24.8 bar(a),  −1 °C", "NLL": "8.0 m", "Outlet nozzle": "7.0 m", "Pumps": "P-101 A/B"}),
    dict(id="P-101", name="Deethanizer reflux pumps A/B", kind="Pump", x=77, y=58, color=COL["pump"],
         shape=dict(type="pump", n=2, spacing=2.4),
         given="Centrifugal, one operating + one spare; suction centre-line 0.6 m; centre (77, 58)", assumed="Pump B drawn 2.4 m east of A",
         info={"Duty": "Reflux to T-102 + ethane product (stream 14)", "Pump / motor efficiency": "0.55 / 0.90", "Suction centre-line": "0.6 m"}),
    dict(id="E-106", name="Ethane product chiller", kind="Heat exchanger", x=86, y=60, color=COL["hx"],
         shape=dict(type="hcyl", r=0.5, len=5, axis="x", zc=1.2), given="Sub-cools ethane −1 → −30 °C; nozzle 1.2 m; centre (86, 60)",
         assumed="Size 1 × 5 m", info={"Service": "Ethane −1 → −30 °C (propane refrigerant)", "Pressure drop (liquid)": "0.7 bar", "Nozzle elevation": "1.2 m"}),
    dict(id="T-103", name="Depropanizer", kind="Column", x=100, y=66, color=COL["column"],
         shape=dict(type="vcyl", r=0.9, h=36.5, z0=1.0, trays=True, skirt=True),
         given="D ≈ 1.8 m; reflux (tray 1) 33.0 m; feed 18.0 m; overhead 36.0 m; NLL 4.0 m; bottoms 2.0 m (Figure 3)",
         assumed="Height 37.5 m (outlet + 1.5 m) and 1 m skirt",
         info={"Operating": "17.0 top / 17.3 bottom bar(a)", "Temperatures": "≈ 50 °C top / 112 °C bottom", "Column pressure drop": "0.3 bar",
               "Feed (S15)": "18.0 m", "Reflux (S18)": "tray 1 at 33.0 m", "Overhead outlet": "36.0 m", "Reboiler": "E-108 (lps)"}),
    dict(id="E-108", name="Depropanizer reboiler", kind="Heat exchanger", x=93, y=66, color=COL["hx"],
         shape=dict(type="hcyl", r=0.5, len=4, axis="x", zc=3.0), given="lps thermosiphon; centre (93, 66)",
         assumed="Size 1 × 4 m and elevation 3 m", info={"Bottoms temperature": "112 °C", "Pressure drop": "neglected (Table 3-6)"}),
    dict(id="E-107", name="Depropanizer condenser", kind="Heat exchanger", x=110, y=76, color=COL["hx"],
         shape=dict(type="hcyl", r=0.6, len=6, axis="x", zc=14.0), given="Cooling-water total condenser mounted at 14.0 m (Figure 3)",
         assumed="Size 1.2 × 6 m", info={"Service": "Condenses vapour at 17.0 bar(a) to liquid at 45 °C", "Elevation": "14.0 m", "Pressure drop (incl. vapour line)": "0.2 bar"}),
    dict(id="V-103", name="Depropanizer reflux drum", kind="Vessel (horizontal)", x=110, y=76, color=COL["vessel"],
         shape=dict(type="hcyl", r=1.0, len=6, axis="x", zc=9.0, frame=dict(h_top=13.4)),
         given="Horizontal, D = 2.0 m; outlet nozzle 8.0 m; NLL 9.0 m; centre (110, 76) (Figure 3)", assumed="Length 6 m",
         info={"Operating": "16.8 bar(a),  45 °C", "Diameter": "2.0 m", "Outlet nozzle": "8.0 m", "Normal liquid level": "9.0 m", "Pumps": "P-102 A/B"}),
    dict(id="P-102", name="Depropanizer reflux pumps A/B", kind="Pump", x=108, y=58, color=COL["pump"],
         shape=dict(type="pump", n=2, spacing=2.4),
         given="Centrifugal, one operating + one installed spare; suction centre-line 0.6 m; centre (108, 58)", assumed="Pump B drawn 2.4 m east of A",
         info={"Duty": "Reflux (S18) to T-103 tray 1 + propane product (S19) to TK-202", "Pump / motor efficiency": "0.55 / 0.90", "NPSH required": "3.0 m"}),
    dict(id="T-104", name="Debutanizer (LPG column)", kind="Column", x=132, y=66, color=COL["column"],
         shape=dict(type="vcyl", r=0.8, h=31.5, z0=1.0, trays=True, skirt=True),
         given="D ≈ 1.6 m; feed 14.0 m; reflux 27.0 m; overhead 30.0 m; bottoms 2.0 m; NLL 4.0 m",
         assumed="Height 32 m (outlet + 1.5 m) and 1 m skirt",
         info={"Operating": "5.7 top / 6.0 bottom bar(a)", "Column pressure drop": "0.3 bar", "Bottoms temperature": "102 °C",
               "Feed (S20)": "14.0 m", "Reflux": "27.0 m", "Overhead outlet": "30.0 m", "Reboiler": "E-110 (lps)"}),
    dict(id="E-110", name="Debutanizer reboiler", kind="Heat exchanger", x=125, y=66, color=COL["hx"],
         shape=dict(type="hcyl", r=0.5, len=4, axis="x", zc=3.0), given="lps thermosiphon; centre (125, 66)",
         assumed="Size 1 × 4 m and elevation 3 m", info={"Bottoms temperature": "102 °C", "Pressure drop": "neglected (Table 3-6)"}),
    dict(id="E-109", name="Debutanizer condenser", kind="Heat exchanger", x=142, y=76, color=COL["hx"],
         shape=dict(type="hcyl", r=0.6, len=5, axis="x", zc=14.0), given="Cooling-water total condenser (45 °C) above V-104",
         assumed="Size 1.2 × 5 m and elevation 14 m", info={"Service": "Total condensation to 45 °C", "Pressure drop (incl. vapour line)": "0.2 bar"}),
    dict(id="V-104", name="Debutanizer reflux drum", kind="Vessel (horizontal)", x=142, y=76, color=COL["vessel"],
         shape=dict(type="hcyl", r=1.0, len=6, axis="x", zc=8.0, frame=dict(h_top=13.4)),
         given="NLL 8.0 m; outlet nozzle 7.0 m; centre (142, 76)", assumed="Diameter 2.0 m and length 6 m",
         info={"Operating": "5.5 bar(a)", "NLL": "8.0 m", "Outlet nozzle": "7.0 m", "Pumps": "P-103 A/B"}),
    dict(id="P-103", name="Debutanizer reflux pumps A/B", kind="Pump", x=140, y=58, color=COL["pump"],
         shape=dict(type="pump", n=2, spacing=2.4), given="Centrifugal, A operating + B spare; centre (140, 58)", assumed="Pump B drawn 2.4 m east of A",
         info={"Duty": "Reflux to T-104 + LPG product (stream 21)", "Pump / motor efficiency": "0.55 / 0.90", "Suction centre-line": "0.6 m"}),
    dict(id="E-111", name="C5+ product cooler", kind="Heat exchanger", x=152, y=60, color=COL["hx"],
         shape=dict(type="hcyl", r=0.5, len=5, axis="x", zc=1.2), given="Cooling water 102 → 35 °C; nozzle 1.2 m; centre (152, 60)",
         assumed="Size 1 × 5 m", info={"Service": "C5+ 102 → 35 °C (cooling water)", "Pressure drop (liquid)": "0.7 bar", "Nozzle elevation": "1.2 m"}),
    # ---- storage ------------------------------------------------------------------------------------
    dict(id="TK-201", name="Ethane sphere", kind="Storage sphere", x=50, y=160, color=COL["tank"],
         shape=dict(type="sphere", r=5.0, zc=7.0, legs=True), given="D = 10 m (524 m³), equator 7.0 m, top inlet 12.0 m; insulated, −30 °C, 13.0 bar(a)",
         assumed="Leg arrangement", vol_m3=524.0,
         info={"Operating": "−30 °C, 13.0 bar(a)", "Volume": "524 m³ (D = 10 m)", "Top inlet": "12.0 m", "Type": "Insulated, semi-refrigerated"}),
    dict(id="TK-202", name="Propane sphere", kind="Storage sphere", x=85, y=160, color=COL["tank"],
         shape=dict(type="sphere", r=6.0, zc=8.5, legs=True), given="D = 12 m (905 m³), equator 8.5 m, top inlet 14.5 m; ≤ 45 °C, 16.0 bar(a)",
         assumed="Leg arrangement", vol_m3=905.0,
         info={"Operating": "≤ 45 °C, 16.0 bar(a)", "Volume": "905 m³ (D = 12 m)", "Top inlet": "14.5 m", "Type": "Pressurised sphere"}),
    dict(id="TK-203", name="LPG sphere", kind="Storage sphere", x=120, y=160, color=COL["tank"],
         shape=dict(type="sphere", r=6.0, zc=8.5, legs=True), given="D = 12 m (905 m³), equator 8.5 m, top inlet 14.5 m; ≤ 45 °C, 5.5 bar(a)",
         assumed="Leg arrangement", vol_m3=905.0,
         info={"Operating": "≤ 45 °C, 5.5 bar(a)", "Volume": "905 m³ (D = 12 m)", "Top inlet": "14.5 m", "Type": "Pressurised sphere"}),
    dict(id="TK-204A", name="C5+ tank A", kind="Storage tank", x=160, y=160, color=COL["tank"],
         shape=dict(type="vcyl", r=5.0, h=10.0, z0=0.0, dome=True), given="D = 10 m, H = 10 m (785 m³); fill nozzle 0.5 m; max level 9.0 m; 35 °C, 2.0 bar(a)",
         assumed="Dome roof drawn for appearance", vol_m3=785.0,
         info={"Operating": "35 °C, 2.0 bar(a)", "Volume": "785 m³", "Fill nozzle": "0.5 m", "Maximum liquid level": "9.0 m", "Type": "Low-pressure tank with vapour recovery"}),
    dict(id="TK-204B", name="C5+ tank B", kind="Storage tank", x=182, y=160, color=COL["tank"],
         shape=dict(type="vcyl", r=5.0, h=10.0, z0=0.0, dome=True), given="D = 10 m, H = 10 m (785 m³); fill nozzle 0.5 m; max level 9.0 m; 35 °C, 2.0 bar(a)",
         assumed="Dome roof drawn for appearance", vol_m3=785.0,
         info={"Operating": "35 °C, 2.0 bar(a)", "Volume": "785 m³", "Fill nozzle": "0.5 m", "Maximum liquid level": "9.0 m", "Type": "Low-pressure tank with vapour recovery"}),
]

# non-process site items (approximate positions read from Figure 2 – used only for context)
SITE = dict(
    process_area=dict(x0=0, x1=180, y0=0, y1=92),
    storage_area=dict(x0=20, x1=195, y0=112, y1=213),
    main_road=dict(x0=-30, x1=260, y0=98, y1=108),
    side_road=dict(x0=200, x1=208, y0=0, y1=230),
    dike=dict(x0=150, x1=194, y0=145, y1=176),
    control_room=dict(x=228, y=45, sx=22, sy=12, sz=4.0),
    truck_bays=[dict(x=229, y=y, sx=26, sy=9, sz=0.4) for y in (130, 150, 170, 190)],
)

# ----------------------------------------------------------------------------------------------
# PIPE RACKS  (centre-lines & tiers from Table 6-1 / Part 4)
# ----------------------------------------------------------------------------------------------
RACKS = dict(
    main=dict(axis="x", c=50.0, a0=5.0, a1=173.0, width=6.0, tiers=[6.0, 8.0]),
    branch=dict(axis="y", c=170.0, a0=50.0, a1=125.0, width=6.0, tiers=[6.0, 8.0], bridge=(96.0, 110.0)),
    storage=dict(axis="x", c=125.0, a0=35.0, a1=173.0, width=6.0, tiers=[6.0]),
)

# ----------------------------------------------------------------------------------------------
# STREAM ROUTES   (legs = polylines;  every route follows routing rules 1-5 of the brief)
# lane = side-step (m) on the rack so parallel pipes do not overlap in 3-D
# ----------------------------------------------------------------------------------------------
_t101_s7 = south(40, 66, 1.0, -0.6)
_t101_s13 = south(40, 66, 1.0, 0.6)
_t102_in = south(68, 66, 0.9, -0.6)
_t102_out = south(68, 66, 0.9, 0.0)
_t102_rf = south(68, 66, 0.9, 0.6)
_t103_in = south(100, 66, 0.9, -0.6)
_t103_out = south(100, 66, 0.9, 0.0)
_t103_rf = south(100, 66, 0.9, 0.6)
_t104_in = south(132, 66, 0.8, -0.6)
_t104_out = south(132, 66, 0.8, 0.0)
_t104_rf = south(132, 66, 0.8, 0.6)

ROUTES = {
    "1":  dict(legs=[[(0, 50, 8), (8.5, 50, 8), (8.5, 28, 8), (8.5, 28, 1.5), (10, 28, 1.5)]], lane=0.0,
               note="Battery limit (0, 50, +8.0 m) → upper rack tier → PK-101 inlet"),
    "2":  dict(legs=[[(20, 16, 1.0), (20, 6, 1.0)]], lane=0.0, note="Short stub to the regeneration system (outside the study)"),
    "3":  dict(legs=[[(30, 28, 1.5), (33, 28, 1.5), (33, 33, 1.5), (40, 33, 1.5)]], lane=0.0, note="Adjacent equipment – short run at nozzle level"),
    "4":  dict(legs=[[(50, 33, 1.5), (57, 33, 1.5)]], lane=0.0, note="Adjacent equipment – short run at nozzle level"),
    "5":  dict(legs=[[(67, 33, 1.5), (72, 33, 1.5), (72, 33, 3.0), (77, 33, 3.0)]], lane=0.0, note="Adjacent equipment – short run (V-101 inlet at 3.0 m)"),
    "6":  dict(legs=[[(79, 33, 5.0), (85, 33, 5.0), (85, 32, 5.0), (85, 32, 1.5), (90.5, 32, 1.5)]], lane=0.0,
               note="V-101 vapour outlet (5.0 m) → X-101 inlet (1.5 m)"),
    "7":  dict(legs=[[(78.7, 33.7, 0.8), (80.5, 33.7, 0.8), (80.5, 33.7, 6.0), (80.5, 50, 6.0), (39.4, 50, 6.0),
                       (39.4, _t101_s7[1], 6.0), (39.4, _t101_s7[1], 18.0)]], lane=-2.25,
               note="Lower rack tier (+6.0 m); enters T-101 at 18.0 m"),
    "8":  dict(legs=[[(93.5, 32, 1.5), (96, 32, 1.5), (96, 32, 8.0), (96, 50, 8.0), (42.2, 50, 8.0), (42.2, 66, 8.0),
                       (42.2, 66, 28.0), (41.0, 66, 28.0)]], lane=-1.5, note="Upper rack tier (+8.0 m); enters T-101 top at 28.0 m"),
    "9":  dict(legs=[[(39.0, 66, 33.5), (37.8, 66, 33.5), (37.8, 66, 8.0), (37.8, 50, 8.0), (44.2, 50, 8.0), (44.2, 33, 8.0),
                       (44.2, 33, 1.5)]], lane=-0.5, note="Task 6 line 9 – drawn 2 m off the column centre-line so it does not cross the shell"),
    "10": dict(legs=[[(45.8, 33, 1.5), (45.8, 33, 8.0), (45.8, 50, 8.0), (115, 50, 8.0), (115, 28, 8.0), (115, 28, 2.0)]], lane=0.5,
               note="Task 6 line 10 – upper rack tier"),
    "11": dict(legs=[[(121, 28, 2.0), (121, 28, 8.0), (121, 50, 8.0), (142, 50, 8.0), (142, 30, 8.0), (142, 30, 5.0)]], lane=1.5,
               note="Task 6 line 11 – upper rack tier"),
    "12": dict(legs=[[(148, 30, 5.0), (148, 30, 8.0), (148, 50, 8.0), (159, 50, 8.0), (159, 15, 8.0), (159, 15, 1.0), (161, 15, 1.0)],
                      [(169, 15, 1.0), (180, 15, 1.0)]], lane=2.5, note="Task 6 line 12 – via PK-103 (skid) to the east battery limit (180, 15)"),
    "13": dict(legs=[[(_t101_s13[0], _t101_s13[1], 2.0), (_t101_s13[0], _t101_s13[1], 6.0), (_t101_s13[0], 50, 6.0), (67.4, 50, 6.0),
                       (67.4, _t102_in[1], 6.0), (67.4, _t102_in[1], 16.0)]], lane=-1.35, note="Lower rack tier; T-101 bottoms (2.0 m) → T-102 feed (16.0 m)"),
    "14": dict(legs=[[(77.6, 58, 1.4), (77.6, 58, 2.6), (83.5, 58, 2.6), (83.5, 60, 2.6), (83.5, 60, 1.2)],
                      [(88.5, 60, 1.2), (88.5, 60, 6.0), (88.5, 50, 6.0), (170, 50, 6.0), (170, 125, 6.0), (50, 125, 6.0),
                       (50, 153.5, 6.0), (50, 153.5, 13.5), (50, 160, 13.5), (50, 160, 12.0)]], lane=-3.15,
               leg_t=[-1.0, -30.0], note="P-101 → E-106 (−1 → −30 °C, stainless) → racks → TK-201 top inlet (12.0 m)"),
    "15": dict(legs=[[(_t102_out[0], _t102_out[1], 2.0), (_t102_out[0], _t102_out[1], 6.0), (68, 50, 6.0), (99.4, 50, 6.0),
                       (99.4, _t103_in[1], 6.0), (99.4, _t103_in[1], 18.0)]], lane=-0.45, note="Lower rack tier; T-102 bottoms → T-103 feed (18.0 m)"),
    "16": dict(legs=[[(100.9, 66, 36.0), (104, 66, 36.0), (104, 76, 36.0), (104, 76, 14.9), (107.5, 76, 14.9)],
                      [(110, 76, 13.4), (110, 76, 10.0)]], lane=0.0, note="Overhead vapour → E-107 (14.0 m) → V-103 (Figure 3)"),
    "17": dict(legs=[[(110, 76, 8.0), (110, 76, 0.6), (108, 76, 0.6), (108, 59.6, 0.6)]], lane=0.0, note="Task 7 suction line (V-103 → P-102 A)"),
    "17C": dict(legs=[[(108, 58, 1.4), (108, 58, 6.0), (108, 50, 6.0)]], lane=3.2, note="Task 7 common discharge (pump → tee on the main rack)"),
    "18": dict(legs=[[(108, 50, 6.0), (100.6, 50, 6.0), (100.6, _t103_rf[1], 6.0), (100.6, _t103_rf[1], 33.0)]], lane=3.2,
               note="Task 7 reflux line → T-103 tray 1 (33.0 m)"),
    "19": dict(legs=[[(108, 50, 6.0), (170, 50, 6.0), (170, 125, 6.0), (85, 125, 6.0), (85, 152.5, 6.0), (85, 152.5, 16.0),
                       (85, 160, 16.0), (85, 160, 14.5)]], lane=3.2, note="Task 7 product line via main rack → branch rack (pipe bridge) → storage rack → TK-202 top inlet"),
    "20": dict(legs=[[(_t103_out[0], _t103_out[1], 2.0), (_t103_out[0], _t103_out[1], 6.0), (100, 50, 6.0), (131.4, 50, 6.0),
                       (131.4, _t104_in[1], 6.0), (131.4, _t104_in[1], 14.0)]], lane=0.45, note="Lower rack tier; T-103 bottoms → T-104 feed (14.0 m)"),
    "21": dict(legs=[[(140.6, 58, 1.4), (140.6, 58, 6.0), (140.6, 50, 6.0), (170, 50, 6.0), (170, 125, 6.0), (120, 125, 6.0),
                       (120, 152.5, 6.0), (120, 152.5, 16.0), (120, 160, 16.0), (120, 160, 14.5)]], lane=4.1, note="P-103 → racks → TK-203 top inlet (14.5 m)"),
    "22": dict(legs=[[(_t104_out[0], _t104_out[1], 2.0), (_t104_out[0], _t104_out[1], 6.0), (132, 50, 6.0), (149.5, 50, 6.0),
                       (149.5, 60, 6.0), (149.5, 60, 1.2)]], lane=1.35, note="Lower rack tier; T-104 bottoms → E-111"),
    "23": dict(legs=[[(154.5, 60, 1.2), (154.5, 60, 6.0), (154.5, 50, 6.0), (170, 50, 6.0), (170, 125, 6.0), (160, 125, 6.0),
                       (160, 154.0, 6.0), (160, 154.0, 0.5), (160, 155.0, 0.5)],
                      [(160, 154.0, 0.5), (182, 154.0, 0.5), (182, 155.0, 0.5)]], lane=5.0,
               note="E-111 → racks → TK-204 A (bottom inlet 0.5 m) and TK-204 B (branch drawn at grade)"),
    "R-1": dict(legs=[[(60, 18, 1.0), (60, 32.1, 1.0)]], lane=0.0, note="PK-102 → E-102 shell (adjacent)"),
    "R-2": dict(legs=[[(64, 32.1, 1.5), (64, 18, 1.5)]], lane=0.0, note="E-102 shell → PK-102 (adjacent)"),
    # ---- lines that exist on the PFD but are NOT numbered in the brief ---------------------------
    "RF-102": dict(legs=[[(76.4, 58, 1.4), (76.4, 58, 6.0), (76.4, 50, 6.0), (68.6, 50, 6.0), (68.6, _t102_rf[1], 6.0),
                           (68.6, _t102_rf[1], 31.5)]], lane=-4.05, unnumbered=True, note="T-102 reflux (not numbered in the brief)"),
    "RF-104": dict(legs=[[(139.4, 58, 1.4), (139.4, 58, 6.0), (139.4, 50, 6.0), (132.6, 50, 6.0), (132.6, _t104_rf[1], 6.0),
                           (132.6, _t104_rf[1], 27.0)]], lane=2.25, unnumbered=True, note="T-104 reflux (not numbered in the brief)"),
    "SU-101": dict(legs=[[(78, 76, 7.0), (78, 76, 0.6), (77, 76, 0.6), (77, 59.6, 0.6)]], lane=0.0, unnumbered=True, note="V-102 → P-101 suction"),
    "SU-103": dict(legs=[[(142, 76, 7.0), (142, 76, 0.6), (140, 76, 0.6), (140, 59.6, 0.6)]], lane=0.0, unnumbered=True, note="V-104 → P-103 suction"),
    "OH-102": dict(legs=[[(68.9, 66, 34.5), (72, 66, 34.5), (72, 76, 34.5), (72, 76, 14.9), (75.5, 76, 14.9)], [(78, 76, 13.4), (78, 76, 9.0)]],
                   lane=0.0, unnumbered=True, note="T-102 overhead → E-104 → V-102 (not numbered in the brief)"),
    "OH-104": dict(legs=[[(132.8, 66, 30.0), (136, 66, 30.0), (136, 76, 30.0), (136, 76, 14.9), (139.5, 76, 14.9)], [(142, 76, 13.4), (142, 76, 9.0)]],
                   lane=0.0, unnumbered=True, note="T-104 overhead → E-109 → V-104 (not numbered in the brief)"),
}

# order used by the guided tour (follows the process)
TOUR_ORDER = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "17C", "18", "19",
              "20", "21", "22", "23", "R-1", "R-2"]


def apply_lanes(route):
    """Side-step points that lie on a rack centre-line (so parallel pipes sit side by side on the rack)."""
    off = route.get("lane", 0.0)
    if not off:
        return route["legs"]
    out = []
    for leg in route["legs"]:
        new = []
        for (x, y, z) in leg:
            on_tier = z in (6.0, 8.0)
            nx, ny = x, y
            if on_tier and abs(y - 50.0) < 1e-9 and 5 <= x <= 173:
                ny = y + off
            if on_tier and abs(x - 170.0) < 1e-9 and 50 <= y <= 125:
                nx = x + off
            if on_tier and abs(y - 125.0) < 1e-9 and 35 <= x <= 173:
                ny = 125.0 + off
            new.append((nx, ny, z))
        out.append(new)
    return out


def path_length(pts):
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
