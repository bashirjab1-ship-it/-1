# -*- coding: utf-8 -*-
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager
from kivy.core.window import Window
Window.softinput_mode = 'below_target'
from kivy.resources import resource_add_path
from kivy.utils import platform
import os

# ✅ الاستيرادات (كانت محذوفة)
from screens import (
    MainScreen, ClientScreen, InvoiceScreen,
    ReceiptScreen, SearchScreen, InvoiceSearchScreen,
    CenterScreen,
)
from expenses_module import SupplierScreen, ExpensesScreen
from debtors_module import DebtorScreen, DebtorTransactionScreen
from supplier_payments_module import SupplierPaymentScreen
from balances_report import BalancesReportScreen
from fiscal_year_module import FiscalYearScreen


# ✅ db_init و _migrate_dates_once قبل الكلاس (أفضل)
def db_init():
    import database as db
    db.init_db()
    db.init_year_management()
    _migrate_dates_once(db)
    print("✅ قاعدة البيانات جاهزة")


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
            # ✅ حذف "payments" لأنه غير موجود في database.py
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
        # ✅ إضافة مسار الموارد (متوافق مع أندرويد والحاسوب)
        if platform == 'android':
            resource_add_path('fonts')
            resource_add_path('PDFs')
        else:
            resource_add_path(os.path.join(os.path.dirname(__file__), 'fonts'))
            resource_add_path(os.path.join(os.path.dirname(__file__), 'PDFs'))

        db_init()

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
            except Exception as e:
                print("خطأ طلب الصلاحية:", e)
    # ═══════════════════════════════════════════════════
    #   دوال CSV (داخل الكلاس — self معرّف)
    # ═══════════════════════════════════════════════════

    def import_csv(self):
        from plyer import filechooser
        filechooser.open_file(
            title="اختر ملف CSV للاستيراد",
            filters=[("CSV", "*.csv")],
            on_selection=self._on_csv_selected
        )

    def _on_csv_selected(self, selection):
        if not selection:
            return
        path = selection[0]
        import csv
        try:
            with open(path, 'r', encoding='utf-8-sig') as f:
                rows = list(csv.reader(f))
            print(f"✅ تم قراءة {len(rows)} صف من CSV")
            # TODO: معالجة الصفوف وإدخالها في قاعدة البيانات
        except Exception as e:
            print("❌ خطأ قراءة CSV:", e)

    def export_csv(self):
        from kivy.uix.popup import Popup
        from kivy.uix.filechooser import FileChooserListView
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.button import Button

        # ✅ مجلد آمن للكتابة على أندرويد
        try:
            base_dir = self.user_data_dir
        except Exception:
            base_dir = '.'

        content = BoxLayout(orientation='vertical')
        fc = FileChooserListView(path=base_dir)
        content.add_widget(fc)
        btn = Button(text='حفظ هنا', size_hint_y=0.1)
        content.add_widget(btn)
        popup = Popup(title="اختر مجلد الحفظ", content=content, size_hint=(0.9, 0.9))
        btn.bind(on_release=lambda x: (self._save_csv(fc.path), popup.dismiss()))
        popup.open()

    def _save_csv(self, directory):
        import csv, os
        from database import db_conn
        try:
            conn = db_conn()
            c = conn.cursor()
            c.execute("SELECT id, name, phone, address FROM clients")
            rows = c.fetchall()
            conn.close()
            path = os.path.join(directory, "clients_export.csv")
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                w = csv.writer(f)
                w.writerow(["ID", "الاسم", "الهاتف", "العنوان"])
                w.writerows(rows)
            print(f"✅ تم التصدير إلى {path}")
        except Exception as e:
            print("❌ خطأ تصدير CSV:", e)


if __name__ == '__main__':
    AccountingApp().run()
