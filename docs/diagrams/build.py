"""Draw the report diagrams as SVG: python docs/diagrams/build.py"""

from html import escape
from pathlib import Path

INK, MUTED, BRAND, TINT, LINE = "#17252f", "#566672", "#14566b", "#e8f1f5", "#83949f"


class Drawing:
    def __init__(self, width, height, title):
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'width="{width}" height="{height}" role="img" font-size="16" fill="{INK}" '
            'font-family="Helvetica, Arial, sans-serif">',
            f"<title>{escape(title)}</title>",
            "<defs>",
            marker("solid", '<path d="M0 0L12 6L0 12z"/>'),
            marker("open", f'<path d="M1 1L11 6L1 11" fill="none" stroke="{INK}"/>'),
            marker("hollow", f'<path d="M1 1L15 8L1 15z" fill="#fff" stroke="{INK}"/>', 16, 15),
            # Crow's foot endings: exactly one, and zero or many
            marker("one", f'<path d="M4 1V15M9 1V15" stroke="{INK}"/>', 16, 14),
            marker(
                "many",
                f'<path d="M12 8L24 1M12 8L24 15M12 8H24" stroke="{INK}"/>'
                f'<circle cx="7" cy="8" r="4.5" fill="#fff" stroke="{INK}"/>',
                24,
                24,
                16,
            ),
            "</defs>",
            f'<rect width="{width}" height="{height}" fill="#fff"/>',
        ]

    def rect(self, x, y, w, h, fill="#fff", stroke=INK, dash=None, radius=0):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
            f'fill="{fill}" stroke="{stroke}"{extra}/>'
        )

    def text(self, x, y, value, anchor="middle", size=16, weight=400, fill=INK, back=False):
        halo = ' stroke="#fff" stroke-width="6" paint-order="stroke"' if back else ""
        for index, row in enumerate(value.split("\n")):
            self.parts.append(
                f'<text x="{x}" y="{y + index * size * 1.25}" text-anchor="{anchor}" '
                f'font-size="{size}" font-weight="{weight}" fill="{fill}"{halo}>'
                f"{escape(row)}</text>"
            )

    def line(self, points, end=None, start=None, dash=None, stroke=INK):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        extra += f' marker-end="url(#{end})"' if end else ""
        extra += f' marker-start="url(#{start})"' if start else ""
        path = " ".join(f"{x},{y}" for x, y in points)
        self.parts.append(f'<polyline points="{path}" fill="none" stroke="{stroke}"{extra}/>')

    def add(self, svg):
        self.parts.append(svg)

    def save(self, name):
        path = Path(__file__).with_name(f"{name}.svg")
        path.write_text("\n".join([*self.parts, "</svg>\n"]), encoding="utf-8")
        print(path.name)


def marker(name, shape, size=12, ref=11, height=None):
    height = height or size
    return (
        f'<marker id="{name}" markerWidth="{size}" markerHeight="{height}" refX="{ref}" '
        f'refY="{height / 2}" orient="auto-start-reverse" markerUnits="userSpaceOnUse">'
        f"{shape}</marker>"
    )


def use_case():
    d = Drawing(900, 870, "Use case diagram")

    def actor(x, y, name):
        d.add(
            f'<g fill="none" stroke="{INK}" stroke-width="2"><circle cx="{x}" cy="{y}" r="14" '
            f'fill="#fff"/><path d="M{x} {y + 14}v38M{x - 24} {y + 28}h48M{x} {y + 52}l-20 30'
            f'M{x} {y + 52}l20 30"/></g>'
        )
        d.text(x, y + 106, name, weight=700)

    d.rect(300, 20, 570, 830, fill="#fbfcfd")
    d.text(585, 50, "Patient Profile Management System", size=18, weight=700)

    def case(y, label, actor_y):
        d.line([(146, actor_y), (440, y)], stroke=LINE)
        d.add(f'<ellipse cx="585" cy="{y}" rx="145" ry="27" fill="{TINT}" stroke="{BRAND}"/>')
        d.text(585, y + 6, label)

    shared = ["Sign in", "Search and filter patients", "View patient and notes", "Create patient",
              "Edit patient", "Add visit note", "View clinic summary"]  # fmt: skip
    for index, label in enumerate(shared):
        case(100 + index * 70, label, 250)
    for index, label in enumerate(
        [
            "Archive patient",
            "Create staff account",
            "View access history and activity",
            "List archived patients",
        ]
    ):
        case(600 + index * 70, label, 705)
    actor(120, 210, "Clinician")
    actor(120, 665, "Administrator")
    d.line([(120, 647), (120, 326)], end="hollow")
    d.text(134, 480, "inherits all\nclinician actions", anchor="start", size=14, fill=MUTED)
    d.save("use-case")


def architecture():
    d = Drawing(940, 660, "Cloud architecture diagram")

    def box(x, y, w, h, title, detail):
        d.rect(x, y, w, h, fill=TINT, stroke=BRAND, radius=4)
        rows = detail.count("\n") + 1
        top = y + h / 2 - (rows * 17.5) / 2
        d.text(x + w / 2, top, title, weight=700)
        d.text(x + w / 2, top + 21, detail, size=14)

    box(20, 270, 190, 110, "Web browser", "Clinician or\nadministrator")
    d.rect(300, 20, 620, 620, stroke=INK)
    d.text(316, 46, "AWS Cloud, eu-west-2 (London)", anchor="start", weight=700)
    box(440, 75, 340, 90, "Amazon S3 static website", "HTML, CSS and JavaScript client files")

    d.rect(330, 200, 570, 420, stroke=MUTED, dash="8 5")
    d.text(346, 226, "VPC", anchor="start", weight=700, fill=MUTED)
    d.rect(360, 245, 510, 180, stroke=BRAND)
    d.text(376, 270, "AWS Elastic Beanstalk, single EC2 instance", anchor="start", weight=700)
    d.text(376, 408, "Security group: port 80 from the internet", anchor="start", size=14)
    box(380, 290, 190, 90, "Nginx proxy", "Port 80")
    box(660, 290, 190, 90, "FastAPI service", "Python")
    d.line([(570, 335), (660, 335)], end="solid")

    d.rect(500, 485, 370, 120, stroke=BRAND)
    box(660, 500, 190, 65, "Amazon RDS", "PostgreSQL")
    d.text(514, 592, "Security group: port 5432 from Beanstalk only", anchor="start", size=14)
    d.line([(755, 380), (755, 500)], end="solid")
    d.text(743, 458, "SQL over TLS, port 5432", anchor="end", size=14, back=True)

    d.line([(115, 270), (115, 120), (440, 120)], end="solid")
    d.text(128, 75, "1. Load client\nHTTP GET", anchor="start", size=14)
    d.line([(210, 335), (380, 335)], end="solid")
    d.text(217, 300, "2. API calls", anchor="start", size=14, back=True)
    d.text(217, 320, "HTTP, JSON", anchor="start", size=14, back=True)
    d.text(217, 357, "JWT bearer", anchor="start", size=14, back=True)
    d.save("cloud-architecture")


def sequence():
    d = Drawing(960, 1130, "Sequence diagram: sign in, then create a patient")
    user, client, api, db = 90, 330, 610, 860
    for x, name in ((user, "Clinician"), (client, "Web client"),
                    (api, "FastAPI service"), (db, "Database")):  # fmt: skip
        d.line([(x, 60), (x, 1110)], dash="6 5", stroke=LINE)
        d.rect(x - 75, 20, 150, 40, fill=TINT, stroke=BRAND)
        d.text(x, 46, name, weight=700)

    def call(y, a, b, label):
        d.line([(a, y), (b, y)], end="solid")
        d.text((a + b) / 2, y - 8, label, size=14, back=True)

    def reply(y, a, b, label):
        d.line([(a, y), (b, y)], end="open", dash="6 4")
        d.text((a + b) / 2, y - 8, label, size=14, back=True)

    def own(y, x, label):
        d.line([(x, y), (x + 34, y), (x + 34, y + 20), (x, y + 20)], end="solid")
        d.text(x + 42, y + 15, label, anchor="start", size=14, back=True)

    def alt(top, middle, bottom, first, second):
        d.rect(24, top, 912, bottom - top, fill="none", stroke=MUTED)
        d.add(f'<path d="M24 {top}h52v16l-10 10h-42z" fill="#fff" stroke="{MUTED}"/>')
        d.text(48, top + 18, "alt", size=14, weight=700)
        d.text(88, top + 18, f"[{first}]", anchor="start", size=14, weight=700, back=True)
        d.line([(24, middle), (936, middle)], dash="8 5", stroke=MUTED)
        d.text(88, middle + 20, f"[{second}]", anchor="start", size=14, weight=700, back=True)

    call(100, user, client, "Enter email and password")
    call(140, client, api, "POST /auth/login")
    call(180, api, db, "SELECT user by email")
    reply(220, db, api, "User row, or none")
    own(238, api, "Verify Argon2 hash")
    alt(280, 370, 460, "email or password wrong", "credentials valid")
    reply(325, api, client, "401")
    reply(350, client, user, "Show error")
    reply(415, api, client, "200, JWT and role")
    reply(445, client, user, "Show patient list")

    call(500, user, client, "Complete patient form")
    call(540, client, api, "POST /patients, bearer token")
    own(558, api, "Check signature and expiry")
    call(615, api, db, "SELECT user by token ID")
    reply(655, db, api, "User row")
    own(673, api, "Validate patient fields")
    call(730, api, db, "INSERT patient")
    alt(755, 875, 1090, "MRN already exists", "MRN is unique")
    reply(800, db, api, "Unique constraint error")
    reply(830, api, client, "409")
    reply(860, client, user, "Show error on MRN field")
    reply(925, db, api, "Patient ID")
    call(965, api, db, "INSERT audit event, COMMIT")
    reply(1005, db, api, "Committed")
    reply(1035, api, client, "201, patient")
    reply(1070, client, user, "Show “MRN saved” and profile")
    d.save("sequence-create-patient")


def entity_relationship():
    d = Drawing(1000, 680, "Entity relationship diagram")

    def table(x, y, w, name, columns):
        d.rect(x, y, w, 34, fill=BRAND, stroke=BRAND)
        d.text(x + 12, y + 23, name, anchor="start", weight=700, fill="#fff")
        d.rect(x, y + 34, w, len(columns) * 24 + 12, stroke=BRAND)
        for index, (key, column, kind) in enumerate(columns):
            row = y + 58 + index * 24
            d.text(x + 10, row, key, anchor="start", size=13, weight=700, fill=BRAND)
            d.text(x + 44, row, column, anchor="start", size=14)
            d.text(x + w - 10, row, kind, anchor="end", size=13, fill=MUTED)

    table(20, 230, 260, "users", [
        ("PK", "id", "integer"), ("UK", "email", "varchar(254)"),
        ("", "full_name", "varchar(120)"), ("", "password_hash", "varchar(255)"),
        ("", "role", "varchar(20)"), ("", "created_at", "timestamptz"),
    ])  # fmt: skip
    table(370, 30, 260, "visit_notes", [
        ("PK", "id", "integer"), ("FK", "patient_id", "integer"), ("FK", "author_id", "integer"),
        ("", "summary", "text"), ("", "diagnosis ?", "varchar(300)"),
        ("", "created_at", "timestamptz"),
    ])  # fmt: skip
    table(370, 440, 260, "audit_events", [
        ("PK", "id", "integer"), ("FK", "user_id", "integer"), ("FK", "patient_id", "integer"),
        ("", "action", "varchar(20)"), ("", "created_at", "timestamptz"),
    ])  # fmt: skip
    table(710, 150, 270, "patients", [
        ("PK", "id", "integer"), ("UK", "mrn", "varchar(30)"),
        ("", "full_name", "varchar(120)"), ("", "date_of_birth", "date"),
        ("", "gender ?", "varchar(20)"), ("", "phone ?", "varchar(30)"),
        ("", "blood_group ?", "varchar(3)"), ("", "allergies ?", "varchar(500)"),
        ("", "emergency_contact ?", "varchar(200)"), ("", "created_at", "timestamptz"),
        ("", "updated_at", "timestamptz"), ("", "archived_at ?", "timestamptz"),
    ])  # fmt: skip
    for points, x, y, label in (
        ([(150, 230), (150, 130), (370, 130)], 160, 120, "writes"),
        ([(150, 420), (150, 530), (370, 530)], 160, 552, "performs"),
        ([(845, 150), (845, 100), (630, 100)], 700, 90, "has"),
        ([(845, 484), (845, 550), (630, 550)], 700, 572, "is logged in"),
    ):
        d.line(points, start="one", end="many")
        d.text(x, y, label, anchor="start", size=14, back=True)
    d.text(20, 655, "PK = primary key, FK = foreign key, UK = unique, ? = optional",
           anchor="start", size=14, fill=MUTED)  # fmt: skip
    d.save("entity-relationship")


if __name__ == "__main__":
    use_case()
    architecture()
    sequence()
    entity_relationship()
