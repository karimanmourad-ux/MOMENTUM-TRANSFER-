# MomenTrans Gas – 3-D design review (Streamlit)

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```
Open the address Streamlit prints (usually http://localhost:8501). Internet is NOT needed (three.js is bundled in `static/`).

## Tabs
1. **📊 Data** – streams (Table 3-3/3-5 + task results), equipment data sheets, pipe sizing (Tasks 5-7), flow devices (editable), layout.
2. **🏭 3D plant** – real-scale model (elevations in metres). Hover = data, click = full data sheet, moving dots = flow,
   "Process tour" = flies along streams 1 → 23. Button under the model saves a **standalone HTML** of the model.
3. **📋 Final summary** – results of Tasks 1, 3, 4, 5, 6, 7 + automatic list of open items.

## Update workflow
* Changed something in Excel?  Upload the new `.xlsx` in the sidebar (or run `python extract_from_excel.py NGP_Engineering_Calculations.xlsx`
  to refresh `data/results.json`).  Nothing else needs editing.
* Devices (valves, check valves, instruments): edit them in the Data tab ➜ they appear in the 3-D model instantly;
  download `devices.csv` to keep your edits.  `data/devices.csv` is the default list.

## Files
| file | role |
|---|---|
| `app.py` | Streamlit interface |
| `extract_from_excel.py` | reads the workbook → one dictionary (values that are blank / Excel errors become "pending") |
| `plant_layout.py` | geometry from the brief: coordinates, elevations, racks, routes (every dimension not in the brief is flagged *assumed*) |
| `plant_model.py` | merges geometry + results + devices into the scene |
| `make_devices.py` | regenerates `data/devices.csv` |
| `viewer.py`, `static/` | three.js viewer (self-contained) |

## Honest limitations
* Route geometry follows the brief's routing rules; the 3-D lengths differ slightly from the Task 6/7 design lengths (stand-off from vessels, side-step on racks, no +10 %).
* Vessel/skid sizes that the brief does not give are assumed (listed in every data sheet).
* Streams 8, 12 and the unnumbered lines (T-102/T-104 reflux, suctions, overheads) have no pipe sizing in the tasks → shown as "not sized".
* Devices marked `photo-verify` were read from a partial photo of the hand-marked PFD – please check.
