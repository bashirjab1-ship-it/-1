# -*- coding: utf-8 -*-
import csv
import os
import re
import sqlite3
import traceback
from datetime import datetime

from kivy.app import App
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.resources import resource_add_path
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import ScreenManager
from kivy.uix.scrollview import ScrollView
from kivy.utils import platform

Window.softinput_mode = 'below_target'

# ✅ الاستيرادات
from screens import (
    MainScreen, ClientScreen, InvoiceScreen,
    ReceiptScreen, SearchScreen, InvoiceSearchScreen,
    CenterScreen, ar, FONT_PATH,
)
from expenses_module import SupplierScreen, ExpensesScreen
from debtors_module import DebtorScreen, DebtorTransactionScreen
from supplier_payments_module import SupplierPaymentScreen
from balances_report import BalancesReportScreen
from fiscal_year_module import FiscalYearScreen
from login_screen import LoginScreen
from company_settings_screen import CompanySettingsScreen

# ✅ مجلد التصدير — يُشتق تلقائياً من مجلد قاعدة البيانات
EXPORT_DIR = None

CORE_TABLES = ("centers", "invoices", "clients", "receipts")

# ═══════════════════════════════════════════════════
#   قائمة الجداول المعروفة
#   مرتبة تنازلياً حسب الطول لضمان المطابقة الصحيحة
# ═══════════════════════════════════════════════════
KNOWN_TABLES = sorted(
    [
        "invoice_items",
        "invoice_drivers",
        "supplier_payments",
        "debtor_transactions",
        "clients",
        "centers",
        "invoices",
        "receipts",
        "suppliers",
        "expenses",
        "debtors",
    ],
    key=len, reverse=True
)

TABLE_LABELS = {
    "clients": "العملاء",
    "centers": "المراكز",
    "invoices": "الفواتير",
    "invoice_items": "بنود_الفواتير",
    "invoice_drivers": "سائقو_الفواتير",
    "receipts": "السندات",
    "suppliers": "الموردون",
    "expenses": "المصروفات",
    "debtors": "المدينون",
    "debtor_transactions": "حركات_المدينين",
    "supplier_payments": "سندات_دفع_الموردين",
}


def _get_export_dir():
    """يعيد مجلد التصدير بجانب قاعدة البيانات (يشتق المسار تلقائياً)"""
    global EXPORT_DIR
    if EXPORT_DIR:
        return EXPORT_DIR
    try:
        import database as db
        db._init_paths()
        EXPORT_DIR = os.path.join(db.DB_FOLDER, "تصدير_CSV")
    except Exception as e:
        print("⚠️ تعذر تحديد مجلد التصدير:", e)
        EXPORT_DIR = "/storage/emulated/0/AccountingApp/تصدير_CSV"
    return EXPORT_DIR


def _extract_table_from_filename(filename):
    """يستخرج اسم الجدول من اسم ملف CSV بشكل صحيح"""
    base = os.path.basename(filename)
    for t in KNOWN_TABLES:
        if base.startswith(t + "_") or base == t + ".csv":
            return t
    return base.split('_')[0].replace('.csv', '')


def _show_error_popup(title, message):
    try:
        Popup(
            title=ar(title),
            title_font=FONT_PATH,
            title_size=dp(16),
            content=Label(
                text=ar(str(message)),
                font_name=FONT_PATH,
                font_size=dp(13),
                halign='center',
                valign='middle',
                text_size=(dp(320), None),
            ),
            size_hint=(0.88, 0.45),
        ).open()
    except Exception as e:
        print("⚠️ تعذر فتح نافذة الخطأ:", e)


def _get_existing_tables(db_module):
    db_module._init_paths()
    conn = None
    try:
        conn = db_module.db_conn()
        cur = conn.cursor()
        return {
            r[0]
            for r in cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
    finally:
        if conn:
            conn.close()


def db_init(show_ui_errors=False):
    """تهيئة قاعدة البيانات والترقيات بشكل آمن ومضمون"""
    import database as db

    try:
        db._init_paths()
        db.init_db()

        if hasattr(db, "init_year_management"):
            db.init_year_management()
        else:
            print("⚠️ تحذير: init_year_management غير موجودة في database.py")

        if hasattr(db, "init_settings_table"):
            db.init_settings_table()
        else:
            print("⚠️ تحذير: init_settings_table غير موجودة في database.py")

        _migrate_dates_once(db)

        tables = _get_existing_tables(db)
        missing_core = [t for t in CORE_TABLES if t not in tables]
        if missing_core:
            raise RuntimeError(f"الجداول الأساسية ناقصة بعد التهيئة: {missing_core}")

        print("✅ قاعدة البيانات جاهزة:", db.DB_PATH)
        return True
    except Exception as e:
        traceback.print_exc()
        print("❌ خطأ تهيئة DB:", e)
        if show_ui_errors:
            _show_error_popup("خطأ قاعدة البيانات", f"تعذر تهيئة قاعدة البيانات:\n{e}")
        return False


def _migrate_dates_once(db):
    """تطبيع كل التواريخ القديمة بصيغة YYYY-MM-DD (آمنة للتكرار)"""
    def _norm(s):
        if not s or not str(s).strip():
            return None
        s = str(s).strip().replace('/', '-').replace('.', '-')
        parts = s.split('-')
        if len(parts) == 3 and all(p.isdigit() for p in parts):
            if len(parts[0]) == 4:
                y, m, d = parts
            else:
                d, m, y = parts
            try:
                return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
            except Exception:
                return s
        return s

    conn = None
    try:
        conn = sqlite3.connect(db.DB_PATH, timeout=30)
        cur = conn.cursor()
        tables = [
            ("invoices", "date"),
            ("receipts", "date"),
            ("debtor_transactions", "date"),
            ("expenses", "date"),
        ]
        total_fixed = 0
        for table, col in tables:
            try:
                cur.execute(
                    f"SELECT id, {col} FROM {table} WHERE {col} IS NOT NULL AND {col} != ''"
                )
                for rid, d in cur.fetchall():
                    nd = _norm(d)
                    if nd and nd != d:
                        cur.execute(f"UPDATE {table} SET {col}=? WHERE id=?", (nd, rid))
                        total_fixed += 1
            except Exception as e:
                print(f"تخطي {table}: {e}")
        conn.commit()
        if total_fixed:
            print(f"✅ تم تطبيع {total_fixed} تاريخ قديم")
    except Exception as e:
        print("خطأ في الترحيل:", e)
    finally:
        if conn:
            conn.close()


class AccountingApp(App):

    def build(self):
        try:
            from file_manager import ensure_folder
            ensure_folder()
        except Exception as e:
            print("⚠️ تعذر إنشاء مجلد الفواتير:", e)

        if platform == 'android':
            resource_add_path('fonts')
            resource_add_path('PDFs')
        else:
            resource_add_path(os.path.join(os.path.dirname(__file__), 'fonts'))
            resource_add_path(os.path.join(os.path.dirname(__file__), 'PDFs'))

        try:
            export_dir = _get_export_dir()
            os.makedirs(export_dir, exist_ok=True)
        except Exception as e:
            print("⚠️ تعذر إنشاء مجلد التصدير:", e)

        if platform != 'android':
            db_init(show_ui_errors=True)

        sm = ScreenManager()
        sm.add_widget(MainScreen(name='main'))
        sm.add_widget(ClientScreen(name='client'))
        sm.add_widget(CenterScreen(name='center'))
        sm.add_widget(InvoiceScreen(name='invoice'))
        sm.add_widget(ReceiptScreen(name='receipt'))
        sm.add_widget(SearchScreen(name='search'))
        sm.add_widget(InvoiceSearchScreen(name='invoice_search'))
        sm.add_widget(SupplierScreen(name='supplier'))
        sm.add_widget(ExpensesScreen(name='expenses'))
        sm.add_widget(DebtorScreen(name='debtors'))
        sm.add_widget(DebtorTransactionScreen(name='debtor_transaction'))
        sm.add_widget(SupplierPaymentScreen(name='supplier_payment'))
        sm.add_widget(BalancesReportScreen(name='balances_report'))
        sm.add_widget(FiscalYearScreen(name='fiscal_year'))
        sm.add_widget(LoginScreen(name='login'))
        sm.add_widget(CompanySettingsScreen(name='company_settings'))

        sm.current = 'main'
        return sm

    def on_start(self):
        import database as db
    
        if platform == 'android':
            try:
                if not self._has_all_files_permission():
                    from kivy.clock import Clock
                    Clock.schedule_once(lambda dt: self._request_all_files_permission(), 1.5)
                    # لا نضع return هنا حتى يكمل التطبيق عمله بالمسار الاحتياطي
            except Exception as e:
                print("⚠️ خطأ في فحص الصلاحية:", e)
    
        ok = db_init(show_ui_errors=True)
        print("📁 DB_PATH =", db.DB_PATH)
        print("📁 موجود؟", os.path.exists(db.DB_PATH) if db.DB_PATH else False)
    
        if ok and self.root:
            self._route_start_screen()
        elif self.root:
            self.root.current = 'login'

    def _has_all_files_permission(self):
        if platform != 'android':
            return True
        try:
            from jnius import autoclass
            Environment = autoclass('android.os.Environment')
            return bool(Environment.isExternalStorageManager())
        except Exception as e:
            print("خطأ فحص صلاحية الملفات:", e)
            return True

    def _request_all_files_permission(self):
        try:
            from jnius import autoclass
            Intent = autoclass('android.content.Intent')
            Settings = autoclass('android.provider.Settings')
            Uri = autoclass('android.net.Uri')
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            intent = Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION)
            intent.setData(Uri.parse("package:" + PythonActivity.mActivity.getPackageName()))
            PythonActivity.mActivity.startActivity(intent)
            print("⚠️ يرجى منح صلاحية إدارة جميع الملفات")
        except Exception as e:
            traceback.print_exc()
            print("خطأ طلب الصلاحية:", e)

    def on_resume(self):
        """عند العودة من شاشة الصلاحية أو الخلفية — نتحقق من الجداول وDB"""
        if platform != 'android':
            return
        if not self._has_all_files_permission():
            return

        import database as db
        try:
            # إعادة الفحص لضمان استخدام المسار الصحيح بعد منح الصلاحية
            db._DB_INITIALIZED = False
            tables = _get_existing_tables(db) if db.DB_PATH else set()
            missing_core = [t for t in CORE_TABLES if t not in tables]
            if not db.DB_PATH or missing_core:
                ok = db_init(show_ui_errors=True)
                print("✅ DB_PATH بعد العودة =", db.DB_PATH)
                if ok and self.root and self.root.current in ('', 'login', 'main'):
                    self._route_start_screen()
        except Exception as e:
            traceback.print_exc()
            print("خطأ on_resume:", e)
            db_init(show_ui_errors=True)

    def _route_start_screen(self):
        """يوجّه إلى login أو main حسب تفعيل الدخول"""
        if not self.root:
            return
        try:
            import database as db
            if hasattr(db, "get_all_settings"):
                settings = db.get_all_settings()
                if settings.get('login_enabled', '0') == '1':
                    self.root.current = 'login'
                    print("🔒 الدخول مفعّل — توجيه إلى شاشة الدخول")
                    return
            self.root.current = 'main'
            print("🔓 الدخول معطّل — توجيه إلى الشاشة الرئيسية")
        except Exception as e:
            print("⚠️ توجيه الشاشة:", e)

    # ═══════════════════════════════════════════════════
    #   تصدير CSV (من قاعدة البيانات إلى المجلد الموحد)
    # ═══════════════════════════════════════════════════
    def export_csv(self, *args):
        """تصدير جميع الجداول إلى مجلد قاعدة البيانات"""
        from database import db_conn, DB_PATH

        export_dir = _get_export_dir()
        try:
            os.makedirs(export_dir, exist_ok=True)
        except Exception:
            export_dir = self.user_data_dir
            os.makedirs(export_dir, exist_ok=True)

        conn = None
        try:
            conn = db_conn()
            c = conn.cursor()

            tables = [
                ("clients", "العملاء"),
                ("centers", "المراكز"),
                ("invoices", "الفواتير"),
                ("invoice_items", "بنود_الفواتير"),
                ("invoice_drivers", "سائقو_الفواتير"),
                ("receipts", "السندات"),
                ("suppliers", "الموردون"),
                ("expenses", "المصروفات"),
                ("debtors", "المدينون"),
                ("debtor_transactions", "حركات_المدينين"),
                ("supplier_payments", "سندات_دفع_الموردين"),
            ]

            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            exported = []
            errors = []

            for table, label in tables:
                try:
                    c.execute(f"PRAGMA table_info({table})")
                    cols_info = c.fetchall()
                    if not cols_info:
                        errors.append(f"{label}: الجدول غير موجود")
                        continue

                    cols = [col[1] for col in cols_info]
                    c.execute(f"SELECT {','.join(cols)} FROM {table}")
                    rows = c.fetchall()

                    filepath = os.path.join(export_dir, f"{table}_{ts}.csv")
                    with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
                        w = csv.writer(f)
                        w.writerow(cols)
                        w.writerows(rows)
                    exported.append(f"{label}: {len(rows)} صف")
                except Exception as e:
                    errors.append(f"{label}: {e}")

            removed = 0
            if not errors:
                removed = self._cleanup_old_csv(export_dir)

            msg = ar("تم التصدير إلى:") + "\n" + export_dir + "\n\n"
            msg += ar("من قاعدة البيانات:") + "\n" + str(DB_PATH) + "\n\n"
            msg += "\n".join(ar(x) for x in exported)
            if removed:
                msg += "\n\n" + ar("🧹 حُذفت النسخ القديمة:") + f" {removed}"
            if errors:
                msg += "\n\n" + ar("أخطاء:") + "\n" + "\n".join(ar(x) for x in errors)

            Popup(
                title=ar("✅ التصدير"),
                title_font=FONT_PATH,
                title_size=dp(18),
                title_color=(1, 1, 1, 1),
                content=Label(
                    text=msg, halign='center', valign='middle',
                    text_size=(dp(320), None),
                    font_name=FONT_PATH, font_size=dp(13)
                ),
                size_hint=(0.9, 0.75),
                separator_color=(0.72, 0.55, 0.20, 1),
            ).open()
        except Exception as e:
            traceback.print_exc()
            print("❌ خطأ التصدير:", e)
            _show_error_popup("خطأ", str(e))
        finally:
            if conn:
                conn.close()

    def _cleanup_old_csv(self, export_dir, keep_latest_only=True):
        """يحذف النسخ القديمة ويُبقي أحدث نسخة لكل جدول"""
        latest = self._find_latest_csv_per_table(export_dir)
        keep_paths = set(latest.values())

        removed = 0
        for fname in os.listdir(export_dir):
            if not fname.lower().endswith('.csv'):
                continue
            full = os.path.join(export_dir, fname)
            if full not in keep_paths:
                try:
                    os.remove(full)
                    removed += 1
                except Exception as e:
                    print(f"⚠️ تعذر حذف {fname}: {e}")

        return removed

    def _find_latest_csv_per_table(self, export_dir):
        """يبحث عن أحدث ملف CSV لكل جدول"""
        latest = {}
        if not os.path.exists(export_dir):
            return latest

        for fname in os.listdir(export_dir):
            if not fname.lower().endswith('.csv'):
                continue

            table = _extract_table_from_filename(fname)
            if table not in KNOWN_TABLES:
                continue

            m = re.search(r'_(\d{8}_\d{6})\.csv$', fname)
            if m:
                try:
                    ts = datetime.strptime(m.group(1), "%Y%m%d_%H%M%S")
                except Exception:
                    ts = datetime.fromtimestamp(
                        os.path.getmtime(os.path.join(export_dir, fname))
                    )
            else:
                ts = datetime.fromtimestamp(
                    os.path.getmtime(os.path.join(export_dir, fname))
                )

            full_path = os.path.join(export_dir, fname)
            if table not in latest or ts > latest[table][1]:
                latest[table] = (full_path, ts)

        return {t: path for t, (path, _) in latest.items()}

    # ═══════════════════════════════════════════════════
    #   استيراد CSV — أحدث نسخة تلقائياً
    # ═══════════════════════════════════════════════════
    def import_csv(self, *args):
        """استيراد أحدث نسخة من كل جدول في مجلد التصدير مباشرةً"""
        export_dir = _get_export_dir()
        if not os.path.exists(export_dir):
            _show_error_popup("خطأ", "مجلد التصدير غير موجود:\n" + export_dir)
            return

        latest = self._find_latest_csv_per_table(export_dir)
        if not latest:
            _show_error_popup("تنبيه", "لا توجد ملفات CSV في مجلد التصدير")
            return

        db_init(show_ui_errors=False)

        results = []
        for table in sorted(latest.keys()):
            path = latest[table]
            label = TABLE_LABELS.get(table, table)
            try:
                ok, msg = self._import_one_csv(path)
                if ok:
                    results.append(f"✅ {label}: {msg}")
                else:
                    results.append(f"⚠️ {label}: {msg}")
            except Exception as e:
                results.append(f"❌ {label}: {e}")

        msg = ar("نتيجة استيراد أحدث نسخة لكل جدول:") + "\n\n" + "\n".join(results)
        Popup(
            title=ar("اكتمل الاستيراد"),
            title_font=FONT_PATH,
            content=Label(
                text=msg, font_name=FONT_PATH, font_size=dp(11),
                halign='center', valign='middle',
                text_size=(dp(340), None),
            ),
            size_hint=(0.9, 0.75),
        ).open()

    def _import_one_csv(self, filepath):
        """استيراد ملف CSV واحد — يُعيد (ok, message)"""
        from database import db_conn

        if not filepath or not os.path.exists(filepath):
            return False, "الملف غير موجود"

        basename = os.path.basename(filepath)
        table = _extract_table_from_filename(basename)
        if table not in KNOWN_TABLES:
            return False, f"جدول غير معروف: {table}"

        conn = None
        try:
            with open(filepath, 'r', encoding='utf-8-sig') as f:
                reader = csv.reader(f)
                header = next(reader, None)
                rows = list(reader)

            if not header:
                return False, "ملف CSV فارغ"

            conn = db_conn()
            c = conn.cursor()

            c.execute(f"PRAGMA table_info({table})")
            db_cols = [col[1] for col in c.fetchall()]
            if not db_cols:
                return False, f"الجدول غير موجود في DB: {table}"

            common_cols = [col for col in header if col in db_cols]
            if not common_cols:
                return False, "لا توجد أعمدة متطابقة"

            col_indices = [header.index(col) for col in common_cols]
            placeholders = ','.join(['?'] * len(common_cols))
            cols = ','.join(common_cols)

            if 'id' in common_cols:
                sql = f"INSERT OR REPLACE INTO {table} ({cols}) VALUES ({placeholders})"
            else:
                sql = f"INSERT INTO {table} ({cols}) VALUES ({placeholders})"

            inserted = 0
            failed = 0
            for row in rows:
                try:
                    values = [
                        row[i] if i < len(row) else None
                        for i in col_indices
                    ]
                    c.execute(sql, values)
                    inserted += 1
                except Exception as e:
                    failed += 1
                    print(f"⚠️ تخطي صف في {table}: {e}")

            conn.commit()

            if failed:
                return True, f"{inserted} صف (فشل {failed})"
            return True, f"{inserted} صف"
        except Exception as e:
            traceback.print_exc()
            print("❌ خطأ الاستيراد:", e)
            return False, str(e)
        finally:
            if conn:
                conn.close()

    # ═══════════════════════════════════════════════════
    #   استيراد يدوي (اختياري)
    # ═══════════════════════════════════════════════════
    def import_csv_manual(self, *args):
        """فتح نافذة اختيار ملف CSV يدوياً (دعم العربية الكامل)"""
        try:
            import arabic_reshaper
            from bidi.algorithm import get_display

            def _shape_ar(text):
                if not text:
                    return ""
                try:
                    return get_display(arabic_reshaper.reshape(str(text)))
                except Exception:
                    return str(text)
        except Exception:
            def _shape_ar(text):
                return str(text) if text else ""

        start_dir = _get_export_dir()
        if not os.path.exists(start_dir):
            start_dir = "/storage/emulated/0/Download"
        if not os.path.exists(start_dir):
            start_dir = self.user_data_dir

        state = {"path": start_dir, "selected": None}

        class FileRow(ButtonBehavior, BoxLayout):
            def __init__(self, name, is_dir, full_path, **kw):
                super().__init__(**kw)
                self.orientation = 'horizontal'
                self.size_hint_y = None
                self.height = dp(52)
                self.padding = (dp(8), 0)
                self.spacing = dp(6)
                self._full_path = full_path
                self._is_dir = is_dir
                self._selected = False

                with self.canvas.before:
                    self._bg_color = Color(0.22, 0.22, 0.22, 1)
                    self._bg_rect = Rectangle(pos=self.pos, size=self.size)
                self.bind(pos=self._update_rect, size=self._update_rect)

                icon_text = "📁" if is_dir else "📄"
                icon_lbl = Label(
                    text=icon_text, font_size=dp(18),
                    size_hint_x=None, width=dp(34),
                )
                self.add_widget(icon_lbl)

                try:
                    shaped = _shape_ar(name)
                except Exception:
                    shaped = name

                name_lbl = Label(
                    text=shaped, font_name=FONT_PATH, font_size=dp(14),
                    color=(0.95, 0.95, 0.95, 1),
                    halign='right', valign='middle', size_hint_x=1,
                )
                name_lbl.bind(size=lambda w, v: setattr(w, 'text_size', v))
                self.add_widget(name_lbl)

                if is_dir:
                    arrow = Label(
                        text="›", font_size=dp(20),
                        color=(0.7, 0.7, 0.7, 1),
                        size_hint_x=None, width=dp(20),
                    )
                    self.add_widget(arrow)

            def _update_rect(self, *a):
                self._bg_rect.pos = self.pos
                self._bg_rect.size = self.size

            def set_selected(self, value):
                self._selected = value
                if value:
                    self._bg_color.rgba = (0.72, 0.55, 0.20, 1)
                else:
                    self._bg_color.rgba = (0.22, 0.22, 0.22, 1)

        rows_box = GridLayout(cols=1, spacing=dp(1),
                              size_hint_y=None, padding=0)
        rows_box.bind(minimum_height=rows_box.setter('height'))

        scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False)
        scroll.add_widget(rows_box)

        path_label = Label(
            text=_shape_ar("المسار:") + " " + start_dir,
            font_name=FONT_PATH, font_size=dp(11),
            color=(0.65, 0.65, 0.65, 1),
            size_hint_y=None, height=dp(28),
            halign='center', valign='middle',
            text_size=(None, dp(28)),
        )

        def refresh_rows(current_path):
            state["path"] = current_path
            state["selected"] = None
            rows_box.clear_widgets()

            try:
                entries = os.listdir(current_path)
            except Exception:
                entries = []

            dirs, files = [], []
            for name in entries:
                if name.startswith('.'):
                    continue
                full = os.path.join(current_path, name)
                if os.path.isdir(full):
                    dirs.append(name)
                elif name.lower().endswith('.csv'):
                    files.append(name)

            def _get_ts(path):
                m = re.search(r'_(\d{8}_\d{6})\.csv$', os.path.basename(path))
                if m:
                    try:
                        return datetime.strptime(m.group(1), "%Y%m%d_%H%M%S")
                    except Exception:
                        pass
                try:
                    return datetime.fromtimestamp(os.path.getmtime(path))
                except Exception:
                    return datetime.min

            dirs.sort()
            files.sort(key=lambda n: _get_ts(os.path.join(current_path, n)), reverse=True)

            parent = os.path.dirname(current_path)
            if parent and parent != current_path:
                row = FileRow(".. (المجلد الأعلى)", True, parent)
                row.bind(on_release=lambda inst: refresh_rows(parent))
                rows_box.add_widget(row)

            for name in dirs:
                full = os.path.join(current_path, name)
                row = FileRow(name, True, full)
                row.bind(on_release=lambda inst, p=full: refresh_rows(p))
                rows_box.add_widget(row)

            for name in files:
                full = os.path.join(current_path, name)
                row = FileRow(name, False, full)

                def _select(inst, p=full):
                    for child in rows_box.children:
                        if isinstance(child, FileRow):
                            child.set_selected(False)
                    inst.set_selected(True)
                    state["selected"] = p
                row.bind(on_release=_select)
                rows_box.add_widget(row)

            if not dirs and not files:
                empty = Label(
                    text=_shape_ar("لا توجد ملفات CSV في هذا المجلد"),
                    font_name=FONT_PATH, font_size=dp(14),
                    color=(0.6, 0.6, 0.6, 1),
                    size_hint_y=None, height=dp(60),
                )
                rows_box.add_widget(empty)

            path_label.text = _shape_ar("المسار:") + " " + current_path

        refresh_rows(start_dir)

        content = BoxLayout(orientation='vertical')
        content.add_widget(scroll)
        content.add_widget(path_label)

        btns = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        ok_btn = Button(
            text=_shape_ar("استيراد"), size_hint_y=None, height=dp(50),
            font_name=FONT_PATH, font_size=dp(16),
            background_color=(0.35, 0.50, 0.30, 1), background_normal='',
            color=(1, 1, 1, 1),
        )
        cancel_btn = Button(
            text=_shape_ar("إلغاء"), size_hint_y=None, height=dp(50),
            font_name=FONT_PATH, font_size=dp(16),
            background_color=(0.65, 0.28, 0.22, 1), background_normal='',
            color=(1, 1, 1, 1),
        )
        btns.add_widget(ok_btn)
        btns.add_widget(cancel_btn)
        content.add_widget(btns)

        popup = Popup(
            title=ar("اختر ملف CSV للاستيراد"),
            title_font=FONT_PATH, title_size=dp(18),
            title_color=(1, 1, 1, 1),
            content=content, size_hint=(0.95, 0.9),
            separator_color=(0.72, 0.55, 0.20, 1),
        )

        def do_import(*a):
            selection = state["selected"]
            popup.dismiss()
            if not selection:
                return
            self._import_csv_file([selection])

        ok_btn.bind(on_release=do_import)
        cancel_btn.bind(on_release=lambda x: popup.dismiss())
        popup.open()

    def _import_csv_file(self, selection):
        """استيراد ملف CSV واحد مع Popup للنتيجة (للاستخدام اليدوي)"""
        if not selection:
            return

        db_init(show_ui_errors=False)
        ok, msg = self._import_one_csv(selection[0])
        title = ar("✅ تم الاستيراد") if ok else ar("⚠️ خطأ")
        Popup(
            title=title, title_font=FONT_PATH,
            content=Label(
                text=msg, font_name=FONT_PATH, font_size=dp(14),
                halign='center', valign='middle',
                text_size=(dp(280), None),
            ),
            size_hint=(0.85, 0.4),
        ).open()


if __name__ == '__main__':
    AccountingApp().run()