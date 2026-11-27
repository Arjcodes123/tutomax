"""Rebuild the SRS from the original v1.0 PDF and apply the v1.1 amendments (Change Request CR-01).

Usage: python build_srs.py
Writes reference/Tutomax_SRS_v1.1.docx and reference/SRS_text_v1.1.txt. The v1.0 files are never modified.
Changed or new text is highlighted in the .docx so a reader can find every amendment.
"""
import io
import re
from pathlib import Path

import fitz
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

REF = Path(__file__).resolve().parents[2] / "reference"


def parse(pdf):
    """Turn the PDF into a list of blocks: ['h0'|'h1'|'h2'|'sub'|'p'|'b'|'bullet', text], ['table', rows], ['img', bytes]."""
    out = []
    table = None  # {'cols': [x...], 'rows': [...], 'last_y': y}
    for page in pdf:
        items = []
        for blk in page.get_text("dict")["blocks"]:
            for line in blk.get("lines", []):
                spans = [s for s in line["spans"] if s["text"].strip()]
                if spans:
                    items.append((line["bbox"][1], line["bbox"][0], spans))
        for info in page.get_image_info(xrefs=True):
            items.append((info["bbox"][1], info["bbox"][0], info["xref"]))
        items.sort(key=lambda i: (round(i[0]), i[1]))
        prev_y = None
        if table:
            table["last_y"] = None  # new page
        for y, x, spans in items:
            if isinstance(spans, int):
                out.append(["img", pdf.extract_image(spans)["image"]])
                table = None
                continue
            text = "".join(s["text"] for s in spans).strip()
            font, size = spans[0]["font"], round(spans[0]["size"], 1)
            if font.startswith("Carlito-Bold") and size == 10.5:  # table header cell
                if table and table.get("building_header") == round(y):
                    table["cols"].append(x)
                    table["header"].append(text)
                    continue
                table = {"cols": [x], "header": [text], "building_header": round(y), "last_y": None}
                continue
            if table and x >= 74:
                if "rows" not in table:
                    header = table["header"]
                    prev = next((b for b in reversed(out) if b[0] not in ("skip",)), None)
                    if prev and prev[0] == "table" and prev[1][0] == header:
                        table["rows"] = prev[1]
                    else:
                        table["rows"] = [header]
                        out.append(["table", table["rows"]])
                rows = table["rows"]
                col = max(i for i, c in enumerate(table["cols"]) if x >= c - 3)
                last = table["last_y"]
                continuation = len(rows) > 1 and ((last is None and col != 0) or (last is not None and y - last < 16))
                if not continuation:
                    rows.append([""] * len(table["cols"]))
                cell = rows[-1][col]
                rows[-1][col] = (cell + " " + text).strip() if cell else text
                table["last_y"] = y
                continue
            table = None
            if font.startswith("Carlito"):
                kind = "h0" if size >= 17 else "h1" if size >= 13.5 else "h2" if size >= 12.5 else "p"
            elif "Italic" in font:
                kind = "sub"
            elif "Bold" in font and len(spans) == 1:
                kind = "b"
            else:
                kind = "p"
            if re.match(r"^[•▪·]", text):
                out.append(["bullet", text[1:].strip()])
            elif x > 80 and kind == "p" and out and out[-1][0] == "bullet":
                if prev_y is not None and y - prev_y < 15 and not text[:1].isupper():
                    out[-1][1] += " " + text
                else:
                    out.append(["bullet", text])
            elif x > 80 and kind == "p":
                out.append(["bullet", text])
            elif kind in ("p", "sub") and out and out[-1][0] == kind and prev_y is not None and y - prev_y < 15:
                out[-1][1] += " " + text
            elif kind in ("p", "sub") and out and out[-1][0] == kind and prev_y is None and not out[-1][1].endswith("."):
                out[-1][1] += " " + text
            else:
                out.append([kind, text])
            prev_y = y
    for b in out:
        if b[0] != "img" and b[0] != "table":
            b[1] = b[1].replace("FR- ", "FR-").replace("multi- ", "multi-")
        if b[0] == "table":
            for r in b[1]:
                r[:] = [c.replace("FR- ", "FR-") for c in r]
            for r in b[1]:
                r[0] = r[0].replace("ParentStudentLin k", "ParentStudentLink")
        elif b[0] == "bullet":
            b[1] = b[1].lstrip("•· ").strip()
    return [b for b in out if b[0] == "img" or b[1] not in ("", "•")]


# ---------------------------------------------------------------- amendments (v1.1)
class New(str):
    """Marks text that is new or changed in v1.1."""


def find(blocks, kind, start):
    for i, b in enumerate(blocks):
        if b[0] == kind and b[1].startswith(start):
            return i
    raise SystemExit(f"anchor not found: {kind} {start!r}")


def row(blocks, key, col=0, nth=0):
    hits = [(t, i) for b in blocks if b[0] == "table" for t in [b[1]] for i, r in enumerate(t) if i and r[col] == key]
    if len(hits) <= nth:
        raise SystemExit(f"row not found: {key!r}")
    return hits[nth]


def set_cell(blocks, key, col, value, key_col=0):
    for n in range(20):
        t, i = row(blocks, key, key_col, n)
        if len(t[i]) > col:
            break
    t[i][col] = New(value)


def add_rows(blocks, after_key, rows, key_col=0, nth=0):
    t, i = row(blocks, after_key, key_col, nth)
    t[i + 1:i + 1] = [[New(c) for c in r] for r in rows]


def amend(blocks):
    sub = find(blocks, "sub", "Tutoring Academy Management Platform")
    blocks[sub + 1:sub + 1] = [
        ["b", New("Version 1.1, 26 November 2026")],
        ["table", [["Version", "Date", "Change", "Requirements affected"],
                   ["1.0", "Sprint 1", "Original specification", "All"],
                   [New("1.1"), New("26 Nov 2026"),
                    New("Change Request CR-01: tutors may sign up with an academy code and are approved or rejected by "
                        "the Academy Admin; every tutor provides a LinkedIn profile. Changes are highlighted."),
                    New("1.2, 2.2, 2.3, FR-1.3, FR-1.4, FR-1.8 to FR-1.12, FR-8.1, 4.2, 5, NFR-14, UC-1, UC-11, UC-12")]]],
    ]
    i = find(blocks, "bullet", "Role-based accounts")
    j = i
    while "onboarding" not in blocks[j][1]:
        j += 1
    blocks[i:j + 1] = [["bullet", New("Role-based accounts for academy admin, tutor, parent and student, with "
                                      "invitation-based onboarding, and tutor sign-up with an academy code that the "
                                      "Academy Admin approves or rejects")]]

    set_cell(blocks, "Tutor", 3, "Join an academy by invitation or sign-up; simple attendance and grade entry; own "
                                 "schedule and roster")
    i = find(blocks, "bullet", "Business rules")
    j = i + 1
    while j < len(blocks) and blocks[j][0] == "bullet" and "invitation flow" not in blocks[j - 1][1]:
        blocks[i][1] += " " + blocks[j][1]
        del blocks[j]
    blocks[i][1] = New(blocks[i][1].replace(
        "sends invitations;",
        "sends invitations; only an Academy Admin of an academy approves or rejects tutor sign-up requests for it;"))

    set_cell(blocks, "FR-1.3", 1, "Only an Academy Admin shall be able to invite tutors, parents and students. In "
             "addition, a tutor may request to join an academy by signing up with that academy's code (FR-1.9). "
             "Parents, students, Academy Admins and Platform Admins shall not be able to sign up themselves.")
    set_cell(blocks, "FR-1.4", 1, "Each invitation shall attach the invited user to the correct academy and role (and to "
             "the correct class or child where applicable). Each sign-up request shall be attached to the academy that "
             "owns the code entered, with the role Tutor; the applicant shall not be able to choose a role.")
    add_rows(blocks, "FR-1.7", [
        ["FR-1.8", "The system shall assign each academy a unique academy code when the academy is onboarded. The code "
                   "shall be 8 characters generated with a cryptographically secure random generator from an alphabet "
                   "without look-alike characters (no 0, O, 1, I or L), and shall be accepted in upper or lower case."],
        ["FR-1.9", "A tutor shall be able to sign up with full name, email, password, LinkedIn profile and academy code, "
                   "and verify the email with a one-time code. If the academy code is not valid (wrong, replaced, or of a "
                   "suspended academy) the system shall say so and create no account. If it is valid, the system shall "
                   "tell the applicant that the application will be accepted or rejected by the academy."],
        ["FR-1.10", "A signed-up tutor shall remain pending, with no access to the tutor portal or to any academy data, "
                    "until approved. Before approval the system shall not reveal the academy's name or any other detail "
                    "of the academy on any screen, message or response sent to the applicant."],
        ["FR-1.11", "An Academy Admin shall be able to view, approve and reject pending tutor requests for their own "
                    "academy, and to view and regenerate the academy code. Regenerating shall stop the old code working "
                    "at once. The applicant shall be told the decision by email; a rejected request leaves no account."],
        ["FR-1.12", "Every tutor shall provide a LinkedIn profile address, at sign-up or when accepting an invitation. "
                    "The system shall check that it is a LinkedIn profile address and shall show it to the Academy Admin "
                    "of the tutor's academy."],
    ])
    set_cell(blocks, "FR-8.1", 1, "A Platform Admin shall be able to onboard, view and manage academies (each with its "
             "own Academy Admin and academy code) and users across all academies.")
    set_cell(blocks, "Academy", 1, "id, name, currency, tax_rate, join_code (unique)")
    users = next(b[1] for b in blocks if b[0] == "table" and b[1][0][0] == "Entity")
    next(r for r in users if r[0] == "User")[1] = New("id, academy_id (null for Platform Admin), role, name, email, "
                                                      "password_hash, status (pending or active), linkedin_url (tutors)")
    img = next(i for i, b in enumerate(blocks) if b[0] == "img")
    end = next(i for i in range(img, len(blocks)) if blocks[i][0] == "h1")
    blocks.insert(end, ["sub", New("The diagram dates from v1.0. The v1.1 attributes (Academy.join_code, "
                                       "User.status, User.linkedin_url) are listed in the data dictionary above; no "
                                       "relationship changed.")])
    add_rows(blocks, "Class and Tutor Setup", [
        ["", "Join Requests", "Approve or reject tutor sign-ups, see their LinkedIn profile, view and "
                                           "regenerate the academy code"]], key_col=1)
    add_rows(blocks, "My Schedule", [
        ["", "Sign Up", "Join an academy with its code and a LinkedIn profile"],
        ["", "Waiting for Approval", "Shown to a pending tutor; names no academy"]], key_col=1)
    # sign-up screens read first in the Tutor portal
    t, i = row(blocks, "My Schedule", 1)
    t.insert(i, t.pop(i + 1))
    t.insert(i + 1, t.pop(i + 2))
    add_rows(blocks, "NFR-13", [
        ["NFR-14", "Security", "Tutor sign-up attempts shall be rate limited so that academy codes cannot be found by "
                               "repeated guessing."]])
    set_cell(blocks, "Main flow", 1, "1. Admin enters the invitee's name, email and role. 2. System sends an invitation "
             "link. 3. Invitee opens the link and sets a password; a tutor also enters a LinkedIn profile. 4. System "
             "creates the account under the admin's academy with that role.")
    uc = [
        ("UC-11: Tutor Signs Up with an Academy Code", [
            ["Actor", "Tutor (not yet a user)"],
            ["Precondition", "The tutor has received an academy code from an academy."],
            ["Main flow", "1. Tutor opens Sign Up. 2. Tutor enters name, email, password, LinkedIn profile and academy "
                          "code. 3. System accepts the code and says the application will be accepted or rejected by "
                          "the academy. 4. Tutor enters the one-time code sent by email. 5. System creates a pending "
                          "account and shows Waiting for Approval, without naming the academy."],
            ["Alternative flow", "Invalid academy code: system says the code is not valid and creates nothing. Email "
                                 "already registered: the screen looks the same as a success, no account is created and "
                                 "the owner of the email is notified."],
            ["Postcondition", "A pending request is visible to that academy's Academy Admin only."]]),
        ("UC-12: Approve or Reject a Tutor Request", [
            ["Actor", "Academy Admin"],
            ["Precondition", "Admin is logged in; a pending request exists for the admin's academy."],
            ["Main flow", "1. Admin opens Join Requests. 2. Admin reviews the name, email and LinkedIn profile. 3. "
                          "Admin approves. 4. System activates the account and emails the tutor."],
            ["Alternative flow", "Admin rejects: system removes the pending account and sends an email that does not "
                                 "name the academy."],
            ["Postcondition", "The tutor can use the tutor portal, or no account exists and the email can be used "
                              "again."]]),
    ]
    for title, rows in uc:
        blocks.append(["h2", New(title)])
        blocks.append(["table", [["Field", "Description"]] + [[New(a), New(b)] for a, b in rows]])
    return blocks


# ---------------------------------------------------------------- writers
def shade(cell, color):
    pr = cell._tc.get_or_add_tcPr()
    el = OxmlElement("w:shd")
    el.set(qn("w:val"), "clear")
    el.set(qn("w:fill"), color)
    pr.append(el)


def to_docx(blocks, path):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Inches(1)
    base = doc.styles["Normal"]
    base.font.name, base.font.size = "Cambria", Pt(11)
    for style, size, color in (("Title", 18, "17365D"), ("Heading 1", 14, "365F91"), ("Heading 2", 13, "4F81BD")):
        s = doc.styles[style]
        s.font.name, s.font.size = "Calibri", Pt(size)
        s.font.color.rgb = RGBColor.from_string(color)
        s.element.rPr.rFonts.set(qn("w:asciiTheme"), "Calibri") if False else None
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            s.element.rPr.rFonts.attrib.pop(qn(a), None)

    def run(par, text, **kw):
        r = par.add_run(str(text))
        for k, v in kw.items():
            setattr(r, k, v)
        if isinstance(text, New):
            r.font.highlight_color = 7  # yellow
        return r

    for kind, val in blocks:
        if kind in ("h0", "h1", "h2"):
            run(doc.add_paragraph(style={"h0": "Title", "h1": "Heading 1", "h2": "Heading 2"}[kind]), val)
        elif kind == "sub":
            run(doc.add_paragraph(), val, italic=True)
        elif kind == "b":
            run(doc.add_paragraph(), val, bold=True)
        elif kind == "bullet":
            run(doc.add_paragraph(style="List Bullet"), val)
        elif kind == "p":
            run(doc.add_paragraph(), val)
        elif kind == "img":
            doc.add_picture(io.BytesIO(val), width=Inches(6.4))
        elif kind == "table":
            n = len(val[0])
            tb = doc.add_table(rows=len(val), cols=n)
            tb.style = "Table Grid"
            tb.autofit = False
            widths = {2: [1.15, 5.35], 3: [1.5, 1.9, 3.1], 4: [1.1, 1.8, 1.3, 2.3]}[n]
            if val[0][0] == "Version":
                widths = [0.75, 0.95, 3.0, 1.8]
            for i, r in enumerate(val):
                for j, c in enumerate(r):
                    cell = tb.cell(i, j)
                    cell.width = Inches(widths[j])
                    p = cell.paragraphs[0]
                    rr = run(p, c, bold=(i == 0 or j == 0))
                    rr.font.size = Pt(10)
                    if i == 0:
                        shade(cell, "DCE6F2")
            head = tb.rows[0]._tr.get_or_add_trPr()
            rep = OxmlElement("w:tblHeader")
            head.append(rep)
            doc.add_paragraph()
    doc.save(path)


def to_text(blocks, path):
    lines = []
    for kind, val in blocks:
        if kind == "table":
            lines += [" | ".join(str(c) for c in r) for r in val] + [""]
        elif kind == "img":
            lines.append("[Figure: entity relationship diagram]")
        elif kind == "bullet":
            lines.append(f"- {val}")
        elif kind in ("h0", "h1", "h2"):
            lines += ["", ("#" * (int(kind[1]) + 1)) + " " + val]
        else:
            lines.append(str(val))
    path.write_text("\n".join(lines) + "\n", encoding="utf8")


if __name__ == "__main__":
    pdf = fitz.open(REF / "Tutomax SRS.pdf")
    blocks = amend(parse(pdf))
    to_docx(blocks, REF / "Tutomax_SRS_v1.1.docx")
    to_text(blocks, REF / "SRS_text_v1.1.txt")
    print("ok", len(blocks), "blocks")
