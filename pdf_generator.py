# -*- coding: utf-8 -*-
"""
مولّد ملفات PDF - النبيل لخدمات الشحن والتخليص الجمركي
يستخدم fpdf2 مع دعم كامل للعربية
تصميم احترافي - هوية كحلي + ذهبي
"""
# -*- coding: utf-8 -*-
import os
from datetime import datetime

import arabic_reshaper
from bidi.algorithm import get_display

from fpdf import FPDF

from kivy.app import App
from kivy.resources import resource_find
from kivy.logger import Logger
from kivy.utils import platform
from kivy.uix.popup import Popup
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.metrics import dp, sp


# ============ مسار الخط ============
def _find_font(filename):
    """البحث عن الخط في عدة أماكن (Pydroid + APK + سطح المكتب)"""
    candidates = [
        f'fonts/{filename}',
        f'./fonts/{filename}',
        f'assets/fonts/{filename}',
        filename,
    ]
    for path in candidates:
        found = resource_find(path)
        if found:
            return found
    for path in candidates:
        if os.path.exists(path):
            return path
    local = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', filename)
    if os.path.exists(local):
        return local
    return f'fonts/{filename}'


FONT_PATH = _find_font('Amiri-Regular.ttf')
FONT_BOLD_PATH = _find_font('Amiri-Bold.ttf')

# ============ مجلد حفظ PDF ============
def _get_pdf_folder():
    try:
        app = App.get_running_app()
        folder = os.path.join(app.user_data_dir, "PDFs") if app else "PDFs"
    except Exception:
        folder = "PDFs"
    os.makedirs(folder, exist_ok=True)
    return folder


PDF_FOLDER = _get_pdf_folder()

# ============ بيانات الشركة ============
COMPANY_NAME_AR = "النبيل لخدمات الشحن والتخليص الجمركي"
COMPANY_NAME_AR_SHORT = "النبيل للشحن والتخليص"
COMPANY_NAME_AR_LINE1 = "النبيل لخدمات الشحن"
COMPANY_NAME_AR_LINE2 = "والتخليص الجمركي"
COMPANY_NAME_EN = "AL-NABEEL"
COMPANY_NAME_EN_SUB = "Shipping & Customs Clearance"
COMPANY_PHONE = "هاتف: 777400606  |  730200033"
COMPANY_PHONE_SHORT = "777400606 | 730200033"


# ============ دالة التعريب ============
def ar_pdf(text):
    if not text:
        return ""
    try:
        return get_display(arabic_reshaper.reshape(str(text)))
    except Exception:
        return str(text)


# ============ الألوان (RGB) ============
COLOR_BG = (248, 250, 252)
COLOR_CARD = (238, 242, 247)
COLOR_BORDER = (184, 196, 212)
COLOR_HEADER = (15, 44, 76)
COLOR_TEXT_DARK = (15, 44, 76)
COLOR_TEXT_GRAY = (90, 107, 125)
COLOR_TEXT_LIGHT = (255, 255, 255)
COLOR_GOLD = (201, 162, 39)
COLOR_GOLD_LIGHT = (232, 217, 168)
COLOR_RED = (192, 57, 43)
COLOR_GREEN = (30, 132, 73)
COLOR_LINE = (214, 222, 232)
COLOR_CREAM = (255, 249, 230)
COLOR_GREEN_BG = (232, 245, 233)
COLOR_RED_BG = (255, 235, 238)

from kivy.core.text import LabelBase
from kivy.resources import resource_find

font_path = resource_find('fonts/Amiri-Regular.ttf')
if font_path:
    LabelBase.register(name='Amiri', fn_regular=font_path)
    LabelBase.register(name='Roboto', fn_regular=font_path)
# ============ دوال مساعدة ============
def _setup_pdf(pdf, orientation='P'):
    """تهيئة PDF مع الخطوط — آمن ضد غياب Amiri-Bold"""
    pdf.set_auto_page_break(False)

    # الخط العادي (مطلوب)
    if not os.path.exists(FONT_PATH):
        raise Exception(f"الخط مفقود: {FONT_PATH}")
    pdf.add_font('Amiri', '', FONT_PATH)

    # الخط العريض: استخدم Amiri-Bold إن وُجد، وإلا استخدم العادي
    if os.path.exists(FONT_BOLD_PATH):
        pdf.add_font('Amiri', 'B', FONT_BOLD_PATH)
        Logger.info(f"PDF-FONT: Bold = {FONT_BOLD_PATH}")
    else:
        pdf.add_font('Amiri', 'B', FONT_PATH)
        Logger.info(f"PDF-FONT: Bold احتياطي = {FONT_PATH}")


def _draw_text_right(pdf, text, x, y, size=12, color=COLOR_TEXT_DARK, bold=False):
    """نص بمحاذاة اليمين (x = الحد الأيمن)"""
    pdf.set_font('Amiri', 'B' if bold else '', size)
    pdf.set_text_color(*color)
    text_ar = ar_pdf(text)
    # حساب عرض النص لضبط موضع البداية
    w = pdf.get_string_width(text_ar)
    pdf.set_xy(x - w, y)
    pdf.cell(w, 6, text_ar)


def _draw_text_left(pdf, text, x, y, size=12, color=COLOR_TEXT_DARK, bold=False):
    """نص بمحاذاة اليسار"""
    pdf.set_font('Amiri', 'B' if bold else '', size)
    pdf.set_text_color(*color)
    pdf.set_xy(x, y)
    pdf.cell(0, 6, ar_pdf(text))


def _draw_text_center(pdf, text, cx, y, size=12, color=COLOR_TEXT_DARK, bold=False):
    """نص في المنتصف (cx = المركز)"""
    pdf.set_font('Amiri', 'B' if bold else '', size)
    pdf.set_text_color(*color)
    text_ar = ar_pdf(text)
    w = pdf.get_string_width(text_ar)
    pdf.set_xy(cx - w / 2, y)
    pdf.cell(w, 6, text_ar)


def _draw_rect(pdf, x, y, width, height, fill_color=None, border_color=None, border_width=0.3):
    """رسم مستطيل (y = الأعلى)"""
    if fill_color is not None:
        pdf.set_fill_color(*fill_color)
    if border_color is not None:
        pdf.set_draw_color(*border_color)
        pdf.set_line_width(border_width)

    style = ''
    if fill_color is not None:
        style += 'F'
    if border_color is not None:
        style += 'D'
    if not style:
        style = 'D'

    pdf.rect(x, y, width, height, style=style)


def _draw_line(pdf, x1, y1, x2, y2, color=COLOR_LINE, width=0.3):
    pdf.set_draw_color(*color)
    pdf.set_line_width(width)
    pdf.line(x1, y1, x2, y2)


def _wrap_text(pdf, text, font_size, max_width):
    """يقسم النص إلى أسطر بناءً على العرض"""
    if not text:
        return [""]
    text = str(text)
    words = text.split()
    lines = []
    current = ""
    for word in words:
        test = current + " " + word if current else word
        w = pdf.get_string_width(ar_pdf(test))
        if w <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


# ============ رأس وتذييل الصفحة ============
def _draw_logo(pdf, cx, cy, size=11):
    """شعار دائري"""
    pdf.set_fill_color(*COLOR_GOLD)
    pdf.set_draw_color(*COLOR_HEADER)
    pdf.set_line_width(0.5)
    pdf.ellipse(cx - size, cy - size, size * 2, size * 2, style='FD')
    _draw_text_center(pdf, "ن", cx, cy - 4, size=16, color=COLOR_TEXT_LIGHT, bold=True)


def _draw_header(pdf, title):
    """رأس الصفحة الكامل - يرجع y الجديد"""
    page_w = pdf.w
    # خلفية كحلية
    _draw_rect(pdf, 0, 0, page_w, 28, fill_color=COLOR_HEADER)
    _draw_rect(pdf, 0, 28, page_w, 1.5, fill_color=COLOR_GOLD)
    # شعار
    _draw_logo(pdf, page_w / 2, 15, size=9)
    # اسم الشركة (يمين)
    _draw_text_right(pdf, COMPANY_NAME_AR_LINE1, page_w / 2 - 14, 5, size=13, color=COLOR_TEXT_LIGHT, bold=True)
    _draw_text_right(pdf, COMPANY_NAME_AR_LINE2, page_w / 2 - 14, 12, size=10, color=COLOR_GOLD_LIGHT)
    # اسم الشركة (يسار)
    _draw_text_left(pdf, COMPANY_NAME_EN, page_w / 2 + 14, 5, size=12, color=COLOR_GOLD, bold=True)
    _draw_text_left(pdf, COMPANY_NAME_EN_SUB, page_w / 2 + 14, 12, size=9, color=COLOR_GOLD_LIGHT)

    # شريط العنوان
    title_y = 30
    _draw_rect(pdf, 0, title_y, page_w, 12, fill_color=COLOR_CARD)
    _draw_line(pdf, 0, title_y, page_w, title_y, color=COLOR_GOLD, width=0.5)
    _draw_line(pdf, 0, title_y + 12, page_w, title_y + 12, color=COLOR_GOLD, width=0.5)
    _draw_text_center(pdf, title, page_w / 2, title_y + 3, size=14, color=COLOR_HEADER, bold=True)

    return title_y + 12 + 4  # y الجديد


def _draw_footer(pdf, print_datetime=None):
    """تذييل الصفحة"""
    if print_datetime is None:
        print_datetime = datetime.now().strftime("%Y-%m-%d  %H:%M")
    page_w = pdf.w
    page_h = pdf.h
    y_line = page_h - 14
    _draw_line(pdf, 14, y_line, page_w - 14, y_line, color=COLOR_GOLD, width=0.5)
    _draw_text_center(pdf, COMPANY_NAME_AR, page_w / 2, y_line + 2, size=8, color=COLOR_TEXT_GRAY)
    _draw_text_center(pdf, COMPANY_PHONE, page_w / 2, y_line + 6, size=7, color=COLOR_TEXT_GRAY)
    _draw_text_left(pdf, "تاريخ الطباعة: " + print_datetime, 14, y_line + 6, size=7, color=COLOR_TEXT_GRAY)


# ============ نافذة "فتح؟" ============
def _show_open_dialog(filepath, title_text="تم الحفظ"):
    """نافذة تأكيد فيها: فتح / إلغاء (نصوص عربية خام لـ Kivy)"""
    filepath_s = str(filepath)

    dialog_title = "تأكيد"
    title_clean = str(title_text)
    filename_clean = os.path.basename(filepath_s)
    open_txt = "فتح الملف"
    cancel_txt = "إلغاء"

    layout = BoxLayout(orientation='vertical', spacing=dp(10), padding=dp(14))

    lbl = Label(
        text="[b]{}[/b]\n\n{}".format(title_clean, filename_clean),
        markup=True,
        halign="center",
        valign="middle",
        font_size=sp(15),
        color=(0.06, 0.17, 0.30, 1),
    )
    lbl.bind(size=lambda *a: setattr(lbl, 'text_size', (lbl.width - dp(20), None)))
    layout.add_widget(lbl)

    btns = BoxLayout(orientation='horizontal', spacing=dp(10), size_hint_y=None, height=dp(48))

    btn_open = Button(
        text=open_txt,
        background_normal='',
        background_color=(0.79, 0.63, 0.15, 1),
        color=(1, 1, 1, 1),
        font_size=sp(15),
    )
    btn_cancel = Button(
        text=cancel_txt,
        background_normal='',
        background_color=(0.35, 0.42, 0.49, 1),
        color=(1, 1, 1, 1),
        font_size=sp(15),
    )
    btns.add_widget(btn_open)
    btns.add_widget(btn_cancel)
    layout.add_widget(btns)

    popup = Popup(
        title=dialog_title,
        title_color=(0.06, 0.17, 0.30, 1),
        title_size=sp(15),
        content=layout,
        size_hint=(0.85, 0.45),
        auto_dismiss=False,
        background='',
        background_color=(0.97, 0.98, 0.99, 1),
    )

    def do_open(*a):
        popup.dismiss()
        _open_pdf(filepath_s)

    def do_cancel(*a):
        popup.dismiss()

    btn_open.bind(on_release=do_open)
    btn_cancel.bind(on_release=do_cancel)
    popup.open()


# ============ فتح PDF في قارئ PDF ============
def _open_pdf(filepath):
    Logger.info("PDF-GEN: فتح الملف: " + filepath)
    if platform == 'android':
        try:
            from jnius import autoclass
            Intent = autoclass('android.content.Intent')
            File = autoclass('java.io.File')
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            FileProvider = autoclass('androidx.core.content.FileProvider')

            context = PythonActivity.mActivity
            file_obj = File(filepath)
            authority = context.getPackageName() + ".fileprovider"
            uri = FileProvider.getUriForFile(context, authority, file_obj)

            intent = Intent(Intent.ACTION_VIEW)
            intent.setDataAndType(uri, "application/pdf")
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)

            context.startActivity(Intent.createChooser(intent, "فتح PDF"))
            return True
        except Exception as e:
            Logger.error("PDF-GEN: فشل الفتح: " + str(e))
            return False
    else:
        try:
            import webbrowser
            webbrowser.open("file://" + filepath)
            return True
        except Exception as e:
            Logger.error("PDF-GEN: فشل الفتح: " + str(e))
            return False


# ============ دوال مساعدة للفاتورة ============
def _draw_info_card(pdf, x, y_top, width, invoice_data, client_name):
    """بطاقة معلومات الفاتورة"""
    card_h = 30
    y = y_top
    _draw_rect(pdf, x, y, width, card_h, fill_color=COLOR_CARD,
               border_color=COLOR_GOLD, border_width=0.5)
    _draw_rect(pdf, x, y, 1.5, card_h, fill_color=COLOR_GOLD)

    # الصف الأول: العميل / رقم الفاتورة
    _draw_text_right(pdf, "العميل", x + width - 4, y + 3, size=9, color=COLOR_TEXT_GRAY)
    _draw_text_right(pdf, client_name or '—', x + width - 4, y + 8, size=13, color=COLOR_TEXT_DARK, bold=True)

    # فاصل رأسي
    sep_x = x + width * 0.50
    _draw_line(pdf, sep_x, y + 3, sep_x, y + 14, color=COLOR_BORDER, width=0.3)

    _draw_text_left(pdf, "رقم الفاتورة", x + 4, y + 3, size=9, color=COLOR_TEXT_GRAY)
    _draw_text_left(pdf, str(invoice_data.get('invoice_no', '') or '—'), x + 4, y + 8,
                    size=12, color=COLOR_TEXT_DARK, bold=True)

    # فاصل أفقي
    _draw_line(pdf, x + 4, y + 17, x + width - 4, y + 17, color=COLOR_BORDER, width=0.2)

    # الصف الثاني: 4 حقول
    col_w = (width - 8) / 4.0
    fields = [
        ("التاريخ", str(invoice_data.get('date', '') or '—')),
        ("رقم البيان", str(invoice_data.get('statement_no', '') or '—')),
        ("المركز", str(invoice_data.get('center_name', '') or '—')),
        ("عدد القواطر", str(invoice_data.get('qawakir_count', '') or '—')),
    ]
    for i, (label, value) in enumerate(fields):
        cx = x + width - 4 - col_w * (i + 0.5)
        _draw_text_center(pdf, label, cx, y + 19, size=8, color=COLOR_TEXT_GRAY)
        _draw_text_center(pdf, value, cx, y + 24, size=10, color=COLOR_TEXT_DARK, bold=True)
        if i < len(fields) - 1:
            sx = x + width - 4 - col_w * (i + 1)
            _draw_line(pdf, sx, y + 19, sx, y + 28, color=COLOR_BORDER, width=0.2)

    return y + card_h + 2


def _draw_table_header(pdf, x, y, width, headers, widths):
    """رأس الجدول - يرجع (y_after_header, positions)"""
    header_h = 8
    _draw_rect(pdf, x, y, width, header_h, fill_color=COLOR_HEADER)
    _draw_rect(pdf, x, y + header_h, width, 1, fill_color=COLOR_GOLD)

    # حساب المراكز
    x_right = x + width
    positions = []
    for w in widths:
        positions.append(x_right - w / 2)
        x_right -= w

    for i, h in enumerate(headers):
        _draw_text_center(pdf, h, positions[i], y + 2, size=10, color=COLOR_TEXT_LIGHT, bold=True)

    return y + header_h + 1, positions


# ========================================================
#   1. الفاتورة
# ========================================================
def generate_invoice_pdf(invoice_data, client_name, filename=None, ask_open=True):
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = (client_name or "عميل").replace(' ', '_')
        filename = f"فاتورة_{safe_name}_{timestamp}.pdf"
    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(PDF_FOLDER, filename)

    pdf = FPDF(orientation='P', unit='mm', format='A4')
    _setup_pdf(pdf)
    pdf.add_page()

    print_datetime = datetime.now().strftime("%Y-%m-%d  %H:%M")
    page_w = pdf.w

    # الرأس
    y = _draw_header(pdf, "فـاتــورة")
    y += 2

    # بطاقة المعلومات
    margin = 12
    table_x = margin
    table_width = page_w - margin * 2
    y = _draw_info_card(pdf, table_x, y, table_width, invoice_data, client_name)

    items = invoice_data.get('items', []) or []
    drivers = invoice_data.get('drivers', []) or []

    # رأس الجدول
    col_ratios = [0.07, 0.48, 0.29, 0.16]
    col_widths = [table_width * r for r in col_ratios]
    headers = ["م", "البيان / الوصف", "التفاصيل", "المبلغ"]

    y, col_centers = _draw_table_header(pdf, table_x, y, table_width, headers, col_widths)

    # صفوف العناصر
    row_h = 7
    item_index = 0
    for row_idx, item in enumerate(items):
        if isinstance(item, dict):
            desc = item.get('desc', '') or item.get('description', '')
            amount = item.get('amount', 0) or 0
        elif isinstance(item, (tuple, list)):
            desc = item[0] if len(item) > 0 else ''
            amount = item[1] if len(item) > 1 else 0
        else:
            desc, amount = str(item), ''

        # تقسيم النص
        desc_lines = _wrap_text(pdf, desc, 10, col_widths[1] - 3)
        this_row_h = max(row_h, len(desc_lines) * 4.5 + 3)

        if y + this_row_h > pdf.h - 25:
            _draw_footer(pdf, print_datetime)
            pdf.add_page()
            y = _draw_header(pdf, "فـاتــورة (تكملة)")
            y += 4
            y, col_centers = _draw_table_header(pdf, table_x, y, table_width, headers, col_widths)

        # خلفية
        bg = COLOR_BG if row_idx % 2 == 0 else COLOR_CARD
        _draw_rect(pdf, table_x, y, table_width, this_row_h, fill_color=bg)
        _draw_line(pdf, table_x, y + this_row_h, table_x + table_width, y + this_row_h,
                   color=COLOR_LINE, width=0.2)

        item_index += 1
        try:
            amount_str = "{:,.2f}".format(float(amount))
        except (ValueError, TypeError):
            amount_str = str(amount)

        # رقم العنصر
        _draw_text_center(pdf, str(item_index), col_centers[0], y + 2, size=10, color=COLOR_TEXT_DARK)
        # الوصف (متعدد الأسطر)
        for li, line in enumerate(desc_lines):
            _draw_text_right(pdf, line, col_centers[1] + col_widths[1] / 2 - 1.5,
                             y + 2 + li * 4.5, size=10, color=COLOR_TEXT_DARK)
        # التفاصيل (فارغ)
        _draw_text_center(pdf, "", col_centers[2], y + 2, size=10)
        # المبلغ
        _draw_text_center(pdf, amount_str, col_centers[3], y + 2, size=10,
                          color=COLOR_HEADER, bold=True)

        y += this_row_h

    # صفوف السائقين
    if drivers:
        drv_ratios = [0.52, 0.30, 0.18]
        drv_widths = [table_width * r for r in drv_ratios]
        drv_headers = ["نوع البضاعة", "اسم السائق", "رقم اللوحة"]

        # رأس السائقين
        if y + 8 > pdf.h - 25:
            _draw_footer(pdf, print_datetime)
            pdf.add_page()
            y = _draw_header(pdf, "فـاتــورة (تكملة السائقين)")
            y += 4
            y, col_centers = _draw_table_header(pdf, table_x, y, table_width, headers, col_widths)

        _draw_rect(pdf, table_x, y, table_width, 7, fill_color=COLOR_GOLD)
        x_right = table_x + table_width
        drv_centers = []
        for w in drv_widths:
            drv_centers.append(x_right - w / 2)
            x_right -= w
        for i, h in enumerate(drv_headers):
            _draw_text_center(pdf, h, drv_centers[i], y + 1.5, size=10, color=COLOR_HEADER, bold=True)
        y += 7

        # صفوف السائقين
        for idx_d, drv in enumerate(drivers):
            if isinstance(drv, dict):
                d_name = drv.get('driver', '') or '—'
                d_plate = drv.get('plate', '') or '—'
                d_goods = drv.get('goods', '') or '—'
            else:
                d_name = drv[0] if len(drv) > 0 else '—'
                d_plate = drv[1] if len(drv) > 1 else '—'
                d_goods = drv[2] if len(drv) > 2 else '—'

            if y + row_h > pdf.h - 25:
                _draw_footer(pdf, print_datetime)
                pdf.add_page()
                y = _draw_header(pdf, "فـاتــورة (تكملة السائقين)")
                y += 4
                _draw_rect(pdf, table_x, y, table_width, 7, fill_color=COLOR_GOLD)
                for i, h in enumerate(drv_headers):
                    _draw_text_center(pdf, h, drv_centers[i], y + 1.5, size=10, color=COLOR_HEADER, bold=True)
                y += 7

            bg = COLOR_BG if idx_d % 2 == 0 else COLOR_CARD
            _draw_rect(pdf, table_x, y, table_width, row_h, fill_color=bg)
            _draw_line(pdf, table_x, y + row_h, table_x + table_width, y + row_h,
                       color=COLOR_LINE, width=0.2)

            _draw_text_center(pdf, str(d_goods), drv_centers[0], y + 2, size=10, color=COLOR_TEXT_DARK)
            _draw_text_center(pdf, str(d_name), drv_centers[1], y + 2, size=10, color=COLOR_TEXT_DARK)
            _draw_text_center(pdf, str(d_plate), drv_centers[2], y + 2, size=10, color=COLOR_TEXT_DARK)
            y += row_h

    # إجمالي
    total = invoice_data.get('amount', 0) or 0
    if y + 25 > pdf.h - 25:
        _draw_footer(pdf, print_datetime)
        pdf.add_page()
        y = _draw_header(pdf, "ملخص الفاتورة")
        y += 6

    y += 4
    total_h = 14
    _draw_rect(pdf, table_x + 0.5, y - 0.5, table_width, total_h, fill_color=COLOR_LINE)
    _draw_rect(pdf, table_x, y, table_width, total_h, fill_color=COLOR_HEADER,
               border_color=COLOR_GOLD, border_width=0.5)
    _draw_rect(pdf, table_x, y + total_h - 1.5, table_width, 1.5, fill_color=COLOR_GOLD)

    try:
        total_str = "{:,.2f}".format(float(total))
    except (ValueError, TypeError):
        total_str = str(total)

    _draw_text_right(pdf, "الإجمالي الكلي", table_x + table_width - 4, y + 4,
                     size=12, color=COLOR_GOLD_LIGHT, bold=True)
    _draw_text_left(pdf, total_str, table_x + 4, y + 3,
                    size=16, color=COLOR_TEXT_LIGHT, bold=True)
    _draw_text_center(pdf, "فقط لا غير", table_x + table_width / 2, y + 4,
                      size=9, color=COLOR_GOLD_LIGHT)

    y += total_h + 3

    # ملاحظات
    notes_text = invoice_data.get('notes', '')
    if notes_text:
        notes = str(notes_text).strip()
        if notes:
            notes_lines = _wrap_text(pdf, notes, 10, table_width - 25)
            notes_h = max(10, len(notes_lines) * 4.5 + 5)
            if y + notes_h > pdf.h - 20:
                _draw_footer(pdf, print_datetime)
                pdf.add_page()
                y = _draw_header(pdf, "فـاتــورة (تكملة الملاحظات)")
                y += 4

            title_w = 20
            body_w = table_width - title_w - 1
            # عنوان الملاحظات (يمين)
            _draw_rect(pdf, table_x + body_w + 1, y, title_w, notes_h,
                       fill_color=COLOR_GOLD, border_color=COLOR_GOLD, border_width=0.3)
            _draw_text_center(pdf, "ملاحظات", table_x + body_w + 1 + title_w / 2,
                              y + notes_h / 2 - 2, size=10, color=COLOR_HEADER, bold=True)
            # محتوى الملاحظات
            _draw_rect(pdf, table_x, y, body_w, notes_h,
                       fill_color=COLOR_CREAM, border_color=COLOR_GOLD, border_width=0.3)
            for i, line in enumerate(notes_lines):
                _draw_text_right(pdf, line, table_x + body_w - 3,
                                 y + 2 + i * 4.5, size=9, color=COLOR_TEXT_DARK)

    _draw_footer(pdf, print_datetime)
    pdf.output(filepath)

    if ask_open:
        _show_open_dialog(filepath, "تم حفظ الفاتورة")
    return filepath


# ========================================================
#   2. سند القبض
# ========================================================
def generate_receipt_pdf(receipt_data, client_name, filename=None, ask_open=True):
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = (client_name or "عميل").replace(' ', '_')
        filename = f"سند_قبض_{safe_name}_{timestamp}.pdf"
    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(PDF_FOLDER, filename)

    pdf = FPDF(orientation='P', unit='mm', format='A4')
    _setup_pdf(pdf)
    pdf.add_page()

    print_datetime = datetime.now().strftime("%Y-%m-%d  %H:%M")
    page_w = pdf.w
    page_h = pdf.h

    y = _draw_header(pdf, "سـنـد قـبـض")
    y += 6

    # صندوق البيانات
    margin = 14
    box_x = margin
    box_w = page_w - margin * 2
    box_h = 55
    _draw_rect(pdf, box_x, y, box_w, box_h, fill_color=COLOR_CARD,
               border_color=COLOR_GOLD, border_width=0.5)
    _draw_rect(pdf, box_x, y, 1.5, box_h, fill_color=COLOR_GOLD)

    # التاريخ
    _draw_text_right(pdf, "التاريخ:", box_x + box_w - 5, y + 5, size=10, color=COLOR_TEXT_GRAY)
    _draw_text_right(pdf, str(receipt_data.get('date', '') or '—'),
                     box_x + box_w - 25, y + 5, size=11, color=COLOR_TEXT_DARK, bold=True)
    _draw_line(pdf, box_x + 5, y + 12, box_x + box_w - 5, y + 12, color=COLOR_BORDER, width=0.2)

    # اسم العميل
    _draw_text_right(pdf, "اسم العميل:", box_x + box_w - 5, y + 20, size=10, color=COLOR_TEXT_GRAY)
    _draw_text_right(pdf, client_name or '—', box_x + box_w - 30, y + 20, size=14,
                     color=COLOR_TEXT_DARK, bold=True)
    _draw_line(pdf, box_x + 5, y + 30, box_x + box_w - 5, y + 30, color=COLOR_BORDER, width=0.2)

    # البيان
    if receipt_data.get('notes'):
        _draw_text_right(pdf, "البيان:", box_x + box_w - 5, y + 35, size=10, color=COLOR_TEXT_GRAY)
        _draw_text_right(pdf, str(receipt_data['notes']), box_x + box_w - 25, y + 35,
                         size=11, color=COLOR_TEXT_DARK)

    y += box_h + 8

    # المبلغ
    amount = receipt_data.get('amount', 0) or 0
    amount_h = 22
    _draw_rect(pdf, margin, y, page_w - margin * 2, amount_h,
               fill_color=COLOR_HEADER, border_color=COLOR_GOLD, border_width=0.6)
    _draw_rect(pdf, margin, y + amount_h - 1.5, page_w - margin * 2, 1.5, fill_color=COLOR_GOLD)

    _draw_text_right(pdf, "المبلغ المستلم:", page_w - margin - 5, y + 7,
                     size=12, color=COLOR_GOLD_LIGHT, bold=True)
    _draw_text_left(pdf, f"{amount} ريال", margin + 5, y + 6,
                    size=16, color=COLOR_TEXT_LIGHT, bold=True)

    # التوقيعات
    y += amount_h + 20
    _draw_text_center(pdf, "توقيع المستلم", margin + 30, y, size=10, color=COLOR_TEXT_DARK)
    _draw_line(pdf, margin + 5, y + 8, margin + 55, y + 8, color=COLOR_BORDER, width=0.4)

    _draw_text_center(pdf, "توقيع أمين الصندوق", page_w - margin - 30, y, size=10, color=COLOR_TEXT_DARK)
    _draw_line(pdf, page_w - margin - 55, y + 8, page_w - margin - 5, y + 8,
               color=COLOR_BORDER, width=0.4)

    _draw_footer(pdf, print_datetime)
    pdf.output(filepath)

    if ask_open:
        _show_open_dialog(filepath, "تم حفظ السند")
    return filepath


# ========================================================
#   عناصر الكشوفات
# ========================================================
def _draw_statement_header(pdf, title, client_name=None, period_text=None):
    """رأس مبسط للكشوفات - يرجع y الجديد"""
    page_w = pdf.w
    _draw_rect(pdf, 0, 0, page_w, 20, fill_color=COLOR_HEADER)
    _draw_rect(pdf, 0, 20, page_w, 1, fill_color=COLOR_GOLD)
    _draw_logo(pdf, page_w / 2, 10, size=7)
    _draw_text_right(pdf, COMPANY_NAME_AR_LINE1, page_w / 2 - 10, 3, size=11,
                     color=COLOR_TEXT_LIGHT, bold=True)
    _draw_text_right(pdf, COMPANY_NAME_AR_LINE2, page_w / 2 - 10, 10, size=8,
                     color=COLOR_GOLD_LIGHT)
    _draw_text_left(pdf, COMPANY_NAME_EN, page_w / 2 + 10, 3, size=10,
                    color=COLOR_GOLD, bold=True)
    _draw_text_left(pdf, COMPANY_NAME_EN_SUB, page_w / 2 + 10, 10, size=7,
                    color=COLOR_GOLD_LIGHT)
    _draw_text_left(pdf, COMPANY_PHONE_SHORT, 12, 8, size=7, color=COLOR_GOLD_LIGHT)

    # شريط العنوان
    title_y = 22
    _draw_rect(pdf, 0, title_y, page_w, 11, fill_color=COLOR_CARD)
    _draw_line(pdf, 0, title_y, page_w, title_y, color=COLOR_GOLD, width=0.4)
    _draw_line(pdf, 0, title_y + 11, page_w, title_y + 11, color=COLOR_GOLD, width=0.4)

    _draw_text_right(pdf, title, page_w - 14, title_y + 3, size=13,
                     color=COLOR_HEADER, bold=True)
    if client_name:
        _draw_text_right(pdf, "|  " + client_name, page_w - 70, title_y + 4,
                         size=11, color=COLOR_GOLD, bold=True)
    if period_text:
        _draw_text_left(pdf, period_text, 14, title_y + 4, size=9, color=COLOR_TEXT_GRAY)

    return title_y + 11 + 3


def _draw_statement_footer(pdf):
    print_datetime = datetime.now().strftime("%Y-%m-%d  %H:%M")
    page_w = pdf.w
    page_h = pdf.h
    _draw_line(pdf, 10, page_h - 8, page_w - 10, page_h - 8, color=COLOR_GOLD, width=0.4)
    _draw_text_right(pdf, COMPANY_NAME_AR, page_w - 12, page_h - 6, size=7, color=COLOR_TEXT_GRAY)
    _draw_text_center(pdf, COMPANY_PHONE, page_w / 2, page_h - 6, size=7, color=COLOR_TEXT_GRAY)
    _draw_text_left(pdf, "تاريخ الطباعة: " + print_datetime, 12, page_h - 6, size=7, color=COLOR_TEXT_GRAY)


def _safe_opening(opening):
    try:
        return float(opening) if opening is not None else 0.0
    except (TypeError, ValueError):
        return 0.0


# ========================================================
#   3. كشف حساب عميل
# ========================================================
def generate_statement_pdf(client_name, rows, total_invoices, total_receipts,
                            balance, period_text=None, filename=None,
                            opening=None, opening_year=None, ask_open=True):
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = (client_name or "عميل").replace(' ', '_')
        filename = f"كشف_حساب_{safe_name}_{timestamp}.pdf"
    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(PDF_FOLDER, filename)

    opening_val = _safe_opening(opening)
    has_opening = abs(opening_val) > 0.001

    reordered_rows = []
    for row in (rows or []):
        if len(row) >= 7:
            date, doc_no, stmt_no, center, desc, amount, rtype = row[:7]
            reordered_rows.append((date, doc_no, rtype, stmt_no, center, desc, amount))
        else:
            reordered_rows.append(row)
    rows = reordered_rows

    if has_opening:
        year_txt = str(opening_year) if opening_year else ""
        opening_row = ("—", "—", "افتتاحي", "—", "—",
                       f"رصيد افتتاحي (سنة {year_txt})",
                       "{:,.2f}".format(abs(opening_val)))
        rows = [opening_row] + rows

    pdf = FPDF(orientation='P', unit='mm', format='A4')
    _setup_pdf(pdf)
    pdf.add_page()

    y = _draw_statement_header(pdf, "كشف حساب عميل", client_name=client_name,
                                period_text=period_text)

    table_x = 10
    table_width = pdf.w - 20
    col_widths = [table_width * r for r in (0.13, 0.15, 0.11, 0.10, 0.12, 0.27, 0.12)]
    headers = ["التاريخ", "رقم المستند", "النوع", "رقم البيان", "المركز", "التفاصيل", "المبلغ"]

    # رأس الجدول
    header_h = 8
    _draw_rect(pdf, table_x, y, table_width, header_h, fill_color=COLOR_HEADER)
    _draw_rect(pdf, table_x, y + header_h, table_width, 1, fill_color=COLOR_GOLD)

    x_right = table_x + table_width
    col_centers = []
    for w in col_widths:
        col_centers.append(x_right - w / 2)
        x_right -= w

    for i, h in enumerate(headers):
        _draw_text_center(pdf, h, col_centers[i], y + 2, size=9, color=COLOR_TEXT_LIGHT, bold=True)
    y += header_h + 1

    # صفوف
    def new_page(title_text):
        _draw_statement_footer(pdf)
        pdf.add_page()
        yy = _draw_statement_header(pdf, title_text, client_name=client_name,
                                     period_text=period_text)
        _draw_rect(pdf, table_x, yy, table_width, header_h, fill_color=COLOR_HEADER)
        _draw_rect(pdf, table_x, yy + header_h, table_width, 1, fill_color=COLOR_GOLD)
        for i, h in enumerate(headers):
            _draw_text_center(pdf, h, col_centers[i], yy + 2, size=9,
                              color=COLOR_TEXT_LIGHT, bold=True)
        return yy + header_h + 1

    for idx, row in enumerate(rows):
        is_opening = (has_opening and idx == 0)
        details_text = row[5] if len(row) > 5 and row[5] else "—"
        wrapped = _wrap_text(pdf, details_text, 9, col_widths[5] - 3)
        row_h = max(7, len(wrapped) * 4.2 + 3)

        if y + row_h > pdf.h - 16:
            y = new_page("كشف حساب (تكملة)")

        bg = COLOR_GOLD_LIGHT if is_opening else (COLOR_BG if idx % 2 == 0 else COLOR_CARD)
        _draw_rect(pdf, table_x, y, table_width, row_h, fill_color=bg)
        _draw_line(pdf, table_x, y + row_h, table_x + table_width, y + row_h,
                   color=COLOR_LINE, width=0.2)

        # الخلايا
        for i, item in enumerate(row):
            if i == 5:
                continue
            item = item if item not in (None, "") else "—"

            if is_opening:
                color = COLOR_GOLD
            elif i == 2:
                color = COLOR_GREEN if "سند" in str(item) else COLOR_RED
            else:
                color = COLOR_TEXT_DARK

            if i == 6 and isinstance(item, (int, float)):
                item = "{:,.2f}".format(item)

            _draw_text_center(pdf, str(item), col_centers[i], y + 2, size=9, color=color)

        # التفاصيل
        details_x_right = col_centers[5] + col_widths[5] / 2 - 1.5
        details_color = COLOR_GOLD if is_opening else COLOR_TEXT_DARK
        for li, line in enumerate(wrapped):
            _draw_text_right(pdf, line, details_x_right, y + 2 + li * 4.2, size=9, color=details_color)

        y += row_h

    # إطار الجدول
    # (اختياري — يمكن إضافته)

    y += 4

    # ملخص
    if y + 22 > pdf.h - 16:
        y = new_page("ملخص الحساب")
        y += 2

    sum_h = 18
    sum_x = 10
    sum_w = pdf.w - 20
    _draw_rect(pdf, sum_x, y, sum_w, sum_h, fill_color=COLOR_CARD,
               border_color=COLOR_GOLD, border_width=0.5)
    _draw_rect(pdf, sum_x, y, 1.5, sum_h, fill_color=COLOR_GOLD)

    _draw_text_center(pdf, "إجمالي الفواتير", sum_x + sum_w * 0.83, y + 3,
                      size=9, color=COLOR_TEXT_GRAY)
    _draw_text_center(pdf, "{:,.2f} ريال".format(total_invoices),
                      sum_x + sum_w * 0.83, y + 9, size=12, color=COLOR_TEXT_DARK, bold=True)

    _draw_text_center(pdf, "إجمالي السندات", sum_x + sum_w * 0.50, y + 3,
                      size=9, color=COLOR_TEXT_GRAY)
    _draw_text_center(pdf, "{:,.2f} ريال".format(total_receipts),
                      sum_x + sum_w * 0.50, y + 9, size=12, color=COLOR_TEXT_DARK, bold=True)

    if balance > 0:
        status, status_color = f"عليكم: {balance:,.2f}", COLOR_RED
    elif balance < 0:
        status, status_color = f"لكم: {abs(balance):,.2f}", COLOR_GREEN
    else:
        status, status_color = "الحساب متوازن", COLOR_TEXT_DARK

    _draw_text_center(pdf, "الرصيد النهائي", sum_x + sum_w * 0.17, y + 3,
                      size=9, color=COLOR_TEXT_GRAY)
    _draw_text_center(pdf, status, sum_x + sum_w * 0.17, y + 9,
                      size=12, color=status_color, bold=True)

    # فواصل
    _draw_line(pdf, sum_x + sum_w * 0.66, y + 2, sum_x + sum_w * 0.66, y + sum_h - 2,
               color=COLOR_BORDER, width=0.3)
    _draw_line(pdf, sum_x + sum_w * 0.33, y + 2, sum_x + sum_w * 0.33, y + sum_h - 2,
               color=COLOR_BORDER, width=0.3)

    _draw_statement_footer(pdf)
    pdf.output(filepath)

    if ask_open:
        _show_open_dialog(filepath, "تم حفظ كشف الحساب")
    return filepath


# ========================================================
#   4. تقرير الأرصدة
# ========================================================
def generate_balances_pdf(report_data, filename=None, ask_open=True):
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"تقرير_الأرصدة_{timestamp}.pdf"
    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(PDF_FOLDER, filename)

    pdf = FPDF(orientation='L', unit='mm', format='A4')
    _setup_pdf(pdf)
    pdf.add_page()

    print_datetime = datetime.now().strftime("%Y-%m-%d  %H:%M")
    page_w = pdf.w

    # الرأس
    _draw_rect(pdf, 0, 0, page_w, 20, fill_color=COLOR_HEADER)
    _draw_rect(pdf, 0, 20, page_w, 1, fill_color=COLOR_GOLD)
    _draw_logo(pdf, page_w / 2, 10, size=7)
    _draw_text_right(pdf, COMPANY_NAME_AR_LINE1, page_w / 2 - 10, 3, size=11,
                     color=COLOR_TEXT_LIGHT, bold=True)
    _draw_text_right(pdf, COMPANY_NAME_AR_LINE2, page_w / 2 - 10, 10, size=8,
                     color=COLOR_GOLD_LIGHT)
    _draw_text_left(pdf, COMPANY_NAME_EN, page_w / 2 + 10, 3, size=10,
                    color=COLOR_GOLD, bold=True)
    _draw_text_left(pdf, COMPANY_NAME_EN_SUB, page_w / 2 + 10, 10, size=7,
                    color=COLOR_GOLD_LIGHT)
    _draw_text_left(pdf, COMPANY_PHONE_SHORT, 12, 6, size=7, color=COLOR_GOLD_LIGHT)
    _draw_text_left(pdf, "تاريخ الطباعة: " + print_datetime, 12, 12, size=7, color=COLOR_GOLD_LIGHT)

    # العنوان
    title_y = 22
    _draw_rect(pdf, 0, title_y, page_w, 11, fill_color=COLOR_CARD)
    _draw_line(pdf, 0, title_y, page_w, title_y, color=COLOR_GOLD, width=0.4)
    _draw_line(pdf, 0, title_y + 11, page_w, title_y + 11, color=COLOR_GOLD, width=0.4)
    _draw_text_center(pdf, "تقرير الأرصدة", page_w / 2, title_y + 3, size=14,
                      color=COLOR_HEADER, bold=True)

    y = title_y + 14

    table_x = 10
    table_width = page_w - 20
    section_w = table_width / 3.0

    # المواقع
    sec_clients_x = table_x + table_width - section_w
    sec_debtors_x = table_x + table_width - 2 * section_w
    sec_suppliers_x = table_x

    # رؤوس الأقسام
    sec_h = 13
    for x_sec, t1, t2 in [
        (sec_clients_x, "العملاء", "(لك عليهم)"),
        (sec_debtors_x, "المدينون لي", "(ديون شخصية)"),
        (sec_suppliers_x, "الموردون", "(عليّ لهم)"),
    ]:
        _draw_rect(pdf, x_sec, y, section_w, sec_h, fill_color=COLOR_HEADER)
        _draw_rect(pdf, x_sec, y + sec_h, section_w, 1, fill_color=COLOR_GOLD)
        _draw_text_center(pdf, t1, x_sec + section_w / 2, y + 1, size=11,
                          color=COLOR_TEXT_LIGHT, bold=True)
        _draw_text_center(pdf, t2, x_sec + section_w / 2, y + 7, size=8, color=COLOR_GOLD_LIGHT)

    y += sec_h + 1

    # رؤوس الأعمدة الفرعية
    name_w = section_w * 0.50
    debit_w = section_w * 0.25
    credit_w = section_w * 0.25

    col_h = 7

    def _draw_sub_headers(x_section):
        x_name = x_section + section_w - name_w
        x_debit = x_name - debit_w
        x_credit = x_debit - credit_w
        _draw_rect(pdf, x_name, y, name_w, col_h, fill_color=COLOR_CARD,
                   border_color=COLOR_BORDER, border_width=0.2)
        _draw_text_center(pdf, "الاسم", x_name + name_w / 2, y + 1.5, size=9, color=COLOR_HEADER, bold=True)
        _draw_rect(pdf, x_debit, y, debit_w, col_h, fill_color=COLOR_GREEN_BG,
                   border_color=COLOR_BORDER, border_width=0.2)
        _draw_text_center(pdf, "مدين", x_debit + debit_w / 2, y + 1.5, size=9, color=COLOR_GREEN, bold=True)
        _draw_rect(pdf, x_credit, y, credit_w, col_h, fill_color=COLOR_RED_BG,
                   border_color=COLOR_BORDER, border_width=0.2)
        _draw_text_center(pdf, "دائن", x_credit + credit_w / 2, y + 1.5, size=9, color=COLOR_RED, bold=True)
        return x_name, x_debit, x_credit

    cols_clients = _draw_sub_headers(sec_clients_x)
    cols_debtors = _draw_sub_headers(sec_debtors_x)
    cols_suppliers = _draw_sub_headers(sec_suppliers_x)
    y += col_h

    # البيانات
    clients = report_data.get('clients_debit', [])
    debtors = report_data.get('debtors_debit', [])
    suppliers = report_data.get('suppliers_credit', [])
    max_rows = max(len(clients), len(debtors), len(suppliers), 1)

    row_h = 6

    def _draw_row(cols, name, bal, is_supplier, row_idx):
        x_name, x_debit, x_credit = cols
        bg = COLOR_BG if row_idx % 2 == 0 else COLOR_CARD
        _draw_rect(pdf, x_name, y, name_w, row_h, fill_color=bg,
                   border_color=COLOR_BORDER, border_width=0.15)
        if name:
            _draw_text_right(pdf, name, x_name + name_w - 2, y + 1.5, size=8, color=COLOR_TEXT_DARK)
        debit_val = credit_val = 0
        if bal:
            try:
                bal = float(bal)
            except (TypeError, ValueError):
                bal = 0
            if not is_supplier:
                debit_val, credit_val = (bal, 0) if bal > 0 else (0, abs(bal))
            else:
                debit_val, credit_val = (0, bal) if bal > 0 else (abs(bal), 0)
        _draw_rect(pdf, x_debit, y, debit_w, row_h, fill_color=bg,
                   border_color=COLOR_BORDER, border_width=0.15)
        if debit_val > 0:
            _draw_text_center(pdf, "{:,.2f}".format(debit_val), x_debit + debit_w / 2,
                              y + 1.5, size=7, color=COLOR_GREEN)
        _draw_rect(pdf, x_credit, y, credit_w, row_h, fill_color=bg,
                   border_color=COLOR_BORDER, border_width=0.15)
        if credit_val > 0:
            _draw_text_center(pdf, "{:,.2f}".format(credit_val), x_credit + credit_w / 2,
                              y + 1.5, size=7, color=COLOR_RED)

    for i in range(max_rows):
        cl = clients[i] if i < len(clients) else (None, 0)
        db = debtors[i] if i < len(debtors) else (None, 0)
        sp = suppliers[i] if i < len(suppliers) else (None, 0)
        _draw_row(cols_clients, cl[0], cl[1], False, i)
        _draw_row(cols_debtors, db[0], db[1], False, i)
        _draw_row(cols_suppliers, sp[0], sp[1], True, i)
        y += row_h

    # الإجماليات
    total_h = 8

    def _draw_total(cols, items, is_supplier):
        x_name, x_debit, x_credit = cols
        td = tc = 0
        for _, bal in items:
            if not bal:
                continue
            try:
                bal = float(bal)
            except (TypeError, ValueError):
                continue
            if not is_supplier:
                td, tc = (td + bal, tc) if bal > 0 else (td, tc + abs(bal))
            else:
                td, tc = (td + abs(bal), tc) if bal < 0 else (td, tc + bal)
        _draw_rect(pdf, x_name, y, name_w, total_h, fill_color=COLOR_CREAM,
                   border_color=COLOR_GOLD, border_width=0.3)
        _draw_text_center(pdf, "الإجمالي", x_name + name_w / 2, y + 2,
                          size=9, color=COLOR_HEADER, bold=True)
        _draw_rect(pdf, x_debit, y, debit_w, total_h, fill_color=COLOR_CREAM,
                   border_color=COLOR_GOLD, border_width=0.3)
        if td:
            _draw_text_center(pdf, "{:,.2f}".format(td), x_debit + debit_w / 2,
                              y + 2, size=8, color=COLOR_GREEN, bold=True)
        _draw_rect(pdf, x_credit, y, credit_w, total_h, fill_color=COLOR_CREAM,
                   border_color=COLOR_GOLD, border_width=0.3)
        if tc:
            _draw_text_center(pdf, "{:,.2f}".format(tc), x_credit + credit_w / 2,
                              y + 2, size=8, color=COLOR_RED, bold=True)

    _draw_total(cols_clients, clients, False)
    _draw_total(cols_debtors, debtors, False)
    _draw_total(cols_suppliers, suppliers, True)

    y += total_h + 5

    # الملخص
    sum_h = 25
    _draw_rect(pdf, table_x, y, table_width, sum_h, fill_color=COLOR_CARD,
               border_color=COLOR_GOLD, border_width=0.5)
    _draw_rect(pdf, table_x, y + sum_h - 1.5, table_width, 1.5, fill_color=COLOR_GOLD)

    col1_x = table_x + table_width * 0.83
    col2_x = table_x + table_width * 0.50
    col3_x = table_x + table_width * 0.17

    _draw_text_center(pdf, "إجمالي لي", col1_x, y + 4, size=9, color=COLOR_TEXT_GRAY)
    _draw_text_center(pdf, "{:,.2f}".format(report_data.get('total_li', 0)),
                      col1_x, y + 11, size=14, color=COLOR_GREEN, bold=True)

    _draw_text_center(pdf, "إجمالي عليّ", col2_x, y + 4, size=9, color=COLOR_TEXT_GRAY)
    _draw_text_center(pdf, "{:,.2f}".format(report_data.get('total_ali', 0)),
                      col2_x, y + 11, size=14, color=COLOR_RED, bold=True)

    net = report_data.get('net', 0)
    if net > 0:
        net_label, net_color, net_val = "الصافي (لك)", COLOR_GREEN, net
    elif net < 0:
        net_label, net_color, net_val = "الصافي (عليك)", COLOR_RED, abs(net)
    else:
        net_label, net_color, net_val = "الصافي", COLOR_TEXT_DARK, 0

    _draw_text_center(pdf, net_label, col3_x, y + 4, size=9, color=COLOR_TEXT_GRAY)
    _draw_text_center(pdf, "{:,.2f}".format(net_val), col3_x, y + 11, size=14,
                      color=net_color, bold=True)

    _draw_line(pdf, table_x + table_width * 0.33, y + 3,
               table_x + table_width * 0.33, y + sum_h - 3, color=COLOR_BORDER, width=0.3)
    _draw_line(pdf, table_x + table_width * 0.66, y + 3,
               table_x + table_width * 0.66, y + sum_h - 3, color=COLOR_BORDER, width=0.3)

    _draw_footer(pdf, print_datetime)
    pdf.output(filepath)

    if ask_open:
        _show_open_dialog(filepath, "تم حفظ تقرير الأرصدة")
    return filepath


# ========================================================
#   5. كشف حساب مورد
# ========================================================
def generate_supplier_statement_pdf(supplier_name, rows, total_expenses,
                                     total_payments, balance, period_text=None,
                                     filename=None, opening=None, opening_year=None,
                                     ask_open=True):
    return _generate_party_statement(
        "كشف حساب مورد", "كشف_مورد", supplier_name, rows,
        total_expenses, total_payments, balance,
        period_text, filename, opening, opening_year,
        headers=["التاريخ", "رقم المستند", "النوع", "البيان", "مدين (لك)", "دائن (عليك)"],
        summary_labels=("إجمالي المشتريات", "إجمالي المدفوع", "الرصيد"),
        positive_label="عليك", negative_label="لك",
        ask_open=ask_open)


# ========================================================
#   6. كشف حساب مدين لي
# ========================================================
def generate_debtor_statement_pdf(debtor_name, rows, total_debit, total_credit,
                                    balance, period_text=None, filename=None,
                                    opening=None, opening_year=None, ask_open=True):
    return _generate_party_statement(
        "كشف حساب مدين لي", "كشف_مدين", debtor_name, rows,
        total_debit, total_credit, balance,
        period_text, filename, opening, opening_year,
        headers=["التاريخ", "رقم المستند", "النوع", "البيان", "مدين (قرض)", "دائن (سداد)"],
        summary_labels=("إجمالي القروض", "إجمالي السداد", "الرصيد"),
        positive_label="مدين", negative_label="دائن",
        ask_open=ask_open)


def _generate_party_statement(title, file_prefix, party_name, rows,
                               total_debit, total_credit, balance,
                               period_text, filename, opening, opening_year,
                               headers, summary_labels, positive_label, negative_label,
                               ask_open=True):
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = (party_name or "طرف").replace(' ', '_')
        filename = f"{file_prefix}_{safe_name}_{timestamp}.pdf"
    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(PDF_FOLDER, filename)

    opening_val = _safe_opening(opening)
    has_opening = abs(opening_val) > 0.001

    rows = list(rows or [])
    if has_opening:
        year_txt = str(opening_year) if opening_year else ""
        opening_row = ("—", "—", "افتتاحي", f"رصيد افتتاحي (سنة {year_txt})",
                       opening_val if opening_val > 0 else 0,
                       abs(opening_val) if opening_val < 0 else 0)
        rows = [opening_row] + rows

    pdf = FPDF(orientation='P', unit='mm', format='A4')
    _setup_pdf(pdf)
    pdf.add_page()

    y = _draw_statement_header(pdf, title, client_name=party_name, period_text=period_text)

    table_x = 10
    table_width = pdf.w - 20
    col_widths = [table_width * r for r in (0.14, 0.16, 0.14, 0.30, 0.13, 0.13)]

    header_h = 8
    _draw_rect(pdf, table_x, y, table_width, header_h, fill_color=COLOR_HEADER)
    _draw_rect(pdf, table_x, y + header_h, table_width, 1, fill_color=COLOR_GOLD)

    x_right = table_x + table_width
    col_centers = []
    for w in col_widths:
        col_centers.append(x_right - w / 2)
        x_right -= w
    for i, h in enumerate(headers):
        _draw_text_center(pdf, h, col_centers[i], y + 2, size=9, color=COLOR_TEXT_LIGHT, bold=True)
    y += header_h + 1

    def new_page():
        _draw_statement_footer(pdf)
        pdf.add_page()
        yy = _draw_statement_header(pdf, title + " (تكملة)",
                                     client_name=party_name, period_text=period_text)
        _draw_rect(pdf, table_x, yy, table_width, header_h, fill_color=COLOR_HEADER)
        _draw_rect(pdf, table_x, yy + header_h, table_width, 1, fill_color=COLOR_GOLD)
        for i, h in enumerate(headers):
            _draw_text_center(pdf, h, col_centers[i], yy + 2, size=9,
                              color=COLOR_TEXT_LIGHT, bold=True)
        return yy + header_h + 1

    for idx, row in enumerate(rows):
        is_opening = (has_opening and idx == 0)
        vals = list(row) + ["—"] * max(0, 6 - len(row))
        date, doc_no, ttype, desc, debit, credit = vals[:6]

        desc_lines = _wrap_text(pdf, str(desc), 9, col_widths[3] - 3)
        row_h = max(7, len(desc_lines) * 4.2 + 3)

        if y + row_h > pdf.h - 16:
            y = new_page()

        bg = COLOR_GOLD_LIGHT if is_opening else (COLOR_BG if idx % 2 == 0 else COLOR_CARD)
        _draw_rect(pdf, table_x, y, table_width, row_h, fill_color=bg)
        _draw_line(pdf, table_x, y + row_h, table_x + table_width, y + row_h,
                   color=COLOR_LINE, width=0.2)

        debit_str = "{:,.2f}".format(debit) if debit else "—"
        credit_str = "{:,.2f}".format(credit) if credit else "—"

        values = [
            (str(date or '—'), COLOR_GOLD if is_opening else COLOR_TEXT_DARK),
            (str(doc_no or '—'), COLOR_GOLD if is_opening else COLOR_TEXT_DARK),
            (str(ttype or '—'), COLOR_GOLD if is_opening else COLOR_TEXT_DARK),
            None,  # desc - يتم رسمه بشكل منفصل
            (debit_str, COLOR_GOLD if is_opening else COLOR_RED),
            (credit_str, COLOR_GOLD if is_opening else COLOR_GREEN),
        ]

        for i, (val, color) in enumerate(values):
            if i == 3:
                continue
            _draw_text_center(pdf, str(val), col_centers[i], y + 2, size=9, color=color)

        # البيان (متعدد الأسطر)
        desc_x_right = col_centers[3] + col_widths[3] / 2 - 1.5
        for li, line in enumerate(desc_lines):
            _draw_text_right(pdf, line, desc_x_right, y + 2 + li * 4.2,
                             size=9, color=COLOR_GOLD if is_opening else COLOR_TEXT_DARK)

        y += row_h

    y += 4
    if y + 22 > pdf.h - 16:
        y = new_page()
        y += 2

    sum_h = 18
    sum_x = 10
    sum_w = pdf.w - 20
    _draw_rect(pdf, sum_x, y, sum_w, sum_h, fill_color=COLOR_CARD,
               border_color=COLOR_GOLD, border_width=0.5)
    _draw_rect(pdf, sum_x, y, 1.5, sum_h, fill_color=COLOR_GOLD)

    _draw_text_center(pdf, summary_labels[0], sum_x + sum_w * 0.83, y + 3,
                      size=9, color=COLOR_TEXT_GRAY)
    _draw_text_center(pdf, "{:,.2f} ريال".format(total_debit),
                      sum_x + sum_w * 0.83, y + 9, size=12, color=COLOR_RED, bold=True)

    _draw_text_center(pdf, summary_labels[1], sum_x + sum_w * 0.50, y + 3,
                      size=9, color=COLOR_TEXT_GRAY)
    _draw_text_center(pdf, "{:,.2f} ريال".format(total_credit),
                      sum_x + sum_w * 0.50, y + 9, size=12, color=COLOR_GREEN, bold=True)

    if balance > 0:
        status, sc = f"{positive_label}: {balance:,.2f}", COLOR_RED
    elif balance < 0:
        status, sc = f"{negative_label}: {abs(balance):,.2f}", COLOR_GREEN
    else:
        status, sc = "الحساب متوازن", COLOR_TEXT_DARK

    _draw_text_center(pdf, summary_labels[2], sum_x + sum_w * 0.17, y + 3,
                      size=9, color=COLOR_TEXT_GRAY)
    _draw_text_center(pdf, status, sum_x + sum_w * 0.17, y + 9,
                      size=12, color=sc, bold=True)

    _draw_line(pdf, sum_x + sum_w * 0.66, y + 2, sum_x + sum_w * 0.66, y + sum_h - 2,
               color=COLOR_BORDER, width=0.3)
    _draw_line(pdf, sum_x + sum_w * 0.33, y + 2, sum_x + sum_w * 0.33, y + sum_h - 2,
               color=COLOR_BORDER, width=0.3)

    _draw_statement_footer(pdf)
    pdf.output(filepath)

    if ask_open:
        _show_open_dialog(filepath, "تم حفظ الكشف")
    return filepath
