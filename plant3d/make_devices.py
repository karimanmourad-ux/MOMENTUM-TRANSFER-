"""
make_devices.py – writes data/devices.csv  (Task 2: flow devices on every line)

The CSV is the ONLY place the device list lives, so you can open it in Excel, correct / complete it, save it and
upload it again in the app (sidebar) – the 3-D model re-draws itself.

Columns
  stream      stream id the device sits on (blank for devices attached to a vessel)
  leg         leg index of the stream (0 = first polyline; stream 12/14/16/23 have two legs)
  d_m         distance from the START of that leg in metres (negative = measured from the END)
  type        gate | check | control | globe | orifice | strainer | PI | TI | FI | FIC | LIC | psv
  tag, note
  source      where the device comes from
  confidence  given = shown on the brief's PFD | rule = required by routing rules 6/7 |
              photo-verify = read from the hand-marked PFD photo (please verify) | recommended = our recommendation
  x,y,z       only for devices attached to a vessel (stream blank)
"""
import csv
from pathlib import Path

rows = []


def add(stream, d, type_, tag="", note="", source="", conf="", leg=0, x="", y="", z=""):
    rows.append(dict(stream=stream, leg=leg, d_m=d, type=type_, tag=tag, note=note, source=source, confidence=conf, x=x, y=y, z=z))


def station(stream, d, tag, note, source, conf, leg=0, kind="control"):
    """Rule 7 of the brief: control valve with an upstream and a downstream isolation valve (+ manual globe bypass)."""
    add(stream, d - 1.6, "gate", f"{tag}-U", "Upstream isolation valve of the control-valve station", "Brief – routing rule 7", "rule", leg)
    add(stream, d, kind, tag, note + " (station also has a manual globe-valve bypass – not drawn)", source, conf, leg)
    add(stream, d + 1.6, "gate", f"{tag}-D", "Downstream isolation valve of the control-valve station", "Brief – routing rule 7", "rule", leg)


PHOTO = "Hand-marked PFD photo (Task 2 draft)"
PFD = "Brief – Figure 1 (PFD)"
R6 = "Brief – routing rule 6 (pump fittings)"

# ---------------------------------------------------------------- streams 1-12 : from the photo ----------------------------
add("1", 2.0, "gate", "XV-101", "Isolation valve at the battery limit", PHOTO, "photo-verify")
add("1", 5.0, "check", "NRV-101", "Check valve (non-return)", PHOTO, "photo-verify")
add("1", 7.6, "FI", "FI-101", "Flow indicator on the raw feed", PHOTO, "photo-verify")
add("1", 12.0, "PI", "PI-101", "Pressure indicator", PHOTO, "photo-verify")
add("2", 2.5, "gate", "XV-102", "Isolation valve on the water line", PHOTO, "photo-verify")
add("2", 6.5, "check", "NRV-102", "Check valve on the water line", PHOTO, "photo-verify")
add("3", 1.4, "gate", "XV-103", "Isolation valve at PK-101 outlet", PHOTO, "photo-verify")
add("3", 9.0, "PI", "PI-103", "Pressure indicator", PHOTO, "photo-verify")
add("4", 1.5, "gate", "XV-104", "Isolation valve", PHOTO, "photo-verify")
add("4", 4.5, "PI", "PI-104", "Pressure indicator", PHOTO, "photo-verify")
add("5", 2.0, "gate", "XV-105", "Isolation valve before V-101", PHOTO, "photo-verify")
add("6", 2.2, "gate", "XV-106", "Isolation valve at V-101 vapour outlet", PHOTO, "photo-verify")
add("6", 4.6, "FI", "FI-106", "Flow indicator", PHOTO, "photo-verify")
add("6", 9.0, "PI", "PI-106", "Pressure indicator", PHOTO, "photo-verify")
add("6", 13.2, "control", "ESDV-101", "Orange valve at the expander inlet in the photo – shut-down / trip or control valve: PLEASE CONFIRM", PHOTO, "photo-verify")
add("7", 4.4, "control", "LV-101", "Level control valve (V-101 level, LIC-101) – let-down into T-101", PFD, "given")
add("7", 2.8, "gate", "LV-101-U", "Upstream isolation valve", "Brief – routing rule 7", "rule")
add("7", 6.0, "gate", "LV-101-D", "Downstream isolation valve", "Brief – routing rule 7", "rule")
add("7", -4.0, "check", "NRV-107", "Check valve before T-101 (red in the photo)", PHOTO, "photo-verify")
add("", "", "LIC", "LIC-101", "Level controller on V-101 (sets stream 7 flow)", PFD, "given", x=80.4, y=31.4, z=1.5)
add("8", 1.2, "TI", "TI-108", "Temperature indicator at the expander outlet", PHOTO, "photo-verify")
add("8", -4.0, "gate", "XV-108", "Isolation valve at T-101 top feed", PHOTO, "photo-verify")
add("8", -9.0, "PI", "PI-108", "Pressure indicator", PHOTO, "photo-verify")
add("9", 4.0, "gate", "XV-109A", "Isolation valve (T-101 overhead)", PHOTO, "photo-verify")
add("9", 7.0, "control", "PCV-109", "Control valve on the overhead (photo) – PLEASE CONFIRM function", PHOTO, "photo-verify")
add("9", 10.0, "gate", "XV-109B", "Isolation valve", PHOTO, "photo-verify")
add("9", 14.0, "PI", "PI-109", "Pressure indicator", PHOTO, "photo-verify")
add("", "", "psv", "PSV-101", "Relief valve on T-101 top, discharging to flare (green in the photo)", PHOTO, "photo-verify", x=40.0, y=66.0, z=35.2)
add("", "", "psv", "PSV-102", "Relief valve on V-101, discharging to flare (green in the photo)", PHOTO, "photo-verify", x=78.0, y=33.0, z=6.6)
add("10", 3.0, "gate", "XV-110", "Isolation valve at E-101 shell outlet", PHOTO, "photo-verify")
add("10", 5.2, "check", "NRV-110", "Check valve", PHOTO, "photo-verify")
add("10", 12.0, "PI", "PI-110", "Pressure indicator", PHOTO, "photo-verify")
add("10", 14.5, "TI", "TI-110", "Temperature indicator", PHOTO, "photo-verify")
add("11", 2.0, "check", "NRV-111", "Check valve at C-101 discharge", PHOTO, "photo-verify")
add("11", 4.2, "psv", "PSV-103", "Relief valve on C-101 discharge, to flare (green in the photo)", PHOTO, "photo-verify")
add("11", 8.0, "PI", "PI-111", "Pressure indicator", PHOTO, "photo-verify")
add("11", 10.5, "TI", "TI-111", "Temperature indicator (discharge ≈ 74 °C)", PHOTO, "photo-verify")
add("11", -4.0, "gate", "XV-111", "Isolation valve before E-112", PHOTO, "photo-verify")
add("12", 3.0, "gate", "XV-112A", "Isolation valve at E-112 outlet", PHOTO, "photo-verify", leg=0)
add("12", -2.5, "gate", "XV-112B", "Isolation valve before PK-103", PHOTO, "photo-verify", leg=0)
add("12", 2.5, "check", "NRV-112", "Check valve at the battery limit", PHOTO, "photo-verify", leg=1)
add("12", 5.5, "PI", "PI-112", "Pressure indicator", PHOTO, "photo-verify", leg=1)
add("12", 8.5, "gate", "XV-112C", "Isolation valve at the battery limit", PHOTO, "photo-verify", leg=1)

# ---------------------------------------------------------------- streams 13-23 : control valves on the PFD + rules 6/7 -----
station("13", 11.0, "LV-102", "Level control valve (T-101 bottoms level)", PFD, "given")
station("15", 11.0, "LV-104", "Level control valve (T-102 bottoms level)", PFD, "given")
station("20", 11.0, "LV-106", "Level control valve (T-103 bottoms level)", PFD, "given")
station("14", 9.0, "LV-103", "Level control valve (V-102 level → ethane product rate)", PFD, "given", leg=1)
station("21", 22.0, "LV-107", "Level control valve (V-104 level → LPG product rate)", PFD, "given")
station("23", 22.0, "LV-108", "Level control valve (T-104 bottoms level)", PFD, "given")
# Task 7 – P-102 system
add("17", -2.5, "strainer", "STR-102", "Pump suction strainer", R6, "rule")
add("17", -5.5, "gate", "XV-102S", "Pump suction isolation valve", R6, "rule")
add("17C", 1.5, "check", "NRV-102D", "Pump discharge check valve", R6, "rule")
add("17C", 3.3, "gate", "XV-102D", "Pump discharge isolation valve", R6, "rule")
add("18", 3.0, "orifice", "FE-102", "Orifice flow meter – 0.1 bar permanent loss (Table 3-6 note)", "Brief – Task 7", "given")
station("18", 37.0, "FV-102", "Reflux flow control valve (FIC-102) – min. 0.7 bar", "Brief – Task 7", "given")
add("18", 37.0, "FIC", "FIC-102", "Flow controller (reflux)", "Brief – Task 7", "given")
station("19", 10.0, "LV-105", "Product level control valve (LIC on V-103) – absorbs the extra ΔP found in Task 7(b)", "Brief – Task 7", "given")
add("19", 10.0, "LIC", "LIC-102", "Level controller on V-103", "Brief – Task 7", "given")
add("19", 40.0, "psv", "TRV-102", "Thermal relief valve (liquid propane trapped between isolation valves) – recommendation", "Task 7 discussion", "recommended")
# P-101 and P-103 (rule 6) + their reflux control
for pid, sus, rf, prod, vid in (("101", "SU-101", "RF-102", ("14", 0), "V-102"), ("103", "SU-103", "RF-104", ("21", 0), "V-104")):
    add(sus, -2.5, "strainer", f"STR-{pid}", "Pump suction strainer", R6, "rule")
    add(sus, -5.5, "gate", f"XV-{pid}S", "Pump suction isolation valve", R6, "rule")
    add(rf, 1.5, "check", f"NRV-{pid}R", "Pump discharge check valve (reflux branch)", R6, "rule")
    add(rf, 3.3, "gate", f"XV-{pid}R", "Pump discharge isolation valve (reflux branch)", R6, "rule")
add("RF-102", 15.0, "orifice", "FE-101", "Orifice flow meter on the T-102 reflux", PFD, "given")
station("RF-102", 48.0, "FV-101", "T-102 reflux flow control valve (FIC-101)", PFD, "given")
add("RF-102", 48.0, "FIC", "FIC-101", "Flow controller (T-102 reflux)", PFD, "given")
add("RF-104", 15.0, "orifice", "FE-103", "Orifice flow meter on the T-104 reflux", PFD, "given")
station("RF-104", 45.0, "FV-103", "T-104 reflux flow control valve (FIC-103)", PFD, "given")
add("RF-104", 45.0, "FIC", "FIC-103", "Flow controller (T-104 reflux)", PFD, "given")
add("14", 3.0, "check", "NRV-101P", "Pump discharge check valve (ethane product branch)", R6, "rule", leg=0)
add("14", 5.5, "gate", "XV-101P", "Pump discharge isolation valve (ethane product branch)", R6, "rule", leg=0)
add("21", 1.5, "check", "NRV-103P", "Pump discharge check valve (LPG product branch)", R6, "rule")
add("21", 3.3, "gate", "XV-103P", "Pump discharge isolation valve (LPG product branch)", R6, "rule")

if __name__ == "__main__":
    out = Path(__file__).parent / "data" / "devices.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("wrote", out, len(rows), "devices")
