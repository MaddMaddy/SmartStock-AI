import os
import sqlite3
from datetime import datetime

import pandas as pd
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="SmartStock AI", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #171614;
    --panel: #24221e;
    --gold: #d4af57;
    --gold-light: #e6c36d;
    --text: #f5f0e5;
}

html, body, [class*="css"], .stApp {
    font-family: 'Poppins', sans-serif !important;
}

.stApp {
    background: #171614;
    color: #f5f0e5;
}

.main .block-container {
    padding: 1.5rem 2rem 3rem;
    animation: pageFade .5s ease;
}

@keyframes pageFade {
    from {opacity:0; transform:translateY(10px);}
    to {opacity:1; transform:translateY(0);}
}

h1, h2, h3 {
    color: #d4af57 !important;
}

[data-testid="stSidebar"] {
    background: #100f0d;
    border-right: 1px solid #b89545;
}

.stButton > button,
.stFormSubmitButton > button {
    background: linear-gradient(135deg, #d4af57, #b58b32);
    color: #171614 !important;
    border: 1px solid #b89545;
    border-radius: 10px;
    font-weight: 700;
    transition: all .3s ease;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    transform: translateY(-3px);
    box-shadow: 0 5px 15px rgba(212,175,87,.25);
    border-color: #e6c36d;
}

.stTextInput input,
.stNumberInput input,
.stTextArea textarea,
[data-baseweb="select"] > div {
    background: #24221e !important;
    color: white !important;
    border: 1px solid #8f7135 !important;
    border-radius: 9px !important;
}

[data-baseweb="select"] * {
    color: white !important;
}

[data-testid="stMetric"] {
    background: linear-gradient(145deg, #29251f, #201e19);
    border: 1px solid rgba(212,175,87,.4);
    border-radius: 17px;
    padding: 23px;
    min-height: 135px;
    box-shadow: 0 5px 18px rgba(0,0,0,.2);
}

[data-testid="stMetricLabel"] {
    color: #d5cbb8 !important;
    font-size: 16px !important;
    font-weight: 600 !important;
}

[data-testid="stMetricValue"] {
    color: #e2b957 !important;
    font-size: 27px !important;
    font-weight: 700 !important;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background: #24221e;
    border: 1px solid rgba(212,175,87,.35) !important;
    border-radius: 16px !important;
}

[data-testid="stDataFrame"] {
    border: 1px solid rgba(212,175,87,.3);
    border-radius: 12px;
    overflow: hidden;
}

[data-testid="stChatMessage"] {
    background: #24221e;
    border: 1px solid rgba(212,175,87,.25);
    border-radius: 14px;
    padding: 12px;
}

[data-testid="stChatMessageAvatar"] {
    display: flex !important;
    visibility: visible !important;
    opacity: 1 !important;
}

[data-testid="stChatInput"] textarea {
    background: #24221e !important;
    color: white !important;
    border: 1px solid #8f7135 !important;
    border-radius: 12px !important;
}

[data-testid="stAlert"] {
    border-radius: 12px;
}

hr {
    border-color: rgba(212,175,87,.3) !important;
}

.brand-banner {
    color: #f3dfad;
    font-size: 32px;
    font-weight: 800;
    margin-bottom: 5px;
}

.muted-sub {
    color: #c5bfae;
    font-size: 14px;
    margin-bottom: 20px;
}

.sec-title {
    color: #e6c36d;
    font-size: 22px;
    font-weight: 700;
    margin-bottom: 15px;
}

.feature-card {
    background: linear-gradient(145deg, #29251f, #171512);
    padding: 25px;
    border-radius: 18px;
    border: 1px solid rgba(212,175,87,.35);
    min-height: 175px;
    transition: all .3s ease;
    box-shadow: 0 5px 18px rgba(0,0,0,.2);
}

.feature-card:hover {
    transform: translateY(-6px);
    border-color: #d4af57;
    box-shadow: 0 12px 28px rgba(212,175,87,.16);
}

.feature-icon {
    width: 55px;
    height: 55px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 15px;
    background: linear-gradient(135deg, #d4af57, #8f7135);
    color: #171614;
    font-size: 32px;
    font-weight: 800;
    margin-bottom: 15px;
}

.feature-card h3 {
    color: #e2b957 !important;
    font-size: 19px;
    margin-bottom: 8px;
}

.feature-card p {
    color: #d5d0c5;
    font-size: 14px;
    line-height: 1.6;
}

@media (max-width: 800px) {
    .main .block-container {
        padding: 1rem .7rem 2rem;
    }
}
</style>
""", unsafe_allow_html=True)


GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

if not GEMINI_API_KEY:
    try:
        GEMINI_API_KEY = str(st.secrets["GEMINI_API_KEY"]).strip()
    except Exception:
        GEMINI_API_KEY = ""

client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

DB = "smartstock_ui.db"
DEFAULT_MIN_LEVEL = 3


def get_conn():
    return sqlite3.connect(DB, timeout=10, check_same_thread=False)


def log_movement(c, product_name, movement_label, qty, dt_str=None):
    ts = dt_str or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute(
        "INSERT INTO stock_movements (product_name, movement_type, quantity, created_at) VALUES (?, ?, ?, ?)",
        (product_name, movement_label, int(qty), ts),
    )


def init_db():
    c = get_conn()

    c.execute("""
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
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS stock_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT,
            movement_type TEXT,
            quantity INTEGER,
            created_at TEXT
        )
    """)

    if c.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        c.executemany("""
            INSERT INTO products
            (name, category, quantity, min_threshold, unit_price, supplier_email, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [
            ("Charger", "Accessories", 2, 3, 40.0, "orders@gadget.pk", 1),
            ("pen", "Accessories", 100, 3, 20.0, "orders@gadget.pk", 1),
            ("Keyboard", "Accessories", 108, 3, 1500.0, "orders@gadget.pk", 1),
            ("Mouse", "Accessories", 12, 3, 800.0, "orders@gadget.pk", 1),
            ("Laptop", "Electronics", 65, 3, 50000.0, "supply@tech.pk", 1),
        ])

    else:
        c.execute(
            "UPDATE products SET min_threshold = ? WHERE min_threshold IS NULL OR min_threshold != ?",
            (3, 3)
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


def is_low_stock(qty, min_lvl):
    return int(qty) < int(min_lvl if min_lvl is not None else DEFAULT_MIN_LEVEL)


def get_kpis():
    c = get_conn()
    try:
        tp = c.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        tu = int(c.execute("SELECT COALESCE(SUM(quantity),0) FROM products").fetchone()[0])
        iv = float(c.execute("SELECT COALESCE(SUM(quantity*unit_price),0) FROM products").fetchone()[0])
        av = c.execute("SELECT COUNT(*) FROM products WHERE quantity>0").fetchone()[0]
        ac = c.execute("SELECT COUNT(*) FROM products WHERE is_active=1").fetchone()[0]
        ct = c.execute("SELECT COUNT(DISTINCT category) FROM products").fetchone()[0]
        return tp, tu, iv, av, ac, ct
    finally:
        c.close()


def get_products_df():
    c = get_conn()
    try:
        df = pd.read_sql_query(
            "SELECT id, name, category, quantity, min_threshold, unit_price, supplier_email FROM products ORDER BY id DESC",
            c
        )
    finally:
        c.close()

    if not df.empty:
        df["Status"] = df.apply(
            lambda r: "Low Stock" if is_low_stock(r["quantity"], r["min_threshold"]) else "In Stock",
            axis=1
        )
    return df


def get_movements_df():
    c = get_conn()
    try:
        return pd.read_sql_query(
            "SELECT id, product_name, movement_type, quantity, created_at FROM stock_movements ORDER BY id DESC",
            c
        )
    finally:
        c.close()


def get_low_stock_df():
    c = get_conn()
    try:
        df = pd.read_sql_query("""
            SELECT id, name, category, quantity, min_threshold, unit_price, supplier_email
            FROM products
            WHERE quantity < min_threshold
            ORDER BY quantity ASC, id ASC
        """, c)
    finally:
        c.close()

    if not df.empty:
        df["Suggested Restock"] = df.apply(
            lambda r: f"+{max(10, (int(r['min_threshold'] or 3) * 3) - int(r['quantity']))} pcs",
            axis=1
        )
    return df


def add_product_db(name, cat, qty, pr, mn, em):
    clean_name = (name or "").strip()

    if not clean_name:
        return False, "Product name likhein."

    c = get_conn()

    try:
        q_i = int(qty or 0)
        min_val = int(mn if mn is not None else 3)

        c.execute(
            "INSERT INTO products (name, category, quantity, min_threshold, unit_price, supplier_email, is_active) VALUES (?,?,?,?,?,?,1)",
            (clean_name, (cat or "Accessories").strip(), q_i,
             min_val, float(pr or 0), (em or "orders@supplier.pk").strip())
        )

        if q_i > 0:
            log_movement(c, clean_name, "+ NEW STOCK", q_i)

        c.commit()
        return True, f"'{clean_name}' added (Min Level: {min_val})."

    except sqlite3.IntegrityError:
        return False, f"'{clean_name}' already exists."

    except Exception as e:
        return False, f"Error: {e}"

    finally:
        c.close()


def update_stock_db(prod, qty_val, sign):
    if not prod:
        return False, "Product select karein."

    v = int(qty_val or 0)

    if v <= 0:
        return False, "Quantity 0 se zyada honi chahiye."

    c = get_conn()

    try:
        r = c.execute(
            "SELECT id, quantity FROM products WHERE name=?",
            (prod,)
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

        c.execute("UPDATE products SET quantity=? WHERE id=?", (nq, r[0]))

        if moved_qty > 0:
            log_movement(c, prod, m_label, moved_qty)

        c.commit()
        return True, f"{prod}: {old_q} -> {nq}"

    finally:
        c.close()
        def view_inventory() -> str:
    c = get_conn()
    try:
        df = pd.read_sql_query("SELECT * FROM products", c)
        return df.to_string(index=False)
    finally:
        c.close()


def low_stock_list() -> str:
    c = get_conn()
    try:
        df = pd.read_sql_query(
            "SELECT * FROM products WHERE quantity < min_threshold", c
        )
        return "None" if df.empty else df.to_string(index=False)
    finally:
        c.close()


def change_stock(product_name: str, delta: int) -> str:
    clean = (product_name or "").strip()

    if not clean:
        return "Product name missing."

    c = get_conn()

    try:
        r = c.execute(
            "SELECT id, name, quantity FROM products WHERE LOWER(name) = LOWER(?)",
            (clean,)
        ).fetchone()

        if not r:
            r = c.execute(
                "SELECT id, name, quantity FROM products WHERE LOWER(name) LIKE LOWER(?) ORDER BY id ASC",
                (f"%{clean}%",)
            ).fetchone()

        if not r:
            return f"Existing product '{clean}' not found. Do not create a new product; check product name."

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

        c.execute("UPDATE products SET quantity = ? WHERE id = ?", (nq, r[0]))

        if moved > 0:
            log_movement(c, r[1], m_label, moved)

        c.commit()
        return f"Updated existing product '{r[1]}': {old_q} -> {nq}."

    finally:
        c.close()


def create_product(name, category, quantity, unit_price,
                   min_threshold=DEFAULT_MIN_LEVEL,
                   supplier_email="orders@supplier.pk"):
    c = get_conn()

    try:
        q_i = int(quantity or 0)

        c.execute(
            "INSERT INTO products (name, category, quantity, min_threshold, unit_price, supplier_email, is_active) VALUES (?,?,?,?,?,?,1)",
            (name, category, q_i, min_threshold, unit_price, supplier_email)
        )

        if q_i > 0:
            log_movement(c, name, "+ NEW STOCK", q_i)

        c.commit()
        return f"Added {name}"

    except Exception as e:
        return str(e)

    finally:
        c.close()


def remove_product(product_name):
    c = get_conn()

    try:
        r = c.execute(
            "SELECT id, name FROM products WHERE name LIKE ?",
            (f"%{product_name}%",)
        ).fetchone()

        if not r:
            return "Not found."

        c.execute("DELETE FROM products WHERE id=?", (r[0],))
        c.commit()
        return f"Deleted {r[1]}"

    finally:
        c.close()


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

        if role in ("user", "assistant") and isinstance(content_text, str) and content_text.strip():
            gemini_role = "user" if role == "user" else "model"
            contents.append(
                types.Content(
                    role=gemini_role,
                    parts=[types.Part.from_text(text=content_text)]
                )
            )

    contents.append(
        types.Content(role="user", parts=[types.Part.from_text(text=msg)])
    )

    return contents


def ask_gemini(msg, history=None):
    if not client:
        return "GEMINI_API_KEY set nahi hai. Streamlit Secrets ya Environment Variables mein GEMINI_API_KEY add karein."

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
                    remove_product
                ],
                temperature=0.2,
            ),
        )

        return res.text or "Theek hai, batayein aage kya karna hai."

    except Exception as e:
        return f"Gemini error: {e}"


# SESSION STATE
if "active_page" not in st.session_state:
    st.session_state.active_page = "Home"

if "show_add_form" not in st.session_state:
    st.session_state.show_add_form = False

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Assalam-o-Alaikum! Main **SmartStock AI** hoon. Inventory check karni ho, stock update karna ho, ya low-stock alerts dekhne hon—bas neeche likhein.",
        }
    ]

if "ai_report_text" not in st.session_state:
    st.session_state.ai_report_text = ""


# TOP NAVIGATION
nav_items = ["Dashboard", "Products", "Stock Management", "AI Assistant", "Reports"]

top_cols = st.columns([2.2, 1.2, 1.2, 1.8, 1.5, 1.2])

with top_cols[0]:
    if st.button("SmartStock AI", key="logo_home_btn", use_container_width=True):
        st.session_state.active_page = "Home"
        st.rerun()

for idx, item in enumerate(nav_items, start=1):
    with top_cols[idx]:
        btn_type = "primary" if st.session_state.active_page == item else "secondary"

        if st.button(item, key=f"nav_{item}", type=btn_type, use_container_width=True):
            st.session_state.active_page = item
            st.rerun()


st.divider()
page = st.session_state.active_page


# HOME PAGE
if page == "Home":

    st.markdown("""
    <div style="
        background:linear-gradient(135deg,#29251f,#100f0d);
        border:1px solid #b89545;
        border-radius:20px;
        padding:50px 30px;
        margin-top:15px;
        text-align:center;
        box-shadow:0 10px 30px rgba(0,0,0,.2);
    ">
        <p style="color:#d4af57;font-size:13px;letter-spacing:3px;">
            SMART INVENTORY MANAGEMENT
        </p>
        <h1 style="color:#f5f0e5;font-size:42px;">
            Welcome to SmartStock AI
        </h1>
        <p style="color:#c5bfae;font-size:16px;">
            Manage your inventory smarter, faster and easier.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    st.markdown(
        '<h2 style="text-align:center;color:#D4AF57;">Everything You Need</h2>',
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">▦</div>
            <h3>Inventory Management</h3>
            <p>Manage products, categories and stock details in one place.</p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">✧</div>
            <h3>AI Assistant</h3>
            <p>Ask questions and get intelligent inventory insights.</p>
        </div>
        """, unsafe_allow_html=True)

    col3, col4 = st.columns(2)

    with col3:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">⌁</div>
            <h3>Stock Alerts</h3>
            <p>Keep track of low-stock products and avoid shortages.</p>
        </div>
        """, unsafe_allow_html=True)

    with col4:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">◫</div>
            <h3>Reports & Analytics</h3>
            <p>View inventory reports and understand your stock.</p>
        </div>
        """, unsafe_allow_html=True)

    st.write("")

    left, center, right = st.columns([1, 2, 1])

    with center:
        if st.button("🚀  Open Dashboard", use_container_width=True):
            st.session_state.active_page = "Dashboard"
            st.rerun()


# DASHBOARD PAGE
elif page == "Dashboard":

    st.markdown(
        '<div class="brand-banner">SmartStock Dashboard</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="muted-sub">Manage your inventory easily | {datetime.now().strftime("%d %B %Y")}</div>',
        unsafe_allow_html=True
    )

    tp, tu, iv, av, ac, ct = get_kpis()

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Products", tp)
    c2.metric("Total Stock Units", tu)
    c3.metric("Inventory Value", f"Rs. {iv:,.1f}")

    c4, c5, c6 = st.columns(3)

    c4.metric("Available Products", av)
    c5.metric("Active Products", ac)
    c6.metric("Categories", ct)


# PRODUCTS PAGE
elif page == "Products":

    head_l, head_r = st.columns([7, 3])

    with head_l:
        st.markdown(
            '<div class="sec-title">Inventory Products</div>',
            unsafe_allow_html=True
        )

    with head_r:
        if st.button("+ Add Product", type="primary", use_container_width=True):
            st.session_state.show_add_form = not st.session_state.show_add_form

    if st.session_state.show_add_form:

        with st.container(border=True):

            st.subheader("Add New Product")

            f1, f2, f3 = st.columns(3)

            p_name = f1.text_input("Product Name", placeholder="e.g. USB Cable")
            p_cat = f2.text_input("Category", value="Accessories")
            p_qty = f3.number_input("Quantity", min_value=0, value=10, step=1)

            f4, f5, f6 = st.columns(3)

            p_price = f4.number_input("Price (Rs.)", min_value=0.0, value=500.0, step=10.0)
            p_min = f5.number_input("Min Level", min_value=1, value=DEFAULT_MIN_LEVEL, step=1)
            p_email = f6.text_input("Supplier Email", value="orders@supplier.pk")

            b_save, b_exit = st.columns([1.5, 1.5])

            if b_save.button("Save Product", type="primary"):

                ok, msg = add_product_db(
                    p_name, p_cat, p_qty, p_price, p_min, p_email
                )

                if ok:
                    st.success(msg)
                    st.session_state.show_add_form = False
                    st.rerun()
                else:
                    st.error(msg)

            if b_exit.button("Exit"):
                st.session_state.show_add_form = False
                st.rerun()

    with st.container(border=True):
        st.dataframe(
            get_products_df(),
            use_container_width=True,
            hide_index=True
        )
        # STOCK MANAGEMENT PAGE
elif page == "Stock Management":

    with st.container(border=True):

        st.markdown(
            '<div class="sec-title">Stock Management</div>',
            unsafe_allow_html=True
        )

        c = get_conn()

        try:
            prod_list = [
                r[0] for r in c.execute(
                    "SELECT name FROM products ORDER BY id ASC"
                ).fetchall()
            ]
        finally:
            c.close()

        if not prod_list:
            st.warning("Koi product mojood nahi hai.")

        else:

            st.subheader("↓ Stock In")
            st.info("Add new products or increase existing stock quantity.")

            with st.form("stock_in_form", clear_on_submit=True):

                in_c1, in_c2, in_c3 = st.columns([3, 2, 1.5])

                dd_in = in_c1.selectbox(
                    "Select Product (Stock In)",
                    [""] + prod_list,
                    index=0,
                    key="dd_in"
                )

                qty_in_text = in_c2.text_input(
                    "Quantity to Add",
                    value="",
                    placeholder="Enter quantity",
                    key="qty_in_text"
                )

                submitted_in = in_c3.form_submit_button(
                    "+ Add Stock",
                    type="primary",
                    use_container_width=True
                )

                if submitted_in:

                    if not dd_in:
                        st.warning("Please select a product.")

                    elif not qty_in_text.strip().isdigit() or int(qty_in_text) <= 0:
                        st.warning("Please enter a valid quantity.")

                    else:
                        ok, msg = update_stock_db(
                            dd_in, int(qty_in_text), 1
                        )

                        if ok:
                            st.success(msg)
                        else:
                            st.error(msg)

            st.divider()

            st.subheader("↑ Stock Out")
            st.info("Remove products from your available inventory.")

            with st.form("stock_out_form", clear_on_submit=True):

                out_c1, out_c2, out_c3 = st.columns([3, 2, 1.5])

                dd_out = out_c1.selectbox(
                    "Select Product (Stock Out)",
                    [""] + prod_list,
                    index=0,
                    key="dd_out"
                )

                qty_out_text = out_c2.text_input(
                    "Quantity to Remove",
                    value="",
                    placeholder="Enter quantity",
                    key="qty_out_text"
                )

                submitted_out = out_c3.form_submit_button(
                    "- Remove Stock",
                    type="primary",
                    use_container_width=True
                )

                if submitted_out:

                    if not dd_out:
                        st.warning("Please select a product.")

                    elif not qty_out_text.strip().isdigit() or int(qty_out_text) <= 0:
                        st.warning("Please enter a valid quantity.")

                    else:
                        ok, msg = update_stock_db(
                            dd_out, int(qty_out_text), -1
                        )

                        if ok:
                            st.success(msg)
                        else:
                            st.error(msg)


# AI ASSISTANT PAGE
elif page == "AI Assistant":

    st.markdown("""
    <div style="
        background:linear-gradient(135deg,#29251f,#100f0d);
        border:1px solid #b89545;
        border-radius:16px;
        padding:22px 25px;
        margin-bottom:15px;
        display:flex;
        align-items:center;
        gap:18px;
    ">
        <div style="
            background:#3a3020;
            border:1px solid #d4af57;
            border-radius:14px;
            padding:10px 17px;
            font-size:38px;
            color:#d4af57;
        ">✦</div>

        <div>
            <h2 style="color:#d4af57;margin:0;">
                SmartStock AI Assistant
            </h2>

            <p style="color:#c5bfae;margin:5px 0 0;">
                Live Inventory Connected — Your intelligent inventory companion
            </p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    chip_cols = st.columns(4)

    quick_prompts = [
        ("Full Inventory Dikhao", "Show all products in inventory cleanly."),
        ("Low Stock Items", "Which products are currently low stock?"),
        ("Total Stock Value", "Calculate total inventory value and top valuable items."),
        ("Restock Suggestions", "Give restock suggestions based on current stock."),
    ]

    triggered_prompt = None

    for i, (label, q_text) in enumerate(quick_prompts):

        if chip_cols[i].button(label, use_container_width=True):
            triggered_prompt = q_text

    for m in st.session_state.messages:

        with st.chat_message(
            m["role"],
            avatar="✨" if m["role"] == "assistant" else "👤"
        ):
            st.markdown(m["content"])

    user_input = st.chat_input(
        "Message SmartStock AI... (e.g. 'Charger mein 20 units add karo')"
    )

    prompt_to_run = user_input or triggered_prompt

    if prompt_to_run:

        st.session_state.messages.append({
            "role": "user",
            "content": prompt_to_run
        })

        with st.chat_message("user", avatar="👤"):
            st.markdown(prompt_to_run)

        with st.chat_message("assistant", avatar="✨"):

            with st.spinner("Checking inventory..."):
                reply = ask_gemini(
                    prompt_to_run,
                    st.session_state.messages[:-1]
                )

            st.markdown(reply)

        st.session_state.messages.append({
            "role": "assistant",
            "content": reply
        })

        st.rerun()

    if st.button("Clear Chat"):

        st.session_state.messages = [
            {
                "role": "assistant",
                "content": "Chat clear ho gayi. Inventory check karni ho ya stock update karna ho to batayein.",
            }
        ]

        st.rerun()


# REPORTS PAGE
elif page == "Reports":

    with st.container(border=True):

        r_top_l, r_top_r = st.columns([8, 2])

        with r_top_l:
            st.markdown(
                '<div class="sec-title">Stock Movement History</div>',
                unsafe_allow_html=True
            )

        with r_top_r:
            if st.button(
                "Refresh Reports",
                type="primary",
                use_container_width=True
            ):
                st.rerun()

        st.dataframe(
            get_movements_df(),
            use_container_width=True,
            hide_index=True
        )

    st.write("")

    with st.container(border=True):

        st.markdown(
            '<div class="sec-title">Low Stock Alert Report</div>',
            unsafe_allow_html=True
        )

        st.caption(
            "Products below minimum threshold (default < 3) requiring restock"
        )

        df_low = get_low_stock_df()

        if df_low.empty:
            st.success(
                "All products are above minimum stock level (< 3 triggers alert)."
            )

        else:
            st.warning(
                f"Alert: {len(df_low)} product(s) ka stock minimum level se kam hai."
            )

            st.dataframe(
                df_low,
                use_container_width=True,
                hide_index=True
            )

    st.write("")

    with st.container(border=True):

        st.subheader("AI Summary & Restock Recommendations")

        if st.button("Generate AI Report"):

            with st.spinner("Generating report..."):

                st.session_state.ai_report_text = ask_gemini(
                    "Give a short inventory report with low stock items (quantity < min_threshold), total value, and restock suggestions."
                )

        if st.session_state.ai_report_text:
            st.write(st.session_state.ai_report_text)
