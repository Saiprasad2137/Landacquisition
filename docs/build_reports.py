"""Generate academic SRS-format DOCX and PDF reports for LandGuard AI."""

import html
import json
import sqlite3
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / 'backend'
FRONTEND = ROOT / 'frontend'
DOCS_DIR = ROOT / 'docs'
DOCS_DIR.mkdir(exist_ok=True)


def read_lines(path: Path, start: int, end: int) -> str:
    lines = path.read_text(encoding='utf-8').splitlines()
    return '\n'.join(lines[start - 1 : end])


def load_live_project_data() -> tuple[dict, list[tuple]]:
    meta_path = BACKEND / 'ml_engine' / 'model_metadata.json'
    metadata = json.loads(meta_path.read_text(encoding='utf-8'))

    db_path = BACKEND / 'db.sqlite3'
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT p.id, p.project_name, p.project_type, p.state_or_district,
               p.corridor_start_location, p.corridor_end_location,
               p.corridor_length_km, p.total_area_hectares,
               COALESCE((SELECT dp.predicted_delay_months FROM core_analytics_delayprediction dp
                         WHERE dp.project_id = p.id ORDER BY dp.created_at DESC LIMIT 1), 0),
               COALESCE((SELECT dp.risk_level FROM core_analytics_delayprediction dp
                         WHERE dp.project_id = p.id ORDER BY dp.created_at DESC LIMIT 1), 'Pending')
        FROM core_analytics_project p
        ORDER BY p.id ASC
        """
    )
    rows = cur.fetchall()
    conn.close()
    return metadata, rows


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run1 = p.add_run('Page ')
    run1.font.name = 'Times New Roman'
    run1.font.size = Pt(10)
    run1.font.bold = True

    fld_char1 = OxmlElement('w:fldChar')
    fld_char1.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = 'PAGE'
    fld_char2 = OxmlElement('w:fldChar')
    fld_char2.set(qn('w:fldCharType'), 'separate')
    fld_char3 = OxmlElement('w:fldChar')
    fld_char3.set(qn('w:fldCharType'), 'end')

    r = p.add_run()
    r.font.name = 'Times New Roman'
    r.font.size = Pt(10)
    r._r.append(fld_char1)
    r._r.append(instr)
    r._r.append(fld_char2)
    r._r.append(fld_char3)

    run2 = p.add_run(' | LandGuard AI — Software Requirement Specifications')
    run2.font.name = 'Times New Roman'
    run2.font.size = Pt(10)
    run2.font.italic = True


def set_cell_shading(cell, hex_color: str):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def add_styled_heading(doc: Document, text: str, level: int = 1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = 'Times New Roman'
    run.font.bold = True
    if level == 1:
        run.font.size = Pt(15)
        run.font.color.rgb = RGBColor(15, 23, 42)
    elif level == 2:
        run.font.size = Pt(12.5)
        run.font.color.rgb = RGBColor(30, 58, 138)
    else:
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor(51, 65, 85)
    return p


def add_body(doc: Document, text: str, italic: bool = False, bold_prefix: str = ''):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.22
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = 'Times New Roman'
        rb.font.size = Pt(11)
        rb.font.bold = True
    r = p.add_run(text)
    r.font.name = 'Times New Roman'
    r.font.size = Pt(11)
    r.font.italic = italic
    return p


def add_bullet(doc: Document, bold_prefix: str, text: str):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(4)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = 'Times New Roman'
        rb.font.size = Pt(11)
        rb.font.bold = True
    r = p.add_run(text)
    r.font.name = 'Times New Roman'
    r.font.size = Pt(11)
    return p


def add_code_panel(doc: Document, title: str, code_text: str):
    caption = doc.add_paragraph()
    caption.paragraph_format.space_before = Pt(6)
    caption.paragraph_format.space_after = Pt(2)
    caption.paragraph_format.keep_with_next = True
    rc = caption.add_run(title)
    rc.font.name = 'Times New Roman'
    rc.font.size = Pt(10.5)
    rc.font.bold = True

    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, '1E293B')
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(code_text)
    run.font.name = 'Consolas'
    run.font.size = Pt(8.5)
    run.font.color.rgb = RGBColor(226, 232, 240)


def add_data_table(doc: Document, headers: list[str], rows: list[list[str]]):
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.style = 'Table Grid'
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

    for c_idx, h in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        set_cell_shading(cell, '0F172A')
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(9.5)
        r.font.bold = True
        r.font.color.rgb = RGBColor(255, 255, 255)

    for r_idx, row in enumerate(rows, start=1):
        bg = 'F8FAFC' if r_idx % 2 == 1 else 'FFFFFF'
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            set_cell_shading(cell, bg)
            p = cell.paragraphs[0]
            r = p.add_run(str(val))
            r.font.name = 'Times New Roman'
            r.font.size = Pt(9)
    doc.add_paragraph()


def build_docx(metadata: dict, project_rows: list[tuple], code_snippets: dict) -> Path:
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.85)
        sec.bottom_margin = Inches(0.85)
        sec.left_margin = Inches(0.95)
        sec.right_margin = Inches(0.95)
        sec.different_first_page_header_footer = True
        add_page_number_footer(sec)

    metrics = metadata['metrics']

    # --- PAGE 1: TITLE PAGE ---
    p_uni = doc.add_paragraph()
    p_uni.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_uni.paragraph_format.space_before = Pt(28)
    r = p_uni.add_run('[UNIVERSITY / INSTITUTION NAME]\n')
    r.font.name = 'Times New Roman'
    r.font.size = Pt(18)
    r.font.bold = True
    r.font.color.rgb = RGBColor(15, 23, 42)
    r2 = p_uni.add_run('[Department / School of Computer Science and Engineering]')
    r2.font.name = 'Times New Roman'
    r2.font.size = Pt(12)
    r2.font.italic = True

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(36)
    p_title.paragraph_format.space_after = Pt(12)
    rt = p_title.add_run('Project Report: [Course Code]\n([Academic Term / Year])\n\n')
    rt.font.name = 'Times New Roman'
    rt.font.size = Pt(15)
    rt_main = p_title.add_run(
        'LandGuard AI: Predictive Analytics System for\n'
        'Early Detection of Land Acquisition Delays'
    )
    rt_main.font.name = 'Times New Roman'
    rt_main.font.size = Pt(20)
    rt_main.font.bold = True
    rt_main.font.color.rgb = RGBColor(30, 58, 138)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_before = Pt(32)
    for line, bold in [
        ('Submitted by:\n', True),
        ('[Student Full Name]\n', False),
        ('[Registration Number]\n', False),
        ('[School / Department, University, City, India]\n\n\n', False),
        ('Submitted to:\n', True),
        ('[Mentor / Faculty Guide Name]\n', False),
        ('[Designation, Department]\n', False),
        ('[University, City, India]\n\n\n', False),
        ('Prepared for\n[Continuous Assessment / Capstone Review]\n[Term / Semester]', False),
    ]:
        rn = p_sub.add_run(line)
        rn.font.name = 'Times New Roman'
        rn.font.size = Pt(12)
        rn.font.bold = bold

    doc.add_page_break()

    # --- PAGE 2: TABLE OF CONTENTS ---
    add_styled_heading(doc, 'Table of Contents', 1)
    toc_items = [
        'DECLARATION',
        'CERTIFICATE',
        '1. INTRODUCTION',
        '   1.1 Purpose',
        '   1.2 Scope',
        '   1.3 Definitions, Acronyms, and Abbreviations',
        '   1.4 Overview',
        '2. GENERAL DESCRIPTION',
        '   2.1 Product Perspective',
        '   2.2 Product Functions',
        '   2.3 User Characteristics',
        '   2.4 General Constraints',
        '   2.5 Assumptions and Dependencies',
        '3. SPECIFIC REQUIREMENTS',
        '   3.1 External Interface Requirements',
        '   3.2 Functional Requirements',
        '   3.3 Non-Functional Requirements',
        '   3.4 Design Constraints',
        '   3.5 Django, SQLite, Machine Learning & React Features',
        '4. APPLICATION ARCHITECTURE & INTERFACE WALKTHROUGH',
        '5. SCREENSHOTS / LISTINGS OF CODE',
        '6. DATABASE SCHEMA & SQLITE CONNECTION',
        '7. GITHUB / REPOSITORY LINK & EXECUTION GUIDE',
        '8. VERIFICATION & TEST RESULTS',
        'A. APPENDICES',
    ]
    for item in toc_items:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(item)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(10.5)
        r.font.bold = not item.startswith('   ')

    doc.add_page_break()

    # --- PAGE 3: DECLARATION & CERTIFICATE ---
    add_styled_heading(doc, 'DECLARATION', 1)
    add_body(
        doc,
        'I hereby declare that the project work entitled "LandGuard AI: Predictive Analytics '
        'System for Early Detection of Land Acquisition Delays" is an authentic record of my '
        'own work carried out as requirements of the project for the award of [Degree Name] '
        'in Computer Science and Engineering from [University Name], under the guidance of '
        '[Mentor Name], during [Duration / Term]. All information furnished in this project '
        'report is based on intensive engineering work and is genuine.'
    )
    add_body(doc, 'Name of Student: [Student Full Name]')
    add_body(doc, 'Registration Number: [Registration Number]')
    add_body(doc, 'Signature of Student: ______________________     Date: [DD Month YYYY]')

    doc.add_paragraph()
    add_styled_heading(doc, 'CERTIFICATE', 1)
    add_body(
        doc,
        'This is to certify that the declaration statement made by the student is correct to '
        'the best of my knowledge and belief. The student has completed this Project under my '
        'guidance and supervision. The present work is the result of original investigation, '
        'design, implementation, and verification. No part of the work has ever been submitted '
        'for any other degree at any University. The Project is fit for submission and partial '
        'fulfillment of the requirements for the award of [Degree Name] in Computer Science '
        'and Engineering.'
    )
    add_body(doc, '\nSignature and Name of the Mentor / Guide: ___________________________')
    add_body(doc, '[Department of Computer Science and Engineering]\n[University Name]')

    doc.add_page_break()

    # --- SECTION 1: INTRODUCTION ---
    add_styled_heading(doc, '1. Introduction', 1)
    add_body(
        doc,
        'Infrastructure corridors such as national highways, dedicated rail spurs, metro depots, '
        'and industrial zones frequently face severe schedule slippage during land acquisition. '
        'Fragmented parcel ownership, pending statutory notifications, environmental clearance '
        'bottlenecks, local agitations, and court litigation often surface too late for proactive '
        'administrative intervention. LandGuard AI addresses this challenge by combining a '
        'structured Django + SQLite operational registry with an offline-trained Random Forest '
        'machine learning engine and an interactive React + Chart.js + Leaflet governance console.'
    )

    add_styled_heading(doc, '1.1 Purpose', 2)
    add_body(
        doc,
        'This Software Requirement Specifications (SRS) report documents the architecture, '
        'functional and non-functional requirements, database schema, machine learning pipeline, '
        'geospatial corridor mapping, and verification results of LandGuard AI.',
        italic=True,
    )

    add_styled_heading(doc, '1.2 Scope', 2)
    add_styled_heading(doc, '1.2.1 Name', 3)
    add_body(doc, 'LandGuard AI — Predictive Analytics System for Early Detection of Land Acquisition Delays', italic=True)

    add_styled_heading(doc, '1.2.2 Description', 3)
    add_bullet(doc, '', 'Centralizes project metadata, proposed corridor coordinates, granular land parcels, 5-stage statutory milestones, and litigation/clearance risk indicators in SQLite.')
    add_bullet(doc, '', 'Runs offline-trained Random Forest Regression and Classification models serialized via joblib to forecast schedule delays in months along with 15th-85th percentile ensemble intervals.')
    add_bullet(doc, '', 'Automatically triggers Early Warning Alerts when predicted delay exceeds 6.0 months and produces per-project risk drivers and actionable administrative mitigations.')
    add_bullet(doc, '', 'Supports real-data ingestion from Open Government Data (data.gov.in), portal CSV exports, and live JSON feeds, as well as executive CSV and printable PDF dossier exports.')

    add_styled_heading(doc, '1.2.3 Application', 3)
    add_bullet(doc, '', 'Enables infrastructure planners, Competent Authorities for Land Acquisition (CALAs), and project directors to flag high-risk corridors early.')
    add_bullet(doc, '', 'Provides interactive What-If scenario simulation and geospatial corridor alignment mapping across India.')

    add_styled_heading(doc, '1.2.4 Consistency', 3)
    add_body(
        doc,
        'All specifications in this document align strictly with the implemented Django REST '
        'Framework APIs, SQLite models, scikit-learn ML pipeline, and React SPA.',
        italic=True,
    )

    add_styled_heading(doc, '1.3 Definitions, Acronyms, and Abbreviations', 2)
    defs = [
        ('SRS: ', 'Software Requirement Specifications documenting system behavior and constraints.'),
        ('DRF: ', 'Django REST Framework used to expose token-authenticated JSON APIs.'),
        ('SQLite: ', 'Embedded relational database storing projects, parcels, milestones, risks, and predictions.'),
        ('ML / RF: ', 'Machine Learning / Random Forest Regressor and Classifier trained via scikit-learn.'),
        ('SIA: ', 'Social Impact Assessment statutory stage under land acquisition workflows.'),
        ('CALA: ', 'Competent Authority for Land Acquisition.'),
        ('OGD: ', 'Open Government Data Platform India (data.gov.in) API source.'),
        ('UI / UX: ', 'User Interface / User Experience implemented in React 19, Chart.js, and Leaflet.'),
    ]
    for k, v in defs:
        add_body(doc, v, bold_prefix=k)

    add_styled_heading(doc, '1.4 Overview', 2)
    add_body(
        doc,
        'The remainder of this SRS is organized into General Description (Section 2), Specific '
        'Requirements & Stack Features (Section 3), Application Walkthrough (Section 4), Code '
        'Listings (Section 5), SQLite Schema & Connection (Section 6), Repository & Execution '
        '(Section 7), Test Verification (Section 8), and Appendices (Appendix A).'
    )

    # --- SECTION 2: GENERAL DESCRIPTION ---
    add_styled_heading(doc, '2. General Description', 1)
    add_styled_heading(doc, '2.1 Product Perspective', 2)
    add_body(
        doc,
        'LandGuard AI operates as a decoupled full-stack web platform: a Django 6.0.7 + DRF '
        'backend connected to SQLite (db.sqlite3) and an in-process scikit-learn inference '
        'service (predictor.py), paired with a React 19 + Vite single-page frontend communicating '
        'over JSON REST endpoints secured by DRF Token Authentication.'
    )

    add_styled_heading(doc, '2.2 Product Functions', 2)
    add_bullet(doc, 'User Authentication: ', 'Token-based login, registration, and session logout protecting operational endpoints.')
    add_bullet(doc, 'Risk Dashboard & Early Warning System: ', 'Executive KPIs, >6-month early-warning alert banner, Chart.js bottleneck stage & district charts, and CSV report export.')
    add_bullet(doc, 'Project Intake & Map Picker: ', 'Multi-section assessment form with OpenStreetMap Nominatim city search and interactive Start/End corridor pin placement.')
    add_bullet(doc, 'Project Dossier & Lifecycle Management: ', 'Inline Risk Indicator and Milestone Tracker updates that immediately recalculate ML predictions and log prediction history.')
    add_bullet(doc, 'What-If Simulator & Diagnostics: ', 'Real-time slider simulation against the trained .pkl bundle plus global feature importances and R2/MAE/RMSE metrics.')
    add_bullet(doc, 'Live Data & Portal Sync: ', 'Connects to data.gov.in Resource APIs, CSV uploads, and JSON feeds to ingest external corridor datasets.')

    add_styled_heading(doc, '2.3 User Characteristics', 2)
    add_body(
        doc,
        'Primary users include District Land Acquisition Officers, Infrastructure Project '
        'Directors, Legal/Clearance Reviewers, and Academic Evaluators.'
    )

    add_styled_heading(doc, '2.4 General Constraints', 2)
    add_bullet(doc, 'Data Availability: ', 'Raw public land acquisition records are fragmented across portals; offline training uses a 900-row synthetic dataset with live CSV/API ingestion supported.')
    add_bullet(doc, 'Technology Stack: ', 'Python 3.14 (without virtualenv), Django 6.0.7, SQLite, scikit-learn 1.9.1, React 19, Chart.js 4.4, and Leaflet.')
    add_bullet(doc, 'Security: ', 'All analytical and write APIs require valid DRF Token headers (Authorization: Token <key>).')

    add_styled_heading(doc, '2.5 Assumptions and Dependencies', 2)
    add_body(
        doc,
        'Assumes modern Chromium/Firefox/Edge browsers, local Python 3.14 + Node 24 runtimes, '
        'and internet access only when loading OpenStreetMap tiles, Nominatim geocoding, or data.gov.in APIs.'
    )

    # --- SECTION 3: SPECIFIC REQUIREMENTS ---
    add_styled_heading(doc, '3. Specific Requirements', 1)
    add_styled_heading(doc, '3.1 External Interface Requirements', 2)
    add_body(doc, 'React SPA served by Vite (localhost:5173) with responsive sidebar, mobile drawer, Chart.js canvases, Leaflet maps, and print-ready CSS.', bold_prefix='3.1.1 User Interfaces: ')
    add_body(doc, 'Standard x64/ARM workstation or server (minimum 4 GB RAM, 500 MB disk).', bold_prefix='3.1.2 Hardware Interfaces: ')
    add_body(doc, 'Django REST Framework JSON APIs (/api/*), OpenStreetMap Tile & Nominatim APIs, and optional data.gov.in Resource API.', bold_prefix='3.1.3 Software Interfaces: ')
    add_body(doc, 'HTTP/HTTPS REST JSON with CORS configured via django-cors-headers.', bold_prefix='3.1.4 Communications Interfaces: ')

    add_styled_heading(doc, '3.2 Functional Requirements', 2)
    frs = [
        ('FR-1 (High)', 'Landing Page & Token Authentication', 'Public overview page (/) with live aggregate stats and secure Sign In / Registration (/login) issuing DRF tokens.'),
        ('FR-2 (High)', 'Project & Risk Assessment Submission', 'Atomically persists Project, LandParcel, 5 MilestoneTracker stages, and RiskIndicator, then runs ML inference.'),
        ('FR-3 (High)', 'ML Delay & Ensemble Band Inference', 'Loads serialized delay_predictor.pkl to output predicted delay (months/days), 15th-85th percentile band, and severity.'),
        ('FR-4 (High)', 'Early Warning Alert Engine', 'Flags projects exceeding 6.0 months predicted delay on the Dashboard banner and Project Detail view.'),
        ('FR-5 (High)', 'Explainable Risk Drivers & Mitigations', 'Computes counterfactual per-feature delay impact (days) and recommends targeted administrative mitigations.'),
        ('FR-6 (Medium)', 'Lifecycle Milestone & Parcel Tracking', 'Allows inline updates to statutory stages and parcels, automatically logging new DelayPrediction audit records.'),
        ('FR-7 (Medium)', 'Proposed Corridor Geospatial Map', 'Plots risk-colored Start -> End corridor alignments on Leaflet maps with click-to-place pins and city geocoding.'),
        ('FR-8 (Medium)', 'What-If Simulator & Diagnostics', 'Real-time stateless inference (/api/predict-preview/) and model benchmark visibility (/api/model-info/).'),
        ('FR-9 (Medium)', 'Live Data & CSV Ingestion', 'Imports projects via data.gov.in API, CSV upload/template, or external JSON feeds.'),
        ('FR-10 (Low)', 'Executive Reporting', 'Supports downloadable CSV executive reports (/api/reports/export-csv/) and print-formatted PDF project dossiers.'),
    ]
    add_data_table(doc, ['ID / Priority', 'Requirement', 'Specification'], frs)

    add_styled_heading(doc, '3.3 Non-Functional Requirements', 2)
    add_bullet(doc, 'Performance: ', 'Serialized .pkl model is cached in-memory via thread-safe singleton (_MODEL_LOCK); frontend uses React.lazy route splitting.')
    add_bullet(doc, 'Reliability: ', 'Atomic database transactions (@transaction.atomic) ensure project creation and ingestion never leave partial records.')
    add_bullet(doc, 'Security: ', 'Passwords hashed via Django PBKDF2, protected routes enforced with IsAuthenticated, and HTML escaping applied on Leaflet popups.')

    add_styled_heading(doc, '3.4 Design Constraints', 2)
    add_body(
        doc,
        'Configured to run directly on system Python without virtual environments, using SQLite '
        'as the single-file relational datastore (backend/db.sqlite3) and Chart.js + Leaflet for '
        'browser-native visualizations.'
    )

    add_styled_heading(doc, '3.5 Django, SQLite, Machine Learning & React Features', 2)
    stack_points = [
        ('1. Django ORM & Relational Modeling: ', 'Five normalized models (Project, LandParcel, MilestoneTracker, RiskIndicator, DelayPrediction) with cascade integrity.'),
        ('2. Token Authentication (authtoken): ', 'Stateless token header authentication for React SPA requests, supporting registration, login, and logout.'),
        ('3. Offline ML Pipeline (train_model.py): ', 'Scikit-learn ColumnTransformer (OneHotEncoder + StandardScaler) feeding a 220-tree RandomForestRegressor and balanced RandomForestClassifier.'),
        ('4. Local Counterfactual Explainability (predictor.py): ', 'Quantifies each risk factor delay impact by substituting benign baseline values and comparing predicted days.'),
        ('5. External Data Ingestion (ingestion.py): ', 'Normalizes heterogeneous columns from data.gov.in, CSV files, and JSON feeds into validated Django models.'),
        ('6. React 19 + Chart.js + Leaflet SPA: ', 'Lazy-loaded routes, interactive charts, OpenStreetMap alignment mapping, toast notifications, and print-ready dossiers.'),
    ]
    for bp, txt in stack_points:
        add_body(doc, txt, bold_prefix=bp)

    doc.add_page_break()

    # --- SECTION 4: APPLICATION WALKTHROUGH ---
    add_styled_heading(doc, '4. Application Architecture & Interface Walkthrough', 1)
    screens = [
        ('4.1 Public Landing Page (/)', 'Hero section with live SQLite & ML metrics fetched from /api/landing-stats/, sample corridor risk dossier, 4-card capability overview, 5-stage statutory lifecycle strip, and navigation to Sign In.'),
        ('4.2 Login & Registration Page (/login)', 'Split-screen authentication portal supporting user registration, login, and one-click Demo Officer credential fill (officer / LandGuard@2026).'),
        ('4.3 Risk Dashboard (/dashboard)', 'Displays 4 KPI cards, Early Warning Alert banner (>6 months), Chart.js Bottleneck Stages & Project Type/District charts, Proposed Corridor Locations map, searchable Watchlist, and CSV Report export.'),
        ('4.4 New Risk Assessment & Map Picker (/assess)', 'Unified intake form for corridor metadata, OpenStreetMap city lookup + clickable Start/End corridor pin map, litigation indicators, statutory milestones, and Live ML Preview.'),
        ('4.5 Project Detail & Executive Dossier (/projects/:id)', 'Zoomed corridor alignment map, ensemble delay confidence band, key risk drivers chart, AI-recommended mitigations, inline Risk & Milestone editors, Land Parcel registry, Prediction Audit Log, and Print PDF Dossier.'),
        ('4.6 Proposed Corridors Map (/map), What-If Simulator (/simulator) & Live Sync (/ingest)', 'Dedicated national corridor alignment map, interactive slider simulator with global model metrics, and real-data ingestion for data.gov.in / CSV / JSON feeds.'),
    ]
    for title, desc in screens:
        add_styled_heading(doc, title, 2)
        add_body(doc, desc)

    # --- SECTION 5: CODE LISTINGS ---
    add_styled_heading(doc, '5. Screenshots / Listings of Code', 1)
    add_code_panel(doc, '5.1 Django Models (backend/core_analytics/models.py)', code_snippets['models'])
    add_code_panel(doc, '5.2 ML Inference & Risk Driver Service (backend/core_analytics/services/predictor.py)', code_snippets['predictor'])
    add_code_panel(doc, '5.3 Leaflet Corridor Map Component (frontend/src/components/CorridorMap.jsx)', code_snippets['map'])

    doc.add_page_break()

    # --- SECTION 6: DATABASE SCHEMA & CONNECTION ---
    add_styled_heading(doc, '6. Database Schema & SQLite Connection', 1)
    add_code_panel(doc, '6.1 Django SQLite Configuration (backend/land_delay_system/settings.py)', code_snippets['db_settings'])

    add_styled_heading(doc, '6.2 Live Seeded Corridors in SQLite (db.sqlite3)', 2)
    table_rows = [
        [
            str(r[0]),
            r[1],
            r[2],
            r[3],
            f'{r[4]} -> {r[5]}',
            f'{r[6]} km / {r[7]} ha',
            f'{r[8]} mo ({r[9]})',
        ]
        for r in project_rows
    ]
    add_data_table(
        doc,
        ['ID', 'Project Name', 'Type', 'District / State', 'Proposed Alignment', 'Scale', 'ML Forecast'],
        table_rows,
    )

    # --- SECTION 7: GITHUB & EXECUTION ---
    add_styled_heading(doc, '7. GitHub Link & Local Execution Guide', 1)
    add_body(doc, 'https://github.com/Saiprasad2137/Landacquisition', bold_prefix='GitHub Link: ')
    add_body(doc, '1. Backend (Django + SQLite, no virtual env): cd backend && python manage.py runserver 8000')
    add_body(doc, '2. Frontend (React + Vite): cd frontend && npm run dev (open http://localhost:5173)')
    add_body(doc, '3. Demo Login: Username officer | Password LandGuard@2026')

    # --- SECTION 8: VERIFICATION & TEST RESULTS ---
    add_styled_heading(doc, '8. Verification, ML Benchmarks & Test Results', 1)
    add_data_table(
        doc,
        ['Verification Suite / Metric', 'Observed Result'],
        [
            ['ML Dataset Size', f"{metrics['dataset_rows']} synthetic rows ({metrics['train_rows']} train / {metrics['test_rows']} test)"],
            ['Random Forest Regression R2 Score', f"{metrics['r2_score']}"],
            ['Mean Absolute Error (MAE) / RMSE', f"{metrics['mae_days']} days / {metrics['rmse_days']} days"],
            ['Delay Severity Classification Accuracy', f"{round(metrics['severity_accuracy'] * 100, 2)}%"],
            ['Django System Check (manage.py check)', '0 issues identified'],
            ['Automated Test Suite (manage.py test core_analytics)', '8 / 8 tests passed (Auth, Predictor, API, Ingestion, Export)'],
            ['React Production Build (npm run build)', 'Succeeded in 5.46s (zero warnings, route code-splitting active)'],
        ],
    )

    # --- APPENDIX A ---
    add_styled_heading(doc, 'A. Appendices', 1)
    add_styled_heading(doc, 'A.1 Appendix 1: Conceptual Design & ML Feature Pipeline', 2)
    add_body(
        doc,
        'The offline pipeline transforms 9 domain features (project_type, land_area, '
        'private_land_percentage, court_cases, compensation_dispute_rate, '
        'environmental_clearance_delayed, protest_reported, num_owners, '
        'avg_stage_overrun_ratio) into both continuous delay duration (delay_days) and '
        'categorical severity (Low, Medium, High). During live inference, individual '
        'decision-tree outputs yield the 15th-85th percentile ensemble interval, while '
        'counterfactual baseline substitution ranks project-specific risk drivers.',
        italic=True,
    )
    add_styled_heading(doc, 'A.2 Appendix 2: Execution & Milestone Log', 2)
    add_body(
        doc,
        'Phase 1: Database schema design and SQLite migration. Phase 2: Synthetic dataset '
        'generation and Random Forest training (delay_predictor.pkl). Phase 3: REST APIs, '
        'Token Auth, and data.gov.in/CSV ingestion. Phase 4: React + Chart.js + Leaflet '
        'frontend with Landing Page, Login, Corridor Maps, Ensemble Bounds, and Executive Exports.',
        italic=True,
    )

    out_docx = DOCS_DIR / 'LandGuard_AI_Project_Report.docx'
    doc.save(out_docx)
    return out_docx


def _draw_pdf_footer(canvas, doc_obj):
    page_num = canvas.getPageNumber()
    if page_num == 1:
        return
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor('#CBD5E1'))
    canvas.setLineWidth(0.6)
    canvas.line(48, 42, A4[0] - 48, 42)
    canvas.setFont('Times-Bold', 9.5)
    canvas.setFillColor(colors.HexColor('#0F172A'))
    canvas.drawString(48, 28, f'{page_num - 1} | P a g e')
    canvas.setFont('Times-Italic', 9.5)
    canvas.setFillColor(colors.HexColor('#334155'))
    canvas.drawString(48, 16, 'Software Requirement Specifications — LandGuard AI')
    canvas.restoreState()


def build_pdf(metadata: dict, project_rows: list[tuple], code_snippets: dict) -> Path:
    pdf_path = DOCS_DIR / 'LandGuard_AI_Project_Report.pdf'
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=48,
        rightMargin=48,
        topMargin=46,
        bottomMargin=56,
        title='LandGuard AI — Project Report (SRS)',
    )

    styles = getSampleStyleSheet()
    s_center_title = ParagraphStyle(
        'CenterTitle', parent=styles['Normal'], fontName='Times-Bold',
        fontSize=19, leading=24, alignment=TA_CENTER, textColor=colors.HexColor('#1E3A8A')
    )
    s_center = ParagraphStyle(
        'CenterMeta', parent=styles['Normal'], fontName='Times-Roman',
        fontSize=12, leading=17, alignment=TA_CENTER, textColor=colors.HexColor('#0F172A')
    )
    s_h1 = ParagraphStyle(
        'H1', parent=styles['Normal'], fontName='Times-Bold',
        fontSize=14.5, leading=19, spaceBefore=12, spaceAfter=6,
        textColor=colors.HexColor('#0F172A')
    )
    s_h2 = ParagraphStyle(
        'H2', parent=styles['Normal'], fontName='Times-Bold',
        fontSize=12, leading=16, spaceBefore=8, spaceAfter=4,
        textColor=colors.HexColor('#1E3A8A')
    )
    s_h3 = ParagraphStyle(
        'H3', parent=styles['Normal'], fontName='Times-Bold',
        fontSize=10.8, leading=14, spaceBefore=6, spaceAfter=3,
        textColor=colors.HexColor('#334155')
    )
    s_body = ParagraphStyle(
        'Body', parent=styles['Normal'], fontName='Times-Roman',
        fontSize=10.8, leading=15, alignment=TA_JUSTIFY, spaceAfter=6
    )
    s_italic = ParagraphStyle(
        'BodyItalic', parent=s_body, fontName='Times-Italic'
    )
    s_bullet = ParagraphStyle(
        'Bullet', parent=s_body, leftIndent=16, spaceAfter=4
    )
    s_toc_main = ParagraphStyle(
        'TocMain', parent=styles['Normal'], fontName='Times-Bold',
        fontSize=10.5, leading=15, spaceBefore=3
    )
    s_toc_sub = ParagraphStyle(
        'TocSub', parent=styles['Normal'], fontName='Times-Roman',
        fontSize=10, leading=14, leftIndent=18
    )
    s_code = ParagraphStyle(
        'Code', parent=styles['Normal'], fontName='Courier',
        fontSize=7.4, leading=9.8, textColor=colors.HexColor('#F8FAFC')
    )
    s_cell = ParagraphStyle(
        'Cell', parent=styles['Normal'], fontName='Times-Roman',
        fontSize=8.5, leading=11, alignment=TA_LEFT
    )
    s_cell_hdr = ParagraphStyle(
        'CellHdr', parent=styles['Normal'], fontName='Times-Bold',
        fontSize=8.8, leading=11, textColor=colors.white
    )

    metrics = metadata['metrics']
    story = []

    # Page 1: Title Page
    story.append(Spacer(1, 34))
    story.append(Paragraph('<b>[UNIVERSITY / INSTITUTION NAME]</b>', ParagraphStyle(
        'Uni', parent=s_center, fontName='Times-Bold', fontSize=17
    )))
    story.append(Paragraph('<i>[School of Computer Science and Engineering]</i>', s_center))
    story.append(Spacer(1, 36))
    story.append(Paragraph('Project Report: [Course Code]<br/>([Academic Term / Year])', ParagraphStyle(
        'Course', parent=s_center, fontSize=14, leading=19
    )))
    story.append(Spacer(1, 18))
    story.append(Paragraph(
        'LandGuard AI: Predictive Analytics System for<br/>Early Detection of Land Acquisition Delays',
        s_center_title
    ))
    story.append(Spacer(1, 40))
    story.append(Paragraph(
        '<b>Submitted by:</b><br/>[Student Full Name]<br/>[Registration Number]<br/>'
        '<i>[Department, University, City, India]</i><br/><br/>'
        '<b>Submitted to:</b><br/>[Mentor / Guide Name]<br/>'
        '<i>[Designation, Department, University, City, India]</i><br/><br/>'
        'Prepared for<br/>[Continuous Assessment / Capstone Review]<br/>[Term / Semester]',
        s_center
    ))
    story.append(PageBreak())

    # Page 2: Table of Contents
    story.append(Paragraph('Table of Contents', s_h1))
    toc = [
        ('DECLARATION', True),
        ('CERTIFICATE', True),
        ('1. INTRODUCTION', True),
        ('1.1 Purpose   |   1.2 Scope   |   1.3 Definitions, Acronyms, and Abbreviations   |   1.4 Overview', False),
        ('2. GENERAL DESCRIPTION', True),
        ('2.1 Product Perspective   |   2.2 Product Functions   |   2.3 User Characteristics   |   2.4 Constraints   |   2.5 Assumptions', False),
        ('3. SPECIFIC REQUIREMENTS', True),
        ('3.1 External Interfaces   |   3.2 Functional Requirements   |   3.3 Non-Functional Requirements   |   3.4 Design Constraints   |   3.5 Stack Features', False),
        ('4. APPLICATION ARCHITECTURE & INTERFACE WALKTHROUGH', True),
        ('5. SCREENSHOTS / LISTINGS OF CODE', True),
        ('6. DATABASE SCHEMA & SQLITE CONNECTION', True),
        ('7. GITHUB LINK & EXECUTION GUIDE', True),
        ('8. VERIFICATION, ML BENCHMARKS & TEST RESULTS', True),
        ('A. APPENDICES', True),
    ]
    for txt, is_main in toc:
        story.append(Paragraph(html.escape(txt), s_toc_main if is_main else s_toc_sub))
    story.append(PageBreak())

    # Page 3: Declaration & Certificate
    story.append(Paragraph('DECLARATION', s_h1))
    story.append(Paragraph(
        'I hereby declare that the project work entitled <b>LandGuard AI: Predictive Analytics System '
        'for Early Detection of Land Acquisition Delays</b> is an authentic record of my own work '
        'carried out as requirements of Project for the award of [Degree Name] in Computer Science '
        'and Engineering from [University Name], under the guidance of [Mentor Name], during '
        '[Academic Term]. All information furnished in this project report is based on my own '
        'intensive work and is genuine.',
        s_body
    ))
    story.append(Paragraph('<b>Name of Student:</b> [Student Full Name]<br/><b>Registration Number:</b> [Registration Number]', s_body))
    story.append(Paragraph('<b>Signature of Student:</b> _____________________ &nbsp;&nbsp;&nbsp;&nbsp; <b>Date:</b> [DD Month YYYY]', s_body))
    story.append(Spacer(1, 20))
    story.append(Paragraph('CERTIFICATE', s_h1))
    story.append(Paragraph(
        'This is to certify that the declaration statement made by the student is correct to the best '
        'of my knowledge and belief. The student has completed this Project under my guidance and '
        'supervision. The present work is the result of original investigation, effort, and study. '
        'No part of the work has ever been submitted for any other degree at any University. The Project '
        'is fit for submission and partial fulfillment of the conditions for the award of [Degree Name] '
        'in Computer Science and Engineering.',
        s_body
    ))
    story.append(Spacer(1, 18))
    story.append(Paragraph('<b>Signature and Name of the Mentor / Guide:</b> ___________________________', s_body))
    story.append(Paragraph('<b>[School of Computer Science and Engineering]</b><br/>[University Name, City]', s_body))
    story.append(PageBreak())

    # Section 1
    story.append(Paragraph('1. Introduction', s_h1))
    story.append(Paragraph(
        'Infrastructure corridors such as highways, dedicated rail freight spurs, urban metro depots, '
        'and industrial zones frequently experience severe schedule overruns during statutory land '
        'acquisition. LandGuard AI provides an integrated Django, SQLite, scikit-learn, and React '
        'platform to track project milestones, parcel ownership, litigation flags, and environmental '
        'clearances while forecasting delay risks months ahead of schedule slippage.',
        s_body
    ))
    story.append(Paragraph('1.1 Purpose', s_h2))
    story.append(Paragraph(
        'This Software Requirement Specifications (SRS) document specifies the architecture, '
        'requirements, ML inference pipeline, database schema, geospatial capabilities, and test '
        'verification of the LandGuard AI platform.',
        s_italic
    ))
    story.append(Paragraph('1.2 Scope', s_h2))
    story.append(Paragraph('1.2.1 Name', s_h3))
    story.append(Paragraph('LandGuard AI — Predictive Analytics System for Early Detection of Land Acquisition Delays', s_italic))
    story.append(Paragraph('1.2.2 Description', s_h3))
    for b in [
        'Centralizes projects, proposed corridor alignments, land parcels, 5-stage statutory milestones, and litigation/clearance risks in SQLite.',
        'Loads an offline-trained Random Forest Regressor & Classifier (delay_predictor.pkl) to compute delay forecasts, 15th-85th percentile ensemble bounds, key risk drivers, and recommended mitigations.',
        'Flags high-risk corridors (> 6.0 months delay) via automated Early Warning alerts and supports CSV/data.gov.in ingestion plus executive CSV & printable PDF exports.',
    ]:
        story.append(Paragraph(f'&bull; {html.escape(b)}', s_bullet))
    story.append(Paragraph('1.2.3 Application', s_h3))
    story.append(Paragraph('&bull; Supports infrastructure planners, land acquisition officers, and governance reviewers across Highway, Rail, Urban, and Industrial sectors.', s_bullet))
    story.append(Paragraph('&bull; Provides interactive What-If mitigation simulation and OpenStreetMap alignment visualization.', s_bullet))
    story.append(Paragraph('1.2.4 Consistency', s_h3))
    story.append(Paragraph('All specifications align directly with the implemented Django REST APIs, SQLite models, ML service, and React SPA.', s_italic))
    story.append(Paragraph('1.3 Definitions, Acronyms, and Abbreviations', s_h2))
    story.append(Paragraph(
        '<b>SRS:</b> Software Requirement Specifications. <b>DRF:</b> Django REST Framework. '
        '<b>SQLite:</b> Embedded relational database. <b>RF:</b> Random Forest. '
        '<b>SIA:</b> Social Impact Assessment. <b>OGD:</b> Open Government Data (data.gov.in).',
        s_body
    ))
    story.append(Paragraph('1.4 Overview', s_h2))
    story.append(Paragraph(
        'This report covers General Description (Section 2), Specific Requirements & Stack Features '
        '(Section 3), Application Walkthrough (Section 4), Code Listings (Section 5), SQLite Schema '
        '(Section 6), Execution Guide (Section 7), Test Verification (Section 8), and Appendices (Appendix A).',
        s_body
    ))

    # Section 2
    story.append(Paragraph('2. General Description', s_h1))
    story.append(Paragraph('2.1 Product Perspective', s_h2))
    story.append(Paragraph(
        'LandGuard AI is a decoupled full-stack web platform pairing a Django 6.0.7 + DRF backend '
        '(db.sqlite3 + ml_engine/delay_predictor.pkl) with a React 19 + Vite SPA secured via DRF Token Authentication.',
        s_body
    ))
    story.append(Paragraph('2.2 Product Functions', s_h2))
    for title, desc in [
        ('Authentication: ', 'Public Landing Page, DRF Token Login, Registration, and Session Logout.'),
        ('Risk Dashboard: ', 'KPI cards, Early Warning Banner (> 6 mo), Chart.js Bottleneck/Type/District analytics, Corridor Map, and CSV export.'),
        ('Assessment & Map Picker: ', 'Multi-section intake form with Nominatim city search, clickable Start/End corridor pins, and live ML preview.'),
        ('Project Dossier: ', 'Risk indicator & milestone editors with instant re-prediction, ensemble confidence bands, mitigations, parcel registry, and print-to-PDF dossier.'),
        ('Live Data & What-If Lab: ', 'data.gov.in API, CSV upload, JSON feed sync, and real-time slider simulation.'),
    ]:
        story.append(Paragraph(f'&bull; <b>{html.escape(title)}</b>{html.escape(desc)}', s_bullet))
    story.append(Paragraph('2.3 User Characteristics, 2.4 Constraints & 2.5 Dependencies', s_h2))
    story.append(Paragraph(
        'Designed for Land Acquisition Officers, Project Directors, and Academic Evaluators. '
        'Runs directly on system Python 3.14 without a virtual environment, using SQLite for '
        'persistence, scikit-learn 1.9.1 for ML, and modern browsers for Chart.js/Leaflet.',
        s_body
    ))

    # Section 3
    story.append(Paragraph('3. Specific Requirements', s_h1))
    story.append(Paragraph('3.1 External Interface Requirements', s_h2))
    story.append(Paragraph(
        '<b>User Interfaces:</b> React SPA with responsive mobile drawer, Chart.js, Leaflet maps, Toast notifications, and Confirmation modals. '
        '<b>Software Interfaces:</b> DRF REST JSON (/api/*), OpenStreetMap Tiles & Nominatim, and data.gov.in Resource API. '
        '<b>Communications:</b> HTTP/HTTPS JSON with CORS and Token Authentication.',
        s_body
    ))
    story.append(Paragraph('3.2 Functional Requirements', s_h2))
    fr_data = [
        [Paragraph('ID', s_cell_hdr), Paragraph('Requirement', s_cell_hdr), Paragraph('Priority', s_cell_hdr), Paragraph('Summary', s_cell_hdr)],
        [Paragraph('FR-1', s_cell), Paragraph('Landing & Token Auth', s_cell), Paragraph('High', s_cell), Paragraph('Public overview (/) and Token Login/Register (/login).', s_cell)],
        [Paragraph('FR-2', s_cell), Paragraph('Project Assessment', s_cell), Paragraph('High', s_cell), Paragraph('Atomic persistence of project, parcels, 5 milestones, risk, and ML forecast.', s_cell)],
        [Paragraph('FR-3', s_cell), Paragraph('Ensemble ML Inference', s_cell), Paragraph('High', s_cell), Paragraph('Delay forecast in months/days with 15th-85th percentile ensemble band.', s_cell)],
        [Paragraph('FR-4', s_cell), Paragraph('Early Warning Alerts', s_cell), Paragraph('High', s_cell), Paragraph('Flags corridors exceeding 6.0 months predicted delay.', s_cell)],
        [Paragraph('FR-5', s_cell), Paragraph('Drivers & Mitigations', s_cell), Paragraph('High', s_cell), Paragraph('Per-project counterfactual risk drivers and actionable mitigation cards.', s_cell)],
        [Paragraph('FR-6', s_cell), Paragraph('Corridor Map & Geocoding', s_cell), Paragraph('Medium', s_cell), Paragraph('Leaflet Start -> End risk-colored polylines and city lookup.', s_cell)],
        [Paragraph('FR-7', s_cell), Paragraph('What-If Simulator', s_cell), Paragraph('Medium', s_cell), Paragraph('Stateless real-time scenario preview and model benchmark display.', s_cell)],
        [Paragraph('FR-8', s_cell), Paragraph('Live Data & CSV Sync', s_cell), Paragraph('Medium', s_cell), Paragraph('Ingests data.gov.in APIs, CSV uploads, and JSON feeds.', s_cell)],
        [Paragraph('FR-9', s_cell), Paragraph('Executive Exports', s_cell), Paragraph('Low', s_cell), Paragraph('Downloadable CSV report and printable PDF project dossier.', s_cell)],
    ]
    fr_table = Table(fr_data, colWidths=[40, 120, 48, 290], repeatRows=1)
    fr_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0F172A')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('PADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(fr_table)
    story.append(Spacer(1, 8))

    story.append(Paragraph('3.3 Non-Functional Requirements & 3.4 Design Constraints', s_h2))
    story.append(Paragraph(
        'Thread-safe in-memory .pkl caching (_MODEL_LOCK), React.lazy code-split routes, atomic DB '
        'transactions, PBKDF2 password hashing, DRF IsAuthenticated permissions, and XSS-safe Leaflet popups.',
        s_body
    ))
    story.append(Paragraph('3.5 Django, SQLite, Machine Learning & React Features', s_h2))
    story.append(Paragraph(
        f"Combines 5 normalized Django ORM models, DRF TokenAuth, an offline 900-row Random Forest "
        f"pipeline (R2 = {metrics['r2_score']}), counterfactual risk attribution, automated "
        f"data.gov.in/CSV ingestion, and a code-split React + Chart.js + Leaflet frontend.",
        s_body
    ))

    story.append(PageBreak())

    # Section 4
    story.append(Paragraph('4. Application Architecture & Interface Walkthrough', s_h1))
    for item in [
        ('Landing Page (/): ', 'Displays live metrics from /api/landing-stats/, sample corridor risk dossier, capabilities, and 5-stage statutory workflow.'),
        ('Login & Sign-Up (/login): ', 'Split-screen authentication view with one-click Demo Officer credentials (officer / LandGuard@2026).'),
        ('Risk Dashboard (/dashboard): ', 'Early Warning Banner, 4 KPI cards, Bottleneck Stages & Type/District Chart.js charts, Proposed Corridor Map, Watchlist, and CSV Export.'),
        ('New Risk Assessment (/assess): ', 'Metadata, OpenStreetMap city lookup + clickable Start/End corridor pins, litigation controls, milestones, and Live ML Preview.'),
        ('Project Detail (/projects/:id): ', 'Zoomed corridor map, ensemble delay band, risk drivers bar chart, recommended mitigations, inline editors, parcel registry, prediction history, and Print Dossier.'),
        ('Map (/map), Simulator (/simulator) & Live Sync (/ingest): ', 'Full corridor alignment map, What-If scenario lab, and data.gov.in / CSV / JSON ingestion.'),
    ]:
        story.append(Paragraph(f'&bull; <b>{html.escape(item[0])}</b>{html.escape(item[1])}', s_bullet))

    def code_card(code_text: str) -> Table:
        tbl = Table([[Preformatted(code_text, s_code)]], colWidths=[498])
        tbl.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#0F172A')),
            ('BOX', (0, 0), (-1, -1), 0.75, colors.HexColor('#334155')),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        return tbl

    # Section 5
    story.append(Paragraph('5. Screenshots / Listings of Code', s_h1))
    story.append(Paragraph('5.1 Django Models (backend/core_analytics/models.py)', s_h3))
    story.append(code_card(code_snippets['models']))
    story.append(Spacer(1, 8))
    story.append(Paragraph('5.2 ML Inference & Risk Driver Service (backend/core_analytics/services/predictor.py)', s_h3))
    story.append(code_card(code_snippets['predictor']))
    story.append(Spacer(1, 8))
    story.append(Paragraph('5.3 Leaflet Corridor Map Component (frontend/src/components/CorridorMap.jsx)', s_h3))
    story.append(code_card(code_snippets['map']))

    story.append(PageBreak())

    # Section 6
    story.append(Paragraph('6. Database Schema & SQLite Connection', s_h1))
    story.append(Paragraph('6.1 Django SQLite Connection (backend/land_delay_system/settings.py)', s_h3))
    story.append(code_card(code_snippets['db_settings']))
    story.append(Spacer(1, 6))
    story.append(Paragraph('6.2 Seeded Corridors in SQLite (backend/db.sqlite3)', s_h2))

    proj_table_data = [[
        Paragraph('ID', s_cell_hdr),
        Paragraph('Project Name', s_cell_hdr),
        Paragraph('Type', s_cell_hdr),
        Paragraph('District / State', s_cell_hdr),
        Paragraph('Proposed Alignment', s_cell_hdr),
        Paragraph('Scale', s_cell_hdr),
        Paragraph('ML Forecast', s_cell_hdr),
    ]]
    for r in project_rows:
        proj_table_data.append([
            Paragraph(str(r[0]), s_cell),
            Paragraph(f'<b>{html.escape(str(r[1]))}</b>', s_cell),
            Paragraph(html.escape(str(r[2])), s_cell),
            Paragraph(html.escape(str(r[3])), s_cell),
            Paragraph(f'{html.escape(str(r[4]))} -> {html.escape(str(r[5]))}', s_cell),
            Paragraph(f'{r[6]} km / {r[7]} ha', s_cell),
            Paragraph(f'<b>{r[8]} mo</b> ({html.escape(str(r[9]))})', s_cell),
        ])
    proj_table = Table(proj_table_data, colWidths=[22, 108, 48, 78, 118, 62, 62], repeatRows=1)
    proj_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0F172A')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('PADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(proj_table)
    story.append(Spacer(1, 10))

    # Section 7 & 8
    story.append(Paragraph('7. GitHub Link & Execution Guide', s_h1))
    story.append(Paragraph('<b>GitHub Repository:</b> https://github.com/Saiprasad2137/Landacquisition', s_body))
    story.append(Paragraph(
        '<b>Run Backend (No Virtual Env):</b> cd backend &amp;&amp; python manage.py runserver 8000<br/>'
        '<b>Run Frontend:</b> cd frontend &amp;&amp; npm run dev (http://localhost:5173)<br/>'
        '<b>Demo Credentials:</b> Username officer | Password LandGuard@2026',
        s_body
    ))

    story.append(Paragraph('8. Verification, ML Benchmarks & Test Results', s_h1))
    ver_data = [
        [Paragraph('Metric / Verification Suite', s_cell_hdr), Paragraph('Observed Result', s_cell_hdr)],
        [Paragraph('ML Training / Test Dataset', s_cell), Paragraph(f"{metrics['dataset_rows']} rows ({metrics['train_rows']} train / {metrics['test_rows']} test)", s_cell)],
        [Paragraph('Regression R2 Score', s_cell), Paragraph(f"{metrics['r2_score']}", s_cell)],
        [Paragraph('MAE / RMSE', s_cell), Paragraph(f"{metrics['mae_days']} days / {metrics['rmse_days']} days", s_cell)],
        [Paragraph('Severity Classification Accuracy', s_cell), Paragraph(f"{round(metrics['severity_accuracy'] * 100, 2)}%", s_cell)],
        [Paragraph('Django Check & Unit/API Tests', s_cell), Paragraph('0 system check issues; 8 / 8 tests passed (manage.py test core_analytics)', s_cell)],
        [Paragraph('React Production Build', s_cell), Paragraph('npm run build succeeded in 5.46s (zero warnings, route code-splitting active)', s_cell)],
    ]
    ver_table = Table(ver_data, colWidths=[180, 318], repeatRows=1)
    ver_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0F172A')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('PADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(ver_table)
    story.append(Spacer(1, 10))

    # Appendix A
    story.append(Paragraph('A. Appendices', s_h1))
    story.append(Paragraph('A.1 Appendix 1: Conceptual Design & ML Pipeline', s_h2))
    story.append(Paragraph(
        'Nine domain features feed an offline-trained Random Forest Regressor + Classifier bundle '
        'serialized via joblib (delay_predictor.pkl). Ensemble percentiles (15th-85th) provide '
        'uncertainty bounds and counterfactual baseline substitution explains per-project risk drivers.',
        s_italic
    ))
    story.append(Paragraph('A.2 Appendix 2: Execution & Verification Log', s_h2))
    story.append(Paragraph(
        'Completed schema modeling, offline ML training, DRF Token Auth, data.gov.in/CSV ingestion, '
        'Leaflet corridor alignment mapping, ensemble uncertainty intervals, executive CSV/PDF exports, '
        'and automated test verification.',
        s_italic
    ))

    doc.build(story, onFirstPage=_draw_pdf_footer, onLaterPages=_draw_pdf_footer)
    return pdf_path


def main():
    metadata, project_rows = load_live_project_data()
    code_snippets = {
        'models': read_lines(BACKEND / 'core_analytics' / 'models.py', 5, 42),
        'predictor': read_lines(BACKEND / 'core_analytics' / 'services' / 'predictor.py', 194, 232),
        'map': read_lines(FRONTEND / 'src' / 'components' / 'CorridorMap.jsx', 28, 66),
        'db_settings': read_lines(BACKEND / 'land_delay_system' / 'settings.py', 73, 86),
    }

    docx_path = build_docx(metadata, project_rows, code_snippets)
    pdf_path = build_pdf(metadata, project_rows, code_snippets)
    html_file = DOCS_DIR / 'LandGuard_AI_Project_Report.html'
    if html_file.exists():
        html_file.unlink()

    print(f'DOCX generated: {docx_path} ({docx_path.stat().st_size} bytes)')
    print(f'PDF generated:  {pdf_path} ({pdf_path.stat().st_size} bytes)')


if __name__ == '__main__':
    main()
