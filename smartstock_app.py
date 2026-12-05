import os
import sqlite3
from datetime import datetime

import pandas as pd
import gradio as gr
from google import genai
from google.genai import types

# Add GEMINI_API_KEY in your hosting platform's Secrets / Environment Variables.
# Never paste your API key directly into this file or upload it to GitHub.
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

DB = "smartstock_ui.db"
DEFAULT_MIN_LEVEL = 3


def get_conn():
    return sqlite3.connect(DB, timeout=10)


def log_movement(c, product_name: str, movement_label: str, qty: int, dt_str: str = None):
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
            INSERT INTO products (name, category, quantity, min_threshold, unit_price, supplier_email, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [
            ("Charger", "Accessories", 2, DEFAULT_MIN_LEVEL, 40.0, "orders@gadget.pk", 1),
            ("pen", "Accessories", 100, DEFAULT_MIN_LEVEL, 20.0, "orders@gadget.pk", 1),
            ("Keyboard", "Accessories", 108, DEFAULT_MIN_LEVEL, 1500.0, "orders@gadget.pk", 1),
            ("Mouse", "Accessories", 12, DEFAULT_MIN_LEVEL, 800.0, "orders@gadget.pk", 1),
            ("Laptop", "Electronics", 65, DEFAULT_MIN_LEVEL, 50000.0, "supply@tech.pk", 1),
        ])
    else:
        c.execute(
            "UPDATE products SET min_threshold = ? WHERE min_threshold IS NULL OR min_threshold != ?",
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


def is_low_stock(qty, min_lvl):
    return int(qty) < int(min_lvl if min_lvl is not None else DEFAULT_MIN_LEVEL)


def kpis_html():
    c = get_conn()
    tp = c.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    tu = int(c.execute("SELECT COALESCE(SUM(quantity),0) FROM products").fetchone()[0])
    iv = float(c.execute("SELECT COALESCE(SUM(quantity*unit_price),0) FROM products").fetchone()[0])
    av = c.execute("SELECT COUNT(*) FROM products WHERE quantity>0").fetchone()[0]
    ac = c.execute("SELECT COUNT(*) FROM products WHERE is_active=1").fetchone()[0]
    ct = c.execute("SELECT COUNT(DISTINCT category) FROM products").fetchone()[0]
    c.close()
    cards = "".join([
        f'<div class="kpi-card"><div class="kpi-head"><span>{k}</span><span class="kpi-circle"></span></div><div class="kpi-num">{v}</div></div>'
        for k, v in [
            ("Total Products", tp),
            ("Total Stock Units", tu),
            ("Inventory Value", f"Rs. {iv:.1f}"),
            ("Available Products", av),
            ("Active Products", ac),
            ("Categories", ct),
        ]
    ])
    return f'<div class="kpi-grid">{cards}</div>'


def prods_html():
    c = get_conn()
    rows = c.execute(
        "SELECT id, name, category, quantity, min_threshold, unit_price FROM products ORDER BY id DESC"
    ).fetchall()
    c.close()
    body = "".join([
        f'<div class="prod-row"><div>{r[0]}</div><div>{r[1]}</div><div>{r[2]}</div><div>{r[3]}</div><div>Rs. {float(r[5]):.1f}</div><div><span class="status-pill {"badge-low" if is_low_stock(r[3], r[4]) else "badge-ok"}">{"Low Stock" if is_low_stock(r[3], r[4]) else "In Stock"}</span></div></div>'
        for r in rows
    ])
    return (
        '<div class="prod-card-wrap">'
        '<div class="prod-title">Inventory Products</div>'
        '<div class="prod-underline"></div>'
        '<div class="prod-table-head"><div>ID</div><div>Product</div><div>Category</div><div>Quantity</div><div>Price</div><div>Status</div></div>'
        f'<div class="prod-rows-list">{body}</div></div>'
    )


def movement_history_html():
    c = get_conn()
    rows = c.execute(
        "SELECT id, product_name, movement_type, quantity, created_at FROM stock_movements ORDER BY id DESC"
    ).fetchall()
    c.close()

    if not rows:
        body = '<div class="mov-row"><div>-</div><div>No movements yet</div><div>-</div><div>0</div><div>-</div></div>'
    else:
        items = []
        for r in rows:
            m_txt = r[2] or ""
            is_in = "+" in m_txt or "IN" in m_txt.upper() or "NEW" in m_txt.upper()
            badge_cls = "mov-in" if is_in else "mov-out"
            items.append(
                f'<div class="mov-row">'
                f'<div>{r[0]}</div>'
                f'<div>{r[1]}</div>'
                f'<div><span class="mov-tag {badge_cls}">{m_txt}</span></div>'
                f'<div>{r[3]}</div>'
                f'<div>{r[4]}</div>'
                f'</div>'
            )
        body = "".join(items)

    return (
        '<div class="rep-card-wrap">'
        '<div class="rep-main-title">Stock Movement History</div>'
        '<div class="rep-divider"></div>'
        '<div class="mov-table-head"><div>ID</div><div>Product</div><div>Movement</div><div>Quantity</div><div>Date &amp; Time</div></div>'
        f'<div class="mov-rows-list">{body}</div>'
        '</div>'
    )


def low_stock_report_html():
    c = get_conn()
    rows = c.execute("""
        SELECT id, name, category, quantity, min_threshold, unit_price, supplier_email
        FROM products
        WHERE quantity < min_threshold
        ORDER BY quantity ASC, id ASC
    """).fetchall()
    c.close()

    if not rows:
        return (
            '<div class="rep-card-wrap" id="low-stock-section">'
            '<div class="rep-main-title">Low Stock Alert Report</div>'
            '<div class="rep-divider"></div>'
            '<div class="rep-ok-banner">All products are above minimum stock level (&lt; 3 triggers alert). No low-stock items right now.</div>'
            '</div>'
        )

    cards = []
    for r in rows:
        pid, pname, cat, qty, min_lvl, price, email = r
        qty_i = int(qty)
        min_i = int(min_lvl if min_lvl is not None else DEFAULT_MIN_LEVEL)
        suggested_add = max(10, (min_i * 3) - qty_i)
        cards.append(
            f'<div class="low-item-card">'
            f'<div class="low-item-top">'
            f'<div><span class="low-prod-name">{pname}</span> <span class="low-cat-pill">{cat}</span></div>'
            f'<span class="status-pill badge-low">Low Stock ({qty_i} / Min {min_i})</span>'
            f'</div>'
            f'<div class="low-item-meta">'
            f'<span>ID: #{pid}</span>'
            f'<span>Current Stock: <b>{qty_i}</b></span>'
            f'<span>Min Level: <b>{min_i}</b></span>'
            f'<span>Unit Price: <b>Rs. {float(price):.1f}</b></span>'
            f'<span>Suggested Restock: <b>+{suggested_add} pcs</b></span>'
            f'<span>Supplier: <b>{email}</b></span>'
            f'</div>'
            f'</div>'
        )

    return (
        '<div class="rep-card-wrap" id="low-stock-section">'
        '<div class="rep-header-row">'
        '<div>'
        '<div class="rep-main-title">Low Stock Alert Report</div>'
        '<div class="rep-sub-note">Products below minimum threshold (default &lt; 3) requiring restock</div>'
        '</div>'
        f'<span class="low-count-badge">{len(rows)} Low Stock Item(s)</span>'
        '</div>'
        '<div class="rep-divider"></div>'
        '<div class="low-warn-banner">Alert: Neeche diye gaye products ka stock minimum level se kam hai—jaldi restock karein.</div>'
        f'<div class="low-items-grid">{"".join(cards)}</div>'
        '</div>'
    )


def names():
    c = get_conn()
    res = [r[0] for r in c.execute("SELECT name FROM products ORDER BY id ASC").fetchall()]
    c.close()
    return res


def sync():
    n = names()
    f = n[0] if n else None
    return (
        kpis_html(),
        prods_html(),
        gr.update(choices=n, value=f),
        gr.update(choices=n, value=f),
        movement_history_html(),
        low_stock_report_html(),
    )


def nav_fn(p):
    return (
        p,
        *(gr.update(visible=(p == x)) for x in ["Dashboard", "Products", "Stock Management", "AI Assistant", "Reports"]),
        *(gr.update(elem_classes=["nav-btn", "nav-active"] if p == x else ["nav-btn"]) for x in ["Dashboard", "Products", "Stock Management", "AI Assistant", "Reports"]),
    )


def toggle_fn(o):
    nxt = not bool(o)
    return nxt, gr.update(visible=nxt)


def exit_form_fn():
    return (
        False,
        gr.update(visible=False),
        gr.update(value=""),
        gr.update(value="Accessories"),
        gr.update(value=10),
        gr.update(value=500.0),
        gr.update(value=DEFAULT_MIN_LEVEL),
        gr.update(value="orders@supplier.pk"),
        gr.update(value=""),
    )


def add_fn(name, cat, qty, pr, mn, em):
    if not name or not name.strip():
        return (
            "Name likhein.",
            *sync(),
            gr.update(), gr.update(), gr.update(), gr.update(), gr.update(), gr.update(),
        )
    c = get_conn()
    try:
        clean_name = name.strip()
        q_i = int(qty or 0)
        min_val = int(mn if mn is not None else DEFAULT_MIN_LEVEL)
        c.execute(
            "INSERT INTO products (name, category, quantity, min_threshold, unit_price, supplier_email, is_active) VALUES (?,?,?,?,?,?,1)",
            (clean_name, (cat or "Accessories").strip(), q_i, min_val, float(pr or 0),
             (em or "orders@supplier.pk").strip()),
        )
        if q_i > 0:
            log_movement(c, clean_name, "+ NEW STOCK", q_i)
        c.commit()
        m = f"'{clean_name}' added (Min Level: {min_val})."
        return (
            m, *sync(),
            gr.update(value=""), gr.update(value="Accessories"), gr.update(value=10),
            gr.update(value=500.0), gr.update(value=DEFAULT_MIN_LEVEL),
            gr.update(value="orders@supplier.pk"),
        )
    except Exception as e:
        m = f"Error: {e}"
        return (
            m, *sync(),
            gr.update(), gr.update(), gr.update(), gr.update(), gr.update(), gr.update(),
        )
    finally:
        c.close()


def stk_fn(prod, q_txt, sign):
    if not prod:
        return "Product select karein.", *sync(), gr.update(value="")
    try:
        v = int(float(q_txt))
    except Exception:
        return "Valid quantity likhein.", *sync(), gr.update(value="")
    if v <= 0:
        return "Quantity > 0 honi chahiye.", *sync(), gr.update(value="")
    c = get_conn()
    r = c.execute("SELECT id, quantity FROM products WHERE name=?", (prod,)).fetchone()
    if not r:
        c.close()
        return "Not found.", *sync(), gr.update(value="")
    old_q = int(r[1])
    if sign > 0:
        nq, moved_qty, m_label = old_q + v, v, "+ NEW STOCK"
    else:
        nq = max(0, old_q - v)
        moved_qty, m_label = old_q - nq, "- SOLD ITEMS"
    c.execute("UPDATE products SET quantity=? WHERE id=?", (nq, r[0]))
    if moved_qty > 0:
        log_movement(c, prod, m_label, moved_qty)
    c.commit()
    c.close()
    return f"{prod}: {old_q} -> {nq}", *sync(), gr.update(value="")


def view_inventory() -> str:
    """List all products in database."""
    c = get_conn()
    df = pd.read_sql_query("SELECT * FROM products", c)
    c.close()
    return df.to_string(index=False)


def low_stock_list() -> str:
    """List low stock items where quantity is less than min_threshold."""
    c = get_conn()
    df = pd.read_sql_query("SELECT * FROM products WHERE quantity < min_threshold", c)
    c.close()
    return "None" if df.empty else df.to_string(index=False)


def change_stock(product_name: str, delta: int) -> str:
    """Increase or decrease stock of an EXISTING product by delta."""
    clean = (product_name or "").strip()
    if not clean:
        return "Product name missing."
    c = get_conn()
    r = c.execute(
        "SELECT id, name, quantity FROM products WHERE LOWER(name) = LOWER(?)", (clean,)
    ).fetchone()
    if not r:
        r = c.execute(
            "SELECT id, name, quantity FROM products WHERE LOWER(name) LIKE LOWER(?) ORDER BY id ASC",
            (f"%{clean}%",),
        ).fetchone()
    if not r:
        c.close()
        return f"Existing product '{clean}' not found. Do not create a new product; check product name."
    old_q = int(r[2])
    d_val = int(delta)
    if d_val >= 0:
        nq, moved, m_label = old_q + d_val, d_val, "+ NEW STOCK"
    else:
        nq = max(0, old_q + d_val)
        moved, m_label = old_q - nq, "- SOLD ITEMS"
    c.execute("UPDATE products SET quantity = ? WHERE id = ?", (nq, r[0]))
    if moved > 0:
        log_movement(c, r[1], m_label, moved)
    c.commit()
    c.close()
    return f"Updated existing product '{r[1]}': {old_q} -> {nq}."


def create_product(name: str, category: str, quantity: int, unit_price: float,
                   min_threshold: int = DEFAULT_MIN_LEVEL,
                   supplier_email: str = "orders@supplier.pk") -> str:
    """Add new product."""
    c = get_conn()
    try:
        q_i = int(quantity or 0)
        c.execute(
            "INSERT INTO products (name, category, quantity, min_threshold, unit_price, supplier_email, is_active) VALUES (?,?,?,?,?,?,1)",
            (name, category, q_i, min_threshold, unit_price, supplier_email),
        )
        if q_i > 0:
            log_movement(c, name, "+ NEW STOCK", q_i)
        c.commit()
        return f"Added {name}"
    except Exception as e:
        return str(e)
    finally:
        c.close()


def remove_product(product_name: str) -> str:
    """Delete product by name."""
    c = get_conn()
    r = c.execute("SELECT id, name FROM products WHERE name LIKE ?", (f"%{product_name}%",)).fetchone()
    if not r:
        c.close()
        return "Not found."
    c.execute("DELETE FROM products WHERE id=?", (r[0],))
    c.commit()
    c.close()
    return f"Deleted {r[1]}"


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
        text = item.get("content")
        if role in ("user", "assistant") and isinstance(text, str) and text.strip():
            gemini_role = "user" if role == "user" else "model"
            contents.append(types.Content(
                role=gemini_role, parts=[types.Part.from_text(text=text)]
            ))
    contents.append(types.Content(
        role="user", parts=[types.Part.from_text(text=msg)]
    ))
    return contents


def ask_gemini(msg, history=None):
    if client is None:
        return "Gemini API key missing. Add GEMINI_API_KEY in your hosting platform's Secrets / Environment Variables, then restart the app."
    res = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=build_contents(msg, history),
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[view_inventory, low_stock_list, change_stock, create_product, remove_product],
            temperature=0.2,
        ),
    )
    return res.text or "Theek hai, batayein aage kya karna hai."


def chat_ai_fn(msg, history):
    history = list(history or [])
    if not msg or not msg.strip():
        return history, "", *sync()
    user_msg = msg.strip()
    try:
        reply = ask_gemini(user_msg, history)
    except Exception as e:
        reply = f"Error: {e}"
    history.append({"role": "user", "content": user_msg})
    history.append({"role": "assistant", "content": reply})
    return history, "", *sync()


def clear_chat_fn():
    return [{
        "role": "assistant",
        "content": "Chat clear ho gayi. Inventory check karni ho ya stock update karna ho to batayein.",
    }], ""


def rep_ai_fn():
    try:
        return ask_gemini(
            "Give a short inventory report with low stock items (quantity < min_threshold), total value, and restock suggestions."
        )
    except Exception as e:
        return f"Error: {e}"


CSS = """
body,.gradio-container{background:#0d0c09!important;color:#f3f4f6!important;font-family:system-ui,sans-serif!important}
.top-nav-bar{display:flex!important;flex-direction:row!important;flex-wrap:nowrap!important;align-items:center!important;gap:14px!important;background:#14120c!important;border-bottom:1px solid rgba(255,255,255,.06)!important;padding:10px 16px!important;margin-bottom:16px!important;overflow-x:auto!important}
button.logo-btn{background:transparent!important;border:none!important;box-shadow:none!important;color:#f5b942!important;font-size:20px!important;font-weight:700!important;padding:4px 10px 4px 2px!important;margin-right:14px!important;white-space:nowrap!important;min-width:fit-content!important;width:auto!important;flex:0 0 auto!important;cursor:pointer!important}
button.logo-btn:hover{opacity:.88!important}
button.nav-btn{background:transparent!important;border:none!important;color:#d1d5db!important;font-size:14px!important;box-shadow:none!important;padding:7px 12px!important;border-radius:10px!important;white-space:nowrap!important;min-width:fit-content!important;width:auto!important;flex:0 0 auto!important}
button.nav-active{background:rgba(120,88,25,.45)!important;color:#f5b942!important;font-weight:600!important}
.dash-title{font-size:32px;font-weight:700;color:#fff;margin:4px 0 6px}
.dash-sub{font-size:14px;color:#9ca3af;margin-bottom:20px}
.kpi-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;margin-bottom:18px}
@media(max-width:800px){.kpi-grid{grid-template-columns:1fr}}
.kpi-card{background:#17140d;border:1px solid rgba(255,255,255,.07);border-radius:16px;padding:22px 24px}
.kpi-head{display:flex;justify-content:space-between;align-items:center;font-size:18px;font-weight:600;margin-bottom:14px}
.kpi-circle{width:38px;height:38px;border-radius:999px;background:#262114;display:inline-block}
.kpi-num{font-size:24px;font-weight:700;color:#f5b942}
.prod-card-wrap,.stock-card-wrap,.simple-box,.ai-shell,.rep-card-wrap{background:#17140d!important;border:1px solid rgba(255,255,255,.07)!important;border-radius:18px!important;padding:24px!important;margin-bottom:18px!important}
.prod-title,.stock-main-title,.rep-main-title{font-size:24px;font-weight:700;color:#f5b942}
.prod-underline{width:170px;height:2px;background:rgba(245,185,66,.35);margin:6px 0 18px}
.stock-divider,.rep-divider{height:1px;background:rgba(245,185,66,.25);margin:10px 0 18px}
.stock-sec-arrow{font-size:15px;color:#e5e7eb;margin-bottom:4px}
.stock-sec-heading{font-size:20px;font-weight:700;color:#fff;margin-bottom:12px}
.stock-green-banner{background:rgba(22,78,50,.55);border:1px solid rgba(52,211,153,.18);color:#4ade80;padding:15px 18px;border-radius:10px;font-size:14px;margin-bottom:14px}
.stock-control-row{display:flex!important;flex-direction:row!important;align-items:center!important;gap:12px!important;margin-bottom:22px!important}
.inline-lbl{font-size:15px;font-weight:600;white-space:nowrap}
.prod-table-head,.prod-row{display:grid;grid-template-columns:70px 1.5fr 1.2fr 1fr 1.2fr 1fr;align-items:center;padding:14px 18px;border-radius:10px}
.prod-table-head{background:#3d2e10;color:#fff;font-weight:700;margin-bottom:12px}
.prod-rows-list{display:flex;flex-direction:column;gap:10px}
.prod-row{background:#1e1b13;border:1px solid rgba(255,255,255,.06);border-radius:12px}
.status-pill{display:inline-block;padding:5px 14px;border-radius:999px;font-size:13px;font-weight:600}
.badge-low{background:rgba(146,64,14,.45);color:#fbbf24}
.badge-ok{background:rgba(22,101,52,.45);color:#4ade80}
button.gold-add-btn,button.primary{background:#c59b27!important;color:#111827!important;font-weight:700!important;border:none!important;border-radius:10px!important}
.mov-table-head,.mov-row{display:grid;grid-template-columns:65px 1.4fr 1.4fr 1fr 1.5fr;align-items:center;padding:14px 18px;border-radius:10px}
.mov-table-head{background:#3d2e10;color:#fff;font-weight:700;margin-bottom:12px}
.mov-rows-list{display:flex;flex-direction:column;gap:10px}
.mov-row{background:#1e1b13;border:1px solid rgba(255,255,255,.06);border-radius:12px}
.mov-tag{display:inline-block;padding:4px 10px;border-radius:8px;font-size:12.5px;font-weight:700;letter-spacing:.3px}
.mov-in{background:rgba(22,101,52,.35);color:#4ade80}
.mov-out{background:rgba(153,27,27,.35);color:#f87171}
.rep-header-row{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
.rep-sub-note{font-size:13px;color:#9ca3af;margin-top:4px}
.low-count-badge{background:rgba(146,64,14,.5);color:#fbbf24;border:1px solid rgba(251,191,36,.3);padding:6px 14px;border-radius:999px;font-size:13px;font-weight:700}
.rep-ok-banner{background:rgba(22,78,50,.55);border:1px solid rgba(52,211,153,.2);color:#4ade80;padding:14px 18px;border-radius:10px;font-size:14px}
.low-warn-banner{background:rgba(120,53,15,.45);border:1px solid rgba(251,191,36,.25);color:#fcd34d;padding:14px 18px;border-radius:10px;font-size:14px;margin-bottom:14px}
.low-items-grid{display:flex;flex-direction:column;gap:12px}
.low-item-card{background:#1e1b13;border:1px solid rgba(245,185,66,.16);border-radius:14px;padding:16px 18px}
.low-item-top{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px;flex-wrap:wrap}
.low-prod-name{font-size:17px;font-weight:700;color:#fff}
.low-cat-pill{background:#2a2416;color:#d1d5db;padding:3px 10px;border-radius:999px;font-size:12px;margin-left:6px}
.low-item-meta{display:flex;flex-wrap:wrap;gap:16px;font-size:13.5px;color:#d1d5db}
.ai-header{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid rgba(245,185,66,.2);padding-bottom:14px;margin-bottom:14px}
.ai-title{font-size:22px;font-weight:700;color:#f5b942;margin:0}
.ai-sub{font-size:13px;color:#9ca3af;margin-top:3px}
.ai-badge{background:rgba(22,101,52,.45);color:#4ade80;border:1px solid rgba(74,222,128,.25);padding:4px 12px;border-radius:999px;font-size:12px;font-weight:600}
.chip-row{display:flex!important;flex-wrap:wrap!important;gap:8px!important;margin-bottom:12px!important}
button.chip-btn{background:#211d13!important;border:1px solid rgba(245,185,66,.25)!important;color:#f3f4f6!important;font-size:12.5px!important;padding:6px 12px!important;border-radius:999px!important;width:auto!important;flex:0 0 auto!important}
button.chip-btn:hover{border-color:#f5b942!important;color:#f5b942!important}
.ai-chatbot{background:#12100b!important;border:1px solid rgba(255,255,255,.07)!important;border-radius:14px!important}
.ai-input-bar{display:flex!important;align-items:center!important;gap:10px!important;margin-top:12px!important;background:#1e1b13!important;border:1px solid rgba(255,255,255,.08)!important;border-radius:14px!important;padding:8px 10px!important}
"""

init_n = names()
init_v = init_n[0] if init_n else None
WELCOME_MSG = [{
    "role": "assistant",
    "content": "Assalam-o-Alaikum! Main **SmartStock AI** hoon. Inventory check karni ho, stock update karna ho, ya low-stock alerts dekhne hon—bas neeche likhein ya quick buttons use karein.",
}]

with gr.Blocks(css=CSS, title="SmartStock AI") as demo:
    cur_p = gr.State("Dashboard")
    form_st = gr.State(False)
    with gr.Row(elem_classes="top-nav-bar"):
        logo_btn = gr.Button("SmartStock AI", elem_classes=["logo-btn"])
        b_d = gr.Button("Dashboard", elem_classes=["nav-btn", "nav-active"])
        b_p = gr.Button("Products", elem_classes=["nav-btn"])
        b_s = gr.Button("Stock Management", elem_classes=["nav-btn"])
        b_a = gr.Button("AI Assistant", elem_classes=["nav-btn"])
        b_r = gr.Button("Reports", elem_classes=["nav-btn"])

    with gr.Column(visible=True) as p1:
        gr.HTML('<div class="dash-title">SmartStock Dashboard</div><div class="dash-sub">Manage your inventory easily | 05 December 2026</div>')
        kpi_out = gr.HTML(value=kpis_html())

    with gr.Column(visible=False) as p2:
        with gr.Row():
            gr.Column(scale=8)
            with gr.Column(scale=2):
                tog_btn = gr.Button("+ Add Product", elem_classes=["gold-add-btn"])
        with gr.Column(visible=False, elem_classes="simple-box") as f_box:
            gr.Markdown("### Add New Product")
            with gr.Row():
                n_b = gr.Textbox(label="Product Name", placeholder="e.g. USB Cable")
                c_b = gr.Textbox(label="Category", value="Accessories")
                q_b = gr.Number(label="Quantity", value=10, precision=0)
            with gr.Row():
                pr_b = gr.Number(label="Price (Rs.)", value=500.0)
                m_b = gr.Number(label="Min Level", value=DEFAULT_MIN_LEVEL, precision=0)
                em_b = gr.Textbox(label="Supplier Email", value="orders@supplier.pk")
            with gr.Row():
                save_b = gr.Button("Save Product", variant="primary")
                exit_b = gr.Button("Exit")
            f_st = gr.Textbox(label="Status", lines=1)
        tbl_out = gr.HTML(value=prods_html())

    with gr.Column(visible=False, elem_classes="stock-card-wrap") as p3:
        gr.HTML('<div class="stock-main-title">Stock Management</div><div class="stock-divider"></div><div class="stock-sec-arrow">↓</div><div class="stock-sec-heading">Stock In</div><div class="stock-green-banner">Add new products or increase existing stock quantity.</div>')
        with gr.Row(elem_classes="stock-control-row"):
            gr.HTML('<span class="inline-lbl">Select Product</span>')
            dd_in = gr.Dropdown(choices=init_n, value=init_v, show_label=False, container=False, scale=2)
            gr.HTML('<span class="inline-lbl">Quantity to Add</span>')
            qb_in = gr.Textbox(placeholder="Enter quantity", show_label=False, container=False, scale=2)
            btn_in = gr.Button("+ Add Stock", elem_classes=["gold-add-btn"], scale=1)
        gr.HTML('<div class="stock-sec-arrow">↑</div><div class="stock-sec-heading">Stock Out</div><div class="stock-green-banner">Remove products from your available inventory.</div>')
        with gr.Row(elem_classes="stock-control-row"):
            gr.HTML('<span class="inline-lbl">Select Product</span>')
            dd_out = gr.Dropdown(choices=init_n, value=init_v, show_label=False, container=False, scale=2)
            gr.HTML('<span class="inline-lbl">Quantity to Remove</span>')
            qb_out = gr.Textbox(placeholder="Enter quantity", show_label=False, container=False, scale=2)
            btn_out = gr.Button("- Remove Stock", elem_classes=["gold-add-btn"], scale=1)
        stk_msg = gr.Markdown("")

    with gr.Column(visible=False, elem_classes="ai-shell") as p4:
        gr.HTML("""
            <div class="ai-header">
                <div>
                    <div class="ai-title">SmartStock AI Assistant</div>
                    <div class="ai-sub">Inventory queries, stock updates aur low-stock insights poochhein</div>
                </div>
                <span class="ai-badge">● Live Inventory Connected</span>
            </div>
        """)
        with gr.Row(elem_classes="chip-row"):
            q_chip1 = gr.Button("📦 Full Inventory Dikhao", elem_classes=["chip-btn"])
            q_chip2 = gr.Button("⚠️ Low Stock Items", elem_classes=["chip-btn"])
            q_chip3 = gr.Button("💰 Total Stock Value", elem_classes=["chip-btn"])
            q_chip4 = gr.Button("🔄 Restock Suggestions", elem_classes=["chip-btn"])
        ai_chat = gr.Chatbot(value=WELCOME_MSG, height=360, show_label=False, elem_classes=["ai-chatbot"])
        with gr.Row(elem_classes="ai-input-bar"):
            ai_q = gr.Textbox(
                placeholder="Message SmartStock AI... (e.g. 'Charger mein 10 units add karo')",
                show_label=False, container=False, scale=7,
            )
            ai_b = gr.Button("Send ➤", elem_classes=["gold-add-btn"], scale=1)
            ai_clr = gr.Button("Clear", scale=1)

    with gr.Column(visible=False) as p5:
        with gr.Row():
            gr.Column(scale=8)
            with gr.Column(scale=2):
                ref_rep_btn = gr.Button("↻ Refresh Reports", elem_classes=["gold-add-btn"])
        mov_out = gr.HTML(value=movement_history_html())
        low_rep_out = gr.HTML(value=low_stock_report_html())
        with gr.Column(elem_classes="simple-box"):
            gr.Markdown("### AI Summary & Restock Recommendations")
            rp_b = gr.Button("Generate AI Report", variant="primary")
            rp_a = gr.Textbox(label="AI Report", lines=7)

    pages = [p1, p2, p3, p4, p5]
    btns = [b_d, b_p, b_s, b_a, b_r]
    labs = ["Dashboard", "Products", "Stock Management", "AI Assistant", "Reports"]
    sync_o = [kpi_out, tbl_out, dd_in, dd_out, mov_out, low_rep_out]

    logo_btn.click(fn=lambda: nav_fn("Dashboard"), outputs=[cur_p, *pages, *btns])
    for b, l in zip(btns, labs):
        b.click(fn=lambda x=l: nav_fn(x), outputs=[cur_p, *pages, *btns])
    tog_btn.click(fn=toggle_fn, inputs=form_st, outputs=[form_st, f_box])
    demo.load(fn=sync, outputs=sync_o)
    save_b.click(
        fn=add_fn, inputs=[n_b, c_b, q_b, pr_b, m_b, em_b],
        outputs=[f_st, *sync_o, n_b, c_b, q_b, pr_b, m_b, em_b],
    )
    exit_b.click(
        fn=exit_form_fn, outputs=[form_st, f_box, n_b, c_b, q_b, pr_b, m_b, em_b, f_st],
    )
    btn_in.click(
        fn=lambda p, q: stk_fn(p, q, 1), inputs=[dd_in, qb_in],
        outputs=[stk_msg, *sync_o, qb_in],
    )
    btn_out.click(
        fn=lambda p, q: stk_fn(p, q, -1), inputs=[dd_out, qb_out],
        outputs=[stk_msg, *sync_o, qb_out],
    )
    ai_b.click(fn=chat_ai_fn, inputs=[ai_q, ai_chat], outputs=[ai_chat, ai_q, *sync_o])
    ai_q.submit(fn=chat_ai_fn, inputs=[ai_q, ai_chat], outputs=[ai_chat, ai_q, *sync_o])
    ai_clr.click(fn=clear_chat_fn, outputs=[ai_chat, ai_q])
    q_chip1.click(
        fn=lambda h: chat_ai_fn("Show all products in inventory cleanly.", h),
        inputs=[ai_chat], outputs=[ai_chat, ai_q, *sync_o],
    )
    q_chip2.click(
        fn=lambda h: chat_ai_fn("Which products are currently low stock?", h),
        inputs=[ai_chat], outputs=[ai_chat, ai_q, *sync_o],
    )
    q_chip3.click(
        fn=lambda h: chat_ai_fn("Calculate total inventory value and top valuable items.", h),
        inputs=[ai_chat], outputs=[ai_chat, ai_q, *sync_o],
    )
    q_chip4.click(
        fn=lambda h: chat_ai_fn("Give restock suggestions based on current stock.", h),
        inputs=[ai_chat], outputs=[ai_chat, ai_q, *sync_o],
    )
    ref_rep_btn.click(
        fn=lambda: (movement_history_html(), low_stock_report_html()),
        outputs=[mov_out, low_rep_out],
    )
    rp_b.click(fn=rep_ai_fn, outputs=rp_a)

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=int(os.environ.get("PORT", 7860)))
