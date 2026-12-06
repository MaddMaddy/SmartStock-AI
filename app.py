import os
import smtplib
import sqlite3
from datetime import datetime
from email.message import EmailMessage

import pandas as pd
import streamlit as st
from google import genai
from google.genai import types


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="SmartStock AI",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# =========================================================
# CUSTOM DESIGN
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #11110F;
    --surface: #1C1B18;
    --surface2: #25231E;
    --gold: #D4AF57;
    --gold-light: #E8C875;
    --muted: #AAA397;
    --white: #F5F0E5;
    --border: rgba(212,175,87,0.25);
}

- {
    font-family: 'Poppins', sans-serif !important;
}

.stApp {
    background: var(--bg);
    color: var(--white);
}

.main .block-container {
    padding-top: 1.5rem;
    padding-bottom: 3rem;
    max-width: 1450px;
    animation: pageFade 0.5s ease-in-out;
}

@keyframes pageFade {
    from {
        opacity: 0;
        transform: translateY(10px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

/* Headings */

h1, h2, h3 {
    color: var(--gold) !important;
    font-weight: 700 !important;
}

p, label, span {
    color: var(--white);
}

/* Top navigation */

.top-brand {
    color: var(--gold);
    font-size: 25px;
    font-weight: 800;
    letter-spacing: 0.3px;
    padding-top: 5px;
    cursor: pointer;
    user-select: none;
}

.top-subtitle {
    color: var(--muted);
    font-size: 11px;
    letter-spacing: 2px;
    margin-top: -4px;
    cursor: pointer;
    user-select: none;
}

/* Logo button styling scoped ONLY to top navbar first column */
.main .block-container > div > div > div[data-testid="stHorizontalBlock"]:first-of-type > div:first-child .stButton > button {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
    margin: 0 !important;
    text-align: left !important;
    justify-content: flex-start !important;
    height: auto !important;
    min-height: 0 !important;
    line-height: 1.25 !important;
    transform: none !important;
}

.main .block-container > div > div > div[data-testid="stHorizontalBlock"]:first-of-type > div:first-child .stButton > button:hover,
.main .block-container > div > div > div[data-testid="stHorizontalBlock"]:first-of-type > div:first-child .stButton > button:focus,
.main .block-container > div > div > div[data-testid="stHorizontalBlock"]:first-of-type > div:first-child .stButton > button:active {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    transform: none !important;
}

.main .block-container > div > div > div[data-testid="stHorizontalBlock"]:first-of-type > div:first-child .stButton > button p {
    color: var(--gold) !important;
    font-size: 25px !important;
    font-weight: 800 !important;
    letter-spacing: 0.3px !important;
    line-height: 1.2 !important;
    margin: 0 !important;
}

.main .block-container > div > div > div[data-testid="stHorizontalBlock"]:first-of-type > div:first-child .stButton > button p::after {
    content: "\\A SMART INVENTORY SYSTEM";
    white-space: pre;
    display: block;
    color: var(--muted) !important;
    font-size: 11px !important;
    font-weight: 400 !important;
    letter-spacing: 2px !important;
    margin-top: 2px;
}

.stButton > button {
    border-radius: 10px !important;
    font-weight: 600 !important;
    transition: all 0.25s ease !important;
    border: 1px solid var(--border) !important;
}

.stButton > button:hover {
    transform: translateY(-2px);
    border-color: var(--gold) !important;
    box-shadow: 0 5px 16px rgba(212,175,87,0.18);
}

.stButton > button:active {
    transform: scale(0.98);
}

.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #D4AF57, #B58B32) !important;
    color: #171614 !important;
    border: none !important;
}

/* Inputs */

.stTextInput input,
.stNumberInput input,
.stTextArea textarea,
.stSelectbox div[data-baseweb="select"] {
    background: #25231E !important;
    color: var(--white) !important;
    border-radius: 10px !important;
    border: 1px solid #66532F !important;
}

.stTextInput input:focus,
.stNumberInput input:focus,
.stTextArea textarea:focus {
    border-color: var(--gold) !important;
}

/* Select menu */

div[data-baseweb="popover"],
div[data-baseweb="menu"] {
    background: #25231E !important;
}

/* Metrics */

[data-testid="stMetric"] {
    background: linear-gradient(145deg, #28251E, #1B1A17);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 21px;
    min-height: 125px;
    transition: all 0.25s ease;
}

[data-testid="stMetric"]:hover {
    transform: translateY(-4px);
    border-color: var(--gold);
    box-shadow: 0 8px 20px rgba(212,175,87,0.10);
}

[data-testid="stMetricLabel"] {
    color: #C7BEAB !important;
}

[data-testid="stMetricValue"] {
    color: var(--gold-light) !important;
    font-weight: 700 !important;
}

/* Feature cards */

.feature-card {
    background: linear-gradient(145deg, #29251C, #191815);
    padding: 25px;
    border-radius: 17px;
    border: 1px solid var(--border);
    min-height: 180px;
    transition: all 0.3s ease;
    box-shadow: 0 5px 18px rgba(0,0,0,0.18);
}

.feature-card:hover {
    transform: translateY(-6px);
    border-color: var(--gold);
    box-shadow: 0 12px 28px rgba(212,175,87,0.13);
}

.feature-icon {
    width: 52px;
    height: 52px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 14px;
    background: linear-gradient(135deg, #D4AF57, #8F7135);
    color: #171614;
    font-size: 28px;
    font-weight: 800;
    margin-bottom: 15px;
}

.feature-card h3 {
    font-size: 18px;
    margin-bottom: 8px;
}

.feature-card p {
    color: #C5BFAF;
    font-size: 13px;
    line-height: 1.7;
}

/* Hero section */

.hero-section {
    background: linear-gradient(130deg, #30291D, #171512 70%);
    border: 1px solid #8F7135;
    border-radius: 20px;
    padding: 48px 25px;
    text-align: center;
    margin: 10px 0 30px 0;
    box-shadow: 0 10px 35px rgba(0,0,0,0.25);
}

.hero-label {
    color: var(--gold);
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 4px;
}

.hero-title {
    color: #F5F0E5;
    font-size: 39px;
    font-weight: 800;
    margin: 12px 0;
}

.hero-description {
    color: #C5BFAF;
    font-size: 15px;
}

/* Page headings */

.brand-banner {
    font-size: 27px;
    font-weight: 800;
    color: var(--gold);
    margin-bottom: 5px;
}

.muted-sub {
    color: var(--muted);
    font-size: 13px;
    margin-bottom: 22px;
}

.sec-title {
    font-size: 23px;
    font-weight: 700;
    color: var(--gold);
    margin: 8px 0 15px 0;
}

.section-description {
    color: var(--muted);
    font-size: 13px;
    margin-top: -10px;
    margin-bottom: 18px;
}

/* Containers */

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #1C1B18;
    border-color: var(--border) !important;
    border-radius: 15px !important;
}

/* Custom Styled Tables for Products & Reports */

.styled-table-wrap {
    width: 100%;
    overflow-x: auto;
    border: 1px solid var(--border);
    border-radius: 14px;
    background: #1C1B18;
    box-shadow: 0 6px 22px rgba(0,0,0,0.2);
}

table.smart-table {
    width: 100%;
    border-collapse: collapse;
    text-align: left;
}

table.smart-table thead th {
    background: linear-gradient(135deg, #352C1B, #241E14);
    color: var(--gold-light) !important;
    font-size: 12px !important;
    font-weight: 700 !important;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    padding: 14px 16px;
    border-bottom: 2px solid var(--gold);
    white-space: nowrap;
}

table.smart-table tbody td {
    color: var(--white) !important;
    font-size: 13.5px !important;
    font-weight: 400 !important;
    padding: 12px 16px;
    border-bottom: 1px solid rgba(212,175,87,0.12);
    white-space: nowrap;
}

table.smart-table tbody tr:nth-child(even) {
    background: rgba(37, 35, 30, 0.55);
}

table.smart-table tbody tr:hover {
    background: rgba(212, 175, 87, 0.10);
}

table.smart-table tbody tr:last-child td {
    border-bottom: none;
}

.low-stock-alert {
    color: #FF5252 !important;
    background: rgba(255, 82, 82, 0.16);
    border: 1px solid rgba(255, 82, 82, 0.55);
    padding: 4px 10px;
    border-radius: 8px;
    font-weight: 700 !important;
    display: inline-block;
}

/* Dataframes */

[data-testid="stDataFrame"] {
    border: 1px solid var(--border);
    border-radius: 12px;
    overflow: hidden;
}

/* Chat */

[data-testid="stChatMessage"] {
    background: #201F1B;
    border: 1px solid rgba(212,175,87,0.15);
    border-radius: 14px;
    padding: 12px;
    margin-bottom: 10px;
}

[data-testid="stChatMessageAvatar"] {
    display: flex !important;
    visibility: visible !important;
    opacity: 1 !important;
}

[data-testid="stChatInput"] textarea {
    background: #25231E !important;
    color: white !important;
}

/* Dividers */

hr {
    border-color: rgba(212,175,87,0.22) !important;
}

/* Alerts */

[data-testid="stAlert"] {
    border-radius: 12px;
}

/* Footer */

.app-footer {
    text-align: center;
    color: #817B70;
    font-size: 12px;
    padding: 25px 0 5px 0;
}

/* Mobile adjustments */

@media (max-width: 768px) {
    .hero-title {
        font-size: 27px;
    }

    .hero-section {
        padding: 30px 15px;
    }

    .main .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
    }
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# GEMINI & EMAIL CONFIGURATION
# =========================================================

def get_secret_or_env(key: str, default: str = "") -> str:
    val = os.getenv(key, "").strip()
    if val:
        return val
    try:
        return str(st.secrets[key]).strip()
    except Exception:
        return default


GEMINI_API_KEY = get_secret_or_env("GEMINI_API_KEY", "")
SMTP_HOST = get_secret_or_env("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(get_secret_or_env("SMTP_PORT", "587") or 587)
SMTP_EMAIL = get_secret_or_env("SMTP_EMAIL", "")
SMTP_PASSWORD = get_secret_or_env("SMTP_PASSWORD", "").replace(" ", "")

client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None


# =========================================================
# DATABASE CONFIGURATION
# =========================================================

DB = "smartstock_ui.db"
DEFAULT_MIN_LEVEL = 3


def get_conn():
    return sqlite3.connect(DB, timeout=10, check_same_thread=False)


def log_movement(c, product_name: str, movement_label: str,
                 qty: int, dt_str: str = None):

    ts = dt_str or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    c.execute(
        """
        INSERT INTO stock_movements
        (product_name, movement_type, quantity, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (product_name, movement_label, int(qty), ts),
    )


def init_db():

    c = get_conn()

    c.execute(
        """
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            category TEXT,
            quantity INTEGER,
            min_threshold INTEGER DEFAULT 3,
            unit_price REAL,
            supplier_email TEXT,
            is_active INTEGER DEFAULT 1
        )
        """
    )

    c.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT,
            movement_type TEXT,
            quantity INTEGER,
            created_at TEXT
        )
        """
    )

    c.execute(
        """
        CREATE TABLE IF NOT EXISTS low_stock_alerts (
            product_id INTEGER PRIMARY KEY,
            last_alerted_at TEXT
        )
        """
    )

    if c.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:

        c.executemany(
            """
            INSERT INTO products
            (name, category, quantity, min_threshold,
             unit_price, supplier_email, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("Charger", "Accessories", 2, DEFAULT_MIN_LEVEL,
                 40.0, "orders@gadget.pk", 1),

                ("pen", "Accessories", 100, DEFAULT_MIN_LEVEL,
                 20.0, "orders@gadget.pk", 1),

                ("Keyboard", "Accessories", 108, DEFAULT_MIN_LEVEL,
                 1500.0, "orders@gadget.pk", 1),

                ("Mouse", "Accessories", 12, DEFAULT_MIN_LEVEL,
                 800.0, "orders@gadget.pk", 1),

                ("Laptop", "Electronics", 65, DEFAULT_MIN_LEVEL,
                 50000.0, "supply@tech.pk", 1),
            ],
        )

    else:

        c.execute(
            """
            UPDATE products
            SET min_threshold = ?
            WHERE min_threshold IS NULL OR min_threshold != ?
            """,
            (DEFAULT_MIN_LEVEL, DEFAULT_MIN_LEVEL),
        )

    if c.execute("SELECT COUNT(*) FROM stock_movements").fetchone()[0] == 0:

        seed_moves = [
            ("Charger", "- SOLD ITEMS", 18, "2026-12-05 11:32:56"),
            ("Mouse", "+ NEW STOCK", 10, "2026-12-05 10:34:14"),
            ("Mouse", "- SOLD ITEMS", 15, "2026-12-05 10:30:07"),
            ("Laptop", "+ NEW STOCK", 50, "2026-12-05 10:29:18"),
            ("Keyboard", "+ NEW STOCK", 100, "2026-12-05 10:29:01"),
            ("Mouse", "- SOLD ITEMS", 3, "2026-12-05 09:51:23"),
        ]

        for prod, m_type, q_val, dt_v in seed_moves:
            log_movement(c, prod, m_type, q_val, dt_v)

    c.commit()
    c.close()


init_db()


# =========================================================
# LOW STOCK & SUPPLIER EMAIL TRIGGER
# =========================================================

def send_supplier_low_stock_email(
    supplier_email: str,
    product_name: str,
    category: str,
    qty: int,
    min_lvl: int,
):
    if not supplier_email or "@" not in supplier_email:
        return False, f"Supplier email missing for '{product_name}'."

    if not SMTP_EMAIL or not SMTP_PASSWORD:
        return (
            False,
            f"Low stock email for '{product_name}' skipped: SMTP_EMAIL / SMTP_PASSWORD not set.",
        )

    msg = EmailMessage()
    msg["Subject"] = f"Low Stock Alert: {product_name} ({qty} left)"
    msg["From"] = SMTP_EMAIL
    msg["To"] = supplier_email
    msg.set_content(
        f"Hello,\n\n"
        f"This is an automated low-stock alert from SmartStock AI.\n\n"
        f"Product: {product_name}\n"
        f"Category: {category}\n"
        f"Current Stock: {qty} units\n"
        f"Minimum Threshold: {min_lvl} units\n\n"
        f"Your product is below the minimum stock level. Please arrange a restock as soon as possible.\n\n"
        f"Regards,\nSmartStock AI"
    )

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
            server.starttls()
            server.login(SMTP_EMAIL, SMTP_PASSWORD)
            server.send_message(msg)
        return True, f"Low stock email sent to {supplier_email} for '{product_name}'."
    except Exception as e:
        return False, f"Failed to send email to {supplier_email}: {e}"


def sync_low_stock_alerts(target_product_name: str = None):
    c = get_conn()
    notices = []

    try:
        if target_product_name:
            rows = c.execute(
                """
                SELECT id, name, category, quantity, min_threshold, supplier_email
                FROM products
                WHERE LOWER(name) = LOWER(?)
                """,
                (target_product_name,),
            ).fetchall()
        else:
            rows = c.execute(
                """
                SELECT id, name, category, quantity, min_threshold, supplier_email
                FROM products
                """
            ).fetchall()

        for pid, pname, pcat, pqty, pmin, psup in rows:
            q_val = int(pqty or 0)
            m_val = int(pmin if pmin is not None else DEFAULT_MIN_LEVEL)
            already_alerted = (
                c.execute(
                    "SELECT 1 FROM low_stock_alerts WHERE product_id = ?",
                    (pid,),
                ).fetchone()
                is not None
            )

            if q_val < m_val:
                if not already_alerted:
                    _, info = send_supplier_low_stock_email(
                        psup or "", pname, pcat or "", q_val, m_val
                    )
                    c.execute(
                        """
                        INSERT OR REPLACE INTO low_stock_alerts
                        (product_id, last_alerted_at)
                        VALUES (?, ?)
                        """,
                        (pid, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                    )
                    c.commit()
                    notices.append(info)
            else:
                if already_alerted:
                    c.execute(
                        "DELETE FROM low_stock_alerts WHERE product_id = ?",
                        (pid,),
                    )
                    c.commit()

        return notices
    finally:
        c.close()


# =========================================================
# INVENTORY FUNCTIONS
# =========================================================

def is_low_stock(qty, min_lvl):
    return int(qty) < int(
        min_lvl if min_lvl is not None else DEFAULT_MIN_LEVEL
    )


def render_styled_table(df: pd.DataFrame):
    if df is None or df.empty:
        st.info("Koi record mojood nahi hai.")
        return

    headers_html = "".join(
        f"<th>{str(col)}</th>" for col in df.columns
    )

    rows_html_list = []
    for _, row in df.iterrows():
        cells_html = []
        for col, val in zip(df.columns, row):
            s_val = str(val)
            if str(col) == "Status" and s_val == "Low Stock":
                cells_html.append(
                    '<td><span class="low-stock-alert">⚠ Low Stock</span></td>'
                )
            else:
                cells_html.append(f"<td>{s_val}</td>")
        rows_html_list.append(f"<tr>{''.join(cells_html)}</tr>")

    body_html = "".join(rows_html_list)

    st.markdown(
        f"""<div class="styled-table-wrap"><table class="smart-table"><thead><tr>{headers_html}</tr></thead><tbody>{body_html}</tbody></table></div>""",
        unsafe_allow_html=True,
    )


def get_kpis():

    c = get_conn()

    try:
        tp = c.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

        tu = int(
            c.execute(
                "SELECT COALESCE(SUM(quantity),0) FROM products"
            ).fetchone()[0]
        )

        iv = float(
            c.execute(
                "SELECT COALESCE(SUM(quantity*unit_price),0) FROM products"
            ).fetchone()[0]
        )

        av = int(
            c.execute(
                "SELECT COALESCE(SUM(quantity),0) FROM products WHERE quantity>0"
            ).fetchone()[0]
        )

        ac = c.execute(
            "SELECT COUNT(*) FROM products WHERE is_active=1"
        ).fetchone()[0]

        ct = c.execute(
            "SELECT COUNT(DISTINCT category) FROM products"
        ).fetchone()[0]

        return tp, tu, iv, av, ac, ct

    finally:
        c.close()


def get_products_df():

    c = get_conn()

    try:
        df = pd.read_sql_query(
            """
            SELECT id, name, category, quantity, min_threshold,
                   unit_price, supplier_email
            FROM products
            ORDER BY id DESC
            """,
            c,
        )

    finally:
        c.close()

    if not df.empty:

        df["Status"] = df.apply(
            lambda r: (
                "Low Stock"
                if is_low_stock(r["quantity"], r["min_threshold"])
                else "In Stock"
            ),
            axis=1,
        )

    return df


def get_movements_df():

    c = get_conn()

    try:
        return pd.read_sql_query(
            """
            SELECT id, product_name, movement_type,
                   quantity, created_at
            FROM stock_movements
            ORDER BY id DESC
            """,
            c,
        )

    finally:
        c.close()


def get_low_stock_df():

    c = get_conn()

    try:
        df = pd.read_sql_query(
            """
            SELECT id, name, category, quantity,
                   min_threshold, unit_price, supplier_email
            FROM products
            WHERE quantity < min_threshold
            ORDER BY quantity ASC, id ASC
            """,
            c,
        )

    finally:
        c.close()

    if not df.empty:

        df["Suggested Restock"] = df.apply(
            lambda r: (
                f"+{max(10, (int(r['min_threshold'] or DEFAULT_MIN_LEVEL) * 3) - int(r['quantity']))} pcs"
            ),
            axis=1,
        )

    return df


def add_product_db(name: str, cat: str, qty: int,
                   pr: float, mn: int, em: str):

    clean_name = (name or "").strip()

    if not clean_name:
        return False, "Product name likhein."

    c = get_conn()

    try:

        q_i = int(qty or 0)
        min_val = int(
            mn if mn is not None else DEFAULT_MIN_LEVEL
        )

        c.execute(
            """
            INSERT INTO products
            (name, category, quantity, min_threshold,
             unit_price, supplier_email, is_active)
            VALUES (?, ?, ?, ?, ?, ?, 1)
            """,
            (
                clean_name,
                (cat or "Accessories").strip(),
                q_i,
                min_val,
                float(pr or 0),
                (em or "orders@supplier.pk").strip(),
            ),
        )

        if q_i > 0:
            log_movement(c, clean_name, "+ NEW STOCK", q_i)

        c.commit()

        notices = sync_low_stock_alerts(clean_name)
        extra = (" | " + " ; ".join(notices)) if notices else ""

        return True, f"'{clean_name}' added (Min Level: {min_val}).{extra}"

    except sqlite3.IntegrityError:
        return False, f"'{clean_name}' already exists."

    except Exception as e:
        return False, f"Error: {e}"

    finally:
        c.close()


def update_supplier_email_db(prod_name: str, new_email: str):
    clean_prod = (prod_name or "").strip()
    clean_email = (new_email or "").strip()

    if not clean_prod:
        return False, "Product select karein."

    if not clean_email or "@" not in clean_email or "." not in clean_email.split("@")[-1]:
        return False, "Valid supplier email likhein."

    c = get_conn()
    try:
        r = c.execute(
            "SELECT id, supplier_email FROM products WHERE LOWER(name) = LOWER(?)",
            (clean_prod,),
        ).fetchone()

        if not r:
            return False, "Product nahi mila."

        pid, old_email = r[0], r[1]
        c.execute(
            "UPDATE products SET supplier_email = ? WHERE id = ?",
            (clean_email, pid),
        )
        # Reset alert record if email changed so a low-stock product can notify the new supplier
        if (old_email or "").strip().lower() != clean_email.lower():
            c.execute(
                "DELETE FROM low_stock_alerts WHERE product_id = ?",
                (pid,),
            )
        c.commit()

        notices = sync_low_stock_alerts(clean_prod)
        extra = (" | " + " ; ".join(notices)) if notices else ""
        return True, f"{clean_prod} supplier email updated to {clean_email}.{extra}"
    except Exception as e:
        return False, f"Error: {e}"
    finally:
        c.close()


def update_stock_db(prod: str, qty_val: int, sign: int):

    if not prod:
        return False, "Product select karein."

    v = int(qty_val or 0)

    if v <= 0:
        return False, "Quantity 0 se zyada honi chahiye."

    c = get_conn()

    try:

        r = c.execute(
            "SELECT id, quantity FROM products WHERE name=?",
            (prod,),
        ).fetchone()

        if not r:
            return False, "Product nahi mila."

        old_q = int(r[1])

        if sign > 0:

            nq = old_q + v
            moved_qty = v
            m_label = "+ NEW STOCK"

        else:

            nq = max(0, old_q - v)
            moved_qty = old_q - nq
            m_label = "- SOLD ITEMS"

        c.execute(
            "UPDATE products SET quantity=? WHERE id=?",
            (nq, r[0]),
        )

        if moved_qty > 0:
            log_movement(c, prod, m_label, moved_qty)

        c.commit()

        notices = sync_low_stock_alerts(prod)
        extra = (" | " + " ; ".join(notices)) if notices else ""

        return True, f"{prod}: {old_q} -> {nq}{extra}"

    finally:
        c.close()


# =========================================================
# AI INVENTORY TOOLS
# =========================================================

def view_inventory() -> str:
    """List all products in database."""

    c = get_conn()

    try:
        df = pd.read_sql_query(
            "SELECT * FROM products",
            c,
        )

        return df.to_string(index=False)

    finally:
        c.close()


def low_stock_list() -> str:
    """List low stock items where quantity is less than min_threshold."""

    c = get_conn()

    try:
        df = pd.read_sql_query(
            "SELECT * FROM products WHERE quantity < min_threshold",
            c,
        )

        return "None" if df.empty else df.to_string(index=False)

    finally:
        c.close()


def change_stock(product_name: str, delta: int) -> str:
    """Increase or decrease stock of an EXISTING product by delta."""

    clean = (product_name or "").strip()

    if not clean:
        return "Product name missing."

    c = get_conn()

    try:

        r = c.execute(
            """
            SELECT id, name, quantity
            FROM products
            WHERE LOWER(name) = LOWER(?)
            """,
            (clean,),
        ).fetchone()

        if not r:

            r = c.execute(
                """
                SELECT id, name, quantity
                FROM products
                WHERE LOWER(name) LIKE LOWER(?)
                ORDER BY id ASC
                """,
                (f"%{clean}%",),
            ).fetchone()

        if not r:

            return (
                f"Existing product '{clean}' not found. "
                "Do not create a new product; check product name."
            )

        old_q = int(r[2])
        d_val = int(delta)

        if d_val >= 0:

            nq = old_q + d_val
            moved = d_val
            m_label = "+ NEW STOCK"

        else:

            nq = max(0, old_q + d_val)
            moved = old_q - nq
            m_label = "- SOLD ITEMS"

        c.execute(
            "UPDATE products SET quantity = ? WHERE id = ?",
            (nq, r[0]),
        )

        if moved > 0:
            log_movement(c, r[1], m_label, moved)

        c.commit()

        notices = sync_low_stock_alerts(r[1])
        extra = (" " + " ".join(notices)) if notices else ""

        return (
            f"Updated existing product '{r[1]}': "
            f"{old_q} -> {nq}.{extra}"
        )

    finally:
        c.close()


def create_product(
    name: str,
    category: str,
    quantity: int,
    unit_price: float,
    min_threshold: int = DEFAULT_MIN_LEVEL,
    supplier_email: str = "orders@supplier.pk",
) -> str:
    """Add new product."""

    c = get_conn()

    try:

        q_i = int(quantity or 0)

        c.execute(
            """
            INSERT INTO products
            (name, category, quantity, min_threshold,
             unit_price, supplier_email, is_active)
            VALUES (?, ?, ?, ?, ?, ?, 1)
            """,
            (
                name,
                category,
                q_i,
                min_threshold,
                unit_price,
                supplier_email,
            ),
        )

        if q_i > 0:
            log_movement(c, name, "+ NEW STOCK", q_i)

        c.commit()

        notices = sync_low_stock_alerts(name)
        extra = (" " + " ".join(notices)) if notices else ""

        return f"Added {name}{extra}"

    except Exception as e:
        return str(e)

    finally:
        c.close()


def remove_product(product_name: str) -> str:
    """Delete product by name."""

    c = get_conn()

    try:

        r = c.execute(
            "SELECT id, name FROM products WHERE name LIKE ?",
            (f"%{product_name}%",),
        ).fetchone()

        if not r:
            return "Not found."

        c.execute(
            "DELETE FROM products WHERE id=?",
            (r[0],),
        )

        c.execute(
            "DELETE FROM low_stock_alerts WHERE product_id=?",
            (r[0],),
        )

        c.commit()

        return f"Deleted {r[1]}"

    finally:
        c.close()


# =========================================================
# GEMINI ASSISTANT
# =========================================================

SYSTEM_PROMPT = (
    "You are SmartStock AI, a concise and practical inventory assistant. "
    "Always call tools when checking or modifying inventory. "
    "CRITICAL RULE: To increase or decrease stock of an existing product, "
    "ALWAYS call change_stock(product_name=..., delta=...) on the existing product. "
    "NEVER call create_product just to add stock or quantity to an existing product. "
    "NEVER repeat your introduction or greeting mid-conversation. "
    "When the user says short confirmations like 'ok', 'sai ha', 'acha', 'theek', or 'haan', "
    "respond naturally in context of the previous message and execute or offer the concrete next step."
)


def build_contents(msg, history=None):

    contents = []

    for item in (history or []):

        role = item.get("role")
        content_text = item.get("content")

        if (
            role in ("user", "assistant")
            and isinstance(content_text, str)
            and content_text.strip()
        ):

            gemini_role = (
                "user" if role == "user" else "model"
            )

            contents.append(
                types.Content(
                    role=gemini_role,
                    parts=[
                        types.Part.from_text(text=content_text)
                    ],
                )
            )

    contents.append(
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(text=msg)
            ],
        )
    )

    return contents


def ask_gemini(msg, history=None):

    if not client:

        return (
            "GEMINI_API_KEY set nahi hai. "
            "Streamlit Secrets ya Environment Variables mein "
            "GEMINI_API_KEY add karein."
        )

    try:

        res = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=build_contents(msg, history),
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                tools=[
                    view_inventory,
                    low_stock_list,
                    change_stock,
                    create_product,
                    remove_product,
                ],
                temperature=0.2,
            ),
        )

        return res.text or "Theek hai, batayein aage kya karna hai."

    except Exception as e:

        return f"Gemini error: {e}"


# =========================================================
# SESSION STATE
# =========================================================

if "active_page" not in st.session_state:
    st.session_state.active_page = "Home"

if st.query_params.get("goto") == "home":
    st.session_state.active_page = "Home"
    st.query_params.clear()
    st.rerun()

if "show_add_form" not in st.session_state:
    st.session_state.show_add_form = False

if "show_edit_email_form" not in st.session_state:
    st.session_state.show_edit_email_form = False

if "add_form_reset_id" not in st.session_state:
    st.session_state.add_form_reset_id = 0

if "products_feedback" not in st.session_state:
    st.session_state.products_feedback = None

if "messages" not in st.session_state:

    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "Assalam-o-Alaikum! Main **SmartStock AI** hoon. "
                "Inventory check karni ho, stock update karna ho, "
                "ya low-stock alerts dekhne hon—bas neeche likhein."
            ),
        }
    ]

if "ai_report_text" not in st.session_state:
    st.session_state.ai_report_text = ""


# =========================================================
# TOP NAVIGATION
# =========================================================

nav_items = [
    "Dashboard",
    "Products",
    "Stock Management",
    "AI Assistant",
    "Reports",
]

top_cols = st.columns([2.1, 1.15, 1.05, 1.8, 1.45, 1.05])

with top_cols[0]:

    if st.button(
        "✦ SmartStock AI",
        key="nav_logo_home",
        use_container_width=False,
    ):
        st.session_state.active_page = "Home"
        st.session_state.show_add_form = False
        st.session_state.show_edit_email_form = False
        st.rerun()

for idx, item in enumerate(nav_items, start=1):

    with top_cols[idx]:

        btn_type = (
            "primary"
            if st.session_state.active_page == item
            else "secondary"
        )

        if st.button(
            item,
            key=f"nav_{item}",
            type=btn_type,
            use_container_width=True,
        ):

            st.session_state.active_page = item
            if item != "Products":
                st.session_state.show_add_form = False
                st.session_state.show_edit_email_form = False
            st.rerun()


st.divider()

page = st.session_state.active_page


# =========================================================
# HOME PAGE
# =========================================================

if page == "Home":

    st.markdown(
"""<div class="hero-section">
<div class="hero-label">SMART INVENTORY MANAGEMENT</div>
<div class="hero-title">Welcome to SmartStock AI</div>
<div class="hero-description">Manage your inventory smarter, faster and easier. Your complete inventory management solution.</div>
</div>""",
        unsafe_allow_html=True,
    )

    st.markdown(
        '<h2 style="text-align:center; margin-bottom:25px;">Everything You Need</h2>',
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2, gap="large")

    with col1:

        st.markdown(
"""<div class="feature-card">
<div class="feature-icon">▦</div>
<h3>Inventory Management</h3>
<p>Manage products, categories and stock details in one convenient place.</p>
</div>""",
            unsafe_allow_html=True,
        )

    with col2:

        st.markdown(
"""<div class="feature-card">
<div class="feature-icon">✧</div>
<h3>AI Assistant</h3>
<p>Ask questions and get intelligent inventory insights with your AI assistant.</p>
</div>""",
            unsafe_allow_html=True,
        )

    st.write("")

    col3, col4 = st.columns(2, gap="large")

    with col3:

        st.markdown(
"""<div class="feature-card">
<div class="feature-icon">⌁</div>
<h3>Stock Alerts</h3>
<p>Keep track of low-stock products and stay informed about inventory shortages.</p>
</div>""",
            unsafe_allow_html=True,
        )

    with col4:

        st.markdown(
"""<div class="feature-card">
<div class="feature-icon">◫</div>
<h3>Reports & Analytics</h3>
<p>View stock movement history and understand your inventory through reports.</p>
</div>""",
            unsafe_allow_html=True,
        )

    st.write("")
    st.write("")

    left, center, right = st.columns([1, 2, 1])

    with center:

        if st.button(
            "🚀  Open Dashboard",
            use_container_width=True,
            type="primary",
        ):

            st.session_state.active_page = "Dashboard"
            st.rerun()


# =========================================================
# DASHBOARD PAGE
# =========================================================

elif page == "Dashboard":

    st.markdown(
        '<div class="brand-banner">SmartStock Dashboard</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        f'<div class="muted-sub">Manage your inventory easily | {datetime.now().strftime("%d %B %Y")}</div>',
        unsafe_allow_html=True,
    )

    tp, tu, iv, av, ac, ct = get_kpis()

    st.markdown(
        '<div class="sec-title">Inventory Overview</div>',
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3, gap="medium")

    c1.metric("Total Products", tp)
    c2.metric("Total Stock Units", tu)
    c3.metric("Inventory Value", f"Rs. {iv:,.1f}")

    st.write("")

    c4, c5, c6 = st.columns(3, gap="medium")

    c4.metric("Available Products", av)
    c5.metric("Active Products", ac)
    c6.metric("Categories", ct)


# =========================================================
# PRODUCTS PAGE
# =========================================================

elif page == "Products":

    head_l, head_mid, head_r = st.columns([5.2, 2.4, 2.4])

    with head_l:

        st.markdown(
            '<div class="sec-title">Inventory Products</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="section-description">Manage and monitor all your inventory products.</div>',
            unsafe_allow_html=True,
        )

    with head_mid:

        if st.button(
            "✎ Edit Supplier Email",
            use_container_width=True,
            key="toggle_edit_email_btn",
        ):

            st.session_state.show_edit_email_form = (
                not st.session_state.show_edit_email_form
            )
            if st.session_state.show_edit_email_form:
                st.session_state.show_add_form = False
            st.rerun()

    with head_r:

        if st.button(
            "+ Add Product",
            type="primary",
            use_container_width=True,
            key="toggle_add_product_btn",
        ):

            st.session_state.show_add_form = (
                not st.session_state.show_add_form
            )
            if st.session_state.show_add_form:
                st.session_state.show_edit_email_form = False
            st.rerun()

    if st.session_state.products_feedback:
        fb_type, fb_msg = st.session_state.products_feedback
        if fb_type == "success":
            st.success(fb_msg)
        else:
            st.error(fb_msg)
        st.session_state.products_feedback = None

    df_products_now = get_products_df()
    low_now = (
        df_products_now[df_products_now["Status"] == "Low Stock"]
        if not df_products_now.empty
        else pd.DataFrame()
    )

    if not low_now.empty:
        low_names = ", ".join(
            f"{r['name']} ({r['quantity']} left)"
            for _, r in low_now.iterrows()
        )
        st.error(
            f"🚨 LOW STOCK ALERT: {low_names} — stock minimum threshold (< 3) se kam hai!"
        )

    if st.session_state.show_add_form:

        rid = st.session_state.add_form_reset_id

        with st.container(border=True):

            st.subheader("Add New Product")

            f1, f2, f3 = st.columns(3)

            p_name = f1.text_input(
                "Product Name",
                value="",
                placeholder="Enter product name",
                key=f"p_name_{rid}",
            )

            p_cat = f2.text_input(
                "Category",
                value="",
                placeholder="Enter category",
                key=f"p_cat_{rid}",
            )

            p_qty = f3.number_input(
                "Quantity",
                min_value=0,
                value=None,
                placeholder="Enter quantity",
                step=1,
                key=f"p_qty_{rid}",
            )

            f4, f5, f6 = st.columns(3)

            p_price = f4.number_input(
                "Price (Rs.)",
                min_value=0.0,
                value=None,
                placeholder="Enter price",
                step=10.0,
                key=f"p_price_{rid}",
            )

            p_min = f5.number_input(
                "Min Level",
                min_value=1,
                value=None,
                placeholder="Enter min level",
                step=1,
                key=f"p_min_{rid}",
            )

            p_email = f6.text_input(
                "Supplier Email",
                value="",
                placeholder="Enter supplier email",
                key=f"p_email_{rid}",
            )

            b_save, b_exit = st.columns(2)

            if b_save.button(
                "Save Product",
                type="primary",
                use_container_width=True,
                key=f"save_prod_btn_{rid}",
            ):

                ok, msg = add_product_db(
                    p_name,
                    p_cat,
                    p_qty if p_qty is not None else 0,
                    p_price if p_price is not None else 0.0,
                    p_min if p_min is not None else DEFAULT_MIN_LEVEL,
                    p_email,
                )

                if ok:

                    st.session_state.products_feedback = ("success", msg)
                    st.session_state.add_form_reset_id += 1
                    st.session_state.show_add_form = False
                    st.rerun()

                else:

                    st.error(msg)

            if b_exit.button(
                "Exit",
                use_container_width=True,
                key=f"exit_prod_btn_{rid}",
            ):

                st.session_state.show_add_form = False
                st.rerun()

    if st.session_state.show_edit_email_form and not df_products_now.empty:
        prod_names_ordered = (
            df_products_now.sort_values("id", ascending=True)["name"]
            .tolist()
        )
        email_map = dict(
            zip(
                df_products_now["name"],
                df_products_now["supplier_email"].fillna(""),
            )
        )

        with st.container(border=True):
            st.subheader("Edit Supplier Email")
            st.caption(
                "Update the supplier email of any existing product manually."
            )

            ec1, ec2, ec3, ec4 = st.columns([2.3, 3.0, 1.35, 1.15])

            sel_prod = ec1.selectbox(
                "Select Product",
                prod_names_ordered,
                key="edit_sup_prod_select",
            )

            current_sup = str(email_map.get(sel_prod, "") or "")
            new_sup_email = ec2.text_input(
                "Supplier Email",
                value=current_sup,
                placeholder="Enter supplier email",
                key=f"edit_sup_email_input_{sel_prod}",
            )

            ec3.write("")
            ec3.write("")
            if ec3.button(
                "Update Email",
                type="primary",
                use_container_width=True,
                key="submit_sup_email_btn",
            ):
                ok, msg = update_supplier_email_db(
                    sel_prod, new_sup_email
                )
                if ok:
                    st.session_state.products_feedback = ("success", msg)
                    st.session_state.show_edit_email_form = False
                    st.rerun()
                else:
                    st.error(msg)

            ec4.write("")
            ec4.write("")
            if ec4.button(
                "Close",
                use_container_width=True,
                key="close_sup_email_btn",
            ):
                st.session_state.show_edit_email_form = False
                st.rerun()

    st.write("")

    st.markdown(
        '<div class="sec-title">Product List</div>',
        unsafe_allow_html=True,
    )

    render_styled_table(df_products_now)


# =========================================================
# STOCK MANAGEMENT PAGE
# =========================================================

elif page == "Stock Management":

    st.markdown(
        '<div class="sec-title">Stock Management</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="section-description">Add new stock or update existing inventory quantities.</div>',
        unsafe_allow_html=True,
    )

    c = get_conn()

    try:

        prod_list = [
            r[0]
            for r in c.execute(
                "SELECT name FROM products ORDER BY id ASC"
            ).fetchall()
        ]

    finally:
        c.close()

    if not prod_list:

        st.warning("Koi product mojood nahi hai.")

    else:

        # STOCK IN

        with st.container(border=True):

            st.subheader("↓ Stock In")

            st.caption(
                "Add new products or increase existing stock quantity."
            )

            with st.form(
                "stock_in_form",
                clear_on_submit=True,
            ):

                in_c1, in_c2, in_c3 = st.columns(
                    [3, 2, 1.5]
                )

                dd_in = in_c1.selectbox(
                    "Select Product (Stock In)",
                    [""] + prod_list,
                    index=0,
                    key="dd_in",
                )

                qty_in_text = in_c2.text_input(
                    "Quantity to Add",
                    value="",
                    placeholder="Enter quantity",
                    key="qty_in_text",
                )

                submitted_in = in_c3.form_submit_button(
                    "+ Add Stock",
                    type="primary",
                    use_container_width=True,
                )

                if submitted_in:

                    if not dd_in:

                        st.warning("Please select a product.")

                    elif (
                        not qty_in_text.strip().isdigit()
                        or int(qty_in_text) <= 0
                    ):

                        st.warning("Please enter a valid quantity.")

                    else:

                        ok, msg = update_stock_db(
                            dd_in,
                            int(qty_in_text),
                            1,
                        )

                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)

        st.write("")

        # STOCK OUT

        with st.container(border=True):

            st.subheader("↓ Stock Out")

            st.caption(
                "Remove products from your available inventory."
            )

            with st.form(
                "stock_out_form",
                clear_on_submit=True,
            ):

                out_c1, out_c2, out_c3 = st.columns(
                    [3, 2, 1.5]
                )

                dd_out = out_c1.selectbox(
                    "Select Product (Stock Out)",
                    [""] + prod_list,
                    index=0,
                    key="dd_out",
                )

                qty_out_text = out_c2.text_input(
                    "Quantity to Remove",
                    value="",
                    placeholder="Enter quantity",
                    key="qty_out_text",
                )

                submitted_out = out_c3.form_submit_button(
                    "- Remove Stock",
                    type="primary",
                    use_container_width=True,
                )

                if submitted_out:

                    if not dd_out:

                        st.warning("Please select a product.")

                    elif (
                        not qty_out_text.strip().isdigit()
                        or int(qty_out_text) <= 0
                    ):

                        st.warning("Please enter a valid quantity.")

                    else:

                        ok, msg = update_stock_db(
                            dd_out,
                            int(qty_out_text),
                            -1,
                        )

                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)


# =========================================================
# AI ASSISTANT PAGE
# =========================================================

elif page == "AI Assistant":

    st.markdown(
"""<div class="hero-section" style="padding:22px 25px; text-align:left; display:flex; align-items:center; gap:18px;">
<div style="background:#3A3020; border:1px solid #D4AF57; border-radius:14px; padding:10px 17px; font-size:36px; color:#D4AF57;">✦</div>
<div>
<h2 style="margin:0;">SmartStock AI Assistant</h2>
<p style="color:#C5BFAF; margin:5px 0 0 0;">Live Inventory Connected — Your intelligent inventory companion</p>
</div>
</div>""",
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="sec-title">Quick Actions</div>',
        unsafe_allow_html=True,
    )

    chip_cols = st.columns(4)

    quick_prompts = [
        (
            "Full Inventory Dikhao",
            "Show all products in inventory cleanly.",
        ),
        (
            "Low Stock Items",
            "Which products are currently low stock?",
        ),
        (
            "Total Stock Value",
            "Calculate total inventory value and top valuable items.",
        ),
        (
            "Restock Suggestions",
            "Give restock suggestions based on current stock.",
        ),
    ]

    triggered_prompt = None

    for i, (label, q_text) in enumerate(quick_prompts):

        if chip_cols[i].button(
            label,
            key=f"quick_chip_{i}",
            use_container_width=True,
        ):

            triggered_prompt = q_text

    st.divider()

    st.markdown(
        '<div class="sec-title">Chat with SmartStock AI</div>',
        unsafe_allow_html=True,
    )

    for m in st.session_state.messages:

        with st.chat_message(
            m["role"],
            avatar=(
                "✨"
                if m["role"] == "assistant"
                else "👤"
            ),
        ):

            st.markdown(m["content"])

    user_input = st.chat_input(
        "Message SmartStock AI... "
        "(e.g. 'Charger mein 20 units add karo')"
    )

    prompt_to_run = user_input or triggered_prompt

    if prompt_to_run:

        st.session_state.messages.append(
            {
                "role": "user",
                "content": prompt_to_run,
            }
        )

        with st.chat_message(
            "user",
            avatar="👤",
        ):

            st.markdown(prompt_to_run)

        with st.chat_message(
            "assistant",
            avatar="✨",
        ):

            with st.spinner("Checking inventory..."):

                reply = ask_gemini(
                    prompt_to_run,
                    st.session_state.messages[:-1],
                )

            st.markdown(reply)

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": reply,
            }
        )

        st.rerun()

    st.write("")

    if st.button(
        "Clear Chat",
        use_container_width=False,
    ):

        st.session_state.messages = [
            {
                "role": "assistant",
                "content": (
                    "Chat clear ho gayi. Inventory check karni ho "
                    "ya stock update karna ho to batayein."
                ),
            }
        ]

        st.rerun()


# =========================================================
# REPORTS PAGE
# =========================================================

elif page == "Reports":

    r_top_l, r_top_r = st.columns([8, 2])

    with r_top_l:

        st.markdown(
            '<div class="sec-title">Stock Movement History</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="section-description">Track all inventory stock-in and stock-out activities.</div>',
            unsafe_allow_html=True,
        )

    with r_top_r:

        if st.button(
            "Refresh Reports",
            type="primary",
            use_container_width=True,
        ):

            st.rerun()

    render_styled_table(get_movements_df())

    st.divider()

    st.markdown(
        '<div class="sec-title">Low Stock Alert Report</div>',
        unsafe_allow_html=True,
    )

    st.caption(
        "Products below minimum threshold (default < 3) requiring restock."
    )

    df_low = get_low_stock_df()

    if df_low.empty:

        st.success(
            "All products are above minimum stock level "
            "(< 3 triggers alert)."
        )

    else:

        st.warning(
            f"Alert: {len(df_low)} product(s) ka stock "
            "minimum level se kam hai."
        )

        render_styled_table(df_low)

    st.divider()

    st.markdown(
        '<div class="sec-title">AI Summary & Restock Recommendations</div>',
        unsafe_allow_html=True,
    )

    st.caption(
        "Generate an AI-powered summary of your current inventory."
    )

    if st.button(
        "✦ Generate AI Report",
        type="primary",
    ):

        with st.spinner("Generating report..."):

            st.session_state.ai_report_text = ask_gemini(
                "Give a short inventory report with low stock items "
                "(quantity < min_threshold), total value, "
                "and restock suggestions."
            )

    if st.session_state.ai_report_text:

        with st.container(border=True):

            st.markdown("### AI Inventory Report")

            st.write(
                st.session_state.ai_report_text
            )


# =========================================================
# FOOTER
# =========================================================

st.markdown(
"""<div class="app-footer">✦ SmartStock AI | Smart Inventory Management System</div>""",
    unsafe_allow_html=True,
)
