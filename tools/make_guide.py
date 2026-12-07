#!/usr/bin/env python3
"""
Build the user's manual:

    python tools/shoot.py        (first, to refresh the screenshots; serve the folder on 8490)
    python tools/make_guide.py

Writes "Locate Users Manual.docx" in the project folder, then uses LibreOffice (if installed)
to make the .doc and .pdf copies. Needs python-docx and Pillow. The helpers are those of
Sea-Swell-Surf's manual builder.
"""
import os
import re
import subprocess
from datetime import date

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
SCREENS = os.path.join(HERE, "screens")
OUT = os.path.join(ROOT, "Locate Users Manual.docx")
SOFFICE = r"C:\Program Files\LibreOffice\program\soffice.exe"

NAVY = RGBColor(0x0A, 0x2A, 0x4A)
TEAL = RGBColor(0x0E, 0x7C, 0x72)
GREY = RGBColor(0x55, 0x5F, 0x6B)
FONT = "Arial"

doc = Document()

# ── page and styles ──────────────────────────────────────────────────────────
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.left_margin = sec.right_margin = Inches(1)
sec.top_margin = sec.bottom_margin = Inches(0.9)


def style(name, size, bold=False, color=None, before=0, after=6, keep=False):
    s = doc.styles[name]
    s.font.name = FONT
    s.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    s.font.size = Pt(size)
    s.font.bold = bold
    s.font.italic = False
    if color is not None:
        s.font.color.rgb = color
    pf = s.paragraph_format
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    pf.keep_with_next = keep
    return s


style("Normal", 11, after=6).paragraph_format.line_spacing = 1.12
style("Title", 28, bold=True, color=NAVY, after=4)
style("Subtitle", 14, color=TEAL, after=18)
style("Heading 1", 18, bold=True, color=NAVY, before=18, after=8, keep=True)
style("Heading 2", 14, bold=True, color=TEAL, before=14, after=6, keep=True)
style("Heading 3", 12, bold=True, color=NAVY, before=10, after=4, keep=True)
style("List Bullet", 11, after=3)
style("Caption", 9, color=GREY, after=10)


def para(text="", bold_lead=None, style_name=None, align=None, after=None, italic=False, color=None):
    p = doc.add_paragraph(style=style_name)
    if bold_lead:
        p.add_run(bold_lead).bold = True
    r = p.add_run(text)
    r.italic = italic
    if color is not None:
        r.font.color.rgb = color
    if align is not None:
        p.alignment = align
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    return p


def h1(text):
    return doc.add_heading(text, level=1)


def h2(text):
    return doc.add_heading(text, level=2)


def bullets(items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        if isinstance(item, tuple):
            p.add_run(item[0]).bold = True
            p.add_run(item[1])
        else:
            p.add_run(item)


def steps(items):
    """Numbered steps, typed out so every list starts again at 1."""
    for i, item in enumerate(items, 1):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent, pf.first_line_indent = Inches(0.35), Inches(-0.3)
        pf.space_after = Pt(4)
        pf.tab_stops.add_tab_stop(Inches(0.35))
        p.add_run(f"{i}.").bold = True
        p.add_run("\t")
        if isinstance(item, tuple):
            p.add_run(item[0]).bold = True
            p.add_run(item[1])
        else:
            p.add_run(item)


def shade(cell, hex_fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tc_pr.append(shd)


def cell_margins(table, top=70, bottom=70, left=110, right=110):
    mar = OxmlElement("w:tblCellMar")
    for side, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    table._tbl.tblPr.append(mar)


def no_split(row):
    cant = OxmlElement("w:cantSplit")
    cant.set(qn("w:val"), "true")
    row._tr.get_or_add_trPr().append(cant)


def note(text, lead="Note: ", fill="FFF4D6"):
    """A shaded one-cell box for warnings and tips."""
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    cell_margins(t, 90, 90, 140, 140)
    c = t.rows[0].cells[0]
    c.width = Inches(6.5)
    fix_widths(t, [6.5])
    shade(c, fill)
    p = c.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.add_run(lead).bold = True
    p.add_run(text)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def warning(text, lead="Warning: "):
    note(text, lead, fill="F8D7D3")


def fix_widths(t, widths):
    """Column widths that LibreOffice honours too: the table grid, a fixed layout and the
    total table width, not only each cell's width."""
    for i, w in enumerate(widths):
        t.columns[i].width = Inches(w)
    grid = t._tbl.tblGrid
    for i, gc in enumerate(grid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths[i] * 1440)))
    pr = t._tbl.tblPr
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    pr.append(lay)
    tw = pr.find(qn("w:tblW"))
    if tw is None:
        tw = OxmlElement("w:tblW")
        pr.append(tw)
    tw.set(qn("w:w"), str(int(sum(widths) * 1440)))
    tw.set(qn("w:type"), "dxa")


def table(headers, rows, widths, fills=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    cell_margins(t)
    for i, text in enumerate(headers):
        c = t.rows[0].cells[i]
        c.width = Inches(widths[i])
        shade(c, "0A2A4A")
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(text)
        r.bold = True
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for n, row in enumerate(rows):
        new_row = t.add_row()
        no_split(new_row)
        cells = new_row.cells
        for i, text in enumerate(row):
            cells[i].width = Inches(widths[i])
            if fills and fills[n] and i == 0:
                shade(cells[i], fills[n])
            elif n % 2:
                shade(cells[i], "F1F5F9")
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(text)
            if i == 0:
                r.bold = True
    hdr = OxmlElement("w:tblHeader")
    hdr.set(qn("w:val"), "true")
    t.rows[0]._tr.get_or_add_trPr().append(hdr)
    fix_widths(t, widths)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def figure(name, caption, width=6.5, crop=None):
    """One screenshot, full width, caption underneath; crop = (left, top, right, bottom) px."""
    src = os.path.join(SCREENS, name + ".jpg")
    if crop:
        img = Image.open(src).crop(crop)
        src = os.path.join(SCREENS, f"_crop_{name}.jpg")
        img.save(src, quality=92)
    t = doc.add_table(rows=2, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    p = t.rows[0].cells[0].paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(src, width=Inches(width))
    cp = t.rows[1].cells[0].paragraphs[0]
    cp.style = doc.styles["Caption"]
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.add_run(caption)
    for row in t.rows:
        no_split(row)


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def add_field(paragraph, instr):
    run = paragraph.add_run()
    for kind, text in (("begin", None), (None, instr), ("end", None)):
        if kind:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        run._r.append(el)
    return run


# footer: title on the left, page number on the right
fp = sec.footer.paragraphs[0]
fp.paragraph_format.tab_stops.add_tab_stop(Inches(6.5), alignment=2)
r = fp.add_run("Locate \u2013 User\u2019s Manual\tPage ")
r.font.size = Pt(9)
r.font.color.rgb = GREY
add_field(fp, "PAGE").font.size = Pt(9)



def phones(items, width=None):
    """Two or three phone screenshots side by side, each with its caption: [(name, caption), ...]."""
    items = list(items)
    width = width or (2.55 if len(items) <= 2 else 1.95)
    t = doc.add_table(rows=2, cols=len(items))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, (name, caption) in enumerate(items):
        p = t.rows[0].cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(os.path.join(SCREENS, name + ".jpg"), width=Inches(width))
        cp = t.rows[1].cells[i].paragraphs[0]
        cp.style = doc.styles["Caption"]
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.add_run(caption)
    for row in t.rows:
        no_split(row)
    fix_widths(t, [6.5 / len(items)] * len(items))
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def phone(name, caption, width=2.7):
    figure(name, caption, width=width)



URL = "https://jlblan2.github.io/locate/"
VERSION = re.search(r"VERSION = '([^']+)'", open(os.path.join(ROOT, "js", "app.js"), encoding="utf-8").read()).group(1)

# ── title page ───────────────────────────────────────────────────────────────
for _ in range(2):
    doc.add_paragraph()
doc.add_paragraph("Locate", style="Title")
doc.add_paragraph("User’s Manual for computers and phones", style="Subtitle")
para(f"Version {VERSION}. Manual dated {date.today().strftime('%B %d, %Y').replace(' 0', ' ')}", color=GREY)
para("Web address: " + URL)
para("")
para("Locate finds a place on the map from either a latitude and longitude or a street address, "
     "and tells you both:")
bullets([
    ("Type a latitude/longitude ", "and Locate shows the spot on the map and gives its street address."),
    ("Type a street address ", "and Locate shows it on the map and gives its latitude and longitude."),
    ("Tap or click anywhere on the map ", "to get that spot’s position and address."),
])
para("Positions are shown the way you choose: decimal degrees, degrees and decimal minutes, or "
     "degrees, minutes and seconds. You can type a position in any of the three.")
para("Locate is one app for every device: Windows, Mac and Linux computers, iPhones, iPads and "
     "Android phones. It runs in the web browser and can be installed like an ordinary app.")
para("")
warning("Locate is an aid. Addresses and positions come from public map data that can be wrong "
        "or out of date, and the address for a point is only the nearest one known. Do not rely "
        "on it alone for navigation, search and rescue or emergencies: check against charts, "
        "GPS and official sources.")

page_break()

# ── contents ─────────────────────────────────────────────────────────────────
h1("Contents")
for line in [
    "1.  Installing Locate",
    "2.  The screen at a glance",
    "3.  Finding a latitude/longitude",
    "4.  Finding a street address",
    "5.  Tapping the map, moving the pin, and your own location",
    "6.  The map: zooming, street map and satellite",
    "7.  The result card: copying and opening in Google Maps or Google Earth",
    "8.  Settings",
    "9.  Using it with no signal",
    "10. Where the information comes from, and limits",
    "11. Troubleshooting",
]:
    para(line, after=2)

page_break()

# ── 1 ────────────────────────────────────────────────────────────────────────
h1("1.  Installing Locate")
para("Locate is a web app. It does not come from the App Store or Google Play. You open its web "
     "page once and install it, and from then on it opens from its own icon like any other app. "
     "Do this where you have a good internet connection. You can also simply use it in the "
     "browser without installing it.")
h2("iPhone or iPad")
steps([
    ("Open Safari ", "and go to " + URL),
    ("Tap the Share button ", "(the square with an arrow pointing up). On an iPhone it is at the "
     "bottom of the screen; on an iPad, at the top."),
    ("Tap “Add to Home Screen”. ", "If you do not see it, scroll to the bottom of the list, tap "
     "“Edit Actions…” and add it."),
    ("Tap “Add” ", "(top right), close Safari, and open Locate from its new icon."),
])
h2("Android phone or tablet")
steps([
    ("Open Chrome ", "and go to " + URL),
    ("Tap the menu ", "(three dots, top right)."),
    ("Tap “Install app” or “Add to Home screen”, ", "then “Install”."),
    ("Open Locate ", "from its icon on the Home screen or in the app drawer."),
])
para("Samsung Internet: tap the menu (three lines, bottom right), then “Add page to”, then "
     "“Home screen”.")
h2("Windows, Mac or Linux computer")
steps([
    ("Open Chrome or Microsoft Edge ", "and go to " + URL),
    ("Click the install icon ", "at the right-hand end of the address bar (a small screen with a "
     "down arrow), or open the browser menu and choose “Install Locate” (Edge: Apps, Install "
     "this site as an app)."),
    ("Click “Install”. ", "Locate opens in its own window and gets an entry in the Start menu, "
     "the Dock or the applications list."),
])
para("On a Mac with Safari (macOS Sonoma or later): File menu, “Add to Dock”. Firefox cannot "
     "install web apps, but Locate works in a normal Firefox tab.")
h2("The first time you open it")
phones([("disclaimer", "The disclaimer, shown once."),
        ("first", "Ready: type an address or a position.")])
bullets([
    ("Read the disclaimer and tap ", "“I understand and accept”. It is asked only once on each "
     "device. You can read it again from Settings."),
    ("Then type an address or a position ", "in the box at the top (sections 3 and 4). Locate "
     "remembers the last place and shows it again next time."),
    ("On an iPhone, always open Locate from its icon. ", "The icon and Safari keep separate "
     "settings."),
])
h2("Updates and removing it")
bullets([
    ("Updates ", "come by themselves: when Locate is opened with an internet connection it picks "
     "up any new version and reloads. The version number is at the bottom of Settings."),
    ("To remove it: ", "iPhone, press and hold the icon, then Remove App, Delete App. Android, "
     "press and hold the icon, then Uninstall. Computer, open Locate, then the three-dot menu "
     "in its title bar, Uninstall."),
])

page_break()

# ── 2 ────────────────────────────────────────────────────────────────────────
h1("2.  The screen at a glance")
phone("ddm", "A position typed in degrees and decimal minutes: Ponce de Leon Inlet Lighthouse, Florida.", width=3.0)
table(["Part", "What it is for"], [
    ["Search box (top)", "Type an address or a latitude/longitude and tap Find (or press Enter). "
                         "The line under it shows an example in your chosen format."],
    ["◎ button", "Goes to where you are now (section 5)."],
    ["⚙ button", "Settings: position format, decimal places, the manual and the disclaimer (section 8)."],
    ["Map", "Zoom and pan freely. The pin marks the place found. Tap the map to locate another "
            "spot; drag the pin to move it. The layers button (top right) switches between the "
            "street map and satellite pictures (section 6)."],
    ["Result card", "The latitude and longitude in your chosen format, the street address, and "
                    "buttons to copy, share, or open the place in Google Maps or Google Earth "
                    "(section 7). × hides the card; “Show details” brings it back."],
], [1.6, 4.9])
para("On a computer or tablet the result card sits in the top-left corner of the map instead of "
     "at the bottom:")
figure("desktop", "Locate on a computer: an address search for the Ponce de Leon Inlet Lighthouse.", width=6.5)

page_break()

# ── 3 ────────────────────────────────────────────────────────────────────────
h1("3.  Finding a latitude/longitude")
para("Type the latitude first and then the longitude, and tap Find. Locate puts the pin on the "
     "spot, zooms in, and looks up the nearest street address. The three formats below are all "
     "accepted, whichever one is chosen in Settings; the result is always shown in the format "
     "chosen in Settings.")
h2("The three formats")
table(["Format", "What it looks like", "Ways you can type it"], [
    ["Decimal degrees (DD)", "29.08050° N\n80.92770° W",
     "29.0805, -80.9277\n29.0805 N 80.9277 W\nN 29.0805 W 80.9277"],
    ["Degrees and decimal minutes (DDM)", "29° 04.830' N\n80° 55.662' W",
     "29 04.830 N 80 55.662 W\nN29 04.83 W080 55.662\n29 4.83, -80 55.662"],
    ["Degrees, minutes and seconds (DMS)", "29° 04' 49.8\" N\n80° 55' 39.7\" W",
     "29°04'49.8\"N 80°55'39.7\"W\n29 04 49.8 N, 80 55 39.7 W\n29-04-49.8N 080-55-39.7W"],
], [1.7, 1.7, 3.1])
phones([("dd", "Decimal degrees."), ("ddm", "Degrees, decimal minutes."), ("dms", "Degrees, minutes, seconds.")])
para("All three examples are the same place, so all three give the same pin and the same address.")
h2("Rules for typing a position")
bullets([
    ("North/South and East/West: ", "put N, S, E or W before or after each number, or use a "
     "minus sign for South and West (−80.9277 is 80.9277° W). Leave them out and the numbers "
     "are taken as North and East."),
    ("Latitude first. ", "If you use letters you can give longitude first (80 55.662 W 29 04.830 N); "
     "the letters tell Locate which is which."),
    ("Symbols are optional. ", "°, ', \", the letters d, m, s, and words such as deg, min, "
     "North and West can all be typed or left out. Spaces, commas and dashes separate the numbers."),
    ("Only the last number of each value may have decimals: ", "29 04.83 is fine; 29.5 04 is not."),
    ("Minutes and seconds ", "must be less than 60."),
    ("When there are no letters and the two values have different numbers of parts, ",
     "put a comma between latitude and longitude, e.g. 29 4 49.8, -80 55.66."),
])
phones([("error", "A mistake gets a message, not a wrong answer."),
        ("others", "“Other formats” shows the position all ways.")])
para("Tap “Other formats” on the result card to see the same position in the other two formats "
     "and as plain signed decimals (29.080500, -80.927700), which most other programs accept.")

page_break()

# ── 4 ────────────────────────────────────────────────────────────────────────
h1("4.  Finding a street address")
para("Type the address and tap Find. Locate puts the pin on it and shows its latitude and "
     "longitude, with the address as the map service knows it.")
phones([("list", "Several matches: pick one from the list."),
        ("address", "The chosen place, with its position.")])
bullets([
    ("Give the town and state ", "(or country) as well as the street, e.g. “4931 South Peninsula "
     "Drive, Ponce Inlet, FL”. Without them there may be dozens of matches around the world."),
    ("If several places match, ", "a list drops down under the search box; tap the right one."),
    ("Names work too: ", "a landmark, park, marina, airport or town, e.g. “Ponce Inlet Lighthouse”."),
    ("Locate decides by itself ", "whether you typed an address or a position: anything with "
     "letters other than N, S, E, W and the degree words is treated as an address."),
])
note("Address searches go only when you tap Find, never while you type: the free address "
     "service allows one search a second.", lead="Tip: ", fill="E3F2FD")

# ── 5 ────────────────────────────────────────────────────────────────────────
h1("5.  Tapping the map, moving the pin, and your own location")
bullets([
    ("Tap or click anywhere on the map ", "to put the pin there and get its position and address. "
     "Dragging or pinching the map does not move the pin."),
    ("Drag the pin ", "(press and hold it on a phone) to fine-tune the spot; the position and "
     "address update when you let go."),
    ("The ◎ button ", "puts the pin where you are now. The first time, the browser asks for "
     "permission to use your location: allow it. Locate uses your location only to show it; it "
     "is not stored or sent anywhere except to look up the address."),
])
phone("water", "Out on the water there is no street address, so the nearest area is given.", width=2.6)

page_break()

# ── 6 ────────────────────────────────────────────────────────────────────────
h1("6.  The map: zooming, street map and satellite")
h2("Zooming and moving")
table(["To", "Phone or tablet", "Computer"], [
    ["Zoom in", "Spread two fingers, or double-tap", "Scroll wheel up, double-click, or the + button"],
    ["Zoom out", "Pinch two fingers", "Scroll wheel down, or the − button"],
    ["Move the map", "Drag with one finger", "Drag with the mouse"],
], [1.3, 2.6, 2.6])
para("The scale in the bottom-right corner shows distances in metres/kilometres and feet/miles. "
     "Locate zooms in to street level when it finds a place.")
h2("Street map or satellite")
para("The layers button (top right of the map, a stack of squares) picks the map:")
bullets([
    ("Street: ", "roads, street names, towns and water (Esri World Street Map)."),
    ("Satellite: ", "aerial and satellite pictures with place names on top (Esri World Imagery)."),
])
para("On a phone tap the layers button and choose; on a computer just point at it. Locate "
     "remembers your choice.")
phone("satellite", "The satellite view, with the layers choice open.", width=2.2)
figure("desk-sat", "Satellite view on a computer.", width=5.6)

page_break()

# ── 7 ────────────────────────────────────────────────────────────────────────
h1("7.  The result card: copying and opening in Google Maps or Google Earth")
phone("others", "The result card, with “Other formats” open.", width=2.2)
table(["Item", "What it does"], [
    ["Format label", "The format the position is shown in. Change it in Settings."],
    ["Latitude, Longitude", "The position of the pin."],
    ["Other formats", "Tap to show the position in the other two formats and as signed decimals."],
    ["Address", "The street address: of the place you searched for, or the nearest known "
                "address to a position or a tapped spot."],
    ["Copy position", "Copies the position, in your chosen format, to paste into a message, "
                      "a log or another program."],
    ["Copy address", "Copies the address on one line."],
    ["Share", "Phones and some computers: sends the position and address by text message, "
              "e-mail or another app."],
    ["Open in Google Maps", "Opens the same spot in Google Maps (the Google Maps app on a phone "
                            "if it is installed), for directions, Street View and business details."],
    ["Open in Google Earth", "Opens the same spot in Google Earth, for 3-D views and Google’s "
                             "satellite pictures."],
    ["×", "Hides the card so you can see more map. “Show details” brings it back."],
], [1.7, 4.8])
note("The Google buttons send only the latitude and longitude to Google, and only when you tap "
     "them. Locate itself does not use Google and needs no Google account.", lead="Note: ",
     fill="E3F2FD")

# ── 8 ────────────────────────────────────────────────────────────────────────
h1("8.  Settings")
para("Tap ⚙ (top right) to open Settings. Changes take effect at once; tap × or outside the "
     "box to close it.")
phone("settings", "Settings.", width=2.3)
h2("Latitude / longitude format")
para("Chooses how positions are shown: decimal degrees, degrees and decimal minutes (the usual "
     "format on marine GPS and charts), or degrees, minutes and seconds. Each choice shows an "
     "example. You can still type a position in any format.")
h2("Decimal places")
para("How many decimals are shown, and so how finely the position is given:")
table(["Setting", "Decimal degrees", "Decimal minutes", "Seconds"], [
    ["Fewer", "4 places, about 11 m", "2 places, about 18 m", "whole seconds, about 31 m"],
    ["Normal", "5 places, about 1 m", "3 places, about 2 m", "1 place, about 3 m"],
    ["More", "6 places, about 0.1 m", "4 places, about 0.2 m", "2 places, about 0.3 m"],
], [1.1, 1.8, 1.8, 1.8])
para("More decimals do not make the position more accurate than its source: a typed address is "
     "usually good to a few metres to tens of metres, and a phone’s GPS to about 5 m.")
h2("About")
bullets([
    ("User’s manual (PDF): ", "opens this manual. It is kept on the device, so it opens with no signal."),
    ("Disclaimer: ", "shows the disclaimer again."),
    ("Version: ", "the version of Locate you are running."),
])

page_break()

# ── 9 ────────────────────────────────────────────────────────────────────────
h1("9.  Using it with no signal")
bullets([
    ("The app itself is kept on the device ", "once it has been opened online, so it opens with "
     "no signal, and so does this manual."),
    ("Map pictures you have already looked at are kept ", "(up to a few thousand), so the map "
     "still shows the areas you have viewed. Elsewhere it is grey until you are online."),
    ("Latitude/longitude still work offline: ", "typing a position, tapping the map, the ◎ button "
     "(GPS needs no signal), the formats, and copying the position."),
    ("Addresses need a connection: ", "with no signal the card says “Address not available” and "
     "an address search says the service could not be reached."),
    ("The last place is remembered, ", "with its address, and shown when Locate opens."),
])

# ── 10 ───────────────────────────────────────────────────────────────────────
h1("10.  Where the information comes from, and limits")
table(["Information", "Source"], [
    ["Addresses (both ways)", "OpenStreetMap, © OpenStreetMap contributors, through the Nominatim "
                              "service; the Photon service is used if Nominatim cannot be reached."],
    ["Street map", "Esri World Street Map (Esri, HERE, Garmin, USGS, NGA, EPA, USDA, NPS)."],
    ["Satellite pictures", "Esri World Imagery (Esri, Maxar, Earthstar Geographics), with Esri "
                           "boundaries and place names."],
    ["Your location", "Your device’s own GPS or location service."],
], [2.0, 4.5])
h2("Limits")
bullets([
    ("The address for a position is the nearest one in OpenStreetMap, ", "which may be next door, "
     "across the street, or a building name rather than a street number. In the country, at sea "
     "or in a park, it may be only a road, a town or a county."),
    ("Address searches find what OpenStreetMap knows. ", "New streets and some house numbers may "
     "be missing; the pin may then go to the street or the town rather than the house."),
    ("Positions are on the WGS 84 datum, ", "the same as GPS and most modern charts."),
    ("The map pictures ", "may be months or years old and are not navigation charts."),
])

# ── 11 ───────────────────────────────────────────────────────────────────────
h1("11.  Troubleshooting")
table(["Problem", "What to do"], [
    ["“No place found for that address”", "Check the spelling, and add the town and state or "
                                           "country. Try just the street and town, or a nearby "
                                           "landmark."],
    ["The wrong place was found", "Add the town, state or ZIP code. If a list appears, pick the "
                                  "right one. You can also drag the pin to the right spot."],
    ["“Could not tell where the latitude ends”", "Put a comma between the latitude and the "
                                                  "longitude, or add N/S and E/W letters."],
    ["“Minutes must be less than 60” (or seconds)", "A number is in the wrong place, or decimal "
                                                    "degrees were typed with a space. Check "
                                                    "the format (section 3)."],
    ["The pin is on the other side of the world", "A minus sign or the W/S letter is missing: "
                                                  "west longitudes need W or a minus sign."],
    ["“Location permission was refused”", "Allow location for Locate. iPhone: Settings, Privacy "
                                          "& Security, Location Services, Safari Websites (or "
                                          "the browser), While Using. Android: long-press the "
                                          "icon, App info, Permissions, Location. Computer: the "
                                          "lock or settings icon left of the address bar, "
                                          "Location, Allow."],
    ["“Could not get your location”", "Go outside or near a window, turn on Location Services "
                                      "or GPS, and try again."],
    ["“Address not available” or the services could not be reached",
     "There is no internet connection, or the address service is busy. Try again in a minute."],
    ["“No street address found here”", "Normal at sea and in remote areas: there is no address "
                                       "near the point."],
    ["Safari opens a Summarize or Reader panel over Locate", "Close the panel (tap Done or the "
                                                          "Reader button in the address bar). "
                                                          "Version 1.1 and later should not cause "
                                                          "it; installing Locate on the Home Screen "
                                                          "(section 1) avoids it altogether."],
    ["The map is grey", "No connection, and you have not looked at that area before."],
    ["Copy does nothing", "Some browsers block copying unless the page was opened from its own "
                          "web address; use the Share button, or select the text and copy it."],
    ["Locate does not show a change you expected, or an old version number",
     "Open it with an internet connection, then close it fully and open it again; updates "
     "arrive when it is opened online."],
], [2.3, 4.2])
para("")
para("Copyright © 2026 N. Tesla, Inc. All rights reserved. The full disclaimer is shown the "
     "first time Locate starts and can be read again from Settings.", color=GREY)

doc.core_properties.title = "Locate – User’s Manual"
doc.core_properties.author = ""
doc.save(OUT)
print("wrote", OUT)

if os.path.exists(SOFFICE):
    for fmt in ("doc:MS Word 97", "pdf"):
        subprocess.run([SOFFICE, "--headless", "--convert-to", fmt, "--outdir", ROOT, OUT],
                       check=True, capture_output=True, timeout=180)
        print("wrote", os.path.splitext(OUT)[0] + "." + fmt.split(":")[0])
