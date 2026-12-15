"""Writes docs/diagrams/architecture.drawio (9 pages). Run: python scripts/generate_diagrams.py
Export: draw.io -x -f png -p <page, from 1> -o docs/diagrams/<n>.png docs/diagrams/architecture.drawio
"""

import pathlib
from xml.sax.saxutils import escape

OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "diagrams" / "architecture.drawio"

# One color meaning on every page
OURS = "#1971C2"  # built in this repo
EXT = "#E8590C"  # outside systems and people's tools
DATA = "#2B8A3E"  # data stores, queues, caches
INFRA = "#495057"  # hosting, CI, network
RED = "#C92A2A"  # failure path
GREY = "#868E96"
FILL = {OURS: "#E7F5FF", EXT: "#FFF4E6", DATA: "#EBFBEE", INFRA: "#F1F3F5", RED: "#FFF5F5"}

# AWS architecture icon colors (official categories)
AWS_COMPUTE = "#ED7100"
AWS_DB = "#C925D1"
AWS_STORAGE = "#7AA116"
AWS_NET = "#8C4FFF"
AWS_SEC = "#DD344C"
AWS_MGMT = "#E7157B"
AWS_APP = "#E7157B"


class Page:
    def __init__(self, key, name, w=1500, h=900):
        self.key, self.name, self.w, self.h = key, name, w, h
        self.cells, self.n = [], 1

    def id(self):
        self.n += 1
        return f"{self.key}{self.n}"

    def add(self, style, value="", x=0, y=0, w=120, h=60, parent="1", edge=False, src=None, tgt=None, points=None):
        cid = self.id()
        a = f'id="{cid}" value="{escape(value, {chr(34): "&quot;"})}" style="{style}" parent="{parent}"'
        if edge:
            a += ' edge="1"' + (f' source="{src}"' if src else "") + (f' target="{tgt}"' if tgt else "")
            pts = ""
            if points:
                pts = '<Array as="points">' + "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in points) + "</Array>"
            geo = f'<mxGeometry relative="1" as="geometry">{pts}</mxGeometry>'
        else:
            a += ' vertex="1"'
            geo = f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/>'
        self.cells.append(f"<mxCell {a}>{geo}</mxCell>")
        return cid

    def title(self, text, sub=""):
        self.add("text;html=1;fontSize=20;fontStyle=1;align=left;verticalAlign=middle;", text, 40, 16, 1000, 32)
        if sub:
            self.add("text;html=1;fontSize=12;fontColor=#495057;align=left;verticalAlign=middle;", sub, 40, 46, 1300, 22)

    def box(self, label, x, y, w, h, color, bold=False, size=12):
        return self.add(
            f"rounded=1;arcSize=8;html=1;whiteSpace=wrap;fillColor={FILL.get(color, '#FFFFFF')};strokeColor={color};"
            f"strokeWidth=1.5;fontSize={size};{'fontStyle=1;' if bold else ''}",
            label, x, y, w, h,
        )

    def db(self, label, x, y, w=120, h=74, color=DATA):
        return self.add(
            f"shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=10;html=1;whiteSpace=wrap;fillColor={FILL[color]};"
            f"strokeColor={color};strokeWidth=1.5;fontSize=11;",
            label, x, y, w, h,
        )

    def queue(self, label, x, y, w=150, h=48):
        return self.add(
            f"shape=mxgraph.basic.layered_rect;dx=8;html=1;whiteSpace=wrap;fillColor={FILL[DATA]};strokeColor={DATA};"
            "strokeWidth=1.5;fontSize=11;",
            label, x, y, w, h,
        )

    def redis(self, label, x, y, size=54):
        # Official Redis logo shape from the draw.io "mscae" / "cisco" set is not stable; use the AWS ElastiCache icon.
        return self.aws("elasticache_for_redis", label, x, y, AWS_DB, size)

    def group(self, label, x, y, w, h, color, dashed=True):
        return self.add(
            f"rounded=1;arcSize=3;html=1;fillColor=none;{'dashed=1;' if dashed else ''}strokeColor={color};strokeWidth=2;"
            f"verticalAlign=top;align=left;spacingLeft=10;spacingTop=4;fontStyle=1;fontColor={color};fontSize=12;",
            label, x, y, w, h,
        )

    def aws_group(self, kind, label, x, y, w, h, stroke, dashed=False):
        icons = {"cloud": "group_aws_cloud_alt", "region": "group_region", "vpc": "group_vpc2",
                 "public": "group_security_group", "private": "group_security_group", "az": None}
        icon = icons.get(kind)
        style = (
            f"points=[];outlineConnect=0;html=1;whiteSpace=wrap;fontSize=12;fontStyle=1;container=1;collapsible=0;"
            f"recursiveResize=0;shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.{icon};strokeColor={stroke};fillColor=none;"
            f"verticalAlign=top;align=left;spacingLeft=30;fontColor={stroke};{'dashed=1;' if dashed else 'dashed=0;'}"
            if icon else
            f"rounded=0;html=1;fillColor=none;dashed=1;strokeColor={stroke};verticalAlign=top;align=center;fontColor={stroke};fontSize=12;fontStyle=1;"
        )
        return self.add(style, label, x, y, w, h)

    def aws(self, res, label, x, y, color, size=54):
        return self.add(
            f"sketch=0;outlineConnect=0;fontColor=#232F3E;gradientColor=none;fillColor={color};strokeColor=#ffffff;dashed=0;"
            f"verticalLabelPosition=bottom;verticalAlign=top;align=center;html=1;fontSize=11;fontStyle=0;aspect=fixed;"
            f"shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.{res};labelBackgroundColor=#FFFFFF;",
            label, x, y, size, size,
        )

    def person(self, label, x, y):
        return self.add(
            "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;outlineConnect=0;fontSize=12;"
            "strokeColor=#343A40;fillColor=#FFFFFF;",
            label, x, y, 30, 56,
        )

    def arrow(self, s, t, label="", color=GREY, dashed=False, points=None, both=False):
        return self.add(
            f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;endFill=1;strokeColor={color};strokeWidth=1.5;"
            f"fontSize=10;labelBackgroundColor=#FFFFFF;{'dashed=1;' if dashed else ''}{'startArrow=block;startFill=1;' if both else ''}",
            label, edge=True, src=s, tgt=t, points=points,
        )

    def line(self, s, t, label=""):
        return self.add(f"endArrow=none;html=1;strokeColor={GREY};fontSize=10;labelBackgroundColor=#FFFFFF;", label, edge=True, src=s, tgt=t)

    def text(self, label, x, y, w=300, h=24, size=11, bold=False, color="#212529", align="left"):
        return self.add(
            f"text;html=1;whiteSpace=wrap;align={align};verticalAlign=middle;fontSize={size};fontColor={color};"
            f"{'fontStyle=1;' if bold else ''}",
            label, x, y, w, h,
        )

    def legend(self, x, y):
        self.text("Legend", x, y, 120, 20, 12, True)
        for i, (c, t) in enumerate([(OURS, "Built in this repo"), (EXT, "Outside system / user tool"),
                                    (DATA, "Data store / queue / cache"), (INFRA, "Hosting / CI / network"),
                                    (RED, "Failure path")]):
            self.add(f"rounded=1;html=1;fillColor={FILL[c]};strokeColor={c};strokeWidth=1.5;", "", x, y + 26 + i * 22, 16, 14)
            self.text(t, x + 24, y + 21 + i * 22, 190, 22, 11)

    def table(self, title, fields, x, y, color=DATA, w=240):
        h = 26 + 16 * len(fields)
        cid = self.add(
            f"swimlane;fontStyle=1;startSize=26;fillColor={FILL.get(color, '#fff')};strokeColor={color};html=1;fontSize=12;",
            title, x, y, w, h,
        )
        self.add("text;html=1;align=left;verticalAlign=top;spacingLeft=6;fontSize=10;whiteSpace=wrap;",
                 "<br>".join(fields), 0, 26, w, h - 26, parent=cid)
        return cid

    def az(self, path, label, x, y, size=50):
        return self.add(
            f"image;aspect=fixed;html=1;points=[];align=center;fontSize=11;image=img/lib/azure2/{path}.svg;"
            "verticalLabelPosition=bottom;verticalAlign=top;labelBackgroundColor=#FFFFFF;",
            label, x, y, size, size,
        )

    def phone(self, label, x, y, color=OURS):
        return self.add(
            f"shape=mxgraph.android.phone2;strokeWidth=2;html=1;fillColor={FILL[color]};strokeColor={color};"
            "verticalLabelPosition=bottom;verticalAlign=top;fontSize=11;whiteSpace=wrap;",
            label, x, y, 50, 90,
        )

    def state(self, label, x, y, color=OURS, w=150, h=50):
        return self.add(
            f"rounded=1;arcSize=30;html=1;whiteSpace=wrap;fillColor={FILL[color]};strokeColor={color};fontSize=11;",
            label, x, y, w, h,
        )

    def dot(self, x, y):
        return self.add("ellipse;html=1;fillColor=#212529;strokeColor=none;", "", x, y, 20, 20)

    def xml(self):
        edges = [c for c in self.cells if 'edge="1"' in c]
        others = [c for c in self.cells if 'edge="1"' not in c]
        body = '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(edges + others)
        return (
            f'<diagram id="{self.key}" name="{escape(self.name)}"><mxGraphModel dx="{self.w}" dy="{self.h}" grid="1" gridSize="10" '
            f'guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.w}" '
            f'pageHeight="{self.h}" math="0" shadow="0"><root>{body}</root></mxGraphModel></diagram>'
        )


pages = []


def msg(p, xs, a, b, label, y, color="#212529"):
    p.add(f"endArrow=block;endFill=1;html=1;strokeColor={color};fontSize=10;labelBackgroundColor=#FFFFFF;fontColor={color};", label, edge=True)
    p.cells[-1] = p.cells[-1].replace('<mxGeometry relative="1" as="geometry"></mxGeometry>',
        f'<mxGeometry relative="1" as="geometry"><mxPoint x="{xs[a]}" y="{y}" as="sourcePoint"/><mxPoint x="{xs[b]}" y="{y}" as="targetPoint"/></mxGeometry>')


def lifelines(p, cols, top=90, gap=270, x0=60, height=780):
    xs = []
    for i, (n, c) in enumerate(cols):
        x = x0 + i * gap
        xs.append(x + 90)
        p.box(f"<b>{n}</b>", x, top, 180, 40, c)
        p.add(f"line;strokeWidth=1;direction=south;html=1;dashed=1;strokeColor={GREY};", "", x + 89, top + 40, 2, height)
    return xs


# ---------- 1. Context ----------
p = Page("ctx", "1 System context", 1400, 700)
p.title("System context (C4 level 1)", "Executive, finance and operations reporting on Microsoft Fabric")
ex = p.person("Executives", 60, 160)
mm = p.person("Market managers", 60, 330)
an = p.person("Analysts / BI devs", 60, 500)
sysb = p.box("<b>Contoso exec suite</b><br>Fabric Lakehouse + Power BI semantic model<br>+ web app (embed, questions)", 330, 290, 320, 100, OURS)
src = p.box("<b>Order system extract</b><br>daily CSV (Contoso V2 sample)", 780, 140, 280, 60, EXT)
ent = p.box("<b>Microsoft Entra ID</b><br>sign-in, groups, service principal", 780, 280, 280, 60, EXT)
cl = p.box("<b>Claude API</b><br>question -> SQL (schema only)", 780, 420, 280, 60, EXT)
gh = p.box("<b>GitHub</b><br>Git source, CI, fabric-cicd deploy", 780, 560, 280, 60, INFRA)
p.arrow(ex, sysb, "all markets")
p.arrow(mm, sysb, "own markets (RLS)")
p.arrow(an, sysb, "PBIP / TMDL in Git", dashed=True)
p.arrow(src, sysb, "Data Factory copy")
p.arrow(sysb, ent, "tokens")
p.arrow(sysb, cl, "schema + question")
p.arrow(gh, sysb, "deploy", dashed=True)
p.legend(1130, 420)
pages.append(p)

# ---------- 2. Containers ----------
p = Page("cnt", "2 Containers", 1650, 860)
p.title("Containers (C4 level 2)", "Fabric workspace items, all defined in Git (fabric/)")
p.group("Fabric workspace (DEV / PROD)", 40, 90, 1080, 740, INFRA)
pl = p.box("<b>pl_contoso_daily</b> (Data Factory)<br>copy -> notebooks -> refresh, alert on failure", 70, 130, 440, 60, OURS)
nb = p.box("<b>Notebooks</b> nb_01_bronze, nb_02_silver, nb_03_gold<br>import contoso_lake (Environment wheel)", 70, 240, 440, 60, OURS)
env = p.box("<b>env_contoso</b> Environment<br>Spark runtime 2.0, NEE, custom wheel", 70, 350, 440, 60, OURS)
lh = p.db("<b>lh_contoso</b> Lakehouse (OneLake, Delta)<br>Files/landing, bronze_*, silver_*,<br>silver_quarantine_*, dim_*, fact_*", 140, 470, 300, 150)
sql = p.box("SQL analytics endpoint<br>(T-SQL over the Delta tables)", 590, 500, 260, 60, INFRA)
sm = p.box("<b>Contoso Exec Suite</b> semantic model<br>import, incremental refresh, 18 measures,<br>calc group, RLS: Executives / Market managers", 590, 240, 500, 80, OURS)
rp = p.box("<b>Report</b> (PBIR): Executive, Finance, Operations", 590, 130, 500, 60, OURS)
app = p.box("<b>Web app</b> (FastAPI + Tabler)<br>embed token with RLS identity,<br>guarded text-to-SQL", 1220, 240, 380, 80, OURS)
cl = p.box("<b>Claude API</b>", 1220, 420, 380, 50, EXT)
pbi = p.box("<b>Power BI REST</b> (GenerateToken)", 1220, 130, 380, 50, EXT)
p.arrow(pl, nb, "")
p.arrow(env, nb, "", dashed=True)
p.arrow(nb, lh, "Delta", points=[(55, 270), (55, 545)])
p.arrow(lh, sql, "")
p.arrow(sql, sm, "import (RangeStart/RangeEnd)", points=[(720, 400)])
p.arrow(sm, rp, "")
p.arrow(pl, sm, "refresh", dashed=True, points=[(560, 160), (560, 280)])
p.arrow(app, pbi, "")
p.arrow(app, cl, "")
p.arrow(app, sql, "guarded SQL (T-SQL)", points=[(1180, 280), (1180, 530)])
p.legend(1220, 600)
pages.append(p)

# ---------- 3. Deployment ----------
p = Page("dep", "3 Deployment", 1600, 780)
p.title("Deployment: Git -> fabric-cicd -> DEV and PROD workspaces (not run here: needs the owner's Fabric tenant)")
p.group("GitHub", 40, 90, 520, 640, INFRA)
for i, t in enumerate(["ci.yml: app (lint, 27 unit, schema validator)", "ci.yml: semantic-model (Windows, Tabular Editor BPA, 71 rules)",
                       "ci.yml: lakehouse (Spark 4.3 + Delta, real 100K run, 8 Spark tests, 20 eval queries)",
                       "deploy.yml (manual): build wheel -> fabric-cicd publish_all_items", "parameter.yml: SQL endpoint, workspace, connection per env",
                       "parity_check.py: DAX vs SQL reference + RLS check"]):
    p.box(t, 60, 130 + i * 95, 480, 70, INFRA)
p.group("Microsoft Fabric (F-SKU capacity)", 620, 90, 940, 640, EXT)
for j, env in enumerate(["DEV workspace", "PROD workspace"]):
    x = 650 + j * 460
    p.group(env, x, 130, 420, 560, OURS)
    for i, t in enumerate(["lh_contoso Lakehouse", "env_contoso Environment", "3 notebooks", "pl_contoso_daily", "Semantic model + Report", "SQL analytics endpoint"]):
        p.box(t, x + 20, 170 + i * 82, 380, 60, OURS if i < 5 else INFRA)
pages.append(p)

# ---------- 4. Data flow ----------
p = Page("df", "4 Data flow", 1650, 640)
p.title("Data flow: extract to executive screen")
a = p.box("Files/landing<br>8 CSV files", 40, 150, 170, 70, EXT)
b = p.db("bronze_*<br>as delivered + batch id", 260, 140, 180, 90)
c = p.box("silver: typed, latest batch<br>per key, rules", 490, 150, 220, 70, OURS)
q = p.db("silver_quarantine_*<br>failed rules listed", 490, 300, 220, 90)
d = p.db("silver_*", 760, 140, 140, 90)
e = p.box("gold: star schema,<br>budget, RLS map, no PII", 950, 150, 220, 70, OURS)
f = p.db("dim_* / fact_*", 1220, 140, 160, 90)
g = p.box("semantic model<br>(incremental, RLS)", 1220, 320, 180, 60, OURS)
h = p.box("report / embed", 1220, 450, 180, 50, OURS)
i = p.box("text-to-SQL<br>(same RLS)", 950, 450, 200, 60, OURS)
r = p.box("reference.json<br>SQL truth for parity", 950, 320, 200, 60, INFRA)
for x, y, l in [(a, b, ""), (b, c, ""), (c, d, "pass"), (d, e, ""), (e, f, ""), (f, g, ""), (g, h, "")]:
    p.arrow(x, y, l)
p.arrow(c, q, "fail", color=RED)
p.arrow(f, i, "", points=[(1300, 420), (1050, 420)])
p.arrow(f, r, "", dashed=True, points=[(1300, 290), (1050, 290)])
p.text(">1% quarantined: the silver notebook fails the pipeline, no refresh", 490, 400, 420, 22, 11, color=RED)
p.legend(60, 430)
pages.append(p)

# ---------- 5. Sequence ----------
p = Page("seq", "5 Sequence", 1700, 960)
p.title("Sequence: a market manager opens the app and asks a question", "Normal path in black, failure paths in red")
xs = lifelines(p, [("Browser", EXT), ("Web app", OURS), ("Entra ID", EXT), ("Power BI REST", EXT), ("Claude", EXT), ("SQL endpoint", DATA)], height=800)
msg(p, xs, 0, 1, "GET / (signed in: manager.europe@)", 160)
msg(p, xs, 1, 5, "security_country -> DE FR GB IT NL", 200)
msg(p, xs, 1, 2, "client credentials (service principal)", 245)
msg(p, xs, 1, 3, "GenerateToken, identity roles=[Market managers]", 285)
msg(p, xs, 3, 1, "embed token (RLS applied in the model)", 320)
msg(p, xs, 0, 1, "POST /api/ask 'growth by category in Germany'", 370)
msg(p, xs, 1, 4, "schema + question (no data)", 410)
msg(p, xs, 4, 1, "SQL + explanation (structured output)", 445)
msg(p, xs, 1, 5, "guarded SQL with RLS CTEs, LIMIT 1000", 490)
msg(p, xs, 5, 0, "rows (own markets only)", 530)
p.add(f"rounded=1;arcSize=4;html=1;whiteSpace=wrap;fillColor=none;strokeColor={RED};strokeWidth=1.5;fontSize=12;align=left;verticalAlign=top;spacingLeft=12;spacingTop=6;",
      "<b>alt: failure paths</b>", 40, 570, 1640, 370)
msg(p, xs, 4, 1, "SQL reads files / other tables / DDL -> rejected 422", 620, RED)
msg(p, xs, 4, 1, "query avoids dim_customer -> RLS CTEs still filter fact_sales", 665, RED)
msg(p, xs, 4, 1, "stop_reason refusal (fallback model tried first) -> 422", 710, RED)
msg(p, xs, 1, 0, "user not in security_country -> 403", 755, RED)
msg(p, xs, 2, 1, "invalid_client -> explicit error, no embed", 800, RED)
msg(p, xs, 1, 0, "no Anthropic key -> 503 'questions need a key'", 845, RED)
pages.append(p)

# ---------- 6. Use cases ----------
p = Page("uc", "6 Use cases", 1400, 720)
p.title("Use cases")
ex = p.person("Executive", 80, 180)
mm = p.person("Market manager", 80, 430)
dv = p.person("BI developer", 1250, 300)
p.group("Contoso exec suite", 260, 90, 900, 590, OURS)
items = [("See sales, margin, growth, budget variance", 290, 120), ("Compare markets and categories", 290, 200), ("See own markets only (RLS)", 290, 300),
         ("Ask questions in plain English", 290, 380), ("Check delivery performance", 290, 460), ("Open the report in the web app", 290, 540),
         ("Change measures in TMDL, review in a PR", 740, 200), ("Deploy DEV then PROD", 740, 300), ("Verify DAX against SQL", 740, 400)]
els = [p.add(f"ellipse;html=1;whiteSpace=wrap;fillColor={FILL[OURS]};strokeColor={OURS};fontSize=11;", t, x, y, 380, 56) for t, x, y in items]
for k in (0, 1, 3, 4, 5):
    p.line(ex, els[k])
for k in (2, 3, 4, 5):
    p.line(mm, els[k])
for k in (6, 7, 8):
    p.line(dv, els[k])
pages.append(p)

# ---------- 7. Modules ----------
p = Page("mod", "7 Modules", 1500, 760)
p.title("Modules")
for k, (t, f) in enumerate([("src/contoso_lake/bronze.py", ["CSV -> Delta, batch id"]), ("src/contoso_lake/silver.py", ["types, latest batch, rules, quarantine"]),
                            ("src/contoso_lake/gold.py", ["star schema, budget, RLS map"]), ("src/contoso_lake/reference.py", ["SQL truth for DAX parity"]),
                            ("fabric/*.Notebook, *.DataPipeline", ["thin notebooks importing contoso_lake"])]):
    p.table(t, f, 60, 110 + k * 110, OURS, 340)
for k, (t, f) in enumerate([("fabric/Contoso.SemanticModel (TMDL)", ["10 tables, 18 measures, calc group", "roles, refresh policy"]),
                            ("fabric/Contoso.Report (PBIR)", ["3 pages, 18 visuals, custom theme"]), ("fabric/parameter.yml + deploy/", ["fabric-cicd per env"]),
                            ("scripts/validate_fabric.py", ["schemas + field references"]), ("scripts/parity_check.py", ["DAX vs SQL, RLS"])]):
    p.table(t, f, 470, 110 + k * 110, OURS if k < 3 else INFRA, 360)
for k, (t, f) in enumerate([("src/exec_app/guard.py", ["sqlglot: SELECT only, catalog,", "LIMIT, RLS CTEs, T-SQL"]), ("src/exec_app/ask.py", ["Claude structured output"]),
                            ("src/exec_app/embed.py", ["MSAL + GenerateToken"]), ("src/exec_app/main.py + static", ["FastAPI, Tabler, ApexCharts, powerbi-client"])]):
    p.table(t, f, 900, 110 + k * 120, OURS, 360)
pages.append(p)

# ---------- 8. ERD ----------
p = Page("erd", "8 ERD", 1650, 800)
p.title("Gold star schema (semantic model names in brackets)")
fs = p.table("fact_sales [Sales]", ["<b>OrderKey, LineNumber</b>", "OrderDate -> dim_date", "CustomerKey, StoreKey, ProductKey", "Quantity, SalesAmount, CostAmount",
                                   "DiscountAmount, CurrencyCode, DeliveryDays", "partitioned by OrderYear"], 600, 300, OURS, 300)
fb = p.table("fact_budget [Budget]", ["<b>MarketCode, Category, MonthStart</b>", "BudgetAmount"], 1050, 520, OURS, 280)
dd = p.table("dim_date [Calendar]", ["<b>Date</b>", "Year, Quarter, YearMonth, Month..."], 600, 90, DATA, 300)
dc = p.table("dim_customer [Customer]", ["<b>CustomerKey</b>", "City, State, CountryCode", "Gender, Occupation, AgeBand", "(no names, addresses)"], 150, 280, DATA, 280)
dm = p.table("dim_market [Market]", ["<b>CountryCode</b>", "Country, Continent"], 150, 520, DATA, 280)
dp = p.table("dim_product [Product]", ["<b>ProductKey</b>", "names, brand, Category, Subcategory"], 1050, 280, DATA, 280)
dk = p.table("dim_category [Category]", ["<b>Category</b>"], 1400, 400, DATA, 200)
ds = p.table("dim_store [Store]", ["<b>StoreKey</b>", "name, country, IsOnline"], 600, 590, DATA, 300)
sc = p.table("security_country [Security]", ["UserPrincipalName", "CountryCode", "(read by the RLS role only)"], 150, 680, INFRA, 280)
rel = f"edgeStyle=entityRelationEdgeStyle;html=1;endArrow=ERmandOne;startArrow=ERzeroToMany;strokeColor={GREY};"
for x, y in [(fs, dd), (fs, dc), (fs, dp), (fs, ds), (dc, dm), (dp, dk), (fb, dk), (fb, dm), (fb, dd)]:
    p.add(rel, edge=True, src=x, tgt=y)
pages.append(p)

# ---------- 9. States ----------
p = Page("st", "9 State machine", 1550, 640)
p.title("State machines: a daily run and a source row")
d1 = p.dot(40, 135)
s = [p.state(t, 100 + i * 230, 120, c, 190) for i, (t, c) in enumerate([("copying", EXT), ("bronze loaded", INFRA), ("silver validated", OURS), ("gold built", DATA), ("model refreshed", DATA)])]
p.arrow(d1, s[0], "")
p.text("daily, 05:00 UTC", 100, 90, 200, 22, 11)
for x, y in zip(s, s[1:], strict=False):
    p.arrow(x, y, "")
fl = p.state("failed: alert email,<br>model keeps yesterday", 560, 260, RED, 230)
p.arrow(s[2], fl, ">1% quarantined", color=RED)
p.arrow(s[1], fl, "notebook error (1 retry)", color=RED, points=[(425, 285)])
d2 = p.dot(40, 445)
r1 = p.state("bronze row<br>(batch n)", 100, 430, INFRA)
r2 = p.state("silver row", 400, 370, DATA)
r3 = p.state("quarantined<br>(rule names)", 400, 500, RED)
r4 = p.state("replaced by<br>batch n+1", 700, 370, INFRA)
p.arrow(d2, r1, "")
p.arrow(r1, r2, "rules pass, latest for key", points=[(200, 395)])
p.arrow(r1, r3, "rule fails", color=RED, points=[(200, 525)])
p.arrow(r2, r4, "newer batch, same key")
p.legend(1200, 420)
pages.append(p)

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text('<mxfile host="generate_diagrams.py">' + "".join(pg.xml() for pg in pages) + "</mxfile>\n", encoding="utf-8")
print(f"wrote {OUT} ({len(pages)} pages)")
