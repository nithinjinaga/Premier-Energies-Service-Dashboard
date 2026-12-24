#!/usr/bin/env python3
"""
Premier Energies After-Sales — multi-month ingestion.

HOW TO USE:
1. Monthly Excel files live in ../Reports (this folder holds the scripts)
2. Run: python ingest.py
3. It will produce data.db in ../frontend
4. Then run build_dashboard.py to generate the HTML

TO ADD A NEW MONTH:
- Add a new line to SOURCES list below
- Format: ("filename.xlsx", "Sheet Name", "YYYY-MM", eval_col_index, serial_col_index, action_col_index)
- Feb/Mar use eval_idx=12, serial_idx=14, action_idx=20
- Apr/May onwards use eval_idx=13, serial_idx=15, action_idx=21 (due to extra column inserted)

INSTALL REQUIREMENT:
pip install openpyxl
"""
import gzip
import json
import os
import sqlite3
from datetime import datetime
from openpyxl import load_workbook

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPORTS_DIR = os.path.join(BASE_DIR, "..", "Reports")
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")

# ── ADD NEW MONTHS HERE ──────────────────────────────────────────────────────
SOURCES = [
    ("Dec 25 - Daily & Monthly Analyzed Report.xlsx",   "Monthly Report Dec-25",         "2025-12", 12, 14, 20),
    ("Jan 26 - Daily & Monthly Analyzed Report.xlsx",   "Monthly Report Jan-26",         "2026-01", 13, 15, 21),
    ("Feb 26 - Daily & Monthly Analyzed Report.xlsx",   "Monthly Report Feb-26",         "2026-02", 12, 14, 20),
    ("Mar 26 - Daily & Monthly Analyzed Report.xlsx",   "Monthly Report Mar-26",          "2026-03", 12, 14, 20),
    ("April 26 - Daily & Monthly AnalyzedReport.xlsx",  "Monthly Report April-26 ",       "2026-04", 13, 15, 21),
    ("May 26 - Daily & Monthly Analyzed Report.xlsx",   "Monthly Report May-26 Cleaned",  "2026-05", 13, 15, 21),
    ("June 26 - Daily & Monthly Analyzed Report.xlsx",  " Monthly Report June-26",        "2026-06", 13, 15, 21),
    ("July 26 - Daily & Monthly Analyzed Report.xlsx",  "Monthly Report July-26",         "2026-07", 13, 15, 21),
    ("Aug 26 - Daily & Monthly Analyzed Report.xlsx",   "Monthly Report Aug-26",          "2026-08", 13, 15, 21),
    ("Sep 26 - Daily & Monthly Analyzed Report.xlsx",   "Monthly Report Sep-26 ",         "2026-09", 13, 15, 21),
    ("Oct 26 - Daily & Monthly Analyzed Report.xlsx",   "Monthly Report Oct-26",          "2026-10", 13, 15, 21),
    ("Nov 26 - Daily & Monthly Analyzed Report.xlsx",   "Monthly Report Nov-26",          "2026-11", 13, 15, 21),
]

# ── MULTI-MONTH TRACKER FILES ───────────────────────────────────────────────
# Format: ("filename.xlsx", "Sheet Name", eval_col_index, min_month, max_month)
# Month is derived from the date in column 0; only rows in [min_month, max_month] are kept
TRACKER_SOURCES = [
    ("Premier Complaint Tracker - 31 Jan 26 4.xlsx", "Complaint Tracker Details", 12, "2024-12", "2025-11"),
]
# ─────────────────────────────────────────────────────────────────────────────

def col_map(eval_idx):
    shift = 1 if eval_idx == 13 else 0
    return {
        "received_date": 0,
        "complaint_by":  2,
        "customer_type": 3,
        "project":       4,
        "status":        5,
        "complaint_no":  8,
        "reported_problem": 9,
        "location":      10,
        "state":         11,
        "evaluation":    eval_idx,
        "wp":            13 + shift,
        "serial":        14 + shift,
        "make_year":     15 + shift,
        "make_month":    16 + shift,
        "module_type":   17 + shift,
        "plant":         18 + shift,
        "action":        20 + shift,
        "resolution":    21 + shift,
        "settle_date":   22 + shift,
        "settle_days":   23 + shift,
        "visit_date":    25 + shift,
    }

# ── DEFECT NORMALIZATION MAP ─────────────────────────────────────────────────
# Format: "raw value in lowercase" -> ("Category", "Subcategory")
HIER = {
    # Nov-26 additions
    "multi hotspot": ("Cell and Module Defects", "Hotspot"),
    "both glass broken by external": ("Physical and External Damage", "Glass Breakage"),
    "back side glass broken": ("Physical and External Damage", "Glass Breakage"),
    "module damage": ("Physical and External Damage", "Other Physical Damage"),
    "module burn & breakage": ("Physical and External Damage", "Module Breakage"),
    "breakage & burn": ("Physical and External Damage", "Module Breakage"),
    "generation lower than other companies module": ("Junction Box Defects", "JB Issue"),
    "loose mc4 connecter and dust obresved": ("Customer Issue", "Improper Maintenance"),
    "tab lead burn at the output busbar": ("Ribbon Soldering Issue", "Tab Lead Burn"),
    "ribbon burnt": ("Ribbon Soldering Issue", "Tab Lead Burn"),
    "jb reverse": ("Junction Box Defects", "JB Issue"),
    "jb issue & cold soldering": ("Junction Box Defects", "JB Issue"),
    "cold soldering & jb issue": ("Junction Box Defects", "JB Issue"),
    "p & n jb diode issue": ("Junction Box Defects", "JB Issue"),
    "jb burnt": ("Junction Box Defects", "JB Issue"),
    "all jb burn": ("Junction Box Defects", "JB Issue"),
    "all jb diode issue": ("Junction Box Defects", "JB Issue"),
    "p jb detached": ("Junction Box Defects", "JB Issue"),
    "all jb cold soldering": ("Junction Box Defects", "JB Cold Soldering"),
    "liquid silicon potting curing in jbs & jb wire also": ("Junction Box Defects", "JB Issue"),
    "potting compound issue": ("Junction Box Defects", "JB Issue"),
    "cell burn": ("Cell and Module Defects", "Burn Spot"),
    "cell damaged (c11)": ("Cell and Module Defects", "Cell Crack"),
    "backsheet melt": ("Cell and Module Defects", "Module Burn"),
    "busbar shifted into the frame": ("Cell and Module Defects", "String Busbar Open"),
    "white patches observed on cells": ("Aesthetic", "Discoloration"),
    "white patches on cells": ("Aesthetic", "Discoloration"),
    "stain on glass": ("Aesthetic", "Discoloration"),
    "color deviation": ("Aesthetic", "Discoloration"),
    "yellow cell found": ("Aesthetic", "Discoloration"),
    "anti-reflective coating damage, discoloration & glass scratches": ("Aesthetic", "Discoloration"),
    "degradation":                  ("Cell and Module Defects", "Degradation"),
    "internal spots on the affect module": ("Cell and Module Defects", "Burn Spot"),
    "pecvd marks / discolored":     ("Aesthetic", "Discoloration"),
    "lightning issue":              ("Customer Issue", "Lightning Case"),
    "metal pin issue":              ("Junction Box Defects", "JB Issue"),
    "module opened":                ("Inspection", "Module Found Open"),
    "point impact / external impact crack": ("Physical and External Damage", "Glass Breakage"),
    "point impact & edge stress crack":     ("Physical and External Damage", "Glass Breakage"),
    "edge-initiated linear / stress crack": ("Physical and External Damage", "Glass Breakage"),
    "front side glass broken":      ("Physical and External Damage", "Glass Breakage"),
    "front side broken":            ("Physical and External Damage", "Glass Breakage"),
    "front & back side glass broken": ("Physical and External Damage", "Glass Breakage"),
    "both glass broken by extranal": ("Physical and External Damage", "Glass Breakage"),
    "front glass broken by extranal": ("Physical and External Damage", "Glass Breakage"),
    # Junction Box Defects
    "cold soldering":               ("Junction Box Defects", "JB Cold Soldering"),
    "jb issue":                     ("Junction Box Defects", "JB Issue"),
    "jb issue - theft case":        ("Junction Box Defects", "JB Issue"),
    "jb deattached":                ("Junction Box Defects", "JB Issue"),
    "low generation":               ("Junction Box Defects", "JB Issue"),
    "jb burn & glass broken":       ("Junction Box Defects", "JB Issue"),
    "jb burn":                      ("Junction Box Defects", "JB Issue"),
    "jb remove":                    ("Junction Box Defects", "JB Issue"),
    "jb deattach":                  ("Junction Box Defects", "JB Issue"),
    "jb remove by extranal":        ("Junction Box Defects", "JB Issue"),
    "external connection fault":    ("Junction Box Defects", "JB Issue"),
    "jb & cable damege":            ("Junction Box Defects", "JB Issue"),
    # Ribbon Soldering Issue
    "tab lead burn":                ("Ribbon Soldering Issue", "Tab Lead Burn"),
    "improper ribbon soldering":    ("Ribbon Soldering Issue", "Improper Ribbon Soldering"),
    "improper ribbon/tab lead soldering": ("Ribbon Soldering Issue", "Improper Ribbon Soldering"),
    "backsheet burn":               ("Ribbon Soldering Issue", "Backsheet Burn"),
    "back sheet burn":              ("Ribbon Soldering Issue", "Backsheet Burn"),
    "string cold soldering":        ("Ribbon Soldering Issue", "String Cold Soldering"),
    "improper or poor soldering":   ("Ribbon Soldering Issue", "Improper Ribbon Soldering"),
    "sub string short circuit":     ("Ribbon Soldering Issue", "String Cold Soldering"),
    # Cell and Module Defects
    "hotspot":                      ("Cell and Module Defects", "Hotspot"),
    "multiple hotspot":             ("Cell and Module Defects", "Hotspot"),
    "cell crack":                   ("Cell and Module Defects", "Cell Crack"),
    "cell chip":                    ("Cell and Module Defects", "Cell Chip"),
    "cell contamination":           ("Cell and Module Defects", "Cell Contamination"),
    "module burn":                  ("Cell and Module Defects", "Module Burn"),
    "burn module":                  ("Cell and Module Defects", "Module Burn"),
    "burning":                      ("Cell and Module Defects", "Module Burn"),
    "burn modules & glass breakage at shorter side": ("Cell and Module Defects", "Module Burn"),
    "string busbar open":           ("Cell and Module Defects", "String Busbar Open"),
    "transparent backsheet melt down": ("Cell and Module Defects", "Transparent Backsheet Melt Down"),
    "air entrapment during the lamination process": ("Cell and Module Defects", "Air Entrapment during Lamination"),
    "forign particle - cell piece": ("Cell and Module Defects", "Foreign Particle - Cell Piece"),
    "foreign particle - cell piece":("Cell and Module Defects", "Foreign Particle - Cell Piece"),
    "burn spot":                    ("Cell and Module Defects", "Burn Spot"),
    "burn marks":                   ("Cell and Module Defects", "Burn Spot"),
    "burn marks visible":           ("Cell and Module Defects", "Burn Spot"),
    "cell damage":                  ("Cell and Module Defects", "Cell Crack"),
    "cell broken":                  ("Cell and Module Defects", "Cell Crack"),
    # Physical and External Damage
    "glass breakage":               ("Physical and External Damage", "Glass Breakage"),
    "glass broken":                 ("Physical and External Damage", "Glass Breakage"),
    "glass broken/burning":         ("Physical and External Damage", "Glass Breakage"),
    "broken":                       ("Physical and External Damage", "Glass Breakage"),
    "burn marks visible & glass brokage":       ("Physical and External Damage", "Glass Breakage"),
    "glass breakage and visible burn marks":    ("Physical and External Damage", "Glass Breakage"),
    "glass brakage & burn marks":               ("Physical and External Damage", "Glass Breakage"),
    "backsheet burn & glass broken":            ("Physical and External Damage", "Glass Breakage"),
    "back glass broken":                        ("Physical and External Damage", "Glass Breakage"),
    "front glass broken":                       ("Physical and External Damage", "Glass Breakage"),
    "front glass broken  & burning":            ("Physical and External Damage", "Glass Breakage"),
    "both side glass broken & burning":         ("Physical and External Damage", "Glass Breakage"),
    "both side glass broken":                   ("Physical and External Damage", "Glass Breakage"),
    "back glass broken & jb burning":           ("Physical and External Damage", "Glass Breakage"),
    "back glass broken with jb deattached":     ("Physical and External Damage", "Glass Breakage"),
    "back glass broken & burning":              ("Physical and External Damage", "Glass Breakage"),
    "glass breakage with burn spot":            ("Physical and External Damage", "Glass Breakage"),
    "module breakage":                          ("Physical and External Damage", "Module Breakage"),
    "module breakage & burn":                   ("Physical and External Damage", "Module Breakage"),
    "jb tampered & glass breakage":             ("Physical and External Damage", "Glass Breakage"),
    "backsheet scratches":          ("Physical and External Damage", "Backsheet Scratches"),
    "backsheet scratch":            ("Physical and External Damage", "Backsheet Scratches"),
    "mc4 connectors damaged":       ("Physical and External Damage", "MC4 Connectors Damaged"),
    "frame damage":                 ("Physical and External Damage", "Frame Damage"),
    "frame issue":                  ("Physical and External Damage", "Frame Damage"),
    "slight frame bow":             ("Physical and External Damage", "Frame Damage"),
    "frame bow":                    ("Physical and External Damage", "Frame Damage"),
    "damage & burning":             ("Physical and External Damage", "Other Physical Damage"),
    "module damaged":               ("Physical and External Damage", "Other Physical Damage"),
    "module broken":                ("Physical and External Damage", "Other Physical Damage"),
    "hit mark observed":            ("Physical and External Damage", "Other Physical Damage"),
    "externel force applied":       ("Physical and External Damage", "Other Physical Damage"),
    "external force applied":       ("Physical and External Damage", "Other Physical Damage"),
    "damage":                       ("Physical and External Damage", "Other Physical Damage"),
    "broken module":                ("Physical and External Damage", "Other Physical Damage"),
    "frame broken":                 ("Physical and External Damage", "Frame Damage"),
    # Transit Damage
    "transit breakage":             ("Transit Damage", "Transit Breakage"),
    "transit damage":               ("Transit Damage", "Transit Breakage"),
    # Natural Disaster
    "natural disaster":             ("Physical and External Damage", "Natural Disaster"),
    # Aesthetic
    "aesthetic":                    ("Aesthetic", "Aesthetic"),
    "cleaning issue":               ("Aesthetic", "Aesthetic"),
    "asthetic issue":               ("Aesthetic", "Aesthetic"),
    "oil marks on the module":      ("Aesthetic", "Aesthetic"),
    # No Issue
    "no issue":                     ("Inspection", "No Issue"),
    "no issue found":               ("Inspection", "No Issue Found"),
    "not found":                    ("Inspection", "Not Found"),
    "no hotspot":                   ("Inspection", "No Hotspot"),
    "issue found":                  ("Inspection","Issue Found"),
    "not related to premier complaints": ("Inspection", "No Issue"),
    "module not found":                 ("Inspection", "Module not Found"),
    "evidence collection":              ("Inspection", "Evidence Collection"),
    "other manufacturer":               ("Inspection", "Other manufacturer"),
    "module found open":                ("Inspection", "Module Found Open"),
    "found ok":                         ("Inspection", "No Issue"),
    "no problem found":                 ("Inspection", "No Issue Found"),
    "yet to evaluate":                  ("Inspection", "No Issue Found"),
    # Customer Issue
    "wrong connection":             ("Customer Issue", "Wrong Connection"),
    "lightning case":               ("Customer Issue", "Lightning Case"),
    "customer issue":               ("Customer Issue", "Customer Issue"),
    "out of warrenty":              ("Customer Issue", "Out Of Warranty"),
    "installtion issue":            ("Customer Issue", "Installation Issue"),
    "improper maintenance":         ("Customer Issue", "Improper Maintenance"),
    # Additional Junction Box Defects
    "n jb cold soldering":          ("Junction Box Defects", "JB Cold Soldering"),
    "pjb cold soldering":           ("Junction Box Defects", "JB Cold Soldering"),
    "p jb cold soldering":          ("Junction Box Defects", "JB Cold Soldering"),
    "p & n cold soldering":         ("Junction Box Defects", "JB Cold Soldering"),
    "p & m cold soldering":         ("Junction Box Defects", "JB Cold Soldering"),
    "n jb issue":                   ("Junction Box Defects", "JB Issue"),
    "p jb issue":                   ("Junction Box Defects", "JB Issue"),
    "all jb issue":                 ("Junction Box Defects", "JB Issue"),
    "p and n jb issue":             ("Junction Box Defects", "JB Issue"),
    "p & n jb issue":               ("Junction Box Defects", "JB Issue"),
    "p and m jb issue":             ("Junction Box Defects", "JB Issue"),
    "n and m jb issue":             ("Junction Box Defects", "JB Issue"),
    "jb pulled out":                ("Junction Box Defects", "JB Issue"),
    "jb cap missing":               ("Junction Box Defects", "JB Issue"),
    "mc4 connector issue":          ("Junction Box Defects", "MC4 Connectors Damaged"),
    "mc4 connector were burn":      ("Junction Box Defects", "MC4 Connectors Damaged"),
    "oxidation issue":              ("Junction Box Defects", "Oxidation Issue"),
    # Additional Cell and Module Defects
    "module burnt":                 ("Cell and Module Defects", "Module Burn"),
    "panel burn":                   ("Cell and Module Defects", "Module Burn"),
    "busbar burn":                  ("Cell and Module Defects", "String Busbar Open"),
    "cell breakage":                ("Cell and Module Defects", "Cell Crack"),
    "delamination":                 ("Cell and Module Defects", "Air Entrapment during Lamination"),
    "cell gap overlapped":          ("Cell and Module Defects", "Cell Gap Issue"),
    "spot on module":               ("Cell and Module Defects", "Burn Spot"),
    "reverse current from inverter burn the module": ("Cell and Module Defects", "Module Burn"),
    "a piece of paper (inside the glass)": ("Cell and Module Defects", "Foreign Particle - Cell Piece"),
    "during the rework soldering process some solder residue got stuck on the cell": ("Cell and Module Defects", "Burn Spot"),
    "el failure":                   ("Cell and Module Defects", "EL Failure"),
    "low voc":                      ("Junction Box Defects", "JB Issue"),
    "cell/transparent backsheet burn": ("Cell and Module Defects", "Transparent Backsheet Melt Down"),
    "tab lead burn & glass breakage": ("Ribbon Soldering Issue", "Tab Lead Burn"),
    "backsheet damage":             ("Physical and External Damage", "Backsheet Scratches"),
    "improper and loose clipping":  ("Physical and External Damage", "Frame Damage"),
    "closed by client":             ("Inspection", "No Issue"),
    "lightning strike / wrong connection": ("Customer Issue", "Wrong Connection"),
    # Additional Physical and External Damage
    "glass breakage at shorter frame": ("Physical and External Damage", "Glass Breakage"),
    "glass breakage & burn":        ("Physical and External Damage", "Glass Breakage"),
    "spontaneous breakage":         ("Physical and External Damage", "Glass Breakage"),
    "spontaneous glass breakage.":  ("Physical and External Damage", "Glass Breakage"),
    "module glass has been broken and moisture ingress": ("Physical and External Damage", "Glass Breakage"),
    "cell/back sheet burn marks and glass breakage.": ("Physical and External Damage", "Glass Breakage"),
    "breakage by external force":   ("Physical and External Damage", "Other Physical Damage"),
    "clear hit mark/external force impact on the module": ("Physical and External Damage", "Other Physical Damage"),
    "pull forcefully":              ("Physical and External Damage", "Other Physical Damage"),
    "damaged":                      ("Physical and External Damage", "Other Physical Damage"),
    "frame damaged":                ("Physical and External Damage", "Frame Damage"),
    "dent on frame":                ("Physical and External Damage", "Frame Damage"),
    "shading on the claimed modules": ("Physical and External Damage", "Other Physical Damage"),
    "external scratches found on back sheet": ("Physical and External Damage", "Backsheet Scratches"),
    "scratch found on backsheet":   ("Physical and External Damage", "Backsheet Scratches"),
    # Additional Aesthetic
    "snail trail":                  ("Aesthetic", "Snail Trail"),
    "snail trail noticed":          ("Aesthetic", "Snail Trail"),
    "asthetic":                     ("Aesthetic", "Aesthetic"),
    "rma issue":                    ("Aesthetic", "RMA Issue"),
    "cell gap sticker misplaced":   ("Aesthetic", "Aesthetic"),
    # Additional Ribbon Soldering Issue
    "backsheet burn due to poor soldering": ("Ribbon Soldering Issue", "Backsheet Burn"),
    # Additional Transit Damage
    "transit breakage":        ("Transit Damage", "Transit Breakage"),
    "module damaged in transit":    ("Transit Damage", "Transit Breakage"),
    # Additional (Aug 2026)
    "discoloration issue":          ("Aesthetic", "Discoloration"),
    "back sheet scratch":           ("Physical and External Damage", "Backsheet Scratches"),
    "front glass breakage":         ("Physical and External Damage", "Glass Breakage"),
    "glass breakage & visible burn marks": ("Physical and External Damage", "Glass Breakage"),
    "glass breakage with shorter frame with burn spot": ("Physical and External Damage", "Glass Breakage"),
    "hit by something":             ("Physical and External Damage", "Other Physical Damage"),
    "broken by external":           ("Physical and External Damage", "Other Physical Damage"),
    "boat marks":                   ("Physical and External Damage", "Other Physical Damage"),
    "bee trap inside panel":        ("Physical and External Damage", "Other Physical Damage"),
    "damaged during handling, lifting or installation at site": ("Physical and External Damage", "Other Physical Damage"),
    "hotspot issue":                ("Cell and Module Defects", "Hotspot"),
    "improper installation":        ("Customer Issue", "Installation Issue"),
    "jb burn & glass breakage":     ("Junction Box Defects", "JB Issue"),
    "lightening issue":             ("Customer Issue", "Lightning Case"),
    "mc4 connector damaged":        ("Physical and External Damage", "MC4 Connectors Damaged"),
    "p & n jb damaged by theft/riot incident": ("Junction Box Defects", "JB Issue"),
    # Additional (Sep 2026)
    "discoloration":                ("Aesthetic", "Discoloration"),
    "dust observed":                ("Aesthetic", "Aesthetic"),
    "bird dropping on the module":  ("Aesthetic", "Aesthetic"),
    "white/grey marks were observed on the glass, which appear to be surface dirt or dried water/mineral deposits": ("Aesthetic", "Aesthetic"),
    "hardened potting material was observed on the front glass": ("Aesthetic", "Aesthetic"),
    "jb wire cutting":              ("Junction Box Defects", "JB Wire Cutting"),
    "under evalution":              ("Inspection", "Under Evaluation"),
    "back glass broken by external": ("Physical and External Damage", "Glass Breakage"),
    "hot spot issue":               ("Cell and Module Defects", "Hotspot"),
    "c23 cell damaged":             ("Cell and Module Defects", "Cell Damage"),
    "module breakage and burn":     ("Physical and External Damage", "Glass Breakage"),
}
# ─────────────────────────────────────────────────────────────────────────────

# Same customer typed two ways in Excel -> one name
CUSTOMER_MAP = {
    "Ntpc": "NTPC",
    "NTPC - Jakson Ltd": "NTPC",
    "NTPC Limited": "NTPC",
    "SEMBCORP": "Sembcorp",
    "TRUE SUN TRADING COMPANY": "True Sun Trading Company",
    "Madhav Infra Projects Ltd.": "Madhav Infra Projects Ltd",
}

PLANT_MAP = {"P4": "P4 - PEIPL", "P2": "P2 - PEPPL", "P5": "P5 - PEGPL", "P1": "P1 - PEL"}

STATE_MAP = {
    "Tamil nadu": "Tamil Nadu", "Tamilnadu": "Tamil Nadu", " Tamilnadu": "Tamil Nadu",
    "kerala": "Kerala",
    "MP": "Madhya Pradesh",
    "UP": "Uttar Pradesh",
    "Bhuj": "Gujarat",
    "Solapur": "Maharashtra",
    "N/A": "Unknown",
}

def norm_state(v):
    s = clean(v)
    return STATE_MAP.get(s, s) or "Unknown"

def norm_serial(v):
    if v is None: return ""
    s = str(v).strip()
    return "" if s.lower() in ("n/a", "na", "none", "nan", "") else s

def clean(v):
    if v is None: return ""
    return str(v).replace("\xa0", " ").strip()

def date_month(d):
    if d is None: return None
    if isinstance(d, datetime): return d.strftime("%Y-%m")
    try: return datetime.strptime(str(d).split(" ")[0], "%Y-%m-%d").strftime("%Y-%m")
    except (ValueError, TypeError): return None

def iso_date(v):
    if isinstance(v, datetime): return v.strftime("%Y-%m-%d")
    try: return datetime.strptime(clean(v).split(" ")[0], "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError: return ""

def read_tat(val):
    if val is None:
        return None
    try:
        n = float(val)
        return n if n >= 0 else None
    except (ValueError, TypeError):
        return None

FINAL = {"rejected", "credit note"}  # these end a case even if the sheet still says WIP

def read_status(v, cm):
    status = clean(v[cm["status"]])
    if status.lower() == "wip" and len(v) > cm["resolution"]:
        resolution = clean(v[cm["resolution"]]).lower()
        repaired = resolution == "repair" and len(v) > cm["settle_date"] and date_month(v[cm["settle_date"]])
        if resolution in FINAL or repaired:
            return "Closed"
    return status

unmapped = {}
rows = []

def collect(ws, cm, month_of, min_len):
    """Read one sheet into `rows`. month_of(v) -> 'YYYY-MM' or None (skip row)."""
    agg = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        v = list(row)
        if len(v) <= min_len: continue
        month = month_of(v)
        if month is None: continue

        raw_eval = clean(v[cm["evaluation"]])
        if not raw_eval:
            raw_eval = clean(v[cm["reported_problem"]]) if len(v) > cm["reported_problem"] else ""
        if not raw_eval and not norm_serial(v[cm["serial"]]) and not clean(v[cm["status"]]): continue

        mapped = HIER.get(raw_eval.lower())
        serial = norm_serial(v[cm["serial"]])
        if mapped is None:
            unmapped[raw_eval] = unmapped.get(raw_eval, 0) + 1
            category, subcat = ("Unmapped", raw_eval or "Unknown")
        else:
            category, subcat = mapped

        def cell(name):
            return v[cm[name]] if len(v) > cm[name] else None

        customer = clean(v[cm["complaint_by"]])
        cust_type = clean(v[cm["customer_type"]])
        plant = clean(v[cm["plant"]])
        rec = {
            "month":         month,
            "serial":        serial,
            "complaint_by":  CUSTOMER_MAP.get(customer, customer) or "Unknown",
            "customer_type": {"Pump": "Solar Pump"}.get(cust_type, cust_type) or "Unknown",
            "project":       clean(v[cm["project"]]) or "Unknown",
            "state":         norm_state(v[cm["state"]]),
            "status":        read_status(v, cm) or "Unknown",
            "plant":         PLANT_MAP.get(plant, plant) or "Unknown",
            "module_type":   clean(v[cm["module_type"]]) or "Unknown",
            "category":      category,
            "subcategory":   subcat,
            "complaint_no":  clean(v[cm["complaint_no"]]),
            "resolution":    clean(v[cm["resolution"]]),
            "settle_days":   read_tat(v[cm["settle_days"]] if len(v) > cm["settle_days"] else None),
            "weight":        1,
            # below: full.db only
            "evaluation_raw":   raw_eval,
            "reported_problem": clean(cell("reported_problem")),
            "action":           clean(cell("action")),
            "wp":               clean(cell("wp")),
            "make_year":        clean(cell("make_year")),
            "make_month":       clean(cell("make_month")),
            "location":         clean(cell("location")),
            "received_date":    iso_date(cell("received_date")),
            "settle_date":      iso_date(cell("settle_date")),
        }

        # Collapse large blank-serial No-Issue blocks into single aggregate rows
        if (category == "No Issue" or (category == "Inspection" and subcat != "Issue Found")) and not serial:
            akey = (month, rec["complaint_by"], rec["project"], rec["customer_type"],
                    rec["state"], rec["plant"], rec["module_type"])
            a = agg.setdefault(akey, dict(rec, weight=0, is_aggregate=True, _tat_sum=0.0, _tat_count=0))
            a["weight"] += 1
            sd = rec["settle_days"]
            if sd is not None and sd >= 0:
                a["_tat_sum"] += sd
                a["_tat_count"] += 1
        else:
            rec["is_aggregate"] = False
            rows.append(rec)

    for arec in agg.values():
        tat_sum, tat_count = arec.pop("_tat_sum"), arec.pop("_tat_count")
        arec["settle_days"] = round(tat_sum / tat_count, 1) if tat_count else None
        if arec["weight"] >= 50:
            rows.append(arec)
        else:  # small blocks stay as individual rows
            base = dict(arec, weight=1, is_aggregate=False)
            rows.extend(dict(base) for _ in range(arec["weight"]))

def open_sheet(fname, sheet):
    path = os.path.join(REPORTS_DIR, fname)
    if not os.path.exists(path):
        print(f"WARNING: {path} not found — skipping")
        return None, None
    wb = load_workbook(path, read_only=True, data_only=True)
    return wb, wb[sheet]

for fname, sheet, month, eval_idx, serial_idx, action_idx in SOURCES:
    wb, ws = open_sheet(fname, sheet)
    if wb is None: continue
    print(f"Reading {fname} -> sheet '{sheet}'...")
    cm = col_map(eval_idx)

    def month_of(v, cm=cm, month=month):
        if read_status(v, cm).lower() == "closed":
            sd = v[cm["settle_date"]] if len(v) > cm["settle_date"] else None
            return date_month(sd) or month
        return month

    collect(ws, cm, month_of, cm["serial"])
    wb.close()

for fname, sheet, eval_idx, min_month, max_month in TRACKER_SOURCES:
    wb, ws = open_sheet(fname, sheet)
    if wb is None: continue
    print(f"Reading tracker {fname} -> sheet '{sheet}' (months {min_month} to {max_month})...")
    cm = col_map(eval_idx)

    def month_of(v, cm=cm, lo=min_month, hi=max_month):
        if read_status(v, cm).lower().startswith("closed"):
            m = date_month(v[cm["settle_date"]]) or date_month(v[0])
        else:
            m = date_month(v[0])
        return m if m and lo <= m <= hi else None

    collect(ws, cm, month_of, max(cm.values()))
    wb.close()

# An open row left behind in an old sheet is dropped once the same serial is closed in the same or a later month.
# A module closed before the open row was received has come back, so that row stays open.
closed_rows = {}
for r in rows:
    if r["serial"] and r["status"].lower().startswith("closed"):
        closed_rows.setdefault(r["serial"], []).append(r)

def is_stale(r):
    return r["status"].lower() == "wip" and any(
        c["month"] >= r["month"] and (not c["settle_date"] or not r["received_date"] or c["settle_date"] >= r["received_date"])
        for c in closed_rows.get(r["serial"], ()))

stale = [r for r in rows if is_stale(r)]
rows = [r for r in rows if not is_stale(r)]
print(f"\nOld open rows ignored, closed later: {len(stale)}")
for r in stale:
    print(f"   {r['month']} {r['serial']} {r['complaint_by']} {r['complaint_no']}")

print(f"\nTotal embedded rows: {len(rows):,}")
print(f"True module count (weighted): {sum(r['weight'] for r in rows):,}")

if unmapped:
    print("\n!! UNMAPPED values — add these to HIER dict before building dashboard:")
    for k, c in sorted(unmapped.items(), key=lambda x: -x[1]):
        print(f"   '{k}': {c} occurrences")
else:
    print("All evaluation values mapped cleanly.")

from collections import Counter
mc = Counter()
for r in rows:
    mc[r["month"]] += r["weight"]
print("\nPer-month counts:")
for m in sorted(mc):
    print(f"   {m}: {mc[m]:,}")

COLS = ["month","serial","complaint_by","customer_type","project","state","status",
        "plant","category","subcategory","settle_days","weight","is_aggregate","complaint_no","resolution"]
FULL_COLS = COLS + ["module_type","evaluation_raw","reported_problem","action","wp",
                    "make_year","make_month","location","received_date","settle_date"]
COL_TYPES = {"month": "TEXT NOT NULL", "settle_days": "REAL", "weight": "REAL NOT NULL DEFAULT 1",
             "is_aggregate": "INTEGER NOT NULL DEFAULT 0"}

def write_db(path, cols):
    tmp_path = path + ".tmp"  # build aside so a crash never leaves the live db deleted
    if os.path.exists(tmp_path):
        os.remove(tmp_path)
    conn = sqlite3.connect(tmp_path)
    conn.execute(f"CREATE TABLE complaints ({', '.join(c + ' ' + COL_TYPES.get(c, 'TEXT') for c in cols)})")
    conn.executemany(
        f"INSERT INTO complaints ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})",
        [tuple(int(r[c]) if c == "is_aggregate" else r.get(c) for c in cols) for r in rows]
    )
    conn.commit()
    conn.close()
    os.replace(tmp_path, path)

db_path = os.path.join(FRONTEND_DIR, "data.db")
write_db(db_path, COLS)

# full.db.gz: every field, loaded by the question panel only when it is opened
full_path = os.path.join(FRONTEND_DIR, "full.db")
write_db(full_path, FULL_COLS)
with open(full_path, "rb") as f:
    packed = gzip.compress(f.read(), 9, mtime=0)  # mtime=0: same data -> same file
with open(full_path + ".gz.tmp", "wb") as f:
    f.write(packed)
os.replace(full_path + ".gz.tmp", full_path + ".gz")
os.remove(full_path)

# Allowed values for /api/chat. Never add customer or project names: they would leave the browser.
values = {c: sorted({str(r[c]) for r in rows if r[c]})
          for c in ("plant","category","subcategory","status","resolution","customer_type","state","module_type")}
values["months"] = sorted({r["month"] for r in rows})
values_path = os.path.join(BASE_DIR, "..", "api", "_values.json")
with open(values_path, "w", encoding="utf-8", newline="\n") as f:
    json.dump(values, f, indent=1, ensure_ascii=False)

db_size = os.path.getsize(db_path) / (1024 * 1024)
print(f"Wrote data.db ({db_size:.1f} MB) and full.db.gz ({len(packed) / (1024 * 1024):.2f} MB) — now run build_dashboard.py")
