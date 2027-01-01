# -*- coding: utf-8 -*-
import sqlite3
import os
import datetime
from datetime import datetime as _dt
from kivy.utils import platform

# ═══════════════════════════════════════════════════════════
#   مسار قاعدة البيانات
# ═══════════════════════════════════════════════════════════
DB_FOLDER = "/storage/emulated/0/AccountingApp"
DB_PATH = os.path.join(DB_FOLDER, "accounting_app.db")

_DB_INITIALIZED = False


def _try_make_writable(folder):
    """يتحقق فعلياً من إمكانية الكتابة في المجلد (وليس فقط إنشاؤه)"""
    try:
        os.makedirs(folder, exist_ok=True)
        test_file = os.path.join(folder, ".write_test_tmp")
        with open(test_file, "w", encoding="utf-8") as f:
            f.write("ok")
        os.remove(test_file)
        return True
    except Exception as e:
        print(f"⚠️ لا يمكن الكتابة في {folder}: {e}")
        return False


def _get_fallback_folder():
    """يعيد مسار احتياطي آمن حسب البيئة"""
    if platform == 'android':
        # 1) التخزين الخارجي الخاص بالتطبيق (لا يحتاج صلاحيات)
        try:
            from android import mActivity
            ext_dir = mActivity.getExternalFilesDir(None)
            if ext_dir is not None:
                return os.path.join(ext_dir.getAbsolutePath(), "AccountingApp")
        except Exception as e:
            print("⚠️ getExternalFilesDir فشل:", e)

        # 2) التخزين الداخلي الخاص بالتطبيق
        try:
            from android import mActivity
            app_files = mActivity.getFilesDir().getAbsolutePath()
            return os.path.join(app_files, "AccountingApp")
        except Exception as e:
            print("⚠️ getFilesDir فشل:", e)

        # 3) مسار الطوارئ
        return os.path.join(os.getcwd(), "AccountingApp")
    else:
        return os.path.dirname(os.path.abspath(__file__))


def _init_paths():
    """تهيئة المسار مرة واحدة — يجرّب المسار المطلوب ثم الاحتياطي"""
    global DB_FOLDER, DB_PATH, _DB_INITIALIZED
    if _DB_INITIALIZED:
        return

    preferred = "/storage/emulated/0/AccountingApp"

    if _try_make_writable(preferred):
        DB_FOLDER = preferred
        print("✅ استخدام المسار المطلوب:", DB_FOLDER)
    else:
        print("⚠️ المسار المطلوب غير قابل للكتابة — استخدام احتياطي")
        fallback = _get_fallback_folder()
        if _try_make_writable(fallback):
            DB_FOLDER = fallback
            print("✅ استخدام المسار الاحتياطي:", DB_FOLDER)
        else:
            DB_FOLDER = os.path.join(os.getcwd(), "AccountingApp")
            os.makedirs(DB_FOLDER, exist_ok=True)
            print("⚠️ استخدام مسار الطوارئ:", DB_FOLDER)

    DB_PATH = os.path.join(DB_FOLDER, "accounting_app.db")
    _DB_INITIALIZED = True

    print("📁 DB_PATH =", DB_PATH)
    print("📁 موجود؟", os.path.exists(DB_PATH))


def db_conn():
    """يفتح اتصالاً بقاعدة البيانات — يهيّئ المسار تلقائياً"""
    _init_paths()
    try:
        return sqlite3.connect(DB_PATH, timeout=30)
    except Exception as e:
        print(f"❌ خطأ اتصال DB ({DB_PATH}): {e}")
        # احتياطي فقط إذا كان الملف نفسه غير موجود (وليس تالفاً/مقفلاً)
        if not os.path.exists(DB_PATH):
            fallback = os.path.join(_get_fallback_folder(), "accounting_app.db")
            os.makedirs(os.path.dirname(fallback), exist_ok=True)
            print(f"⚠️ استخدام احتياطي: {fallback}")
            return sqlite3.connect(fallback, timeout=30)
        raise


# ═══════════════════════════════════════════════════════════
#   للاستيراد الخارجي (متوافق مع الكود القديم)

def _normalize_date_for_query(d):
    """يطبّع تاريخ للمقارنة في SQL"""
    if not d:
        return d
    import re
    s = str(d).strip().replace('/', '-').replace('.', '-')
    parts = s.split('-')
    if len(parts) == 3 and all(p.isdigit() for p in parts):
        y, m, day = parts
        return f"{int(y):04d}-{int(m):02d}-{int(day):02d}"
    return s
# ============ تهيئة قاعدة البيانات ============

# ============ دالة مساعدة (على مستوى الملف، قبل init_db) ============
def _ensure_columns(conn, table_name, expected_columns):
    """يضمن وجود الأعمدة المتوقعة في الجدول، ويضيف الناقص منها."""
    c = conn.cursor()
    c.execute("PRAGMA table_info({})".format(table_name))
    existing = {row[1] for row in c.fetchall()}
    for col_name, col_type in expected_columns.items():
        if col_name not in existing:
            try:
                c.execute("ALTER TABLE {} ADD COLUMN {} {}".format(
                    table_name, col_name, col_type))
                conn.commit()
                print("✅ أُضيف عمود {}.{}".format(table_name, col_name))
            except sqlite3.OperationalError as e:
                print("⚠️ فشل إضافة {}.{}: {}".format(table_name, col_name, e))


# ============ تهيئة قاعدة البيانات ============
def init_db():
    conn = db_conn()
    c = conn.cursor()

    # ═══════ إنشاء كل الجداول أولاً ═══════
    c.execute('''CREATE TABLE IF NOT EXISTS clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, phone TEXT, address TEXT)''')

    c.execute('''CREATE TABLE IF NOT EXISTS invoices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id INTEGER, date TEXT, amount REAL,
        details TEXT, statement_no TEXT, goods TEXT,
        invoice_no TEXT, previous REAL, notes TEXT,
        qawakir_count TEXT DEFAULT '',
        center_name TEXT DEFAULT '')''')

    c.execute('''CREATE TABLE IF NOT EXISTS receipts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id INTEGER, date TEXT, amount REAL,
        notes TEXT, receipt_no TEXT)''')

    c.execute('''CREATE TABLE IF NOT EXISTS invoice_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_id INTEGER, description TEXT, amount REAL,
        FOREIGN KEY(invoice_id) REFERENCES invoices(id))''')

    c.execute('''CREATE TABLE IF NOT EXISTS centers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE)''')

    c.execute('''CREATE TABLE IF NOT EXISTS invoice_drivers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_id INTEGER,
        driver_name TEXT DEFAULT '',
        plate_number TEXT DEFAULT '',
        goods_type TEXT DEFAULT '',
        FOREIGN KEY(invoice_id) REFERENCES invoices(id))''')

    c.execute('''CREATE TABLE IF NOT EXISTS suppliers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, phone TEXT, address TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')

    c.execute('''CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL, category TEXT, description TEXT,
        amount REAL NOT NULL DEFAULT 0,
        payment_type TEXT DEFAULT 'cash',
        supplier_id INTEGER, expense_no TEXT, notes TEXT,
        paid_cash REAL DEFAULT 0, paid_credit REAL DEFAULT 0,
        FOREIGN KEY(supplier_id) REFERENCES suppliers(id))''')

    c.execute('''CREATE TABLE IF NOT EXISTS debtors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, phone TEXT, address TEXT, notes TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')

    c.execute('''CREATE TABLE IF NOT EXISTS debtor_transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        debtor_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        amount REAL NOT NULL DEFAULT 0,
        txn_type TEXT NOT NULL,
        description TEXT, txn_no TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(debtor_id) REFERENCES debtors(id))''')

    c.execute('''CREATE TABLE IF NOT EXISTS supplier_payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        supplier_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        amount REAL NOT NULL DEFAULT 0,
        payment_no TEXT, notes TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(supplier_id) REFERENCES suppliers(id))''')

    conn.commit()

    # ═══════ ثم الترقيات (إضافة الأعمدة الناقصة) ═══════
    _ensure_columns(conn, 'clients', {
        'name': "TEXT", 'phone': "TEXT", 'address': "TEXT",
    })
    _ensure_columns(conn, 'invoices', {
        'client_id': "INTEGER", 'date': "TEXT",
        'amount': "REAL DEFAULT 0", 'details': "TEXT",
        'statement_no': "TEXT", 'goods': "TEXT",
        'invoice_no': "TEXT", 'previous': "REAL DEFAULT 0",
        'notes': "TEXT", 'qawakir_count': "TEXT DEFAULT ''",
        'center_name': "TEXT DEFAULT ''",
    })
    _ensure_columns(conn, 'receipts', {
        'client_id': "INTEGER", 'date': "TEXT",
        'amount': "REAL DEFAULT 0", 'notes': "TEXT",
        'receipt_no': "TEXT",
    })
    _ensure_columns(conn, 'invoice_items', {
        'invoice_id': "INTEGER", 'description': "TEXT",
        'amount': "REAL DEFAULT 0",
    })
    _ensure_columns(conn, 'invoice_drivers', {
        'invoice_id': "INTEGER", 'driver_name': "TEXT DEFAULT ''",
        'plate_number': "TEXT DEFAULT ''", 'goods_type': "TEXT DEFAULT ''",
    })
    _ensure_columns(conn, 'expenses', {
        'date': "TEXT", 'category': "TEXT",
        'description': "TEXT",
        'amount': "REAL DEFAULT 0",
        'payment_type': "TEXT DEFAULT 'cash'",
        'supplier_id': "INTEGER", 'expense_no': "TEXT", 'notes': "TEXT",
        'paid_cash': "REAL DEFAULT 0", 'paid_credit': "REAL DEFAULT 0",
    })
    _ensure_columns(conn, 'suppliers', {
        'name': "TEXT", 'phone': "TEXT", 'address': "TEXT",
    })
    _ensure_columns(conn, 'supplier_payments', {
        'supplier_id': "INTEGER", 'date': "TEXT",
        'amount': "REAL DEFAULT 0", 'payment_no': "TEXT", 'notes': "TEXT",
    })
    _ensure_columns(conn, 'debtors', {
        'name': "TEXT", 'phone': "TEXT", 'address': "TEXT", 'notes': "TEXT",
    })
    _ensure_columns(conn, 'debtor_transactions', {
        'debtor_id': "INTEGER", 'date': "TEXT",
        'amount': "REAL DEFAULT 0", 'txn_type': "TEXT",
        'description': "TEXT", 'txn_no': "TEXT",
    })
    _ensure_columns(conn, 'centers', {
        'name': "TEXT",
    })
    
    conn.close()
    

# ✅ تهيئة جدول الإعدادات
    init_settings_table()
# ============ 🔢 توليد أرقام تلقائية ============
def get_next_invoice_number():
    """رقم الفاتورة التالي داخل السنة الحالية"""
    fy = get_current_fiscal_year()
    if fy:
        start, end = fy[2], fy[3]
    else:
        _y = datetime.date.today().year
        start, end = "{}-01-01".format(_y), "{}-12-31".format(_y)

    conn = db_conn()
    c = conn.cursor()
    c.execute(
        "SELECT COUNT(*) FROM invoices WHERE DATE(date) >= DATE(?) AND DATE(date) <= DATE(?)",
        (start, end))
    count = c.fetchone()[0]
    conn.close()
    return "INV-{:04d}".format(count + 1)


def get_next_receipt_number():
    """رقم سند القبض التالي داخل السنة الحالية"""
    fy = get_current_fiscal_year()
    if fy:
        start, end = fy[2], fy[3]
    else:
        _y = datetime.date.today().year
        start, end = "{}-01-01".format(_y), "{}-12-31".format(_y)

    conn = db_conn()
    c = conn.cursor()
    c.execute(
        "SELECT COUNT(*) FROM receipts WHERE DATE(date) >= DATE(?) AND DATE(date) <= DATE(?)",
        (start, end))
    count = c.fetchone()[0]
    conn.close()
    return "REC-{:04d}".format(count + 1)


def get_next_expense_number():
    """رقم المصروف التالي داخل السنة الحالية"""
    fy = get_current_fiscal_year()
    if fy:
        start, end = fy[2], fy[3]
    else:
        _y = datetime.date.today().year
        start, end = "{}-01-01".format(_y), "{}-12-31".format(_y)

    conn = db_conn()
    c = conn.cursor()
    c.execute(
        "SELECT COUNT(*) FROM expenses WHERE DATE(date) >= DATE(?) AND DATE(date) <= DATE(?)",
        (start, end))
    count = c.fetchone()[0]
    conn.close()
    return "EXP-{:04d}".format(count + 1)


def add_client(name, phone, address):
    conn = db_conn()
    c = conn.cursor()
    c.execute("INSERT INTO clients (name, phone, address) VALUES (?,?,?)",
              (name, phone, address))
    conn.commit()
    conn.close()


def get_clients():
    conn = db_conn()
    c = conn.cursor()
    c.execute("SELECT id, name FROM clients ORDER BY name")
    data = c.fetchall()
    conn.close()
    return data


def get_client_by_id(client_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute("SELECT id, name, phone, address FROM clients WHERE id=?",
              (client_id,))
    data = c.fetchone()
    conn.close()
    return data


def update_client(client_id, name, phone, address):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''UPDATE clients 
                 SET name=?, phone=?, address=? 
                 WHERE id=?''',
              (name, phone, address, client_id))
    conn.commit()
    conn.close()


# ============ دوال الفواتير ============
def add_invoice(client_id, date, amount, details, statement_no,
                goods, invoice_no, previous, notes,
                qawakir_count="", center_name=""):
    date = _normalize_date_for_query(date)

    conn = db_conn()
    c = conn.cursor()
    c.execute('''INSERT INTO invoices 
        (client_id, date, amount, details, statement_no, goods,
         invoice_no, previous, notes, qawakir_count, center_name) 
        VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
        (client_id, date, amount, details, statement_no,
         goods, invoice_no, previous, notes, qawakir_count, center_name))
    invoice_id = c.lastrowid
    conn.commit()
    conn.close()
    return invoice_id


def get_client_invoices(client_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, invoice_no, date, amount, details, goods, notes, center_name
                 FROM invoices WHERE client_id = ?
                 ORDER BY id DESC''', (client_id,))
    data = c.fetchall()
    conn.close()
    return data


def get_invoice_by_id(invoice_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, client_id, date, amount, details,
                        statement_no, goods, invoice_no, previous, notes,
                        qawakir_count, center_name
                 FROM invoices WHERE id = ?''', (invoice_id,))
    invoice = c.fetchone()

    if invoice:
        c.execute('''SELECT description, amount FROM invoice_items 
                     WHERE invoice_id = ? ORDER BY id''', (invoice_id,))
        items = c.fetchall()
        conn.close()
        return invoice, items

    conn.close()
    return None, []


def get_invoice_by_statement_no(statement_no):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, client_id, date, amount, details,
                        statement_no, goods, invoice_no, previous, notes,
                        qawakir_count, center_name
                 FROM invoices
                 WHERE statement_no = ?
                 LIMIT 1''', (statement_no,))
    inv = c.fetchone()

    if not inv:
        conn.close()
        return None, []

    invoice_id = inv[0]
    c.execute('''SELECT description, amount FROM invoice_items 
                 WHERE invoice_id = ? ORDER BY id''', (invoice_id,))
    items = c.fetchall()
    conn.close()

    return inv, items


def search_invoice_by_statement(statement_no):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT i.id, i.client_id, i.date, i.amount, i.details,
                        i.statement_no, i.goods, i.invoice_no, i.previous,
                        i.notes, i.qawakir_count, i.center_name, cl.name
                 FROM invoices i
                 LEFT JOIN clients cl ON i.client_id = cl.id
                 WHERE i.statement_no = ?
                 LIMIT 1''', (statement_no,))
    row = c.fetchone()

    if not row:
        conn.close()
        return None, [], None

    invoice_id = row[0]
    client_name = row[12]

    c.execute('''SELECT description, amount FROM invoice_items 
                 WHERE invoice_id = ? ORDER BY id''', (invoice_id,))
    items = c.fetchall()
    conn.close()

    invoice = row[:12]
    return invoice, items, client_name


def update_invoice(invoice_id, client_id, date, amount, details,
                   statement_no, goods, invoice_no, previous, notes,
                   qawakir_count="", center_name=""):
    date = _normalize_date_for_query(date)

    conn = db_conn()
    c = conn.cursor()
    c.execute('''UPDATE invoices SET
                    client_id = ?,
                    date = ?,
                    amount = ?,
                    details = ?,
                    statement_no = ?,
                    goods = ?,
                    invoice_no = ?,
                    previous = ?,
                    notes = ?,
                    qawakir_count = ?,
                    center_name = ?
                 WHERE id = ?''',
              (client_id, date, amount, details, statement_no,
               goods, invoice_no, previous, notes, qawakir_count,
               center_name, invoice_id))
    conn.commit()
    conn.close()


# ============ دوال بنود الفواتير ============
def add_invoice_item(invoice_id, description, amount):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''INSERT INTO invoice_items 
                 (invoice_id, description, amount) VALUES (?,?,?)''',
              (invoice_id, description, amount))
    conn.commit()
    conn.close()


def get_invoice_items(invoice_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, description, amount FROM invoice_items 
                 WHERE invoice_id = ? ORDER BY id''', (invoice_id,))
    data = c.fetchall()
    conn.close()
    return data


def delete_invoice_items(invoice_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute("DELETE FROM invoice_items WHERE invoice_id = ?", (invoice_id,))
    conn.commit()
    conn.close()


# ============ دوال سندات القبض ============
def add_receipt(client_id, date, amount, notes, receipt_no=""):
    date = _normalize_date_for_query(date)

    conn = db_conn()
    c = conn.cursor()
    c.execute('''INSERT INTO receipts 
                 (client_id, date, amount, notes, receipt_no) 
                 VALUES (?,?,?,?,?)''',
              (client_id, date, amount, notes, receipt_no))
    receipt_id = c.lastrowid
    conn.commit()
    conn.close()
    return receipt_id


def get_client_receipts(client_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, receipt_no, date, amount, notes
                 FROM receipts WHERE client_id = ?
                 ORDER BY id DESC''', (client_id,))
    data = c.fetchall()
    conn.close()
    return data


def get_receipts():
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT r.id, r.client_id, r.date, r.amount, r.notes,
                        r.receipt_no, cl.name
                 FROM receipts r
                 LEFT JOIN clients cl ON cl.id = r.client_id
                 ORDER BY r.id ASC''')
    data = c.fetchall()
    conn.close()
    return [{
        'id': row[0],
        'client_id': row[1],
        'date': row[2],
        'amount': row[3],
        'notes': row[4],
        'receipt_no': row[5],
        'client_name': row[6] or '',
    } for row in data]


def get_receipt_by_no(receipt_no):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT r.id, r.client_id, r.date, r.amount, r.notes,
                        r.receipt_no, cl.name
                 FROM receipts r
                 LEFT JOIN clients cl ON cl.id = r.client_id
                 WHERE r.receipt_no = ?
                 LIMIT 1''', (receipt_no,))
    row = c.fetchone()
    conn.close()
    if not row:
        return None
    return {
        'id': row[0],
        'client_id': row[1],
        'date': row[2],
        'amount': row[3],
        'notes': row[4],
        'receipt_no': row[5],
        'client_name': row[6] or '',
    }


def update_receipt(receipt_id, client_id, date, amount, notes):
    date = _normalize_date_for_query(date)

    conn = db_conn()
    c = conn.cursor()
    c.execute('''UPDATE receipts 
                 SET client_id=?, date=?, amount=?, notes=? 
                 WHERE id=?''',
              (client_id, date, amount, notes, receipt_id))
    conn.commit()
    conn.close()


# ============ كشف حساب العميل ============
def get_client_statement(client_id, date_from=None, date_to=None):
    conn = db_conn()
    c = conn.cursor()

    date_from = _normalize_date_for_query(date_from)
    date_to = _normalize_date_for_query(date_to)

    sql_inv = '''
        SELECT date, invoice_no, statement_no, center_name,
               details, amount, 'فاتورة'
        FROM invoices
        WHERE client_id = ?
    '''
    params_inv = [client_id]

    if date_from:
        sql_inv += " AND DATE(date) >= DATE(?)"
        params_inv.append(date_from)
    if date_to:
        sql_inv += " AND DATE(date) <= DATE(?)"
        params_inv.append(date_to)

    sql_rcp = '''
        SELECT date, receipt_no, NULL, NULL,
               notes, amount, 'سند قبض'
        FROM receipts
        WHERE client_id = ?
    '''
    params_rcp = [client_id]

    if date_from:
        sql_rcp += " AND DATE(date) >= DATE(?)"
        params_rcp.append(date_from)
    if date_to:
        sql_rcp += " AND DATE(date) <= DATE(?)"
        params_rcp.append(date_to)

    sql = '''
        SELECT * FROM (
            {}
            UNION ALL
            {}
        )
        ORDER BY DATE(date) ASC, 2 ASC
    '''.format(sql_inv, sql_rcp)

    c.execute(sql, params_inv + params_rcp)
    rows = c.fetchall()
    conn.close()
    return rows


def get_client_balance(client_id, date_from=None, date_to=None):
    conn = db_conn()
    c = conn.cursor()

    date_from = _normalize_date_for_query(date_from)
    date_to = _normalize_date_for_query(date_to)

    sql_inv = "SELECT COALESCE(SUM(amount), 0) FROM invoices WHERE client_id = ?"
    params_inv = [client_id]
    if date_from:
        sql_inv += " AND DATE(date) >= DATE(?)"
        params_inv.append(date_from)
    if date_to:
        sql_inv += " AND DATE(date) <= DATE(?)"
        params_inv.append(date_to)

    c.execute(sql_inv, params_inv)
    total_invoices = c.fetchone()[0] or 0

    sql_rcp = "SELECT COALESCE(SUM(amount), 0) FROM receipts WHERE client_id = ?"
    params_rcp = [client_id]
    if date_from:
        sql_rcp += " AND DATE(date) >= DATE(?)"
        params_rcp.append(date_from)
    if date_to:
        sql_rcp += " AND DATE(date) <= DATE(?)"
        params_rcp.append(date_to)

    c.execute(sql_rcp, params_rcp)
    total_receipts = c.fetchone()[0] or 0

    conn.close()
    return {
        'invoices': total_invoices,
        'receipts': total_receipts,
        'balance': total_invoices - total_receipts,
    }

def get_total_summary():
    conn = db_conn()
    c = conn.cursor()

    c.execute("SELECT COALESCE(SUM(amount), 0) FROM invoices")
    total_inv = c.fetchone()[0]

    c.execute("SELECT COALESCE(SUM(amount), 0) FROM receipts")
    total_rec = c.fetchone()[0]

    conn.close()

    return {
        'total_invoices': total_inv,
        'total_receipts': total_rec,
        'net_balance': total_inv - total_rec
    }


# ============ التنقل بين الفواتير ============
def get_previous_invoice(current_invoice_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, invoice_no FROM invoices 
                 WHERE id < ? 
                 ORDER BY id DESC LIMIT 1''', (current_invoice_id,))
    row = c.fetchone()
    conn.close()
    return (row[0], row[1]) if row else (None, None)


def get_next_invoice(current_invoice_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, invoice_no FROM invoices 
                 WHERE id > ? 
                 ORDER BY id ASC LIMIT 1''', (current_invoice_id,))
    row = c.fetchone()
    conn.close()
    return (row[0], row[1]) if row else (None, None)


def get_last_invoice():
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, invoice_no FROM invoices 
                 ORDER BY id DESC LIMIT 1''')
    row = c.fetchone()
    conn.close()
    return (row[0], row[1]) if row else (None, None)


def get_client_name_by_invoice(invoice_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT cl.id, cl.name 
                 FROM invoices i
                 LEFT JOIN clients cl ON i.client_id = cl.id
                 WHERE i.id = ?''', (invoice_id,))
    row = c.fetchone()
    conn.close()
    return row


# ============ دوال المراكز ============
def add_center(name):
    conn = db_conn()
    c = conn.cursor()
    c.execute("INSERT INTO centers (name) VALUES (?)", (name,))
    conn.commit()
    conn.close()


def get_centers():
    conn = db_conn()
    c = conn.cursor()
    c.execute("SELECT id, name FROM centers ORDER BY name")
    data = c.fetchall()
    conn.close()
    return data


def get_center_by_id(center_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute("SELECT id, name FROM centers WHERE id=?", (center_id,))
    data = c.fetchone()
    conn.close()
    return data


def delete_center(center_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute("DELETE FROM centers WHERE id=?", (center_id,))
    conn.commit()
    conn.close()


def update_center(center_id, name):
    conn = db_conn()
    c = conn.cursor()
    c.execute("UPDATE centers SET name=? WHERE id=?", (name, center_id))
    conn.commit()
    conn.close()


# ============ دوال سائقي/قواطر الفاتورة ============
def add_invoice_driver(invoice_id, driver_name="",
                       plate_number="", goods_type=""):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''INSERT INTO invoice_drivers 
                 (invoice_id, driver_name, plate_number, goods_type) 
                 VALUES (?,?,?,?)''',
              (invoice_id, driver_name, plate_number, goods_type))
    conn.commit()
    conn.close()


def get_invoice_drivers(invoice_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, driver_name, plate_number, goods_type
                 FROM invoice_drivers
                 WHERE invoice_id = ?
                 ORDER BY id''', (invoice_id,))
    data = c.fetchall()
    conn.close()
    return data


def delete_invoice_drivers(invoice_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute("DELETE FROM invoice_drivers WHERE invoice_id = ?", (invoice_id,))
    conn.commit()
    conn.close()


def get_invoice_driver_count(invoice_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM invoice_drivers WHERE invoice_id = ?",
              (invoice_id,))
    count = c.fetchone()[0]
    conn.close()
    return count


# ========================================================
#   دوال الموردين
# ========================================================
def add_supplier(name, phone="", address=""):
    conn = db_conn()
    c = conn.cursor()
    c.execute("INSERT INTO suppliers (name, phone, address) VALUES (?,?,?)",
              (name, phone, address))
    conn.commit()
    conn.close()


def get_suppliers():
    conn = db_conn()
    c = conn.cursor()
    c.execute("SELECT id, name FROM suppliers ORDER BY name")
    data = c.fetchall()
    conn.close()
    return data


def get_supplier_by_id(supplier_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute("SELECT id, name, phone, address FROM suppliers WHERE id=?",
              (supplier_id,))
    data = c.fetchone()
    conn.close()
    return data


def update_supplier(supplier_id, name, phone, address):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''UPDATE suppliers SET name=?, phone=?, address=?
                 WHERE id=?''', (name, phone, address, supplier_id))
    conn.commit()
    conn.close()


def delete_supplier(supplier_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute("DELETE FROM suppliers WHERE id=?", (supplier_id,))
    conn.commit()
    conn.close()


# ========================================================
#   دوال المصاريف
# ========================================================
def add_expense(date, category, description, amount,
                payment_type, supplier_id=None,
                expense_no="", notes="",
                paid_cash=0, paid_credit=0):
    date = _normalize_date_for_query(date)

    conn = db_conn()
    c = conn.cursor()
    c.execute('''INSERT INTO expenses
                 (date, category, description, amount, payment_type,
                  supplier_id, expense_no, notes, paid_cash, paid_credit)
                 VALUES (?,?,?,?,?,?,?,?,?,?)''',
              (date, category, description, amount, payment_type,
               supplier_id, expense_no, notes, paid_cash, paid_credit))
    expense_id = c.lastrowid
    conn.commit()
    conn.close()
    return expense_id


def update_expense(expense_id, date, category, description, amount,
                   payment_type, supplier_id=None,
                   expense_no="", notes="",
                   paid_cash=0, paid_credit=0):
    date = _normalize_date_for_query(date)

    conn = db_conn()
    c = conn.cursor()
    c.execute('''UPDATE expenses SET
                    date=?, category=?, description=?, amount=?,
                    payment_type=?, supplier_id=?, expense_no=?, notes=?,
                    paid_cash=?, paid_credit=?
                 WHERE id=?''',
              (date, category, description, amount, payment_type,
               supplier_id, expense_no, notes,
               paid_cash, paid_credit, expense_id))
    conn.commit()
    conn.close()


def get_expense_by_id(expense_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, date, category, description, amount,
                        payment_type, supplier_id, expense_no, notes,
                        paid_cash, paid_credit
                 FROM expenses WHERE id=?''', (expense_id,))
    row = c.fetchone()
    conn.close()
    return row


def get_last_expense():
    conn = db_conn()
    c = conn.cursor()
    c.execute("SELECT id, expense_no FROM expenses ORDER BY id DESC LIMIT 1")
    row = c.fetchone()
    conn.close()
    return (row[0], row[1]) if row else (None, None)


def get_previous_expense(current_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, expense_no FROM expenses
                 WHERE id < ? ORDER BY id DESC LIMIT 1''', (current_id,))
    row = c.fetchone()
    conn.close()
    return (row[0], row[1]) if row else (None, None)


def get_next_expense(current_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, expense_no FROM expenses
                 WHERE id > ? ORDER BY id ASC LIMIT 1''', (current_id,))
    row = c.fetchone()
    conn.close()
    return (row[0], row[1]) if row else (None, None)


# ========================================================
#   دوال المدينين لي (القروض والسلف)
# ========================================================
def add_debtor(name, phone="", address="", notes=""):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''INSERT INTO debtors (name, phone, address, notes)
                 VALUES (?,?,?,?)''',
              (name, phone, address, notes))
    debtor_id = c.lastrowid
    conn.commit()
    conn.close()
    return debtor_id


def get_debtors():
    """جلب جميع المدينين مع رصيد كل واحد"""
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT d.id, d.name,
                        COALESCE(SUM(
                            CASE WHEN t.txn_type = 'debit' THEN t.amount
                                 WHEN t.txn_type = 'credit' THEN -t.amount
                                 ELSE 0 END
                        ), 0) AS balance
                 FROM debtors d
                 LEFT JOIN debtor_transactions t ON t.debtor_id = d.id
                 GROUP BY d.id, d.name
                 ORDER BY d.name''')
    data = c.fetchall()
    conn.close()
    return data


def get_debtor_by_id(debtor_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, name, phone, address, notes
                 FROM debtors WHERE id=?''', (debtor_id,))
    row = c.fetchone()
    conn.close()
    return row


def update_debtor(debtor_id, name, phone, address, notes):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''UPDATE debtors
                 SET name=?, phone=?, address=?, notes=?
                 WHERE id=?''',
              (name, phone, address, notes, debtor_id))
    conn.commit()
    conn.close()


def delete_debtor(debtor_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute("DELETE FROM debtor_transactions WHERE debtor_id=?",
              (debtor_id,))
    c.execute("DELETE FROM debtors WHERE id=?", (debtor_id,))
    conn.commit()
    conn.close()


# ---------- معاملات المدينين ----------
def get_next_debit_number():
    """رقم القرض التالي داخل السنة الحالية"""
    fy = get_current_fiscal_year()
    if fy:
        start, end = fy[2], fy[3]
    else:
        _y = datetime.date.today().year
        start, end = "{}-01-01".format(_y), "{}-12-31".format(_y)

    conn = db_conn()
    c = conn.cursor()
    c.execute(
        "SELECT COUNT(*) FROM debtor_transactions "
        "WHERE txn_type='debit' AND DATE(date) >= DATE(?) AND DATE(date) <= DATE(?)",
        (start, end))
    count = c.fetchone()[0]
    conn.close()
    return "DEB-{:04d}".format(count + 1)


def get_next_credit_number():
    """رقم سداد المدين التالي داخل السنة الحالية"""
    fy = get_current_fiscal_year()
    if fy:
        start, end = fy[2], fy[3]
    else:
        _y = datetime.date.today().year
        start, end = "{}-01-01".format(_y), "{}-12-31".format(_y)

    conn = db_conn()
    c = conn.cursor()
    c.execute(
        "SELECT COUNT(*) FROM debtor_transactions "
        "WHERE txn_type='credit' AND DATE(date) >= DATE(?) AND DATE(date) <= DATE(?)",
        (start, end))
    count = c.fetchone()[0]
    conn.close()
    return "PAY-{:04d}".format(count + 1)


def add_debtor_transaction(debtor_id, date, amount, txn_type,
                            description="", txn_no=""):
    date = _normalize_date_for_query(date)

    conn = db_conn()
    c = conn.cursor()
    c.execute('''INSERT INTO debtor_transactions
                 (debtor_id, date, amount, txn_type, description, txn_no)
                 VALUES (?,?,?,?,?,?)''',
              (debtor_id, date, amount, txn_type, description, txn_no))
    txn_id = c.lastrowid
    conn.commit()
    conn.close()
    return txn_id


def update_debtor_transaction(txn_id, debtor_id, date, amount,
                               txn_type, description="", txn_no=""):
    date = _normalize_date_for_query(date)

    conn = db_conn()
    c = conn.cursor()
    c.execute('''UPDATE debtor_transactions
                 SET debtor_id=?, date=?, amount=?, txn_type=?,
                     description=?, txn_no=?
                 WHERE id=?''',
              (debtor_id, date, amount, txn_type, description,
               txn_no, txn_id))
    conn.commit()
    conn.close()


def get_debtor_transaction_by_id(txn_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, debtor_id, date, amount, txn_type,
                        description, txn_no
                 FROM debtor_transactions WHERE id=?''', (txn_id,))
    row = c.fetchone()
    conn.close()
    return row


def get_debtor_transactions(debtor_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, date, amount, txn_type, description, txn_no
                 FROM debtor_transactions
                 WHERE debtor_id=?
                 ORDER BY date ASC, id ASC''', (debtor_id,))
    data = c.fetchall()
    conn.close()
    return data


def get_last_debtor_transaction():
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, txn_no FROM debtor_transactions
                 WHERE txn_type='debit'
                 ORDER BY id DESC LIMIT 1''')
    row = c.fetchone()
    conn.close()
    return (row[0], row[1]) if row else (None, None)

def get_previous_debtor_transaction(current_id):
        conn = db_conn()
        c = conn.cursor()
        c.execute('''SELECT id, txn_no FROM debtor_transactions
                     WHERE id < ? AND txn_type='debit'
                     ORDER BY id DESC LIMIT 1''', (current_id,))
        row = c.fetchone()
        conn.close()
        return (row[0], row[1]) if row else (None, None)

def get_next_debtor_transaction(current_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, txn_no FROM debtor_transactions
                 WHERE id > ? AND txn_type='debit'
                 ORDER BY id ASC LIMIT 1''', (current_id,))
    row = c.fetchone()
    conn.close()
    return (row[0], row[1]) if row else (None, None)

def get_debtor_balance(debtor_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT
                    COALESCE(SUM(CASE WHEN txn_type='debit' THEN amount ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN txn_type='credit' THEN amount ELSE 0 END), 0)
                 FROM debtor_transactions WHERE debtor_id=?''', (debtor_id,))
    row = c.fetchone()
    conn.close()
    total_debit = row[0] or 0
    total_credit = row[1] or 0
    return {
        'debit': total_debit,
        'credit': total_credit,
        'balance': total_debit - total_credit,
    }


def get_debtor_name(txn_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT d.id, d.name
                 FROM debtor_transactions t
                 LEFT JOIN debtors d ON t.debtor_id = d.id
                 WHERE t.id=?''', (txn_id,))
    row = c.fetchone()
    conn.close()
    return row


# ========================================================
#   دوال سندات الدفع للموردين
# ========================================================
def get_next_supplier_payment_number():
    """رقم سند الدفع التالي داخل السنة الحالية"""
    fy = get_current_fiscal_year()
    if fy:
        start, end = fy[2], fy[3]
    else:
        _y = datetime.date.today().year
        start, end = "{}-01-01".format(_y), "{}-12-31".format(_y)

    conn = db_conn()
    c = conn.cursor()
    c.execute(
        "SELECT COUNT(*) FROM supplier_payments WHERE DATE(date) >= DATE(?) AND DATE(date) <= DATE(?)",
        (start, end))
    count = c.fetchone()[0]
    conn.close()
    return "SPY-{:04d}".format(count + 1)


def add_supplier_payment(supplier_id, date, amount,
                          payment_no="", notes=""):
    date = _normalize_date_for_query(date)

    conn = db_conn()
    c = conn.cursor()
    c.execute('''INSERT INTO supplier_payments
                 (supplier_id, date, amount, payment_no, notes)
                 VALUES (?,?,?,?,?)''',
              (supplier_id, date, amount, payment_no, notes))
    payment_id = c.lastrowid
    conn.commit()
    conn.close()
    return payment_id


def update_supplier_payment(payment_id, supplier_id, date,
                             amount, payment_no="", notes=""):
    date = _normalize_date_for_query(date)

    conn = db_conn()
    c = conn.cursor()
    c.execute('''UPDATE supplier_payments
                 SET supplier_id=?, date=?, amount=?,
                     payment_no=?, notes=?
                 WHERE id=?''',
              (supplier_id, date, amount, payment_no, notes, payment_id))
    conn.commit()
    conn.close()


def get_supplier_payment_by_id(payment_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, supplier_id, date, amount, payment_no, notes
                 FROM supplier_payments WHERE id=?''', (payment_id,))
    row = c.fetchone()
    conn.close()
    return row


def get_last_supplier_payment():
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, payment_no FROM supplier_payments
                 ORDER BY id DESC LIMIT 1''')
    row = c.fetchone()
    conn.close()
    return (row[0], row[1]) if row else (None, None)


def get_previous_supplier_payment(current_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, payment_no FROM supplier_payments
                 WHERE id < ? ORDER BY id DESC LIMIT 1''', (current_id,))
    row = c.fetchone()
    conn.close()
    return (row[0], row[1]) if row else (None, None)


def get_next_supplier_payment(current_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, payment_no FROM supplier_payments
                 WHERE id > ? ORDER BY id ASC LIMIT 1''', (current_id,))
    row = c.fetchone()
    conn.close()
    return (row[0], row[1]) if row else (None, None)


def get_supplier_name_by_payment(payment_id):
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT s.id, s.name
                 FROM supplier_payments p
                 LEFT JOIN suppliers s ON p.supplier_id = s.id
                 WHERE p.id=?''', (payment_id,))
    row = c.fetchone()
    conn.close()
    return row


def get_supplier_balance(supplier_id):
    """
    رصيد المورد = مجموع الآجل (paid_credit) - سندات الدفع
    """
    conn = db_conn()
    c = conn.cursor()

    # إجمالي المصاريف الآجلة (الجزء غير المدفوع)
    c.execute('''SELECT COALESCE(SUM(paid_credit), 0)
                 FROM expenses
                 WHERE supplier_id=?
                   AND payment_type IN ('credit', 'mixed')''',
              (supplier_id,))
    total_credit_expenses = c.fetchone()[0] or 0

    # إجمالي سندات الدفع
    c.execute('''SELECT COALESCE(SUM(amount), 0)
                 FROM supplier_payments
                 WHERE supplier_id=?''', (supplier_id,))
    total_payments = c.fetchone()[0] or 0

    conn.close()

    return {
        'expenses': total_credit_expenses,
        'payments': total_payments,
        'balance': total_credit_expenses - total_payments,
    }


# ========================================================
#   دالة موحّدة لسندات القبض (عميل + مدين)
# ========================================================
def get_all_receipts_unified():
    """
    يرجّع كل السندات (عميل + مدين) في قائمة موحّدة مرتّبة زمنياً.
    """
    conn = db_conn()
    c = conn.cursor()
    rows = []

    # سندات العملاء
    c.execute('''SELECT r.id, r.client_id, r.date, r.amount,
                        r.notes, r.receipt_no, cl.name
                 FROM receipts r
                 LEFT JOIN clients cl ON cl.id = r.client_id
                 ORDER BY r.id ASC''')
    for row in c.fetchall():
        rows.append({
            'type': 'client',
            'id': row[0],
            'party_id': row[1],
            'date': row[2] or '',
            'amount': row[3] or 0,
            'notes': row[4] or '',
            'receipt_no': row[5] or '',
            'party_name': row[6] or '',
        })

    # سندات سداد المدينين
    c.execute('''SELECT t.id, t.debtor_id, t.date, t.amount,
                        t.description, t.txn_no, d.name
                 FROM debtor_transactions t
                 LEFT JOIN debtors d ON d.id = t.debtor_id
                 WHERE t.txn_type = 'credit'
                 ORDER BY t.id ASC''')
    for row in c.fetchall():
        rows.append({
            'type': 'debtor',
            'id': row[0],
            'party_id': row[1],
            'date': row[2] or '',
            'amount': row[3] or 0,
            'notes': row[4] or '',
            'receipt_no': row[5] or '',
            'party_name': row[6] or '',
        })

    conn.close()
    rows.sort(key=lambda x: (x['date'] or '', x['receipt_no'] or ''))
    return rows
def get_all_balances_summary():
    """
    يرجع كل الأرصدة غير الصفرية مصنفة:
    - clients_debit: عملاء (رصيد موجب = مدين لك | سالب = دائن)
    - debtors_debit: مدينون لي (رصيد موجب = مدين لك | سالب = دائن)
    - suppliers_credit: موردون (رصيد موجب = أنت مدين لهم | سالب = لهم عندك)
    """
    conn = db_conn()
    c = conn.cursor()

    result = {
        'clients_debit': [],
        'debtors_debit': [],
        'suppliers_credit': [],
        'total_clients': 0,
        'total_debtors': 0,
        'total_suppliers': 0,
    }

    # ─── العملاء ───
    c.execute('''SELECT cl.id, cl.name,
                        COALESCE((SELECT SUM(amount) FROM invoices WHERE client_id=cl.id), 0) -
                        COALESCE((SELECT SUM(amount) FROM receipts WHERE client_id=cl.id), 0)
                        AS balance
                 FROM clients cl
                 ORDER BY cl.name''')
    for row in c.fetchall():
        cid, cname, bal = row
        if bal and abs(bal) > 0.001:
            result['clients_debit'].append((cname, round(bal, 2)))
            result['total_clients'] += bal

    # ─── المدينون ───
    c.execute('''SELECT d.id, d.name,
                        COALESCE(SUM(
                            CASE WHEN t.txn_type='debit' THEN t.amount
                                 WHEN t.txn_type='credit' THEN -t.amount
                                 ELSE 0 END
                        ), 0) AS balance
                 FROM debtors d
                 LEFT JOIN debtor_transactions t ON t.debtor_id = d.id
                 GROUP BY d.id, d.name
                 ORDER BY d.name''')
    for row in c.fetchall():
        did, dname, bal = row
        if bal and abs(bal) > 0.001:
            result['debtors_debit'].append((dname, round(bal, 2)))
            result['total_debtors'] += bal

    # ─── الموردون ───
    c.execute('''SELECT s.id, s.name FROM suppliers s ORDER BY s.name''')
    for sid, sname in c.fetchall():
        c.execute('''SELECT COALESCE(SUM(paid_credit), 0)
                     FROM expenses
                     WHERE supplier_id=? AND payment_type IN ('credit','mixed')''',
                  (sid,))
        total_credit = c.fetchone()[0] or 0
        c.execute('''SELECT COALESCE(SUM(amount), 0)
                     FROM supplier_payments WHERE supplier_id=?''', (sid,))
        total_paid = c.fetchone()[0] or 0
        bal = total_credit - total_paid
        if bal and abs(bal) > 0.001:
            result['suppliers_credit'].append((sname, round(bal, 2)))
            result['total_suppliers'] += bal

    conn.close()

    result['total_clients'] = round(result['total_clients'], 2)
    result['total_debtors'] = round(result['total_debtors'], 2)
    result['total_suppliers'] = round(result['total_suppliers'], 2)

    # إجمالي "لي" = رصيد العملاء الموجب + رصيد المدينين الموجب + رصيد الموردين السالب
    total_li = 0
    total_ali = 0

    for _, bal in result['clients_debit']:
        if bal > 0:
            total_li += bal
        else:
            total_ali += abs(bal)

    for _, bal in result['debtors_debit']:
        if bal > 0:
            total_li += bal
        else:
            total_ali += abs(bal)

    for _, bal in result['suppliers_credit']:
        if bal > 0:
            total_ali += bal
        else:
            total_li += abs(bal)

    result['total_li'] = round(total_li, 2)
    result['total_ali'] = round(total_ali, 2)
    result['net'] = round(total_li - total_ali, 2)

    return result
    # ========================================================
#   كشف حساب مدين لي
# ========================================================
def get_debtor_statement(debtor_id, date_from=None, date_to=None):
    """كشف حساب المدين: تاريخ، رقم مستند، نوع، بيان، مدين، دائن"""
    conn = db_conn()
    c = conn.cursor()

    sql = '''
        SELECT date, txn_no,
               COALESCE(description, ''),
               CASE WHEN txn_type='debit' THEN amount ELSE 0 END,
               CASE WHEN txn_type='credit' THEN amount ELSE 0 END,
               txn_type
        FROM debtor_transactions
        WHERE debtor_id = ?
    '''
    params = [debtor_id]

    date_from = _normalize_date_for_query(date_from)
    date_to = _normalize_date_for_query(date_to)
    if date_from:
        sql += " AND DATE(date) >= DATE(?)"
        params.append(date_from)
    if date_to:
        sql += " AND DATE(date) <= DATE(?)"
        params.append(date_to)
    sql += " ORDER BY DATE(date) ASC, id ASC"

    c.execute(sql, params)
    data = c.fetchall()
    conn.close()

    rows = []
    for row in data:
        date, txn_no, desc, debit, credit, ttype = row
        type_label = "قرض" if ttype == "debit" else "سداد"
        rows.append((date or '', txn_no or '', type_label,
                     desc or '', debit or 0, credit or 0))
    return rows


def get_debtor_balance_period(debtor_id, date_from=None, date_to=None):
    conn = db_conn()
    c = conn.cursor()

    date_from = _normalize_date_for_query(date_from)
    date_to = _normalize_date_for_query(date_to)

    sql = '''SELECT
                COALESCE(SUM(CASE WHEN txn_type='debit' THEN amount ELSE 0 END), 0),
                COALESCE(SUM(CASE WHEN txn_type='credit' THEN amount ELSE 0 END), 0)
             FROM debtor_transactions WHERE debtor_id=?'''
    params = [debtor_id]

    if date_from:
        sql += " AND DATE(date) >= DATE(?)"
        params.append(date_from)
    if date_to:
        sql += " AND DATE(date) <= DATE(?)"
        params.append(date_to)

    c.execute(sql, params)
    row = c.fetchone()
    conn.close()

    debit = row[0] or 0
    credit = row[1] or 0
    return {'debit': debit, 'credit': credit, 'balance': debit - credit}


# ========================================================
#   كشف حساب مورد
# ========================================================
def get_supplier_statement_period(supplier_id, date_from=None, date_to=None):
    conn = db_conn()
    c = conn.cursor()

    date_from = _normalize_date_for_query(date_from)
    date_to = _normalize_date_for_query(date_to)

    rows = []

    sql_exp = '''
        SELECT date, expense_no,
               COALESCE(category, ''),
               COALESCE(description, ''),
               paid_credit
        FROM expenses
        WHERE supplier_id=? AND payment_type IN ('credit', 'mixed')
    '''
    params_exp = [supplier_id]
    if date_from:
        sql_exp += " AND DATE(date) >= DATE(?)"
        params_exp.append(date_from)
    if date_to:
        sql_exp += " AND DATE(date) <= DATE(?)"
        params_exp.append(date_to)
    sql_exp += " ORDER BY DATE(date) ASC, id ASC"
    c.execute(sql_exp, params_exp)
    for r in c.fetchall():
        date, exp_no, category, desc, amount = r
        rows.append((date or '', exp_no or '', "مصروف آجل",
                     category or desc or '', amount or 0, 0))

    sql_pay = '''
        SELECT date, payment_no,
               COALESCE(notes, ''),
               amount
        FROM supplier_payments
        WHERE supplier_id=?
    '''
    params_pay = [supplier_id]
    if date_from:
        sql_pay += " AND DATE(date) >= DATE(?)"
        params_pay.append(date_from)
    if date_to:
        sql_pay += " AND DATE(date) <= DATE(?)"
        params_pay.append(date_to)
    sql_pay += " ORDER BY DATE(date) ASC, id ASC"
    c.execute(sql_pay, params_pay)
    for r in c.fetchall():
        date, pay_no, notes, amount = r
        rows.append((date or '', pay_no or '', "سند دفع",
                     notes or '', 0, amount or 0))

    conn.close()
    rows.sort(key=lambda x: (x[0] or '', x[1] or ''))
    return rows


def get_supplier_balance_period(supplier_id, date_from=None, date_to=None):
    conn = db_conn()
    c = conn.cursor()

    date_from = _normalize_date_for_query(date_from)
    date_to = _normalize_date_for_query(date_to)

    sql_exp = "SELECT COALESCE(SUM(paid_credit), 0) FROM expenses WHERE supplier_id=? AND payment_type IN ('credit','mixed')"
    params = [supplier_id]
    if date_from:
        sql_exp += " AND DATE(date) >= DATE(?)"
        params.append(date_from)
    if date_to:
        sql_exp += " AND DATE(date) <= DATE(?)"
        params.append(date_to)
    c.execute(sql_exp, params)
    total_expenses = c.fetchone()[0] or 0

    sql_pay = "SELECT COALESCE(SUM(amount), 0) FROM supplier_payments WHERE supplier_id=?"
    params = [supplier_id]
    if date_from:
        sql_pay += " AND DATE(date) >= DATE(?)"
        params.append(date_from)
    if date_to:
        sql_pay += " AND DATE(date) <= DATE(?)"
        params.append(date_to)
    c.execute(sql_pay, params)
    total_payments = c.fetchone()[0] or 0

    conn.close()
    return {
        'expenses': total_expenses,
        'payments': total_payments,
        'balance': total_expenses - total_payments,
    }
# ╔════════════════════════════════════════════════════════╗
# ║                                                        ║
# ║   🗓️ نظام إدارة السنوات المالية والأرصدة الافتتاحية    ║
# ║                                                        ║
# ║   - يُضاف في نهاية database.py                        ║
# ║   - لا يحذف ولا يعدّل أي بيانات موجودة                ║
# ║   - كل الجداول تُنشأ بـ IF NOT EXISTS                 ║
# ║                                                        ║
# ╚════════════════════════════════════════════════════════╝

# ═══════════════════════════════════════════════════════
#   1. إنشاء الجداول
# ═══════════════════════════════════════════════════════

def init_year_management():
    """
    إنشاء جداول إدارة السنوات + إنشاء السنة الحالية تلقائياً إن لم توجد.
    آمنة للاستدعاء المتكرر — تستخدم IF NOT EXISTS.
    """
    conn = db_conn()
    c = conn.cursor()

    # جدول السنوات المالية
    c.execute('''CREATE TABLE IF NOT EXISTS fiscal_years (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        year INTEGER NOT NULL UNIQUE,
        start_date TEXT NOT NULL,
        end_date TEXT NOT NULL,
        is_closed INTEGER DEFAULT 0,
        closed_at TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')

    # جدول الأرصدة الافتتاحية
    c.execute('''CREATE TABLE IF NOT EXISTS opening_balances (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        year INTEGER NOT NULL,
        party_type TEXT NOT NULL,
        party_id INTEGER NOT NULL,
        party_name TEXT,
        balance REAL DEFAULT 0,
        notes TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(year, party_type, party_id))''')

    conn.commit()

    # إنشاء السنة الحالية تلقائياً إن لم توجد أي سنة
    c.execute("SELECT COUNT(*) FROM fiscal_years")
    if c.fetchone()[0] == 0:
        today = datetime.date.today()
        current_year = today.year
        start = "{}-01-01".format(current_year)
        end = "{}-12-31".format(current_year)
        c.execute('''INSERT INTO fiscal_years
                     (year, start_date, end_date, is_closed)
                     VALUES (?, ?, ?, 0)''',
                  (current_year, start, end))
        conn.commit()

    conn.close()


# ═══════════════════════════════════════════════════════
#   2. قراءة السنوات
# ═══════════════════════════════════════════════════════

def get_current_fiscal_year():
    """السنة المالية المفتوحة حالياً — ترجع صف أو None"""
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, year, start_date, end_date, is_closed, closed_at
                 FROM fiscal_years
                 WHERE is_closed = 0
                 ORDER BY year DESC LIMIT 1''')
    row = c.fetchone()
    conn.close()
    return row


def get_year_list():
    """كل السنوات المسجلة (المفتوحة والمغلقة)"""
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT id, year, start_date, end_date, is_closed, closed_at
                 FROM fiscal_years ORDER BY year DESC''')
    data = c.fetchall()
    conn.close()
    return data


def get_year_range(year):
    """(start_date, end_date) لسنة معينة"""
    return ("{}-01-01".format(year), "{}-12-31".format(year))


def get_available_years():
    conn = db_conn()
    c = conn.cursor()
    years = set()

    for table in ('invoices', 'receipts', 'expenses',
                  'supplier_payments', 'debtor_transactions'):
        try:
            c.execute("SELECT DISTINCT substr(DATE(date),1,4) FROM {}".format(table))
            for r in c.fetchall():
                if r[0] and r[0].isdigit():
                    years.add(int(r[0]))
        except Exception:
            pass

    c.execute("SELECT year FROM fiscal_years")
    for r in c.fetchall():
        years.add(r[0])

    conn.close()
    return sorted(years, reverse=True)


def is_year_closed(date_str):
    """
    هل التاريخ يقع في سنة مغلقة؟
    تُستدعى قبل الحفظ لمنع التعديل على سنة مغلقة.
    """
    if not date_str:
        return False
    try:
        year = int(str(date_str)[:4])
    except Exception:
        return False
    conn = db_conn()
    c = conn.cursor()
    c.execute("SELECT is_closed FROM fiscal_years WHERE year=?", (year,))
    row = c.fetchone()
    conn.close()
    return bool(row and row[0] == 1)


# ═══════════════════════════════════════════════════════
#   3. الترحيل السنوي
# ═══════════════════════════════════════════════════════

def start_new_year(new_year, start_date=None):
    """
    ترحيل أرصدة السنة الحالية كأرصدة افتتاحية للسنة الجديدة،
    وإغلاق السنة الحالية وفتح الجديدة.

    Args:
        new_year: السنة الجديدة (مثلاً 2027)
        start_date: تاريخ البداية (افتراضي: 1 يناير من new_year)

    Raises:
        ValueError: إذا كانت السنة موجودة مسبقاً
    """
    conn = db_conn()
    c = conn.cursor()

    c.execute("SELECT id FROM fiscal_years WHERE year = ?", (new_year,))
    if c.fetchone():
        conn.close()
        raise ValueError("السنة {} موجودة بالفعل".format(new_year))

    # ─── 1. أرصدة العملاء ───
    c.execute('''SELECT cl.id, cl.name,
                        COALESCE((SELECT SUM(amount) FROM invoices
                                  WHERE client_id=cl.id), 0) -
                        COALESCE((SELECT SUM(amount) FROM receipts
                                  WHERE client_id=cl.id), 0)
                 FROM clients cl''')
    for cid, cname, bal in c.fetchall():
        if abs(bal) > 0.001:
            c.execute('''INSERT INTO opening_balances
                         (year, party_type, party_id, party_name, balance)
                         VALUES (?, 'client', ?, ?, ?)''',
                      (new_year, cid, cname, round(bal, 2)))

    # ─── 2. أرصدة المدينين ───
    c.execute('''SELECT d.id, d.name,
                        COALESCE(SUM(
                            CASE WHEN t.txn_type='debit' THEN t.amount
                                 WHEN t.txn_type='credit' THEN -t.amount
                                 ELSE 0 END
                        ), 0)
                 FROM debtors d
                 LEFT JOIN debtor_transactions t ON t.debtor_id = d.id
                 GROUP BY d.id, d.name''')
    for did, dname, bal in c.fetchall():
        if abs(bal) > 0.001:
            c.execute('''INSERT INTO opening_balances
                         (year, party_type, party_id, party_name, balance)
                         VALUES (?, 'debtor', ?, ?, ?)''',
                      (new_year, did, dname, round(bal, 2)))

    # ─── 3. أرصدة الموردين ───
    c.execute("SELECT id, name FROM suppliers")
    for sid, sname in c.fetchall():
        c.execute('''SELECT COALESCE(SUM(paid_credit), 0) FROM expenses
                     WHERE supplier_id=? AND payment_type IN ('credit','mixed')''',
                  (sid,))
        total_credit = c.fetchone()[0] or 0
        c.execute('''SELECT COALESCE(SUM(amount),0) FROM supplier_payments
                     WHERE supplier_id=?''', (sid,))
        total_paid = c.fetchone()[0] or 0
        bal = total_credit - total_paid
        if abs(bal) > 0.001:
            c.execute('''INSERT INTO opening_balances
                         (year, party_type, party_id, party_name, balance)
                         VALUES (?, 'supplier', ?, ?, ?)''',
                      (new_year, sid, sname, round(bal, 2)))

    # ─── 4. إغلاق السنة الحالية ───
    c.execute('''UPDATE fiscal_years SET is_closed = 1, closed_at = ?
                 WHERE is_closed = 0''',
              (datetime.datetime.now().isoformat(),))

    # ─── 5. فتح السنة الجديدة ───
    if not start_date:
        start_date = "{}-01-01".format(new_year)
    end_date = "{}-12-31".format(new_year)

    c.execute('''INSERT INTO fiscal_years
                 (year, start_date, end_date, is_closed)
                 VALUES (?, ?, ?, 0)''',
              (new_year, start_date, end_date))

    conn.commit()
    conn.close()


def get_opening_balances(year):
    """الأرصدة الافتتاحية لسنة معينة"""
    conn = db_conn()
    c = conn.cursor()
    c.execute('''SELECT party_type, party_id, party_name, balance, notes
                 FROM opening_balances
                 WHERE year = ?
                 ORDER BY party_type, party_name''', (year,))
    data = c.fetchall()
    conn.close()
    return data


# ═══════════════════════════════════════════════════════
#   4. الأرصدة مع الافتتاحي (لكل طرف)
# ═══════════════════════════════════════════════════════

def get_client_balance_with_opening(client_id, year=None):
    """رصيد العميل = الافتتاحي + حركة السنة"""
    if year is None:
        fy = get_current_fiscal_year()
        year = fy[1] if fy else datetime.date.today().year

    start, end = get_year_range(year)
    conn = db_conn()
    c = conn.cursor()

    c.execute('''SELECT balance FROM opening_balances
                 WHERE year=? AND party_type='client' AND party_id=?''',
              (year, client_id))
    row = c.fetchone()
    opening = row[0] if row else 0

    c.execute('''SELECT COALESCE(SUM(amount),0) FROM invoices
                 WHERE client_id=? AND DATE(date)>=DATE(?) AND DATE(date)<=DATE(?)''',
              (client_id, start, end))
    total_inv = c.fetchone()[0] or 0

    c.execute('''SELECT COALESCE(SUM(amount),0) FROM receipts
                 WHERE client_id=? AND DATE(date)>=DATE(?) AND DATE(date)<=DATE(?)''',
              (client_id, start, end))
    total_rec = c.fetchone()[0] or 0

    conn.close()

    return {
        'year': year,
        'opening': opening,
        'invoices': total_inv,
        'receipts': total_rec,
        'balance': opening + total_inv - total_rec,
    }


def get_debtor_balance_with_opening(debtor_id, year=None):
    """رصيد المدين = الافتتاحي + (قروض - سداد)"""
    if year is None:
        fy = get_current_fiscal_year()
        year = fy[1] if fy else datetime.date.today().year

    start, end = get_year_range(year)
    conn = db_conn()
    c = conn.cursor()

    c.execute('''SELECT balance FROM opening_balances
                 WHERE year=? AND party_type='debtor' AND party_id=?''',
              (year, debtor_id))
    row = c.fetchone()
    opening = row[0] if row else 0

    c.execute('''SELECT
                    COALESCE(SUM(CASE WHEN txn_type='debit' THEN amount ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN txn_type='credit' THEN amount ELSE 0 END), 0)
                 FROM debtor_transactions
                 WHERE debtor_id=? AND DATE(date)>=DATE(?) AND DATE(date)<=DATE(?)''',
              (debtor_id, start, end))
    row = c.fetchone()
    total_debit = row[0] or 0
    total_credit = row[1] or 0

    conn.close()

    return {
        'year': year,
        'opening': opening,
        'debit': total_debit,
        'credit': total_credit,
        'balance': opening + total_debit - total_credit,
    }


def get_supplier_balance_with_opening(supplier_id, year=None):
    """رصيد المورد = الافتتاحي + (الآجل - سندات الدفع)"""
    if year is None:
        fy = get_current_fiscal_year()
        year = fy[1] if fy else datetime.date.today().year

    start, end = get_year_range(year)
    conn = db_conn()
    c = conn.cursor()

    c.execute('''SELECT balance FROM opening_balances
                 WHERE year=? AND party_type='supplier' AND party_id=?''',
              (year, supplier_id))
    row = c.fetchone()
    opening = row[0] if row else 0

    c.execute('''SELECT COALESCE(SUM(paid_credit), 0) FROM expenses
                 WHERE supplier_id=? AND payment_type IN ('credit','mixed')
                   AND DATE(date)>=DATE(?) AND DATE(date)<=DATE(?)''',
              (supplier_id, start, end))
    total_credit = c.fetchone()[0] or 0

    c.execute('''SELECT COALESCE(SUM(amount), 0) FROM supplier_payments
                 WHERE supplier_id=? AND DATE(date)>=DATE(?) AND DATE(date)<=DATE(?)''',
              (supplier_id, start, end))
    total_paid = c.fetchone()[0] or 0

    conn.close()

    return {
        'year': year,
        'opening': opening,
        'credit': total_credit,
        'payments': total_paid,
        'balance': opening + total_credit - total_paid,
    }


# ═══════════════════════════════════════════════════════
#   5. الكشوفات مع الافتتاحي
# ═══════════════════════════════════════════════════════

def get_client_statement_with_opening(client_id, date_from=None, date_to=None):
    """كشف حساب العميل مع الرصيد الافتتاحي"""
    opening = 0
    opening_year = None

    if date_from:
        try:
            from_year = int(date_from[:4])
            conn = db_conn()
            c = conn.cursor()
            c.execute('''SELECT balance FROM opening_balances
                         WHERE year=? AND party_type='client' AND party_id=?''',
                      (from_year, client_id))
            row = c.fetchone()
            conn.close()
            if row and abs(row[0]) > 0.001:
                opening = row[0]
                opening_year = from_year
        except Exception:
            pass

    rows = get_client_statement(client_id, date_from=date_from, date_to=date_to)
    return opening, opening_year, rows


def get_debtor_statement_with_opening(debtor_id, date_from=None, date_to=None):
    """كشف حساب المدين مع الرصيد الافتتاحي"""
    opening = 0
    opening_year = None

    if date_from:
        try:
            from_year = int(date_from[:4])
            conn = db_conn()
            c = conn.cursor()
            c.execute('''SELECT balance FROM opening_balances
                         WHERE year=? AND party_type='debtor' AND party_id=?''',
                      (from_year, debtor_id))
            row = c.fetchone()
            conn.close()
            if row and abs(row[0]) > 0.001:
                opening = row[0]
                opening_year = from_year
        except Exception:
            pass

    rows = get_debtor_statement(debtor_id, date_from=date_from, date_to=date_to)
    return opening, opening_year, rows


def get_supplier_statement_with_opening(supplier_id, date_from=None, date_to=None):
    """كشف حساب المورد مع الرصيد الافتتاحي"""
    opening = 0
    opening_year = None

    if date_from:
        try:
            from_year = int(date_from[:4])
            conn = db_conn()
            c = conn.cursor()
            c.execute('''SELECT balance FROM opening_balances
                         WHERE year=? AND party_type='supplier' AND party_id=?''',
                      (from_year, supplier_id))
            row = c.fetchone()
            conn.close()
            if row and abs(row[0]) > 0.001:
                opening = row[0]
                opening_year = from_year
        except Exception:
            pass

    rows = get_supplier_statement_period(supplier_id,
                                          date_from=date_from,
                                          date_to=date_to)
    return opening, opening_year, rows


# ═══════════════════════════════════════════════════════
#   6. ملخص الأرصدة حسب السنة
# ═══════════════════════════════════════════════════════

def get_balances_summary_by_year(year):
    """أرصدة كل الأطراف حتى نهاية سنة معينة"""
    end = "{}-12-31".format(year)
    conn = db_conn()
    c = conn.cursor()

    result = {
        'clients_debit': [],
        'debtors_debit': [],
        'suppliers_credit': [],
        'total_clients': 0,
        'total_debtors': 0,
        'total_suppliers': 0,
        'year': year,
    }

    # ─── العملاء ───
    c.execute('''SELECT cl.id, cl.name,
                        COALESCE((SELECT SUM(amount) FROM invoices
                                  WHERE client_id=cl.id AND DATE(date)<=DATE(?)), 0) -
                        COALESCE((SELECT SUM(amount) FROM receipts
                                  WHERE client_id=cl.id AND DATE(date)<=DATE(?)), 0)
                 FROM clients cl
                 ORDER BY cl.name''', (end, end))
    for cid, cname, bal in c.fetchall():
        if bal and abs(bal) > 0.001:
            result['clients_debit'].append((cname, round(bal, 2)))
            result['total_clients'] += bal

    # ─── المدينون ───
    c.execute('''SELECT d.id, d.name,
                        COALESCE(SUM(
                            CASE WHEN t.txn_type='debit' THEN t.amount
                                 WHEN t.txn_type='credit' THEN -t.amount
                                 ELSE 0 END
                        ), 0) AS balance
                 FROM debtors d
                 LEFT JOIN debtor_transactions t
                    ON t.debtor_id = d.id AND DATE(t.date) <= DATE(?)
                 GROUP BY d.id, d.name
                 ORDER BY d.name''', (end,))
    for did, dname, bal in c.fetchall():
        if bal and abs(bal) > 0.001:
            result['debtors_debit'].append((dname, round(bal, 2)))
            result['total_debtors'] += bal

    # ─── الموردون ───
    c.execute("SELECT id, name FROM suppliers ORDER BY name")
    for sid, sname in c.fetchall():
        c.execute('''SELECT COALESCE(SUM(paid_credit), 0) FROM expenses
                     WHERE supplier_id=? AND payment_type IN ('credit','mixed')
                       AND DATE(date) <= DATE(?)''', (sid, end))
        total_credit = c.fetchone()[0] or 0
        c.execute('''SELECT COALESCE(SUM(amount),0) FROM supplier_payments
                     WHERE supplier_id=? AND DATE(date) <= DATE(?)''', (sid, end))
        total_paid = c.fetchone()[0] or 0
        bal = total_credit - total_paid
        if bal and abs(bal) > 0.001:
            result['suppliers_credit'].append((sname, round(bal, 2)))
            result['total_suppliers'] += bal

    conn.close()

    result['total_clients'] = round(result['total_clients'], 2)
    result['total_debtors'] = round(result['total_debtors'], 2)
    result['total_suppliers'] = round(result['total_suppliers'], 2)

    total_li = 0
    total_ali = 0

    for _, bal in result['clients_debit']:
        if bal > 0:
            total_li += bal
        else:
            total_ali += abs(bal)

    for _, bal in result['debtors_debit']:
        if bal > 0:
            total_li += bal
        else:
            total_ali += abs(bal)

    for _, bal in result['suppliers_credit']:
        if bal > 0:
            total_ali += bal
        else:
            total_li += abs(bal)

    result['total_li'] = round(total_li, 2)
    result['total_ali'] = round(total_ali, 2)
    result['net'] = round(total_li - total_ali, 2)

    return result


# ═══════════════════════════════════════════════════════
#   7. سكريبت تصحيح قديم (لمرة واحدة فقط)
# ═══════════════════════════════════════════════════════

def fix_legacy_expense_credits():
    """
    تصحيح مصاريف قديمة كانت paid_cash و paid_credit = 0
    بسبب مشكلة سابقة في expenses_module.py.
    
    ⚠️ شغّلها مرة واحدة فقط قبل الترحيل الأول.
    """
    conn = db_conn()
    c = conn.cursor()

    # مصاريف آجلة لم تُحفظ فيها paid_credit
    c.execute('''UPDATE expenses
                 SET paid_credit = amount, paid_cash = 0
                 WHERE payment_type = 'credit'
                   AND (paid_credit IS NULL OR paid_credit = 0)''')

    # مصاريف نقدية لم تُحفظ فيها paid_cash
    c.execute('''UPDATE expenses
                 SET paid_cash = amount, paid_credit = 0
                 WHERE payment_type = 'cash'
                   AND (paid_cash IS NULL OR paid_cash = 0)''')

    # المصاريف المختلطة (تحتاج مراجعة يدوية)
    c.execute('''SELECT id, expense_no, amount FROM expenses
                 WHERE payment_type = 'mixed'
                   AND (paid_credit IS NULL OR paid_credit = 0)''')
    mixed = c.fetchall()

    conn.commit()
    conn.close()

    return mixed    
def get_year_summary(year):
    """
    ملخص سنة معينة — تُستخدم في شاشة "أرشيف سنة"
    ترجع: فواتير، سندات، مصاريف، سندات موردين
    """
    start, end = get_year_range(year)
    conn = db_conn()
    c = conn.cursor()

    # الفواتير
    c.execute("SELECT COALESCE(SUM(amount),0) FROM invoices WHERE DATE(date)>=DATE(?) AND DATE(date)<=DATE(?)",
              (start, end))
    total_inv = c.fetchone()[0] or 0

    # سندات القبض
    c.execute("SELECT COALESCE(SUM(amount),0) FROM receipts WHERE DATE(date)>=DATE(?) AND DATE(date)<=DATE(?)",
              (start, end))
    total_rec = c.fetchone()[0] or 0

    # المصاريف
    c.execute("SELECT COALESCE(SUM(amount),0) FROM expenses WHERE DATE(date)>=DATE(?) AND DATE(date)<=DATE(?)",
              (start, end))
    total_exp = c.fetchone()[0] or 0

    # سندات الدفع
    c.execute("SELECT COALESCE(SUM(amount),0) FROM supplier_payments WHERE DATE(date)>=DATE(?) AND DATE(date)<=DATE(?)",
              (start, end))
    total_sup_pay = c.fetchone()[0] or 0

    conn.close()
    return {
        'year': year,
        'invoices': total_inv,
        'receipts': total_rec,
        'expenses': total_exp,
        'supplier_payments': total_sup_pay,
        'client_net': total_inv - total_rec,
        'supplier_net': total_exp - total_sup_pay,
    }
# ═══════════════════════════════════════════════════════
#   إعدادات التطبيق (الشركة + الدخول)
# ═══════════════════════════════════════════════════════

def init_settings_table():
    """إنشاء جدول الإعدادات + القيم الافتراضية"""
    conn = db_conn()
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS app_settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )''')

    defaults = {
        'company_name_ar': 'النبيل لخدمات الشحن والتخليص الجمركي',
        'company_name_ar_short': 'النبيل للشحن والتخليص',
        'company_name_ar_line1': 'النبيل لخدمات الشحن',
        'company_name_ar_line2': 'والتخليص الجمركي',
        'company_name_en': 'AL-NABEEL',
        'company_name_en_sub': 'Shipping & Customs Clearance',
        'company_phone': 'هاتف: 777400606  |  730200033',
        'company_phone_short': '777400606 | 730200033',
        'company_phone_1': '777400606',      # 🆕
        'company_phone_2': '730200033',      # 🆕
        'company_logo_path': '',
        'login_enabled': '0',
        'login_username': 'admin',
        'login_password': 'admin',
    }

    for key, value in defaults.items():
        c.execute('INSERT OR IGNORE INTO app_settings (key, value) VALUES (?, ?)',
                  (key, value))

    conn.commit()
    conn.close()


def get_setting(key, default=''):
    conn = db_conn()
    c = conn.cursor()
    c.execute('SELECT value FROM app_settings WHERE key=?', (key,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else default


def set_setting(key, value):
    conn = db_conn()
    c = conn.cursor()
    c.execute('INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)',
              (key, str(value)))
    conn.commit()
    conn.close()


def get_all_settings():
    conn = db_conn()
    c = conn.cursor()
    c.execute('SELECT key, value FROM app_settings')
    data = {row[0]: row[1] for row in c.fetchall()}
    conn.close()
    return data    