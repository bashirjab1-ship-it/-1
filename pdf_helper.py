# -*- coding: utf-8 -*-
"""
============================================================
  pdf_helper.py
  مساعد موحّد لطباعة PDF وفتحه
============================================================
  يُستخدم من كل الشاشات:
    - InvoiceScreen         → فاتورة
    - ReceiptScreen         → سند قبض
    - SearchScreen          → كشف حساب
    - InvoiceSearchScreen   → بحث فاتورة
============================================================
"""

import re
import traceback
from datetime import datetime


class PDFHelper:
    """كلاس موحّد لتوليد أسماء ملفات PDF وفتحها"""

    # ============================================================
    #  دوال مساعدة داخلية
    # ============================================================
    @staticmethod
    def _clean(text, default=""):
        """ينظّف النص من الرموز الممنوعة في أسماء الملفات"""
        if not text:
            return default
        text = str(text).strip()
        text = re.sub(r'[\\/:*?"<>|]', '_', text)
        text = text.replace(' ', '_')
        return text or default

    @staticmethod
    def _today():
        """التاريخ الحالي بصيغة YYYY-MM-DD"""
        return datetime.now().strftime("%Y-%m-%d")

    # ============================================================
    #  دوال توليد الأسماء
    # ============================================================
    @staticmethod
    def build_invoice_filename(client_name, stmt_no=None):
        """
        فاتورة_اسم_العميل_بيانXXX_التاريخ.pdf
        مثال: فاتورة_محمد_أحمد_بيان1234_2026-10-13.pdf
        """
        name = PDFHelper._clean(client_name, "عميل")
        stmt = PDFHelper._clean(stmt_no, "")
        today = PDFHelper._today()
        if stmt:
            return "فاتورة_{}_بيان{}_{}.pdf".format(name, stmt, today)
        return "فاتورة_{}_{}.pdf".format(name, today)

    @staticmethod
    def build_receipt_filename(client_name, receipt_no=None):
        """
        سند_قبض_اسم_العميل_رقم_السند_التاريخ.pdf
        مثال: سند_قبض_محمد_أحمد_0005_2026-10-13.pdf
        """
        name = PDFHelper._clean(client_name, "عميل")
        rno = PDFHelper._clean(receipt_no, "")
        today = PDFHelper._today()
        if rno:
            return "سند_قبض_{}_{}_{}.pdf".format(name, rno, today)
        return "سند_قبض_{}_{}.pdf".format(name, today)

    @staticmethod
    def build_statement_filename(client_name):
        """
        كشف_حساب_اسم_العميل_التاريخ.pdf
        مثال: كشف_حساب_محمد_أحمد_2026-10-13.pdf
        """
        name = PDFHelper._clean(client_name, "عميل")
        return "كشف_حساب_{}_{}.pdf".format(name, PDFHelper._today())

    @staticmethod
    def build_search_filename(client_name, stmt_no=None):
        """
        بحث_فاتورة_اسم_العميل_بيانXXX_التاريخ.pdf
        مثال: بحث_فاتورة_محمد_أحمد_بيان1234_2026-10-13.pdf
        """
        name = PDFHelper._clean(client_name, "عميل")
        stmt = PDFHelper._clean(stmt_no, "")
        today = PDFHelper._today()
        if stmt:
            return "بحث_فاتورة_{}_بيان{}_{}.pdf".format(name, stmt, today)
        return "بحث_فاتورة_{}_{}.pdf".format(name, today)

    # ============================================================
    #  الدالة الموحّدة: توليد + فتح
    # ============================================================
    @staticmethod
    def generate_and_open(generate_func,
                          filename=None,
                          ar_func=None,
                          font_path=None,
                          make_button_func=None,
                          show_popup_func=None,
                          **kwargs):
        """
        تستدعي دالة توليد PDF ثم تفتح نافذة "هل تريد الفتح؟"

        المعاملات:
        ----------
        generate_func      : دالة توليد PDF
                             (مثل pdf_generator.generate_invoice_pdf)
        filename           : اسم الملف المخصص (اختياري)
        ar_func            : دالة التعريب (ar)
        font_path          : مسار الخط (FONT_PATH)
        make_button_func   : دالة إنشاء زر (make_button)
        show_popup_func    : دالة عرض popup (show_popup)
        **kwargs           : باقي وسائط دالة التوليد

        القيمة المُرجَعة:
        ----------------
        filepath : مسار الملف إذا نجح، أو None إذا فشل
        """
        try:
            # ✅ 1. استدعاء دالة التوليد مع filename
            filepath = generate_func(filename=filename, **kwargs)

            # ✅ 2. فتح نافذة العرض
            import pdf_opener
            pdf_opener.show_pdf_dialog(
                file_path=filepath,
                ar_func=ar_func,
                font_path=font_path,
                make_button_func=make_button_func,
                show_popup_func=show_popup_func,
            )
            return filepath

        except Exception as e:
            print("❌ خطأ في PDFHelper:", e)
            traceback.print_exc()
            if show_popup_func:
                show_popup_func("خطأ", str(e))
            return None

    # ============================================================
    #  دالة مساعدة: توليد الاسم فقط (بدون فتح)
    # ============================================================
    @staticmethod
    def generate_only(generate_func, filename=None, **kwargs):
        """
        تستدعي دالة التوليد فقط دون فتح نافذة العرض.
        مفيدة للاختبار أو الاستخدام الصامت.
        """
        try:
            return generate_func(filename=filename, **kwargs)
        except Exception as e:
            print("❌ خطأ في التوليد:", e)
            traceback.print_exc()
            return None