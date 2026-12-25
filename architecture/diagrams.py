"""Write architecture/approach.drawio. The icons are Microsoft's own files, unchanged, from architecture/icons.

Run: python architecture/diagrams.py          (add --export to also write site/img/diagrams with the draw.io app)
"""
import base64
import subprocess
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "site" / "img" / "diagrams"
APP = "/Applications/draw.io.app/Contents/MacOS/draw.io"
FONT = "fontFamily=Helvetica;"
INK, GRAY, BLUE = "#1b1f24", "#57606a", "#0078d4"
ICON = {p.stem.split("-icon-service-")[-1]: "data:image/svg+xml," + base64.b64encode(p.read_bytes()).decode() for p in (HERE / "icons").glob("*.svg")}
KIND = {"azure": ("#f3f9fd", BLUE, ""), "group": ("#ffffff", "#8a939d", "dashed=1;"), "inner": ("#eaf4fb", "#69afe5", ""),
        "local": ("#f7f7f5", "#8a8a80", ""), "public": ("#f4f8f2", "#6a9a58", ""), "person": ("#fff8ec", "#d49a3a", ""), "identity": ("#f5f3fb", "#8378c4", "")}


class Page:
    def __init__(self, key, title, subtitle, height=900, width=1600):
        self.key, self.name, self.w, self.h, self.cells, self.n, self.at = key, title, width, height, [], 0, {}
        self.cell("", 0, 0, width, height, "fillColor=#ffffff;strokeColor=none;")
        self.text(title, 40, 26, 1500, 40, 30, bold=True)
        self.text(subtitle, 40, 66, 1500, 26, 16, GRAY)

    def cell(self, value, x, y, w, h, style, id=None):
        self.n += 1
        id = id or f"{self.key}{self.n}"
        self.at[id] = (x, y, w, h)
        self.cells.append(f'<mxCell id="{id}" value="{escape(value, True)}" style="html=1;{FONT}{style}" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return id

    def text(self, value, x, y, w, h, size=14, color=INK, bold=False, align="left", back=None, valign="middle"):
        return self.cell(value, x, y, w, h, f"text;whiteSpace=wrap;fontSize={size};fontColor={color};fontStyle={int(bold)};align={align};verticalAlign={valign};spacing=0;"
                         + (f"fillColor={back};" if back else ""))

    def box(self, title, x, y, w, h, kind, icon=None):
        fill, line, extra = KIND[kind]
        self.cell("", x, y, w, h, f"rounded=1;arcSize=12;absoluteArcSize=1;fillColor={fill};strokeColor={line};strokeWidth=1.500;{extra}")
        if icon:
            self.cell("", x + 14, y + 11, 24, 24, f"shape=image;aspect=fixed;image={ICON[icon]};")
        self.text(title, x + (46 if icon else 16), y + 10, w - 60, 26, 16, INK, True)

    def icon(self, id, key, x, y, title, sub="", size=60, width=170):
        """x is the center. The label sits under the icon, as in Microsoft's reference diagrams."""
        self.cell("", x - size / 2, y, size, size, f"shape=image;aspect=fixed;image={ICON[key]};", id)
        self.text(f"<b>{title}</b>" + (f'<br><font color="{GRAY}" style="font-size:13px">{sub}</font>' if sub else ""), x - width / 2, y + size + 6, width, 56, 15, align="center", valign="top")

    def point(self, id, side):
        x, y, w, h = self.at[id]
        return {"l": (x - 8, y + h / 2), "r": (x + w + 8, y + h / 2), "t": (x + w / 2, y - 8), "b": (x + w / 2, y + h + 8)}[side]

    def edge(self, a, b, label="", num=None, via=(), color="#3b434c", dashed=False, where=None, width=150, drop=0, both=False):
        """a and b are "id:side" or a point. drop moves the start under a label."""
        ends = [self.point(*e.split(":")) if isinstance(e, str) else e for e in (a, b)]
        if drop:
            ends[0] = (ends[0][0], ends[0][1] + drop)
        pts = [ends[0], *via, ends[1]]
        self.n += 1
        geo = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in via)
        self.cells.append(f'<mxCell id="{self.key}{self.n}" style="edgeStyle=none;rounded=1;html=1;strokeWidth=2;strokeColor={color};endArrow=block;endFill=1;{"startArrow=block;startFill=1;" if both else ""}{"dashed=1;" if dashed else ""}" edge="1" parent="1">'
                          f'<mxGeometry relative="1" as="geometry"><mxPoint x="{ends[0][0]}" y="{ends[0][1]}" as="sourcePoint"/><mxPoint x="{ends[1][0]}" y="{ends[1][1]}" as="targetPoint"/><Array as="points">{geo}</Array></mxGeometry></mxCell>')
        (x1, y1), (x2, y2) = max(zip(pts, pts[1:]), key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]))
        mx, my = where or ((x1 + x2) / 2, (y1 + y2) / 2)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):  # a label follows the direction of the line it sits on
            if where and min(ax, bx) <= mx <= max(ax, bx) and min(ay, by) <= my <= max(ay, by):
                x1, y1, x2, y2 = ax, ay, bx, by
        level = abs(y1 - y2) < abs(x1 - x2)
        if num:
            self.badge(num, mx, my)
        if label:
            if level:
                self.text(label, mx - width / 2, my - (54 if num else 42), width, 36, 13, INK, align="center", valign="bottom")
            else:
                self.text(label, mx + (20 if num else 10), my - 20, width, 40, 13, INK)

    def badge(self, num, x, y):
        self.cell(f"<b>{num}</b>", x - 13, y - 13, 26, 26, f"ellipse;fillColor={BLUE};strokeColor=#ffffff;strokeWidth=2;fontColor=#ffffff;fontSize=13;")

    def steps(self, items, x, y, w, columns=1, gap=36, size=14):
        rows = -(-len(items) // columns)
        for i, t in enumerate(items):
            cx, cy = x + (i // rows) * (w / columns), y + (i % rows) * gap
            self.badge(i + 1, cx + 13, cy + 13)
            self.text(t, cx + 38, cy - 4, w / columns - 56, 34, size)

    def card(self, value, x, y, w, h, fill="#ffffff", line="#c5ccd3", size=14, align="center", id=None, color=INK):
        return self.cell(value, x, y, w, h, f"rounded=1;arcSize=8;absoluteArcSize=1;whiteSpace=wrap;fillColor={fill};strokeColor={line};strokeWidth=1.500;fontSize={size};fontColor={color};align={align};spacing=8;", id)

    def xml(self):
        return (f'<diagram id="{self.key}" name="{self.name}"><mxGraphModel dx="1000" dy="700" grid="0" page="1" pageWidth="{self.w}" pageHeight="{self.h}"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
                + "".join(self.cells) + "</root></mxGraphModel></diagram>")


def system():
    p = Page("system", "System overview", "The data, the detector and the checks run on one computer. Claude writes from the evidence it asks for. Azure ran only the review page.", 900)
    fill, line, _ = KIND["local"]
    p.cell("", 40, 112, 1520, 380, f"shape=mxgraph.basic.polygon;polyCoords=[[0,0],[1,0],[1,0.58],[0.5,0.58],[0.5,1],[0,1]];polyline=0;fillColor={fill};strokeColor={line};strokeWidth=1.500;")
    p.cell("", 54, 123, 24, 24, f"shape=image;aspect=fixed;image={ICON['Powershell']};")
    p.text("Manisha's computer", 86, 122, 400, 26, 16, bold=True)
    p.box("Anthropic", 830, 352, 260, 140, "person")
    p.card("<b>Claude Sonnet 5.6</b><br>writes the draft", 855, 402, 210, 68, line="#d49a3a", size=15, id="claude")
    p.edge((960, 300), "claude:t", both=True)
    xs = [150, 420, 690, 960, 1230, 1450]
    p.icon("nasa", "File", xs[0], 172, "NASA recordings", "99,837 approaches")
    p.icon("det", "Gear", xs[1], 172, "Audit and detector", "Class and probability")
    p.icon("mcp", "Cubes", xs[2], 172, "Evidence server", "Four read only MCP tools")
    p.icon("agent", "Code", xs[3], 172, "Review agent", "Calls Claude, checks format")
    p.icon("check", "Search", xs[4], 172, "Number checker", "Python, not AI")
    p.icon("cases", "Files", xs[5], 172, "Stored cases", "100 drafts and refusals")
    p.icon("asrs", "File", xs[0], 352, "Crew reports", "3,940 from ASRS, unverified")
    p.icon("find", "Search", xs[1], 352, "Word search", "BM25 in Python")
    p.edge("nasa:r", "det:l", "read", 1)
    p.edge("det:r", "mcp:l", "flag", 2)
    p.edge("asrs:r", "find:l", "load")
    p.edge("find:r", (690, 312), "similar reports", via=[(690, 382)], where=(560, 382))
    p.edge("mcp:r", "agent:l", "evidence", 3, both=True)
    p.edge("agent:r", "check:l", "draft", 4)
    p.edge("check:r", "cases:l", "passed", 5)
    p.box("Microsoft Azure, East US 2", 300, 530, 860, 330, "azure", "Subscriptions")
    p.icon("entra", "Microsoft-Entra-ID", 420, 640, "Microsoft Entra ID", "Sign in")
    p.icon("app", "Worker-Container-App", 690, 640, "Container Apps", "Review page")
    p.icon("acr", "Container-Registries", 1000, 590, "Container Registry", "Page image")
    p.icon("blob", "Storage-Accounts", 1000, 730, "Blob Storage", "One file per decision")
    p.icon("you", "Users", 150, 640, "Safety analyst", "Approves, edits or rejects")
    p.edge("you:r", "entra:l", "sign in", 7, where=(240, 670), width=90)
    p.edge("entra:r", "app:l", "open a case", 8)
    p.edge("acr:l", "app:r", "", via=[(850, 620), (850, 670)])
    p.edge("app:r", "blob:l", "", 9, via=[(850, 670), (850, 760)], where=(850, 730))
    p.edge((1450, 312), "acr:r", "in the image", 6, via=[(1450, 510), (1210, 510), (1210, 620)], where=(1450, 420), width=60)
    p.box("Public, with no NASA recordings", 1190, 640, 370, 220, "public", "Globe-Success")
    p.icon("site", "Folder-Website", 1290, 710, "Story page", "GitHub Pages")
    p.icon("demo", "Browser", 1460, 710, "Demo", "Vercel")
    return p


def resources():
    p = Page("resources", "Azure resources", "What the live test on 2026-12-25 used. Everything except the budget alert was deleted the same day.", 870)
    p.box("Microsoft Entra tenant", 40, 112, 340, 470, "identity", "Microsoft-Entra-ID")
    p.icon("reg", "App-Registrations", 210, 172, "App registration", "ID token only, no client secret", width=240)
    p.icon("ent", "Enterprise-Applications", 210, 312, "Enterprise application", "Only an assigned person may sign in", width=250)
    p.icon("you", "Users", 210, 452, "Safety analyst", "The one assigned person")
    p.box("Azure subscription", 420, 112, 1140, 570, "azure", "Subscriptions")
    p.icon("budget", "Cost-Budgets", 1470, 160, "Budget alert", "10 USD a month", width=150)
    p.box("Resource group approach-review-demo, East US 2", 445, 160, 930, 500, "group", "Resource-Groups")
    p.box("Container Apps environment, Consumption", 470, 220, 400, 230, "inner", "Container-Apps-Environments")
    p.icon("app", "Worker-Container-App", 670, 290, "Review page", "0.5 vCPU, 1 GB, 0 to 1 copies", width=240)
    p.icon("acr", "Container-Registries", 1200, 220, "Container Registry", "Basic, admin user off", width=190)
    p.icon("blob", "Storage-Accounts", 1200, 380, "Storage account", "Container reviews, shared keys off", width=250)
    p.icon("id", "Entra-Managed-Identities", 670, 550, "Managed identity", "The page's only identity", width=200)
    p.icon("ins", "Application-Insights", 940, 550, "Application Insights", "Local keys off", width=180)
    p.icon("log", "Log-Analytics-Workspaces", 1200, 550, "Log Analytics", "30 days, 0.1 GB a day at most", width=210)
    p.edge("you:r", "app:l", "", 1, via=[(400, 482), (400, 320)], where=(400, 400))
    p.edge("acr:l", "app:r", "pull image", 2, via=[(1000, 250), (1000, 320)], where=(1080, 250))
    p.edge((708, 338), "blob:l", "save decision", 3, via=[(1000, 338), (1000, 410)], where=(1080, 410))
    p.edge((670, 432), "id:t", "runs as", 4, where=(670, 500), width=80)
    p.edge((760, 400), "ins:t", "requests", 5, via=[(940, 400)], where=(940, 480), width=80)
    p.edge("ins:r", "log:l", "stored in", 6)
    p.steps(["The analyst opens the page over HTTPS. Container Apps sends anyone without a session to Entra ID.",
             "The environment pulls the private image with the managed identity.",
             "Each decision becomes one JSON file that the page refuses to overwrite.",
             "The page has one identity and holds no password or key.",
             "The page records the route and the result of each request.",
             "Application Insights keeps its data in the workspace."], 60, 715, 1500, 2, 44)
    return p


def lifecycle():
    p = Page("lifecycle", "Data lifecycle", "Where the data came from, how it changed, and what happened to it at the end.", 850)
    names = ["1  Collect", "2  Audit", "3  Learn", "4  Explain", "5  Decide", "6  Keep or delete"]
    w, x0 = 240, 55
    for i, n in enumerate(names):
        p.cell(f"<b>{n}</b>", x0 + i * 250, 116, w, 46, f"shape=step;perimeter=stepPerimeter;fixedSize=1;size=16;fillColor={BLUE if i > 3 else '#4b5563'};strokeColor=none;fontColor=#ffffff;fontSize=16;")
    p.box("On Manisha's computer", 40, 184, 1010, 400, "local", "Powershell")
    p.box("On Azure", 1060, 184, 500, 400, "azure", "Subscriptions")
    c = [x0 + i * 250 + 115 for i in range(6)]
    data = [("a", "Files", "Source files", "99,837 NASA recordings<br>3,940 ASRS crew reports"), ("b", "Search", "Audited data", "Faulty labels and copied<br>recordings removed"),
            ("c", "Gear", "Detector and ranges", "LightGBM, and the normal<br>range for each second"), ("d", "Code", "Checked drafts", "100 cases, each with<br>a draft or a refusal"),
            ("e", "Blob-Block", "Decisions", "12 JSON files with the<br>reviewer and the time"), ("f", "Storage-Accounts", "Azure copy deleted", "Decisions were first copied<br>to the computer")]
    for (id, icon, t, s), x in zip(data, c):
        p.icon(id, icon, x, 262, t, s, 72, 220)
    for a, b in zip("abcde", "bcdef"):
        p.edge(f"{a}:r", f"{b}:l")
    rules = ["The SHA 256 checksum of each NASA file is recorded, so a changed file is noticed.", "The split follows the date. Training comes first and the test period comes last.",
             "Training rows set the limits. The test period was scored once.", "Each number in a draft carries a citation that code can look up.",
             "The page refuses a second decision on a case. Only a person can save one.", "Azure logs had a limit of 30 days and were deleted with the workspace."]
    for t, x in zip(rules, c):
        p.card(t, x - 100, 446, 200, 116, size=13)
    p.text("Who holds what", 40, 612, 700, 30, 20, bold=True)
    for i, (icon, title, body, kind) in enumerate([
            ("Powershell", "Private files", "The NASA files, the ASRS export, the review records with names, and every key stay on the computer. Git ignores them.", "local"),
            ("Code", "Sent to Claude", "Anthropic's service received the evidence for each drafted case, including the crew reports that the agent found.", "person"),
            ("Files", "On Azure for one day", "The 100 test cases, their readings, the normal ranges, and the crew reports that a draft may cite.", "azure"),
            ("Globe-Success", "Public", "GitHub and Vercel hold code, reports with counts and scores, diagrams, and a demo with synthetic traces.", "public")]):
        fill, line, _ = KIND[kind]
        x = 40 + i * 382
        p.card("", x, 656, 374, 160, fill, line)
        p.cell("", x + 18, 672, 36, 36, f"shape=image;aspect=fixed;image={ICON[icon]};")
        p.text(title, x + 66, 672, 290, 36, 18, bold=True)
        p.text(body, x + 20, 718, 336, 88, 14, valign="top")
    return p


def sequence():
    p = Page("sequence", "Sequence: one review on Azure", "From the first request to a stored decision, as src/approach_review/desk.py and cloud.py do it.", 1130)
    who = [("Users", "Analyst's browser"), ("Microsoft-Entra-ID", "Microsoft Entra ID"), ("Container-Apps-Environments", "Container Apps sign in"), ("Worker-Container-App", "Review page"), ("Storage-Accounts", "Blob Storage"), ("Application-Insights", "Application Insights")]
    xs = [150, 410, 670, 930, 1190, 1450]
    for (icon, name), x in zip(who, xs):
        p.icon("i" + name[:3] + str(x), icon, x, 112, name, "", 54, 210)
        p.n += 1
        p.cells.append(f'<mxCell id="life{x}" style="html=1;strokeColor=#b3bbc4;strokeWidth=1.500;dashed=1;endArrow=none;" edge="1" parent="1"><mxGeometry relative="1" as="geometry"><mxPoint x="{x}" y="204" as="sourcePoint"/><mxPoint x="{x}" y="1090" as="targetPoint"/></mxGeometry></mxCell>')
    bands = [(214, 232, "Sign in", "identity"), (456, 176, "Read", "local"), (642, 440, "Decide", "azure")]
    for y, h, t, k in bands:
        fill, line, _ = KIND[k]
        p.cells.insert(3, f'<mxCell id="band{y}" value="{t}" style="html=1;{FONT}rounded=1;arcSize=8;absoluteArcSize=1;fillColor={fill};strokeColor=none;align=left;verticalAlign=top;fontStyle=1;fontSize=15;fontColor={line};spacingLeft=12;spacingTop=6;" vertex="1" parent="1"><mxGeometry x="30" y="{y}" width="1540" height="{h}" as="geometry"/></mxCell>')
    msgs = [(0, 2, "Open the page"), (2, 0, "No session: redirect to sign in"), (0, 1, "Sign in"), (1, 0, "ID token, if assigned"), (0, 2, "ID token, exchanged for a session"),
            (0, 2, "Ask for the queue and a case"), (2, 3, "Request with the verified name"), (3, 0, "Draft, sources, charts and crew reports"),
            (0, 3, "Approve, edit or reject, with the final text"), (3, 3, "Check every number again"), (3, 4, "Write decision, no overwrite"), (4, 3, "Stored, or refused if one exists"), (3, 5, "Route and result, with no names or text"), (3, 0, "Saved, with any warning")]
    ys = [266, 306, 346, 386, 426, 508, 556, 604, 694, 740, 850, 900, 960, 1030]
    for i, ((a, b, t), y) in enumerate(zip(msgs, ys)):
        back = a > b
        if a == b:
            p.edge((xs[a], y), (xs[a] + 6, y + 48), via=[(xs[a] + 90, y), (xs[a] + 90, y + 48)])
            p.text(t, xs[a] + 126, y + 6, 200, 36, 14)
            p.badge(i + 1, xs[a] + 90, y + 24)
            continue
        p.edge((xs[a], y), (xs[b], y), dashed=back)
        left = min(xs[a], xs[b])
        p.badge(i + 1, xs[a] + (22 if b > a else -22), y)
        p.text(t, (left + 44) if b > a else left + 24, y - 24, abs(xs[a] - xs[b]) - 60, 20, 14, align="left")
    p.card("If a number does not match, the page warns the analyst before it saves the text.", 1275, 734, 280, 60, "#fff8ec", "#d49a3a", 13)
    return p


def information():
    p = Page("information", "Information flow", "What crosses each boundary, and what is not allowed to cross.", 900)
    p.box("Public sources", 40, 112, 250, 420, "public", "Globe-Success")
    p.icon("nasa", "Files", 165, 190, "NASA DASHlink", "Flight recordings")
    p.icon("asrs", "File", 165, 400, "ASRS", "Crew reports, unverified")
    p.box("Anthropic", 40, 556, 250, 196, "person")
    p.card("<b>Claude</b><br>writes the claims", 65, 606, 200, 68, line="#d49a3a", size=15, id="claude")
    p.box("Manisha's computer", 420, 112, 480, 640, "local", "Powershell")
    p.icon("ev", "Cubes", 540, 190, "Evidence server", "Readings and ranges", width=180)
    p.icon("det", "Gear", 780, 190, "Detector", "Class and probability")
    p.icon("agent", "Code", 540, 400, "Review agent", "Calls Claude")
    p.icon("chk", "Search", 780, 400, "Number checker", "Python code")
    p.icon("rep", "Files", 680, 610, "Reports and scores", "Counts, never raw rows", width=200)
    p.box("Microsoft Azure", 1080, 112, 480, 400, "azure", "Subscriptions")
    p.icon("app", "Worker-Container-App", 1200, 180, "Review page", "Behind Entra ID")
    p.icon("blob", "Storage-Accounts", 1440, 180, "Blob Storage", "Decisions")
    p.icon("ins", "Application-Insights", 1200, 350, "Application Insights", "Route and result only", width=180)
    p.icon("you", "Users", 1440, 350, "Safety analyst", "Decides")
    p.box("Public", 1080, 560, 480, 192, "public", "Globe-Success")
    p.icon("gh", "Folder-Website", 1200, 610, "GitHub", "Code, reports, story")
    p.icon("ver", "Browser", 1440, 610, "Vercel", "Synthetic demo")
    p.edge("nasa:r", "ev:l", "readings", 1, where=(355, 220), width=110)
    p.edge("asrs:r", (500, 256), "report text", 2, via=[(355, 430), (355, 256)], where=(355, 350), width=48)
    p.edge("det:l", "ev:r", "flag", width=80)
    p.edge((540, 334), "agent:t", "cited values", 3, width=90, both=True, where=(540, 362))
    p.edge("agent:r", "chk:l", "claims", width=80)
    p.edge((540, 526), "claude:r", "evidence", 4, via=[(540, 640)], where=(355, 640), width=100, both=True)
    p.edge("chk:r", "app:l", "checked cases", 5, via=[(990, 430), (990, 210)], where=(990, 320), width=70)
    p.edge("app:r", "blob:l", "decision", 6, width=100)
    p.edge((1200, 326), "ins:t", "")
    p.edge("you:t", (1246, 236), "", 7, via=[(1440, 312), (1330, 312), (1330, 236)], where=(1400, 312))
    p.edge("rep:r", "gh:l", "counts and code", 8, where=(990, 640), width=130)
    p.text("Rules at the boundaries", 40, 776, 500, 28, 18, bold=True)
    rules = ["Text in a crew report is data. The agent obeyed none of 10 planted instructions.", "The agent reads evidence only through four read only tools.",
             "A draft with a wrong or uncited number does not pass. The checker once shared an error with a tool.", "NASA files, the ASRS export, email addresses and keys never go to GitHub or Vercel."]
    for i, t in enumerate(rules):
        p.card(t, 40 + i * 383, 812, 371, 62, size=13, align="left")
    return p


def access():
    p = Page("access", "Identity and access", "Two identities, four narrow roles, and no stored key.", 860)
    p.box("Who asks", 40, 112, 330, 560, "identity", "Microsoft-Entra-ID")
    p.icon("you", "Users", 205, 190, "Safety analyst", "Signs in with Entra ID", width=220)
    p.icon("mi", "Entra-Managed-Identities", 205, 460, "Managed identity", "Used by the review page", width=220)
    p.box("Role, granted on one resource", 520, 112, 420, 560, "local", "Enterprise-Applications")
    p.box("What it may do", 1090, 112, 470, 560, "azure", "Subscriptions")
    rows = [("App role assignment", "May open the page", "Worker-Container-App", "Review page", "Refuses everyone who is not assigned", "you"),
            ("Storage Blob Data Reader", "On the reviews container", "Storage-Container", "Reviews container", "Read the stored decisions", "you"),
            ("Storage Blob Data Contributor", "On the reviews container", "Storage-Container", "Reviews container", "Read and write decisions", "mi"),
            ("AcrPull", "On the registry", "Container-Registries", "Container Registry", "Pull the page image", "mi"),
            ("Monitoring Metrics Publisher", "On Application Insights", "Application-Insights", "Application Insights", "Send request records", "mi")]
    for i, (role, scope, icon, res, does, src) in enumerate(rows):
        y = 164 + i * 100
        color = "#8378c4" if src == "you" else BLUE
        p.card(f'<b>{role}</b><br><font color="{GRAY}" style="font-size:13px">{scope}</font>', 550, y, 360, 70, "#ffffff", color, 16, id=f"r{i}")
        p.cell("", 1118, y + 9, 52, 52, f"shape=image;aspect=fixed;image={ICON[icon]};", f"t{i}")
        p.text(f'<b>{res}</b><br><font color="{GRAY}" style="font-size:14px">{does}</font>', 1190, y, 350, 70, 16)
        sy = 220 if src == "you" else 490
        p.edge((250, sy), (542, y + 35), via=[(440 if src == "you" else 460, sy), (440 if src == "you" else 460, y + 35)] if sy != y + 35 else [], color=color)
        p.edge((918, y + 35), (1108, y + 35), color=color)
    p.text("Turned off", 40, 696, 300, 30, 20, bold=True)
    for i, (t, s) in enumerate([("Registry admin user", "No shared password for images"), ("Storage account keys", "Entra ID is the only way in"), ("Public access to files", "No anonymous read"), ("Keys for telemetry", "Records need the identity"), ("Client secret", "Sign in returns an ID token only")]):
        p.card(f'<b>{t}</b><br><font color="{GRAY}" style="font-size:13px">{s}</font>', 40 + i * 306, 738, 296, 76, "#fafbfc", "#c5ccd3", 15)
    return p


def launch():
    p = Page("launch", "Launch and teardown", "scripts/cloud.sh keeps the page off the internet until the sign in is in place, tests it, and later deletes everything.", 810)
    p.box("Launch: scripts/cloud.sh up", 40, 112, 1520, 376, "azure", "Worker-Container-App")
    x = [150, 400, 650, 900, 1150, 1410]
    for id, icon, cx, t, s in [("bud", "Cost-Budgets", x[0], "Budget alert", "The script stops without it"), ("img", "Code", x[1], "Build the image", "Fixed versions, checked hashes"), ("base", "Templates", x[2], "Create the base", "Registry, storage, logs, identity"),
                               ("push", "Container-Registries", x[3], "Push the image", "With a new time tag"), ("shut", "Worker-Container-App", x[4], "Deploy, page closed", "Sign in is set up first"), ("open", "Globe-Success", x[5], "Open the page", "After 60 seconds")]:
        p.icon(id, icon, cx, 172, t, s, width=220)
    for i, (a, b) in enumerate(zip(["bud", "img", "base", "push", "shut"], ["img", "base", "push", "shut", "open"])):
        p.edge(f"{a}:r", f"{b}:l")
    for i, cx in enumerate(x):
        p.badge(i + 1, cx - 48, 172)
    p.card("<b>Test:</b> six requests with an invented name", 1270, 360, 280, 64, "#fff8ec", "#d49a3a", 15, id="test")
    p.edge((1410, 306), "test:t")
    p.card("<b>All refused:</b> the page stays online", 860, 336, 290, 50, "#eef7ea", "#6a9a58", 15, id="yes")
    p.card("<b>Any accepted:</b> the page goes offline", 860, 412, 290, 50, "#fdecea", "#c0392b", 15, id="no")
    p.edge((1262, 380), "yes:r", via=[(1210, 380), (1210, 361)])
    p.edge((1262, 404), "no:r", via=[(1210, 404), (1210, 437)])
    p.card("<b>Why this order exists.</b> In the first launch, the page was online for a short time before the sign in was active. A test request with an invented name read the queue. No decision had been stored yet. The new order closes that gap. It was tested on the existing deployment, and not on an empty subscription.", 70, 336, 740, 126, "#ffffff", "#c5ccd3", 15, "left")
    p.box("Teardown: scripts/cloud.sh down", 40, 512, 1520, 266, "group", "Resource-Groups")
    y = 566
    for id, icon, cx, t, s in [("copy", "Files", x[0], "Save the evidence", "By hand, before the script"), ("log", "Log-Analytics-Workspaces", x[1], "Delete the logs", "Forced, with no recovery"), ("grp", "Resource-Groups", x[2], "Delete the group", "All resources in it"),
                               ("app", "App-Registrations", x[3], "Delete the sign in", "It lives outside the group"), ("cnt", "Search", x[4], "Count what is left", "0 groups, 0 resources, 0 sign ins"), ("keep", "Cost-Budgets", x[5], "Budget alert", "Kept, and free")]:
        p.icon(id, icon, cx, y, t, s, width=230)
    for a, b in zip(["copy", "log", "grp", "app"], ["log", "grp", "app", "cnt"]):
        p.edge(f"{a}:r", f"{b}:l")
    p.text("The teardown took about 25 minutes, because Azure removes the hosting environment slowly. The estimated cost while it ran was 0.17 USD a day.", 70, 716, 1460, 40, 15, GRAY)
    return p


def decisions():
    p = Page("decisions", "Decision flow", "Code compares, AI proposes, and a person decides.", 760)
    lanes = [("Python code", 112, "local", "Code"), ("AI models", 322, "azure", "Gear"), ("Safety analyst", 532, "person", "Users")]
    for t, y, k, i in lanes:
        fill, line, _ = KIND[k]
        p.cell("", 40, y, 1520, 200, f"rounded=1;arcSize=12;absoluteArcSize=1;fillColor={fill};strokeColor={line};strokeWidth=1.500;")
        p.cell("", 90, y + 48, 52, 52, f"shape=image;aspect=fixed;image={ICON[i]};")
        p.text(t, 50, y + 108, 132, 30, 16, bold=True, align="center")
    C = lambda id, t, x, y, w=180: p.card(t, x, y, w, 72, size=15, id=id)
    C("load", "Load 160 seconds of readings", 220, 176)
    C("score", "Detector gives a class and a probability", 530, 386)
    C("sure", "Sensors complete, and probability at least 0.76?", 520, 176, 200)
    C("draft", "Agent asks for evidence and writes claims with citations", 780, 386, 200)
    C("num", "Does every number match its source?", 960, 176, 200)
    C("save", "Save draft, final text, name and time", 1350, 176, 190)
    C("read", "Read the draft and its evidence", 1090, 596, 200)
    C("dec", "Approve, edit or reject", 1350, 596, 190)
    C("ref", "Review without a draft, and see the reason", 520, 596, 200)
    p.edge("load:b", "score:l", via=[(310, 422)])
    p.edge("score:t", "sure:b")
    p.edge((728, 200), "draft:t", "yes", via=[(880, 200)], where=(830, 200), width=60)
    p.edge((728, 230), "ref:r", "no", via=[(750, 230), (750, 632)], where=(750, 560), color="#c0392b", width=60)
    p.edge("ref:b", "dec:b", "refused case", via=[(620, 706), (1445, 706)], dashed=True, where=(1000, 706))
    p.edge("draft:r", (1020, 256), via=[(1020, 422)])
    p.edge((1100, 256), (900, 466), "no: one retry, then block", via=[(1100, 500), (900, 500)], where=(1100, 440), color="#c0392b", width=110)
    p.edge("num:r", "read:t", "yes", via=[(1240, 212), (1240, 540), (1190, 540)], where=(1240, 420), width=50)
    p.edge("read:r", "dec:l")
    p.edge("dec:t", "save:b", "numbers checked again", where=(1445, 420), width=100)
    return p


def delivery():
    p = Page("delivery", "Delivery", "Claude Code built one stage at a time. Manisha approved each step that cost money or went public.", 660)
    p.icon("spec", "File", 130, 190, "Specification", "Rules and stages")
    p.icon("cc", "Code", 390, 190, "Claude Code", "Tests first, then code")
    p.icon("man", "Users", 650, 190, "Manisha", "Reads the report, says GO", width=190)
    p.icon("gh", "Cubes", 930, 190, "GitHub", "Code and test runs")
    p.box("Azure", 1180, 112, 380, 160, "azure", "Subscriptions")
    p.icon("az", "Worker-Container-App", 1370, 142, "Review page", "Tested, then deleted")
    p.box("Public", 1180, 296, 380, 330, "public", "Globe-Success")
    p.icon("ver", "Browser", 1370, 360, "Vercel", "Demo with synthetic data")
    p.icon("pg", "Folder-Website", 1370, 486, "GitHub Pages", "Story and film")
    p.edge("spec:r", "cc:l", "read", 1)
    p.edge("cc:r", "man:l", "report", 2)
    p.edge((650, 330), (390, 330), "No: fix it", via=[(650, 400), (390, 400)], color="#c0392b", where=(520, 400))
    p.edge("man:r", "gh:l", "GO: push", 3)
    p.edge((650, 182), (1332, 172), "GO: deploy from the computer", 4, via=[(650, 150), (1120, 150), (1120, 172)], where=(870, 150), width=230)
    p.edge("gh:r", "ver:l", "demo folder", 5, via=[(1100, 220), (1100, 390)], where=(1270, 390), width=110)
    p.edge((980, 236), "pg:l", "site folder", 6, via=[(1060, 236), (1060, 516)], where=(1270, 516), width=110)
    p.text("Each stage ended with a written report and stopped until the next GO.", 60, 470, 900, 30, 16, GRAY)
    return p


PAGES = [system, resources, lifecycle, sequence, information, access, launch, decisions, delivery]

if __name__ == "__main__":
    pages = [f() for f in PAGES]
    (HERE / "approach.drawio").write_text('<mxfile host="app.diagrams.net">' + "".join(p.xml() for p in pages) + "</mxfile>")
    if "--export" in sys.argv:
        OUT.mkdir(parents=True, exist_ok=True)
        for i, p in enumerate(pages, 1):
            subprocess.run([APP, "-x", "-f", "png", "-s", "2", "-p", str(i), "-o", str(OUT / f"{p.key}.png"), str(HERE / "approach.drawio")], check=True, capture_output=True)
        print(len(pages), "diagrams")
