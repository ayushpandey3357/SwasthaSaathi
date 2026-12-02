#!/usr/bin/env python3
"""Generate resume.pdf from the resume HTML styling using reportlab."""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.colors import HexColor
from reportlab.platypus import (
    BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table,
    TableStyle, ListFlowable, ListItem
)
from reportlab.lib.styles import ParagraphStyle

# ---- Palette (matches the HTML CSS) ----
NAVY = HexColor("#1b3a5c")
BLUE = HexColor("#1f5f99")
GREY = HexColor("#555555")
LINK = HexColor("#1f5f99")
TEXT = HexColor("#222222")
BORDER = HexColor("#9fb6cc")

# ---- Page geometry (A4, tight margins to fit one page) ----
PAGE_W, PAGE_H = A4
ML = MR = 14 * mm
MT = MB = 11 * mm
CONTENT_W = PAGE_W - ML - MR

# ---- Styles ----
def make_styles():
    s = {}
    s["name"] = ParagraphStyle("name", fontName="Helvetica-Bold", fontSize=20,
                               textColor=NAVY, alignment=TA_CENTER, leading=22,
                               spaceAfter=1)
    s["title"] = ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=10,
                                textColor=BLUE, alignment=TA_CENTER, leading=11,
                                spaceAfter=1)
    s["contact"] = ParagraphStyle("contact", fontName="Helvetica", fontSize=9,
                                  textColor=TEXT, alignment=TA_CENTER, leading=10.5)
    s["h2"] = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11,
                             textColor=NAVY, leading=12.5, spaceBefore=3, spaceAfter=1.5)
    s["body"] = ParagraphStyle("body", fontName="Helvetica", fontSize=9.5,
                               textColor=TEXT, leading=11.6, spaceAfter=1)
    s["tech"] = ParagraphStyle("tech", fontName="Helvetica-Oblique", fontSize=8.5,
                               textColor=GREY, leading=9.5, spaceAfter=0)
    s["links"] = ParagraphStyle("links", fontName="Helvetica-Bold", fontSize=8.5,
                                textColor=LINK, leading=10)
    s["cellL"] = ParagraphStyle("cellL", fontName="Helvetica", fontSize=9.5,
                                textColor=TEXT, leading=11.5, alignment=TA_LEFT)
    s["cellR"] = ParagraphStyle("cellR", fontName="Helvetica", fontSize=9.5,
                                textColor=TEXT, leading=11.5, alignment=TA_LEFT)
    s["boldL"] = ParagraphStyle("boldL", fontName="Helvetica-Bold", fontSize=9.5,
                                textColor=NAVY, leading=11.5, alignment=TA_LEFT)
    s["boldR"] = ParagraphStyle("boldR", fontName="Helvetica-Bold", fontSize=9.5,
                                textColor=TEXT, leading=11.5, alignment=TA_LEFT)
    s["cat"] = ParagraphStyle("cat", fontName="Helvetica-Bold", fontSize=9.5,
                              textColor=NAVY, leading=11.5, alignment=TA_LEFT)
    s["val"] = ParagraphStyle("val", fontName="Helvetica", fontSize=9.5,
                              textColor=TEXT, leading=11.5, alignment=TA_LEFT)
    s["li"] = ParagraphStyle("li", fontName="Helvetica", fontSize=9.5,
                             textColor=TEXT, leading=11.2)
    return s

ST = make_styles()

# ---- Helpers ----
def section_header(text):
    p = Paragraph(text.upper(), ST["h2"])
    t = Table([[p]], colWidths=[CONTENT_W])
    t.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, -1), 1.1, BORDER),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    return t

def row(left, right, left_style=None, right_style=None):
    ls = left_style or ST["boldL"]
    rs = right_style or ST["cellR"]
    t = Table([[Paragraph(left, ls), Paragraph(right, rs)]], colWidths=[CONTENT_W * 0.72, CONTENT_W * 0.28])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (0, 0), (0, 0), "LEFT"),
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return t

def bullets(items):
    flow = []
    for it in items:
        flow.append(ListItem(Paragraph(it, ST["li"]), leftIndent=10, value="•"))
    return ListFlowable(flow, bulletType="bullet", start="•",
                        leftIndent=13, bulletColor=TEXT, bulletFontSize=8.5)

def item_block(title_left, title_right, tech=None, points=None):
    flow = [row(title_left, title_right, ST["boldL"], ST["links"])]
    if tech:
        flow.append(Paragraph(tech, ST["tech"]))
    if points:
        flow.append(bullets(points))
    return flow

# ---- Build story ----
story = []

# Header
story.append(Paragraph("AYUSH KUMAR PANDEY", ST["name"]))
story.append(Paragraph("DEVOPS&nbsp;&nbsp;|&nbsp;&nbsp;CLOUD&nbsp;&nbsp;|&nbsp;&nbsp;LINUX&nbsp;&nbsp;|&nbsp;&nbsp;NETWORKING&nbsp;&nbsp;|&nbsp;&nbsp;PYTHON &amp; SHELL AUTOMATION", ST["title"]))
story.append(Paragraph("Lucknow, India&nbsp;&nbsp;|&nbsp;&nbsp;+91-9336338906&nbsp;&nbsp;|&nbsp;&nbsp;ayushpandey1974@gmail.com", ST["contact"]))
story.append(Paragraph('<font color="#1f5f99">LinkedIn</font>&nbsp;&nbsp;|&nbsp;&nbsp;<font color="#1f5f99">GitHub</font>&nbsp;&nbsp;|&nbsp;&nbsp;<font color="#1f5f99">Portfolio</font>', ST["contact"]))
story.append(Spacer(1, 2))

# Professional Summary
story.append(section_header("Professional Summary"))
story.append(Paragraph(
    "B.Tech Computer Science student (2027) with hands-on experience containerizing and deploying Python web applications using "
    "<b>Docker, Docker Compose, Gunicorn, and Linux</b>. Comfortable with <b>Git workflows, networking fundamentals (TCP/IP, DNS, HTTP), "
    "and security practices</b> such as hashing-based integrity checks, allow-listing, and access guardrails. Strong problem-solving "
    "foundation with 400+ DSA problems solved. Seeking a <b>Graduate Engineer Trainee (DevOps)</b> role to grow in cloud infrastructure, "
    "automation, and security operations.", ST["body"]))

# Education
story.append(section_header("Education"))
story.append(row(
    "Babu Banarasi Das Northern India Institute of Technology, Lucknow",
    "Oct 2023 – Jun 2027", ST["boldL"], ST["cellR"]))
story.append(row(
    "B.Tech, Computer Science and Engineering",
    "<b>CGPA/Percentage: 6.7</b>", ST["cellL"], ST["boldR"]))
story.append(Paragraph(
    "Relevant coursework: Computer Networks, Operating Systems, DBMS, Data Structures &amp; Algorithms, Object-Oriented Programming",
    ST["body"]))
story.append(Spacer(1, 1))
story.append(row("<b>Class XII</b> – CBSE, Kendriya Vidyalaya No.2 GKP", "2023&nbsp;&nbsp;|&nbsp;&nbsp;<b>60%</b>"))
story.append(row("<b>Class X</b> – CBSE, Kendriya Vidyalaya No.2 GKP", "2021&nbsp;&nbsp;|&nbsp;&nbsp;<b>77.8%</b>"))

# Technical Skills
story.append(section_header("Technical Skills"))
skills = [
    ("Operating Systems:", "Linux (Ubuntu, Bash CLI), Windows"),
    ("Scripting &amp; Programming:", "Python (automation, scripting), Bash/Shell, Java, C++, SQL"),
    ("DevOps &amp; Tools:", "Git/GitHub, Docker, Docker Compose, Gunicorn, Postman"),
    ("Cloud &amp; Deployment:", "Render (PaaS deployment), Databricks"),
    ("Networking:", "TCP/IP, OSI model, DNS, HTTP/HTTPS, LAN/WAN, REST APIs, client-server architecture"),
    ("Security Fundamentals:", "SHA-256 hashing &amp; integrity verification, allow-listing, sensitive-path filtering, input validation"),
    ("Backend &amp; Databases:", "Flask, FastAPI, Django; PostgreSQL, MySQL, SQLite, MongoDB"),
    ("Other:", "scikit-learn, PyTorch, OpenCV, Pandas, NumPy"),
]
skill_rows = [[Paragraph(c, ST["cat"]), Paragraph(v, ST["val"])] for c, v in skills]
skill_tbl = Table(skill_rows, colWidths=[CONTENT_W * 0.27, CONTENT_W * 0.73])
skill_tbl.setStyle(TableStyle([
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("LEFTPADDING", (0, 0), (-1, -1), 0),
    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ("TOPPADDING", (0, 0), (-1, -1), 0),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
]))
story.append(skill_tbl)

# Experience
story.append(section_header("Experience"))
story.extend(item_block(
    "Infosys Springboard Virtual Internship – AI Domain",
    'Nov 2025 – Jan 2026 &nbsp; <font color="#1f5f99">GitHub</font> | <font color="#1f5f99">Demo</font>',
    points=[
        "Built and deployed <b>EcoPackAI</b>, a Flask + PostgreSQL web application exposing REST endpoints that rank packaging materials by cost, CO<sub>2</sub> impact, strength, and recyclability.",
        "Managed source code with Git/GitHub, configured database connectivity, and hosted a live demo.",
        "Processed a 500-material dataset and trained Random Forest models, evaluated with MAE, RMSE, and R².",
    ]))

# Projects
story.append(section_header("Projects"))
story.extend(item_block(
    "KrishiMitr – Containerized Multi-Service Application",
    '<font color="#1f5f99">GitHub</font> | <font color="#1f5f99">Demo</font>',
    tech="Tech: Docker, Docker Compose, FastAPI, React, Linux",
    points=[
        "Containerized a <b>multi-service application</b> (React frontend + FastAPI backend) and orchestrated it with <b>Docker Compose</b> for reproducible deployment.",
        "Built REST endpoints integrating ML inference and an external live-weather API; handled inter-service networking and environment configuration.",
    ]))
story.extend(item_block(
    "VideoAuthenticator – Production Deployment on Cloud PaaS",
    '<font color="#1f5f99">GitHub</font> | <font color="#1f5f99">Demo</font>',
    tech="Tech: Django, Gunicorn, Render, Linux, SHA-256, OpenCV",
    points=[
        "Deployed a Django application to the cloud using the <b>Gunicorn WSGI server on Render</b>, with production environment configuration.",
        "Implemented <b>SHA-256 file fingerprinting</b> for integrity verification and duplicate detection of uploaded media.",
        "Built frame-level video analysis (FFT, noise residuals, blur metrics) to generate anomaly scores and verdicts.",
    ]))
story.extend(item_block(
    "Madhav-AI – Secure Automation Assistant with Git Integration",
    '<font color="#1f5f99">GitHub</font>',
    tech="Tech: Python, Git, Ollama (Qwen2.5), DuckDuckGo",
    points=[
        "Built a Python automation assistant that runs <b>Git operations</b> (staging, commits, pushes) and web/media tools through an <b>allow-listed command routing</b> layer.",
        "Added <b>security guardrails</b>: sensitive-path filtering to prevent committing secrets, plus mandatory confirmation before repository changes.",
    ]))
story.extend(item_block(
    "Scholarship Intelligence Crawler – Automated Monitoring Pipeline",
    '<font color="#1f5f99">Demo</font>',
    tech="Tech: Python, Requests, BeautifulSoup, SQLite, Streamlit",
    points=[
        "Built an automated crawl → extract → verify pipeline that monitors web sources and flags unavailable or uncertain listings for review.",
        "Implemented <b>SHA-256 change detection</b> with SQLite history logging to track content changes (29 verified records in current snapshot).",
    ]))

# Certifications
story.append(section_header("Certifications"))
story.append(bullets([
    "Databricks Academy: Fundamentals Accreditation (2026); Get Started with Data Engineering",
    "Infosys Springboard: AI/ML",
]))

# Achievements
story.append(section_header("Achievements"))
story.append(bullets([
    "Solved 400+ DSA problems across LeetCode and GeeksforGeeks.",
    "Secured 3rd place in the INVEDX Coding Competition at BBDNIIT.",
]))

# ---- Document ----
doc = BaseDocTemplate(
    "resume.pdf", pagesize=A4,
    leftMargin=ML, rightMargin=MR, topMargin=MT, bottomMargin=MB,
    title="Ayush Kumar Pandey - Resume", author="Ayush Kumar Pandey",
)
frame = Frame(ML, MB, CONTENT_W, PAGE_H - MT - MB, id="main",
              leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
doc.addPageTemplates([PageTemplate(id="all", frames=[frame])])
doc.build(story)
print("PDF generated: resume.pdf")
