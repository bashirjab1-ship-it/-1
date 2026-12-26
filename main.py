# -*- coding: utf-8 -*-
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager
from kivy.core.window import Window
Window.softinput_mode = 'below_target'
from kivy.resources import resource_add_path
from kivy.utils import platform
import os
import re
from datetime import datetime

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

# ✅ مجلد التصدير الموحد
EXPORT_DIR = "/storage/emulated/0/الفواتير/تصدير_CSV"


# ═══════════════════════════════════════════════════
#   قائمة الجداول المعروفة (مرتبة من الأطول للأقصر
#   لضمان استخراج صحيح لأسماء متعددة الأجزاء)
# ═══════════════════════════════════════════════════
KNOWN_TABLES = [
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
]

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


def _extract_table_from_filename(filename):
    """يستخرج اسم الجدول من اسم ملف CSV بشكل صحيح"""
    base = os.path.basename(filename)
    for t in KNOWN_TABLES:
        if base.startswith(t + "_") or base == t + ".csv":
            return t
    # fallback
    return base.split('_')[0].replace('.csv', '')


def db_init():
    import database as db
    db.init_db()
    db.init_year_management()
    _migrate_dates_once(db)
    print("✅ قاعدة البيانات جاهزة:", db.DB_PATH)


def _migrate_dates_once(db):
    """تطبيع كل التواريخ القديمة بصيغة YYYY-MM-DD (آمنة للتكرار)"""
    import sqlite3

    def _norm(s):
        if not s or not str(s).strip():
            return None
        s = str(s).strip().replace('/', '-').replace('.', '-')
        parts = s.split('-')
        if len(parts) == 3 and all(p.isdigit() for p in parts):
            y, m, d = parts
            return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
        return s

    try:
        conn = sqlite3.connect(db.DB_PATH)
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
                cur.execute(f"SELECT id, {col} FROM {table} WHERE {col} IS NOT NULL AND {col} != ''")
                for rid, d in cur.fetchall():
                    nd = _norm(d)
                    if nd and nd != d:
                        cur.execute(f"UPDATE {table} SET {col}=? WHERE id=?", (nd, rid))
                        total_fixed += 1
            except Exception as e:
                print(f"تخطي {table}: {e}")
        conn.commit()
        conn.close()
        if total_fixed:
            print(f"✅ تم تطبيع {total_fixed} تاريخ قديم")
    except Exception as e:
        print("خطأ في الترحيل:", e)


class AccountingApp(App):

    def build(self):
        try:
            from file_manager import ensure_folder
            ensure_folder()
        except Exception as e:
            print("⚠️ تعذر إنشاء مجلد الفواتير:", e)

        # ✅ إضافة مسار الموارد
        if platform == 'android':
            resource_add_path('fonts')
            resource_add_path('PDFs')
        else:
            resource_add_path(os.path.join(os.path.dirname(__file__), 'fonts'))
            resource_add_path(os.path.join(os.path.dirname(__file__), 'PDFs'))

        # ✅ إنشاء مجلد التصدير
        try:
            os.makedirs(EXPORT_DIR, exist_ok=True)
        except Exception as e:
            print("⚠️ تعذر إنشاء مجلد التصدير:", e)

        # ⚠️ لا نُهيّئ قاعدة البيانات هنا — ننتظر on_start/on_resume
        # بعد منح الصلاحية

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
        return sm

    def on_start(self):
        # 1) طلب الصلاحية أولاً على Android
        if platform == 'android':
            try:
                from jnius import autoclass
                Environment = autoclass('android.os.Environment')
                if not Environment.isExternalStorageManager():
                    Intent = autoclass('android.content.Intent')
                    Settings = autoclass('android.provider.Settings')
                    Uri = autoclass('android.net.Uri')
                    PythonActivity = autoclass('org.kivy.android.PythonActivity')
                    intent = Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION)
                    intent.setData(Uri.parse("package:" + PythonActivity.mActivity.getPackageName()))
                    PythonActivity.mActivity.startActivity(intent)
                    print("⚠️ يرجى منح صلاحية إدارة جميع الملفات")
                    return
            except Exception as e:
                print("خطأ طلب الصلاحية:", e)

        # 2) الصلاحية ممنوحة → تهيئة DB
        try:
            db_init()
            import database as db
            print("📁 DB_PATH =", db.DB_PATH)
            print("📁 موجود؟", os.path.exists(db.DB_PATH))
        except Exception as e:
            print("❌ خطأ تهيئة DB:", e)

    def on_resume(self):
        """عند العودة من شاشة الصلاحية — نُهيّئ DB إن لم تُهيّأ"""
        if platform != 'android':
            return
        try:
            from jnius import autoclass
            Environment = autoclass('android.os.Environment')
            if Environment.isExternalStorageManager():
                import database as db
                if not db.DB_PATH:
                    try:
                        db_init()
                        print("✅ DB_PATH بعد منح الصلاحية =", db.DB_PATH)
                    except Exception as e:
                        print("❌ خطأ تهيئة DB بعد الصلاحية:", e)
        except Exception as e:
            print("خطأ on_resume:", e)

    # ═══════════════════════════════════════════════════
    #   تصدير CSV — قراءة الأعمدة تلقائياً + تعريب
    # ═══════════════════════════════════════════════════
    def export_csv(self, *args):
        """تصدير جميع الجداول إلى مجلد الفواتير"""
        import csv
        from kivy.uix.popup import Popup
        from kivy.uix.label import Label
        from kivy.metrics import dp
        from database import db_conn

        export_dir = EXPORT_DIR
        try:
            os.makedirs(export_dir, exist_ok=True)
        except Exception:
            export_dir = self.user_data_dir
            os.makedirs(export_dir, exist_ok=True)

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

            conn.close()

            # 🧹 تنظيف النسخ القديمة بعد النجاح
            removed = 0
            if not errors:
                removed = self._cleanup_old_csv(export_dir)

            # ✅ تعريب كل النصوص
            msg = ar("تم التصدير إلى:") + "\n" + export_dir + "\n\n"
            msg += "\n".join(ar(x) for x in exported)
            if removed:
                msg += "\n\n" + ar("🧹 حُذفت النسخ القديمة:") + f" {removed}"
            if errors:
                msg += "\n\n" + ar("أخطاء:") + "\n" + "\n".join(ar(x) for x in errors)

            popup = Popup(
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
            )
            popup.open()
        except Exception as e:
            print("❌ خطأ التصدير:", e)
            Popup(
                title=ar("خطأ"),
                title_font=FONT_PATH,
                content=Label(text=str(e), font_name=FONT_PATH),
                size_hint=(0.8, 0.3),
            ).open()

    def _cleanup_old_csv(self, export_dir, keep_latest_only=True):
        """
        يحذف النسخ القديمة من ملفات CSV، ويُبقي فقط أحدث نسخة لكل جدول.
        """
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
        """
        يبحث في مجلد التصدير عن أحدث ملف CSV لكل جدول.
        يُعيد dict: {table_name: full_path}
        """
        latest = {}

        if not os.path.exists(export_dir):
            return latest

        for fname in os.listdir(export_dir):
            if not fname.lower().endswith('.csv'):
                continue

            table = _extract_table_from_filename(fname)
            if table not in KNOWN_TABLES:
                continue

            # ─── استخراج الطابع الزمني (YYYYMMDD_HHMMSS) ───
            m = re.search(r'_(\d{8}_\d{6})\.csv$', fname)
            if m:
                ts_str = m.group(1)
                try:
                    ts = datetime.strptime(ts_str, "%Y%m%d_%H%M%S")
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
    #   استيراد CSV — أحدث نسخة تلقائياً (زر "استيراد" الحالي)
    # ═══════════════════════════════════════════════════
    def import_csv(self, *args):
        """
        استيراد أحدث نسخة من كل جدول في مجلد التصدير مباشرةً.
        (يُستدعى من زر "استيراد" الحالي في الواجهة)
        """
        from kivy.uix.popup import Popup
        from kivy.uix.label import Label
        from kivy.metrics import dp

        export_dir = EXPORT_DIR
        if not os.path.exists(export_dir):
            Popup(
                title=ar("خطأ"),
                title_font=FONT_PATH,
                content=Label(
                    text=ar("مجلد التصدير غير موجود:") + "\n" + export_dir,
                    font_name=FONT_PATH, font_size=dp(13),
                    halign='center',
                ),
                size_hint=(0.85, 0.35),
            ).open()
            return

        latest = self._find_latest_csv_per_table(export_dir)
        if not latest:
            Popup(
                title=ar("تنبيه"),
                title_font=FONT_PATH,
                content=Label(
                    text=ar("لا توجد ملفات CSV في مجلد التصدير"),
                    font_name=FONT_PATH, font_size=dp(14),
                    halign='center',
                ),
                size_hint=(0.85, 0.35),
            ).open()
            return

        # ─── استيراد كل جدول من أحدث ملف ───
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

        msg = ar("نتيجة استيراد أحدث نسخة لكل جدول:") + "\n\n"
        msg += "\n".join(results)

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
        """
        استيراد ملف CSV واحد.
        يُعيد (ok: bool, message: str) — بدون Popup.
        """
        import csv
        from database import db_conn

        if not filepath or not os.path.exists(filepath):
            return False, "الملف غير موجود"

        basename = os.path.basename(filepath)
        table = _extract_table_from_filename(basename)

        if table not in KNOWN_TABLES:
            return False, f"جدول غير معروف: {table}"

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
                conn.close()
                return False, f"الجدول غير موجود في DB: {table}"

            common_cols = [col for col in header if col in db_cols]
            if not common_cols:
                conn.close()
                return False, "لا توجد أعمدة متطابقة"

            placeholders = ','.join(['?'] * len(common_cols))
            cols = ','.join(common_cols)

            inserted = 0
            failed = 0

            for row in rows:
                try:
                    values = [row[header.index(col)] for col in common_cols]
                    c.execute(
                        f"INSERT OR REPLACE INTO {table} ({cols}) VALUES ({placeholders})",
                        values
                    )
                    inserted += 1
                except Exception as e:
                    failed += 1
                    print(f"⚠️ تخطي صف في {table}: {e}")

            conn.commit()
            conn.close()

            if failed:
                return True, f"{inserted} صف (فشل {failed})"
            return True, f"{inserted} صف"
        except Exception as e:
            print("❌ خطأ الاستيراد:", e)
            return False, str(e)

    # ═══════════════════════════════════════════════════
    #   استيراد يدوي (اختيار ملف) — اختياري
    # ═══════════════════════════════════════════════════
    def import_csv_manual(self, *args):
        """
        فتح نافذة اختيار ملف CSV يدوياً (مع دعم العربية الكامل).
        استخدمها من زر إضافي إن أردت الاختيار اليدوي.
        """
        from kivy.uix.popup import Popup
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.button import Button
        from kivy.uix.label import Label
        from kivy.uix.scrollview import ScrollView
        from kivy.uix.gridlayout import GridLayout
        from kivy.uix.behaviors import ButtonBehavior
        from kivy.metrics import dp
        from kivy.graphics import Color, Rectangle

        # ─── دالة تشكيل العربية ───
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

        start_dir = EXPORT_DIR
        if not os.path.exists(start_dir):
            start_dir = "/storage/emulated/0/Download"
        if not os.path.exists(start_dir):
            start_dir = self.user_data_dir

        state = {"path": start_dir, "selected": None}

        # ─── صف قابل للنقر ───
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
                    text=icon_text,
                    font_size=dp(18),
                    size_hint_x=None,
                    width=dp(34),
                )
                self.add_widget(icon_lbl)

                try:
                    shaped = _shape_ar(name)
                except Exception:
                    shaped = name

                name_lbl = Label(
                    text=shaped,
                    font_name=FONT_PATH,
                    font_size=dp(14),
                    color=(0.95, 0.95, 0.95, 1),
                    halign='right',
                    valign='middle',
                    size_hint_x=1,
                )
                name_lbl.bind(size=lambda w, v: setattr(w, 'text_size', v))
                self.add_widget(name_lbl)

                if is_dir:
                    arrow = Label(
                        text="›",
                        font_size=dp(20),
                        color=(0.7, 0.7, 0.7, 1),
                        size_hint_x=None,
                        width=dp(20),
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

        # ─── حاوية الصفوف ───
        rows_box = GridLayout(cols=1, spacing=dp(1),
                              size_hint_y=None, padding=0)
        rows_box.bind(minimum_height=rows_box.setter('height'))

        scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False)
        scroll.add_widget(rows_box)

        path_label = Label(
            text=_shape_ar("المسار:") + " " + start_dir,
            font_name=FONT_PATH,
            font_size=dp(11),
            color=(0.65, 0.65, 0.65, 1),
            size_hint_y=None,
            height=dp(28),
            halign='center',
            valign='middle',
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

            # ✅ ترتيب الملفات من الأحدث للأقدم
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
                    font_name=FONT_PATH,
                    font_size=dp(14),
                    color=(0.6, 0.6, 0.6, 1),
                    size_hint_y=None,
                    height=dp(60),
                )
                rows_box.add_widget(empty)

            path_label.text = _shape_ar("المسار:") + " " + current_path

        refresh_rows(start_dir)

        # ─── التخطيط العام ───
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
            title_font=FONT_PATH,
            title_size=dp(18),
            title_color=(1, 1, 1, 1),
            content=content,
            size_hint=(0.95, 0.9),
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
        from kivy.uix.popup import Popup
        from kivy.uix.label import Label
        from kivy.metrics import dp

        if not selection:
            return

        ok, msg = self._import_one_csv(selection[0])
        title = ar("✅ تم الاستيراد") if ok else ar("⚠️ خطأ")
        Popup(
            title=title,
            title_font=FONT_PATH,
            content=Label(
                text=msg, font_name=FONT_PATH, font_size=dp(14),
                halign='center', valign='middle',
                text_size=(dp(280), None),
            ),
            size_hint=(0.85, 0.4),
        ).open()


if __name__ == '__main__':
    AccountingApp().run()