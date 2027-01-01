# -*- coding: utf-8 -*-
import os
from datetime import datetime

import arabic_reshaper
from bidi.algorithm import get_display

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4, landscape

# ═══════════════════════════════════════════════════════════
#   بيانات الشركة (قيم افتراضية — تُحدَّث من DB عند التوليد)
# ═══════════════════════════════════════════════════════════
COMPANY_NAME_AR = "النبيل لخدمات الشحن والتخليص الجمركي"
COMPANY_NAME_AR_SHORT = "النبيل للشحن والتخليص"
COMPANY_NAME_AR_LINE1 = "النبيل لخدمات الشحن"
COMPANY_NAME_AR_LINE2 = "والتخليص الجمركي"
COMPANY_NAME_EN = "AL-NABEEL"
COMPANY_NAME_EN_SUB = "Shipping & Customs Clearance"
COMPANY_PHONE = "هاتف: 777400606  |  730200033"
COMPANY_PHONE_SHORT = "777400606 | 730200033"


def _refresh_company_data():
    """يُحدّث المتغيرات العامة من قاعدة البيانات (يُستدعى عند التوليد فقط)"""
    global COMPANY_NAME_AR, COMPANY_NAME_AR_SHORT
    global COMPANY_NAME_AR_LINE1, COMPANY_NAME_AR_LINE2
    global COMPANY_NAME_EN, COMPANY_NAME_EN_SUB
    global COMPANY_PHONE, COMPANY_PHONE_SHORT
    try:
        import database as db
        COMPANY_NAME_AR = db.get_setting('company_name_ar', COMPANY_NAME_AR)
        COMPANY_NAME_AR_SHORT = db.get_setting('company_name_ar_short', COMPANY_NAME_AR_SHORT)
        COMPANY_NAME_AR_LINE1 = db.get_setting('company_name_ar_line1', COMPANY_NAME_AR_LINE1)
        COMPANY_NAME_AR_LINE2 = db.get_setting('company_name_ar_line2', COMPANY_NAME_AR_LINE2)
        COMPANY_NAME_EN = db.get_setting('company_name_en', COMPANY_NAME_EN)
        COMPANY_NAME_EN_SUB = db.get_setting('company_name_en_sub', COMPANY_NAME_EN_SUB)
        COMPANY_PHONE = db.get_setting('company_phone', COMPANY_PHONE)
        COMPANY_PHONE_SHORT = db.get_setting('company_phone_short', COMPANY_PHONE_SHORT)
    except Exception as e:
        print("⚠️ تعذر تحديث بيانات الشركة:", e)


# ═══════════════════════════════════════════════════════════
#   مسار الخط (يُحسب عند الحاجة — وليس عند الاستيراد)
# ═══════════════════════════════════════════════════════════
FONT_PATH = None
FONT_BOLD_PATH = None


def _get_pdf_font(bold=False):
    from kivy.resources import resource_find
    target = 'fonts/Amiri-Bold.ttf' if bold else 'fonts/Amiri-Regular.ttf'
    try:
        p = resource_find(target)
        if p and os.path.exists(p):
            return p
    except Exception:
        pass
    base = os.path.dirname(os.path.abspath(__file__))
    local_p = os.path.join(base, target)
    if os.path.exists(local_p):
        return local_p
    for sys_font in (
        '/system/fonts/NotoNaskhArabic-Bold.ttf' if bold else '/system/fonts/NotoNaskhArabic-Regular.ttf',
        '/system/fonts/NotoNaskhArabic-Regular.ttf',
        '/system/fonts/DroidNaskh-Regular.ttf',
    ):
        if os.path.exists(sys_font):
            return sys_font
    return None


def _ensure_fonts():
    """يحسب مسار الخط مرة واحدة عند أول استخدام"""
    global FONT_PATH, FONT_BOLD_PATH
    if FONT_PATH is None:
        FONT_PATH = _get_pdf_font(bold=False)
    if FONT_BOLD_PATH is None:
        FONT_BOLD_PATH = _get_pdf_font(bold=True) or FONT_PATH


# ═══════════════════════════════════════════════════════════
#   مجلد حفظ PDF (يُحسب عند الحاجة — وليس عند الاستيراد)
# ═══════════════════════════════════════════════════════════
PDF_FOLDER = None


def _get_pdf_folder():
    """يعيد مجلد حفظ PDF (يُنشئه إن لم يكن موجوداً)"""
    global PDF_FOLDER
    if PDF_FOLDER:
        try:
            os.makedirs(PDF_FOLDER, exist_ok=True)
            return PDF_FOLDER
        except Exception:
            PDF_FOLDER = None

    candidates = []
    # 1) بجانب قاعدة البيانات (مثالي لتوحيد الملفات)
    try:
        import database as db
        db._init_paths()
        if db.DB_FOLDER:
            candidates.append(os.path.join(db.DB_FOLDER, "الفواتير"))
    except Exception as e:
        print("⚠️ تعذر تحديد مجلد PDF من DB:", e)

    # 2) المسار العام (إن كانت الصلاحية ممنوحة)
    candidates.append("/storage/emulated/0/الفواتير")

    # 3) تخزين التطبيق الخاص
    try:
        from android.storage import app_storage_path
        candidates.append(os.path.join(app_storage_path(), "الفواتير"))
    except Exception:
        pass

    # 4) بجانب ملفات البرنامج (سطح المكتب)
    try:
        candidates.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "الفواتير"))
    except Exception:
        pass

    for folder in candidates:
        try:
            os.makedirs(folder, exist_ok=True)
            test_file = os.path.join(folder, ".write_test")
            with open(test_file, "w") as f:
                f.write("ok")
            os.remove(test_file)
            PDF_FOLDER = folder
            print("📁 PDF_FOLDER =", PDF_FOLDER)
            return PDF_FOLDER
        except Exception:
            continue

    # ملاذ أخير
    PDF_FOLDER = os.getcwd()
    return PDF_FOLDER


# ═══════════════════════════════════════════════════════════
#   تسجيل الخط العربي
# ═══════════════════════════════════════════════════════════
def register_font():
    _ensure_fonts()
    try:
        if FONT_PATH:
            pdfmetrics.registerFont(TTFont('Amiri', FONT_PATH))
        if FONT_BOLD_PATH and FONT_BOLD_PATH != FONT_PATH:
            try:
                pdfmetrics.registerFont(TTFont('Amiri-Bold', FONT_BOLD_PATH))
            except Exception:
                pass
        return True
    except Exception as e:
        print("خطأ في تسجيل الخط:", e)
        return False


# ═══════════════════════════════════════════════════════════
#   دالة التعريب
# ═══════════════════════════════════════════════════════════
def ar_pdf(text):
    if not text:
        return ""
    try:
        return get_display(arabic_reshaper.reshape(str(text)))
    except Exception:
        return str(text)


# ═══════════════════════════════════════════════════════════
#   الألوان — نصوص hex (تُحوَّل عند الاستخدام إن لزم)
#   ⚠️ مهم: لا نستدعي HexColor هنا لتفادي انهيار الاستيراد
# ═══════════════════════════════════════════════════════════
COLOR_BG = '#F8FAFC'
COLOR_CARD = '#EEF2F7'
COLOR_BORDER = '#B8C4D4'
COLOR_HEADER = '#0F2C4C'
COLOR_TEXT_DARK = '#0F2C4C'
COLOR_TEXT_GRAY = '#5A6B7D'
COLOR_TEXT_LIGHT = '#FFFFFF'
COLOR_GOLD = '#C9A227'
COLOR_GOLD_LIGHT = '#E8D9A8'
COLOR_RED = '#C0392B'
COLOR_GREEN = '#1E8449'
COLOR_LINE = '#D6DEE8'


def _color(c):
    """يحوّل hex string إلى HexColor عند الحاجة"""
    if isinstance(c, str):
        return HexColor(c)
    return c


# ═══════════════════════════════════════════════════════════
#   دوال مساعدة
# ═══════════════════════════════════════════════════════════
def draw_text_right(c, text, x, y, font='Amiri', size=12, color=COLOR_TEXT_DARK):
    c.setFont(font, size)
    c.setFillColor(_color(color))
    c.drawRightString(x, y, ar_pdf(text))


def draw_text_left(c, text, x, y, font='Amiri', size=12, color=COLOR_TEXT_DARK):
    c.setFont(font, size)
    c.setFillColor(_color(color))
    c.drawString(x, y, ar_pdf(text))


def draw_text_center(c, text, x, y, font='Amiri', size=12, color=COLOR_TEXT_DARK):
    c.setFont(font, size)
    c.setFillColor(_color(color))
    c.drawCentredString(x, y, ar_pdf(text))


def draw_rect(c, x, y, width, height, fill_color=None, border_color=None, border_width=1):
    if fill_color:
        c.setFillColor(_color(fill_color))
        c.rect(x, y, width, height, fill=1, stroke=0)
    if border_color:
        c.setStrokeColor(_color(border_color))
        c.setLineWidth(border_width)
        c.rect(x, y, width, height, fill=0, stroke=1)


def draw_line(c, x1, y1, x2, y2, color=COLOR_LINE, width=1):
    c.setStrokeColor(_color(color))
    c.setLineWidth(width)
    c.line(x1, y1, x2, y2)


def wrap_text(text, font_name, font_size, max_width):
    if not text:
        return [""]
    text = str(text)
    words = text.split()
    lines = []
    current_line = ""
    for word in words:
        test_line = current_line + " " + word if current_line else word
        width = pdfmetrics.stringWidth(ar_pdf(test_line), font_name, font_size)
        if width <= max_width:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)
            current_line = word
    if current_line:
        lines.append(current_line)
    return lines


# ═══════════════════════════════════════════════════════════
#   شعار الشركة
# ═══════════════════════════════════════════════════════════
def draw_logo(c, cx, cy, size=22):
    c.setFillColor(_color(COLOR_GOLD))
    c.setStrokeColor(_color(COLOR_HEADER))
    c.setLineWidth(1.5)
    c.circle(cx, cy, size, fill=1, stroke=1)
    c.setFillColor(_color(COLOR_TEXT_LIGHT))
    c.setFont('Amiri', 22)
    c.drawCentredString(cx, cy - 8, ar_pdf("ن"))


# ═══════════════════════════════════════════════════════════
#   رأس الصفحة الكامل
# ═══════════════════════════════════════════════════════════
def draw_header(c, width, height, title):
    header_height = 78
    draw_rect(c, 0, height - header_height, width, header_height,
              fill_color=COLOR_HEADER)
    draw_rect(c, 0, height - header_height - 3, width, 3,
              fill_color=COLOR_GOLD)
    draw_logo(c, width / 2, height - 40, size=22)
    draw_text_right(c, COMPANY_NAME_AR_LINE1,
                    width / 2 - 38, height - 32,
                    size=17, color=COLOR_TEXT_LIGHT)
    draw_text_right(c, COMPANY_NAME_AR_LINE2,
                    width / 2 - 38, height - 52,
                    size=12, color=COLOR_GOLD_LIGHT)
    draw_text_left(c, COMPANY_NAME_EN,
                   width / 2 + 38, height - 32,
                   size=15, color=COLOR_GOLD)
    draw_text_left(c, COMPANY_NAME_EN_SUB,
                   width / 2 + 38, height - 52,
                   size=11, color=COLOR_GOLD_LIGHT)
    title_y = height - header_height - 3
    title_height = 32
    draw_rect(c, 0, title_y - title_height, width, title_height,
              fill_color=COLOR_CARD)
    draw_line(c, 0, title_y, width, title_y, color=COLOR_GOLD, width=1)
    draw_line(c, 0, title_y - title_height, width, title_y - title_height,
              color=COLOR_GOLD, width=1)
    draw_text_center(c, title, width / 2, title_y - title_height + 10,
                     size=18, color=COLOR_HEADER)
    return title_y - title_height - 12


# ═══════════════════════════════════════════════════════════
#   تذييل الصفحة
# ═══════════════════════════════════════════════════════════
def draw_footer(c, width, print_datetime=None):
    if print_datetime is None:
        print_datetime = datetime.now().strftime("%Y-%m-%d  %H:%M")
    draw_line(c, 40, 44, width - 40, 44, color=COLOR_GOLD, width=1)
    draw_text_center(c, COMPANY_NAME_AR,
                     width / 2, 30, size=11, color=COLOR_TEXT_GRAY)
    draw_text_center(c, COMPANY_PHONE,
                     width / 2, 16, size=10, color=COLOR_TEXT_GRAY)
    draw_text_left(c, "تاريخ الطباعة: " + print_datetime,
                   40, 16, size=9, color=COLOR_TEXT_GRAY)


# ═══════════════════════════════════════════════════════════
#   بطاقة معلومات الفاتورة
# ═══════════════════════════════════════════════════════════
def draw_unified_info_card(c, x, y_top, width, invoice_data, client_name):
    card_height = 72
    card_y = y_top - card_height
    draw_rect(c, x, card_y, width, card_height,
              fill_color=COLOR_CARD, border_color=COLOR_GOLD, border_width=1.2)
    draw_rect(c, x + width - 4, card_y, 4, card_height, fill_color=COLOR_GOLD)
    line1_y = card_y + card_height - 22
    right_x = x + width - 16
    draw_text_right(c, "العميل", right_x, line1_y + 8,
                    size=10, color=COLOR_TEXT_GRAY)
    draw_text_right(c, client_name or '—', right_x, line1_y - 12,
                    size=17, color=COLOR_TEXT_DARK)
    sep_x = x + width * 0.50
    draw_line(c, sep_x, line1_y - 16, sep_x, line1_y + 14,
              color=COLOR_BORDER, width=0.5)
    left_x = x + 16
    inv_no = str(invoice_data.get('invoice_no', '') or '—')
    draw_text_left(c, "رقم الفاتورة", left_x, line1_y + 8,
                   size=10, color=COLOR_TEXT_GRAY)
    draw_text_left(c, inv_no, left_x, line1_y - 12,
                   size=15, color=COLOR_TEXT_DARK)
    mid_sep_y = card_y + 30
    draw_line(c, x + 12, mid_sep_y, x + width - 16, mid_sep_y,
              color=COLOR_BORDER, width=0.4)
    line2_label_y = card_y + 16
    line2_value_y = card_y + 4
    col_w = (width - 28) / 4.0
    fields = [
        ("التاريخ", str(invoice_data.get('date', '') or '—')),
        ("رقم البيان", str(invoice_data.get('statement_no', '') or '—')),
        ("المركز", str(invoice_data.get('center_name', '') or '—')),
        ("عدد القواطر", str(invoice_data.get('qawakir_count', '') or '—')),
    ]
    for i, (label, value) in enumerate(fields):
        center_x = x + width - 16 - (col_w * (i + 0.5))
        draw_text_center(c, label, center_x, line2_label_y,
                         size=10, color=COLOR_TEXT_GRAY)
        draw_text_center(c, value, center_x, line2_value_y,
                         size=13, color=COLOR_TEXT_DARK)
        if i < len(fields) - 1:
            sep_x = x + width - 16 - (col_w * (i + 1))
            draw_line(c, sep_x, card_y + 4, sep_x, card_y + 26,
                      color=COLOR_BORDER, width=0.3)
    return card_y - 8


def draw_compact_table_header(c, x, y_top, width, headers, widths, height=26):
    header_y = y_top - height
    draw_rect(c, x, header_y, width, height, fill_color=COLOR_HEADER)
    draw_rect(c, x, header_y - 2.5, width, 2.5, fill_color=COLOR_GOLD)
    x_right = x + width
    positions = []
    for w in widths:
        positions.append(x_right - w / 2)
        x_right -= w
    for i, h in enumerate(headers):
        draw_text_center(c, h, positions[i], header_y + 8,
                         size=12, color=COLOR_TEXT_LIGHT)
    return header_y, positions


# ═══════════════════════════════════════════════════════════
#   1. الفاتورة
# ═══════════════════════════════════════════════════════════
def generate_invoice_pdf(invoice_data, client_name, filename=None):
    register_font()
    _refresh_company_data()

    print_datetime = datetime.now().strftime("%Y-%m-%d  %H:%M")
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = (client_name or "عميل").replace(' ', '_')
        filename = "فاتورة_{}_{}.pdf".format(safe_name, timestamp)
    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(_get_pdf_folder(), filename)

    c = canvas.Canvas(filepath, pagesize=A4)
    width, height = A4

    margin = 28
    table_x = margin
    table_width = width - margin * 2
    row_h = 26
    header_h = 26

    current_y = draw_header(c, width, height, "فـاتــورة")
    current_y -= 6
    current_y = draw_unified_info_card(
        c, table_x, current_y, table_width, invoice_data, client_name)

    items = invoice_data.get('items', []) or []
    drivers = invoice_data.get('drivers', []) or []

    col_ratios = [0.07, 0.48, 0.29, 0.16]
    col_widths = [table_width * r for r in col_ratios]
    headers = ["م", "البيان / الوصف", "التفاصيل", "المبلغ"]

    current_y -= 4

    if current_y - header_h < 200:
        draw_footer(c, width, print_datetime)
        c.showPage()
        current_y = draw_header(c, width, height, "فـاتــورة (تكملة)")
        current_y -= 12

    header_y, col_centers = draw_compact_table_header(
        c, table_x, current_y, table_width, headers, col_widths, header_h)
    current_y = header_y
    table_top = header_y + header_h

    item_index = 0
    row_index = 0

    for idx, item in enumerate(items):
        if isinstance(item, dict):
            desc = item.get('desc', '') or item.get('description', '')
            amount = item.get('amount', 0) or 0
        elif isinstance(item, (tuple, list)):
            desc = item[0] if len(item) > 0 else ''
            amount = item[1] if len(item) > 1 else 0
        else:
            desc, amount = str(item), ''

        if current_y - row_h < 200:
            c.setStrokeColor(_color(COLOR_BORDER))
            c.setLineWidth(0.8)
            c.rect(table_x, current_y, table_width,
                   table_top - current_y, fill=0, stroke=1)
            draw_footer(c, width, print_datetime)
            c.showPage()
            current_y = draw_header(c, width, height, "فـاتــورة (تكملة)")
            current_y -= 12
            header_y, col_centers = draw_compact_table_header(
                c, table_x, current_y, table_width, headers, col_widths,
                header_h)
            current_y = header_y
            table_top = header_y + header_h

        current_y -= row_h
        row_y = current_y
        bg = COLOR_BG if row_index % 2 == 0 else COLOR_CARD
        draw_rect(c, table_x, row_y, table_width, row_h, fill_color=bg)
        draw_line(c, table_x, row_y, table_x + table_width, row_y,
                  color=COLOR_LINE, width=0.3)

        item_index += 1
        row_index += 1

        try:
            amount_str = "{:,.2f}".format(float(amount))
        except (ValueError, TypeError):
            amount_str = str(amount)

        row_data = [str(item_index), str(desc), "", amount_str]
        for i, val in enumerate(row_data):
            color = COLOR_HEADER if i == 3 else COLOR_TEXT_DARK
            draw_text_center(c, val, col_centers[i], row_y + 8,
                             size=12, color=color)

    if drivers:
        drv_ratios = [0.52, 0.30, 0.18]
        drv_widths = [table_width * r for r in drv_ratios]
        drv_headers = ["نوع البضاعة", "اسم السائق", "رقم اللوحة"]

        def draw_drivers_header(y_top):
            hy = y_top - row_h
            draw_rect(c, table_x, hy, table_width, row_h,
                      fill_color=COLOR_GOLD)
            draw_rect(c, table_x, hy - 2, table_width, 2,
                      fill_color=COLOR_HEADER)
            x_right = table_x + table_width
            centers = []
            for w in drv_widths:
                centers.append(x_right - w / 2)
                x_right -= w
            for i, h in enumerate(drv_headers):
                draw_text_center(c, h, centers[i], hy + 8,
                                 size=12, color=COLOR_HEADER)
            x_sep = table_x + table_width
            for i in range(len(drv_widths) - 1):
                x_sep -= drv_widths[i]
                draw_line(c, x_sep, hy + 3, x_sep, hy + row_h - 3,
                          color=COLOR_HEADER, width=0.8)
            return hy, centers

        if current_y - row_h < 200:
            c.setStrokeColor(_color(COLOR_BORDER))
            c.setLineWidth(0.8)
            c.rect(table_x, current_y, table_width,
                   table_top - current_y, fill=0, stroke=1)
            draw_footer(c, width, print_datetime)
            c.showPage()
            current_y = draw_header(c, width, height,
                                    "فـاتــورة (تكملة السائقين)")
            current_y -= 12
            header_y, col_centers = draw_compact_table_header(
                c, table_x, current_y, table_width, headers, col_widths,
                header_h)
            current_y = header_y
            table_top = header_y + header_h

        current_y, drv_centers = draw_drivers_header(current_y)

        for idx_d, drv in enumerate(drivers):
            if current_y - row_h < 200:
                c.setStrokeColor(_color(COLOR_BORDER))
                c.setLineWidth(0.8)
                c.rect(table_x, current_y, table_width,
                       table_top - current_y, fill=0, stroke=1)
                draw_footer(c, width, print_datetime)
                c.showPage()
                current_y = draw_header(c, width, height,
                                        "فـاتــورة (تكملة السائقين)")
                current_y -= 12
                header_y, col_centers = draw_compact_table_header(
                    c, table_x, current_y, table_width, headers, col_widths,
                    header_h)
                current_y = header_y
                table_top = header_y + header_h
                current_y, drv_centers = draw_drivers_header(current_y)

            if isinstance(drv, dict):
                d_name = drv.get('driver', '') or '—'
                d_plate = drv.get('plate', '') or '—'
                d_goods = drv.get('goods', '') or '—'
            else:
                d_name = drv[0] if len(drv) > 0 else '—'
                d_plate = drv[1] if len(drv) > 1 else '—'
                d_goods = drv[2] if len(drv) > 2 else '—'

            current_y -= row_h
            row_y = current_y
            bg = COLOR_BG if idx_d % 2 == 0 else COLOR_CARD
            draw_rect(c, table_x, row_y, table_width, row_h, fill_color=bg)
            draw_line(c, table_x, row_y, table_x + table_width, row_y,
                      color=COLOR_LINE, width=0.3)
            row_data = [str(d_goods), str(d_name), str(d_plate)]
            for i, val in enumerate(row_data):
                draw_text_center(c, val, drv_centers[i], row_y + 8,
                                 size=12, color=COLOR_TEXT_DARK)
            x_sep = table_x + table_width
            for i in range(len(drv_widths) - 1):
                x_sep -= drv_widths[i]
                draw_line(c, x_sep, row_y, x_sep, row_y + row_h,
                          color=COLOR_BORDER, width=0.4)

    total = invoice_data.get('amount', 0) or 0

    if current_y - 70 < 100:
        draw_footer(c, width, print_datetime)
        c.showPage()
        current_y = draw_header(c, width, height, "ملخص الفاتورة")
        current_y -= 20

    current_y -= 10
    total_h = 42
    total_y = current_y - total_h
    draw_rect(c, table_x + 2, total_y - 2, table_width, total_h,
              fill_color=COLOR_LINE)
    draw_rect(c, table_x, total_y, table_width, total_h,
              fill_color=COLOR_HEADER, border_color=COLOR_GOLD,
              border_width=1.2)
    draw_rect(c, table_x, total_y + total_h - 3.5, table_width, 3.5,
              fill_color=COLOR_GOLD)

    try:
        total_str = "{:,.2f}".format(float(total))
    except (ValueError, TypeError):
        total_str = str(total)

    draw_text_right(c, "الإجمالي الكلي",
                    table_x + table_width - 20, total_y + 15,
                    size=15, color=COLOR_GOLD_LIGHT)
    draw_text_left(c, total_str,
                   table_x + 20, total_y + 12,
                   size=22, color=COLOR_TEXT_LIGHT)
    draw_text_center(c, "فقط لا غير",
                     table_x + table_width / 2, total_y + 15,
                     size=11, color=COLOR_GOLD_LIGHT)

    notes_text = invoice_data.get('notes', '')
    if notes_text:
        notes = str(notes_text).strip()
        if notes:
            current_y = total_y - 8
            max_chars = 100
            notes_lines = [notes[i:i + max_chars]
                           for i in range(0, len(notes), max_chars)]
            line_h = 15
            notes_h = max(28, len(notes_lines) * line_h + 12)
            if current_y - notes_h < 60:
                draw_footer(c, width, print_datetime)
                c.showPage()
                current_y = draw_header(c, width, height,
                                        "فـاتــورة (تكملة الملاحظات)")
                current_y -= 20
            notes_y = current_y - notes_h
            title_w = 68
            body_w = table_width - title_w - 2
            draw_rect(c, table_x + body_w + 2, notes_y,
                      title_w, notes_h,
                      fill_color=COLOR_GOLD, border_color=COLOR_GOLD,
                      border_width=0.6)
            draw_text_center(c, "ملاحظات",
                             table_x + body_w + 2 + title_w / 2,
                             notes_y + notes_h / 2 - 5,
                             size=12, color=COLOR_HEADER)
            draw_rect(c, table_x, notes_y, body_w, notes_h,
                      fill_color='#FFF9E6',
                      border_color=COLOR_GOLD, border_width=0.6)
            for i, line in enumerate(notes_lines):
                ly = notes_y + notes_h - 15 - (i * line_h)
                draw_text_right(c, line, table_x + body_w - 12,
                                ly, size=11, color=COLOR_TEXT_DARK)

    draw_footer(c, width, print_datetime)
    c.showPage()
    c.save()
    return filepath


# ═══════════════════════════════════════════════════════════
#   2. سند القبض
# ═══════════════════════════════════════════════════════════
def generate_receipt_pdf(receipt_data, client_name, filename=None):
    register_font()
    _refresh_company_data()

    print_datetime = datetime.now().strftime("%Y-%m-%d  %H:%M")
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = (client_name or "عميل").replace(' ', '_')
        filename = "سند_قبض_{}_{}.pdf".format(safe_name, timestamp)
    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(_get_pdf_folder(), filename)

    c = canvas.Canvas(filepath, pagesize=A4)
    width, height = A4

    y = draw_header(c, width, height, "سـنـد قـبـض")
    y -= 15
    box_height = 155
    box_y = y - box_height
    draw_rect(c, 40, box_y, width - 80, box_height,
              fill_color=COLOR_CARD, border_color=COLOR_GOLD, border_width=1.2)
    draw_rect(c, width - 43, box_y, 3, box_height, fill_color=COLOR_GOLD)

    draw_text_right(c, "التاريخ:",
                    width - 55, box_y + box_height - 22,
                    size=12, color=COLOR_TEXT_GRAY)
    draw_text_right(c, str(receipt_data.get('date', '') or '—'),
                    width - 110, box_y + box_height - 22,
                    size=13, color=COLOR_TEXT_DARK)
    draw_line(c, 55, box_y + box_height - 36,
              width - 55, box_y + box_height - 36,
              color=COLOR_BORDER, width=0.6)
    draw_text_right(c, "اسم العميل:",
                    width - 55, box_y + box_height - 66,
                    size=12, color=COLOR_TEXT_GRAY)
    draw_text_right(c, client_name,
                    width - 140, box_y + box_height - 66,
                    size=16, color=COLOR_TEXT_DARK)
    draw_line(c, 55, box_y + box_height - 86,
              width - 55, box_y + box_height - 86,
              color=COLOR_BORDER, width=0.6)
    if receipt_data.get('notes'):
        draw_text_right(c, "البيان:",
                        width - 55, box_y + 28,
                        size=12, color=COLOR_TEXT_GRAY)
        draw_text_right(c, str(receipt_data['notes']),
                        width - 110, box_y + 28,
                        size=13, color=COLOR_TEXT_DARK)

    amount = receipt_data.get('amount', 0) or 0
    amount_y = box_y - 35
    draw_rect(c, 40, amount_y, width - 80, 68,
              fill_color=COLOR_HEADER, border_color=COLOR_GOLD, border_width=1.5)
    draw_rect(c, 40, amount_y + 64, width - 80, 4, fill_color=COLOR_GOLD)
    draw_text_right(c, "المبلغ المستلم:",
                    width - 60, amount_y + 26,
                    size=14, color=COLOR_GOLD_LIGHT)
    draw_text_left(c, "{} ريال".format(amount),
                   60, amount_y + 20,
                   size=22, color=COLOR_TEXT_LIGHT)

    sig_y = amount_y - 75
    draw_text_center(c, "توقيع المستلم", 150, sig_y,
                     size=12, color=COLOR_TEXT_DARK)
    draw_line(c, 80, sig_y - 14, 220, sig_y - 14, color=COLOR_BORDER, width=1)
    draw_text_center(c, "توقيع أمين الصندوق", width - 150, sig_y,
                     size=12, color=COLOR_TEXT_DARK)
    draw_line(c, width - 220, sig_y - 14, width - 80, sig_y - 14,
              color=COLOR_BORDER, width=1)

    draw_footer(c, width, print_datetime)
    c.showPage()
    c.save()
    return filepath


# ═══════════════════════════════════════════════════════════
#   عناصر مشتركة لكشوف الحساب
# ═══════════════════════════════════════════════════════════
def draw_statement_header_simple(c, width, height, title,
                                  client_name=None, period_text=None):
    header_height = 58
    draw_rect(c, 0, height - header_height, width, header_height,
              fill_color=COLOR_HEADER)
    draw_rect(c, 0, height - header_height - 2, width, 2,
              fill_color=COLOR_GOLD)
    draw_logo(c, width / 2, height - 29, size=17)
    draw_text_right(c, COMPANY_NAME_AR_LINE1,
                    width / 2 - 28, height - 22,
                    size=14, color=COLOR_TEXT_LIGHT)
    draw_text_right(c, COMPANY_NAME_AR_LINE2,
                    width / 2 - 28, height - 40,
                    size=10, color=COLOR_GOLD_LIGHT)
    draw_text_left(c, COMPANY_NAME_EN,
                   width / 2 + 28, height - 22,
                   size=12, color=COLOR_GOLD)
    draw_text_left(c, COMPANY_NAME_EN_SUB,
                   width / 2 + 28, height - 40,
                   size=9, color=COLOR_GOLD_LIGHT)
    draw_text_left(c, COMPANY_PHONE_SHORT,
                   45, height - 30, size=9, color=COLOR_GOLD_LIGHT)

    title_y = height - header_height - 2
    title_height = 32
    draw_rect(c, 0, title_y - title_height, width, title_height,
              fill_color=COLOR_CARD)
    draw_line(c, 0, title_y, width, title_y, color=COLOR_GOLD, width=1)
    draw_line(c, 0, title_y - title_height, width, title_y - title_height,
              color=COLOR_GOLD, width=1)
    draw_text_right(c, title, width - 45, title_y - 20,
                    size=17, color=COLOR_HEADER)
    if client_name:
        draw_text_right(c, "|  " + client_name,
                        width - 210, title_y - 20,
                        size=15, color=COLOR_GOLD)
    if period_text:
        draw_text_left(c, period_text, 45, title_y - 20,
                       size=11, color=COLOR_TEXT_GRAY)
    return title_y - title_height - 8


def draw_statement_footer(c, width):
    print_datetime = datetime.now().strftime("%Y-%m-%d  %H:%M")
    draw_line(c, 30, 26, width - 30, 26, color=COLOR_GOLD, width=0.8)
    draw_text_right(c, COMPANY_NAME_AR,
                    width - 35, 13, size=9, color=COLOR_TEXT_GRAY)
    draw_text_center(c, COMPANY_PHONE,
                     width / 2, 13, size=9, color=COLOR_TEXT_GRAY)
    draw_text_left(c, "تاريخ الطباعة: " + print_datetime,
                   35, 13, size=8, color=COLOR_TEXT_GRAY)


def _safe_opening(opening):
    try:
        return float(opening) if opening is not None else 0.0
    except (TypeError, ValueError):
        return 0.0


# ═══════════════════════════════════════════════════════════
#   3. كشف حساب عميل
# ═══════════════════════════════════════════════════════════
def generate_statement_pdf(client_name, rows, total_invoices, total_receipts,
                            balance, period_text=None, filename=None,
                            opening=None, opening_year=None):
    register_font()
    _refresh_company_data()

    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = (client_name or "عميل").replace(' ', '_')
        filename = "كشف_حساب_{}_{}.pdf".format(safe_name, timestamp)

    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(_get_pdf_folder(), filename)

    c = canvas.Canvas(filepath, pagesize=A4)
    width, height = A4

    opening_val = _safe_opening(opening)
    has_opening = abs(opening_val) > 0.001

    reordered_rows = []
    for row in rows:
        if len(row) >= 7:
            date, doc_no, stmt_no, center, desc, amount, rtype = row[:7]
            reordered_rows.append((date, doc_no, rtype, stmt_no,
                                   center, desc, amount))
        else:
            reordered_rows.append(row)
    rows = reordered_rows

    if has_opening:
        year_txt = str(opening_year) if opening_year else ""
        opening_row = (
            "—", "—", "افتتاحي", "—", "—",
            "رصيد افتتاحي (سنة {})".format(year_txt),
            "{:,.2f}".format(abs(opening_val)),
        )
        rows = [opening_row] + list(rows)

    y = draw_statement_header_simple(c, width, height, "كشف حساب عميل",
                                     client_name=client_name,
                                     period_text=period_text)

    table_x = 30
    table_width = width - 60
    header_height = 30

    col_widths = [
        table_width * 0.13,
        table_width * 0.15,
        table_width * 0.11,
        table_width * 0.10,
        table_width * 0.12,
        table_width * 0.27,
        table_width * 0.12,
    ]
    headers = ["التاريخ", "رقم المستند", "النوع",
               "رقم البيان", "المركز", "التفاصيل", "المبلغ"]

    x_right = table_x + table_width
    col_positions = []
    for w in col_widths:
        col_center = x_right - w / 2
        col_positions.append((x_right, col_center, w))
        x_right -= w

    def draw_table_header(y_top):
        header_y = y_top - header_height
        draw_rect(c, table_x, header_y, table_width, header_height,
                  fill_color=COLOR_HEADER)
        draw_rect(c, table_x, header_y - 2.5, table_width, 2.5,
                  fill_color=COLOR_GOLD)
        for i, h in enumerate(headers):
            _, col_center, _ = col_positions[i]
            draw_text_center(c, h, col_center, header_y + 10,
                             size=11, color=COLOR_TEXT_LIGHT)
        return header_y

    header_y = draw_table_header(y)
    current_y = header_y

    def new_page(title_text):
        draw_statement_footer(c, width)
        c.showPage()
        hy = draw_statement_header_simple(c, width, height, title_text,
                                           client_name=client_name,
                                           period_text=period_text)
        return draw_table_header(hy)

    for idx, row in enumerate(rows):
        is_opening_row = (has_opening and idx == 0)

        details_text = row[5] if len(row) > 5 and row[5] else "—"
        wrapped_lines = wrap_text(details_text, 'Amiri', 10,
                                   col_widths[5] - 8)
        line_height = 13
        row_height = max(26, len(wrapped_lines) * line_height + 12)

        if current_y - row_height < 100:
            header_y = new_page("كشف حساب (تكملة)")
            current_y = header_y

        current_y -= row_height
        row_y = current_y

        if is_opening_row:
            bg = COLOR_GOLD_LIGHT
        else:
            bg = COLOR_BG if idx % 2 == 0 else COLOR_CARD
        draw_rect(c, table_x, row_y, table_width, row_height, fill_color=bg)
        draw_line(c, table_x, row_y, table_x + table_width, row_y,
                  color=COLOR_LINE, width=0.3)

        for i, item in enumerate(row):
            if i == 5:
                continue
            if item is None or item == "":
                item = "—"
            _, col_center, _ = col_positions[i]
            if is_opening_row:
                color = COLOR_GOLD
            elif i == 2:
                color = COLOR_GREEN if "سند" in str(item) else COLOR_RED
            else:
                color = COLOR_TEXT_DARK
            if i == 6 and isinstance(item, (int, float)):
                item = "{:,.2f}".format(item)
            text_y = row_y + (row_height / 2) - 4
            draw_text_center(c, str(item), col_center, text_y,
                             size=10, color=color)

        _, details_col_center, details_w = col_positions[5]
        details_x = details_col_center + (details_w / 2) - 4
        start_y = row_y + row_height - 15

        details_color = COLOR_GOLD if is_opening_row else COLOR_TEXT_DARK
        for i, line in enumerate(wrapped_lines):
            ly = start_y - (i * line_height)
            draw_text_right(c, line, details_x, ly,
                            size=10, color=details_color)

    c.setStrokeColor(_color(COLOR_BORDER))
    c.setLineWidth(0.8)
    c.rect(table_x, current_y, table_width,
           header_y + header_height - current_y, fill=0, stroke=1)

    current_y -= 15

    if current_y - 80 < 50:
        header_y = new_page("ملخص الحساب")
        current_y = header_y - 15

    summary_height = 58
    summary_y = current_y - summary_height
    summary_x = 30
    summary_width = width - 60

    draw_rect(c, summary_x, summary_y, summary_width, summary_height,
              fill_color=COLOR_CARD, border_color=COLOR_GOLD,
              border_width=1.2)
    draw_rect(c, summary_x + summary_width - 3, summary_y, 3,
              summary_height, fill_color=COLOR_GOLD)

    mid1 = summary_x + summary_width * 0.66
    mid2 = summary_x + summary_width * 0.33

    draw_text_center(c, "إجمالي الفواتير",
                     summary_x + summary_width * 0.83, summary_y + 38,
                     size=11, color=COLOR_TEXT_GRAY)
    draw_text_center(c, "{:,.2f} ريال".format(total_invoices),
                     summary_x + summary_width * 0.83, summary_y + 14,
                     size=15, color=COLOR_TEXT_DARK)

    draw_text_center(c, "إجمالي السندات",
                     summary_x + summary_width * 0.50, summary_y + 38,
                     size=11, color=COLOR_TEXT_GRAY)
    draw_text_center(c, "{:,.2f} ريال".format(total_receipts),
                     summary_x + summary_width * 0.50, summary_y + 14,
                     size=15, color=COLOR_TEXT_DARK)

    if balance > 0:
        status = "عليكم: {:,.2f}".format(balance)
        status_color = COLOR_RED
    elif balance < 0:
        status = "لكم: {:,.2f}".format(abs(balance))
        status_color = COLOR_GREEN
    else:
        status = "الحساب متوازن"
        status_color = COLOR_TEXT_DARK

    draw_text_center(c, "الرصيد النهائي",
                     summary_x + summary_width * 0.17, summary_y + 38,
                     size=11, color=COLOR_TEXT_GRAY)
    draw_text_center(c, status,
                     summary_x + summary_width * 0.17, summary_y + 14,
                     size=15, color=status_color)

    c.setStrokeColor(_color(COLOR_BORDER))
    c.setLineWidth(0.5)
    c.line(mid1, summary_y + 8, mid1, summary_y + summary_height - 8)
    c.line(mid2, summary_y + 8, mid2, summary_y + summary_height - 8)

    draw_statement_footer(c, width)
    c.showPage()
    c.save()
    return filepath


# ═══════════════════════════════════════════════════════════
#   4. تقرير الأرصدة
# ═══════════════════════════════════════════════════════════
def generate_balances_pdf(report_data, filename=None):
    register_font()
    _refresh_company_data()
    print_datetime = datetime.now().strftime("%Y-%m-%d  %H:%M")

    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = "تقرير_الأرصدة_{}.pdf".format(timestamp)

    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(_get_pdf_folder(), filename)

    c = canvas.Canvas(filepath, pagesize=landscape(A4))
    width, height = landscape(A4)

    header_height = 58
    draw_rect(c, 0, height - header_height, width, header_height,
              fill_color=COLOR_HEADER)
    draw_rect(c, 0, height - header_height - 2, width, 2,
              fill_color=COLOR_GOLD)
    draw_logo(c, width / 2, height - 29, size=17)
    draw_text_right(c, COMPANY_NAME_AR_LINE1,
                    width / 2 - 28, height - 22,
                    size=14, color=COLOR_TEXT_LIGHT)
    draw_text_right(c, COMPANY_NAME_AR_LINE2,
                    width / 2 - 28, height - 40,
                    size=10, color=COLOR_GOLD_LIGHT)
    draw_text_left(c, COMPANY_NAME_EN,
                   width / 2 + 28, height - 22,
                   size=12, color=COLOR_GOLD)
    draw_text_left(c, COMPANY_NAME_EN_SUB,
                   width / 2 + 28, height - 40,
                   size=9, color=COLOR_GOLD_LIGHT)
    draw_text_left(c, COMPANY_PHONE_SHORT,
                   45, height - 22, size=9, color=COLOR_GOLD_LIGHT)
    draw_text_left(c, "تاريخ الطباعة: " + print_datetime,
                   45, height - 40, size=9, color=COLOR_GOLD_LIGHT)

    title_y = height - header_height - 2
    title_height = 32
    draw_rect(c, 0, title_y - title_height, width, title_height,
              fill_color=COLOR_CARD)
    draw_line(c, 0, title_y, width, title_y, color=COLOR_GOLD, width=1)
    draw_line(c, 0, title_y - title_height, width, title_y - title_height,
              color=COLOR_GOLD, width=1)
    draw_text_center(c, "تقرير الأرصدة",
                     width / 2, title_y - title_height + 10,
                     size=18, color=COLOR_HEADER)

    y = title_y - title_height - 8

    table_x = 30
    table_width = width - 60
    section_w = table_width / 3.0

    name_ratio = 0.50
    debit_ratio = 0.25
    credit_ratio = 0.25

    name_w = section_w * name_ratio
    debit_w = section_w * debit_ratio
    credit_w = section_w * credit_ratio

    sec_clients_x = table_x + table_width - section_w
    sec_debtors_x = table_x + table_width - 2 * section_w
    sec_suppliers_x = table_x

    section_header_h = 38
    col_header_h = 28
    y_sec = y - section_header_h

    draw_rect(c, sec_clients_x, y_sec, section_w, section_header_h,
              fill_color=COLOR_HEADER)
    draw_rect(c, sec_clients_x, y_sec - 2, section_w, 2, fill_color=COLOR_GOLD)
    draw_text_center(c, "العملاء",
                     sec_clients_x + section_w / 2, y_sec + 22,
                     size=14, color=COLOR_TEXT_LIGHT)
    draw_text_center(c, "(لك عليهم)",
                     sec_clients_x + section_w / 2, y_sec + 8,
                     size=10, color=COLOR_GOLD_LIGHT)

    draw_rect(c, sec_debtors_x, y_sec, section_w, section_header_h,
              fill_color=COLOR_HEADER)
    draw_rect(c, sec_debtors_x, y_sec - 2, section_w, 2, fill_color=COLOR_GOLD)
    draw_text_center(c, "المدينون لي",
                     sec_debtors_x + section_w / 2, y_sec + 22,
                     size=14, color=COLOR_TEXT_LIGHT)
    draw_text_center(c, "(ديون شخصية)",
                     sec_debtors_x + section_w / 2, y_sec + 8,
                     size=10, color=COLOR_GOLD_LIGHT)

    draw_rect(c, sec_suppliers_x, y_sec, section_w, section_header_h,
              fill_color=COLOR_HEADER)
    draw_rect(c, sec_suppliers_x, y_sec - 2, section_w, 2, fill_color=COLOR_GOLD)
    draw_text_center(c, "الموردون",
                     sec_suppliers_x + section_w / 2, y_sec + 22,
                     size=14, color=COLOR_TEXT_LIGHT)
    draw_text_center(c, "(عليّ لهم)",
                     sec_suppliers_x + section_w / 2, y_sec + 8,
                     size=10, color=COLOR_GOLD_LIGHT)

    y_col = y_sec - col_header_h

    def draw_sub_headers(x_section):
        x_name = x_section + section_w - name_w
        x_debit = x_name - debit_w
        x_credit = x_debit - credit_w
        draw_rect(c, x_name, y_col, name_w, col_header_h,
                  fill_color=COLOR_CARD, border_color=COLOR_BORDER,
                  border_width=0.6)
        draw_text_center(c, "الاسم",
                         x_name + name_w / 2, y_col + 9,
                         size=11, color=COLOR_HEADER)
        draw_rect(c, x_debit, y_col, debit_w, col_header_h,
                  fill_color='#E8F5E9', border_color=COLOR_BORDER,
                  border_width=0.6)
        draw_text_center(c, "مدين",
                         x_debit + debit_w / 2, y_col + 9,
                         size=11, color=COLOR_GREEN)
        draw_rect(c, x_credit, y_col, credit_w, col_header_h,
                  fill_color='#FFEBEE', border_color=COLOR_BORDER,
                  border_width=0.6)
        draw_text_center(c, "دائن",
                         x_credit + credit_w / 2, y_col + 9,
                         size=11, color=COLOR_RED)
        return x_name, x_debit, x_credit

    cols_clients = draw_sub_headers(sec_clients_x)
    cols_debtors = draw_sub_headers(sec_debtors_x)
    cols_suppliers = draw_sub_headers(sec_suppliers_x)

    y = y_col

    row_h = 28
    max_rows = max(len(report_data['clients_debit']),
                   len(report_data['debtors_debit']),
                   len(report_data['suppliers_credit']),
                   1)

    def draw_section_row(x_section, cols, name, bal, is_supplier, row_index):
        x_name, x_debit, x_credit = cols
        bg = COLOR_BG if row_index % 2 == 0 else COLOR_CARD
        draw_rect(c, x_name, y - row_h, name_w, row_h,
                  fill_color=bg, border_color=COLOR_BORDER, border_width=0.5)
        if name:
            draw_text_right(c, name,
                            x_name + name_w - 6, y - row_h + 9,
                            size=10, color=COLOR_TEXT_DARK)
        if bal is None or bal == 0:
            debit_val = 0
            credit_val = 0
        elif not is_supplier:
            if bal > 0:
                debit_val = bal
                credit_val = 0
            else:
                debit_val = 0
                credit_val = abs(bal)
        else:
            if bal > 0:
                debit_val = 0
                credit_val = bal
            else:
                debit_val = abs(bal)
                credit_val = 0
        draw_rect(c, x_debit, y - row_h, debit_w, row_h,
                  fill_color=bg, border_color=COLOR_BORDER, border_width=0.5)
        if debit_val > 0:
            try:
                v = "{:,.2f}".format(debit_val)
            except Exception:
                v = str(debit_val)
            draw_text_center(c, v, x_debit + debit_w / 2, y - row_h + 9,
                             size=9, color=COLOR_GREEN)
        draw_rect(c, x_credit, y - row_h, credit_w, row_h,
                  fill_color=bg, border_color=COLOR_BORDER, border_width=0.5)
        if credit_val > 0:
            try:
                v = "{:,.2f}".format(credit_val)
            except Exception:
                v = str(credit_val)
            draw_text_center(c, v, x_credit + credit_w / 2, y - row_h + 9,
                             size=9, color=COLOR_RED)

    for i in range(max_rows):
        if i < len(report_data['clients_debit']):
            n, b = report_data['clients_debit'][i]
            draw_section_row(sec_clients_x, cols_clients, n, b, False, i)
        else:
            draw_section_row(sec_clients_x, cols_clients, None, 0, False, i)
        if i < len(report_data['debtors_debit']):
            n, b = report_data['debtors_debit'][i]
            draw_section_row(sec_debtors_x, cols_debtors, n, b, False, i)
        else:
            draw_section_row(sec_debtors_x, cols_debtors, None, 0, False, i)
        if i < len(report_data['suppliers_credit']):
            n, b = report_data['suppliers_credit'][i]
            draw_section_row(sec_suppliers_x, cols_suppliers, n, b, True, i)
        else:
            draw_section_row(sec_suppliers_x, cols_suppliers, None, 0, True, i)
        y -= row_h

    total_row_h = 32
    y_total = y - total_row_h

    def draw_section_total(x_section, cols, items, is_supplier):
        x_name, x_debit, x_credit = cols
        total_debit = 0
        total_credit = 0
        for _, bal in items:
            if bal is None or bal == 0:
                continue
            if not is_supplier:
                if bal > 0:
                    total_debit += bal
                else:
                    total_credit += abs(bal)
            else:
                if bal > 0:
                    total_credit += bal
                else:
                    total_debit += abs(bal)
        bg = '#FFF9E6'
        draw_rect(c, x_name, y_total, name_w, total_row_h,
                  fill_color=bg, border_color=COLOR_GOLD, border_width=0.8)
        draw_text_center(c, "الإجمالي",
                         x_name + name_w / 2, y_total + 10,
                         size=11, color=COLOR_HEADER)
        draw_rect(c, x_debit, y_total, debit_w, total_row_h,
                  fill_color=bg, border_color=COLOR_GOLD, border_width=0.8)
        if total_debit > 0:
            try:
                v = "{:,.2f}".format(total_debit)
            except Exception:
                v = str(total_debit)
            draw_text_center(c, v, x_debit + debit_w / 2, y_total + 10,
                             size=10, color=COLOR_GREEN)
        draw_rect(c, x_credit, y_total, credit_w, total_row_h,
                  fill_color=bg, border_color=COLOR_GOLD, border_width=0.8)
        if total_credit > 0:
            try:
                v = "{:,.2f}".format(total_credit)
            except Exception:
                v = str(total_credit)
            draw_text_center(c, v, x_credit + credit_w / 2, y_total + 10,
                             size=10, color=COLOR_RED)

    draw_section_total(sec_clients_x, cols_clients,
                       report_data['clients_debit'], False)
    draw_section_total(sec_debtors_x, cols_debtors,
                       report_data['debtors_debit'], False)
    draw_section_total(sec_suppliers_x, cols_suppliers,
                       report_data['suppliers_credit'], True)

    y = y_total - 25

    summary_h = 75
    summary_y = y - summary_h
    if summary_y < 60:
        draw_footer(c, width, print_datetime)
        c.showPage()
        y = draw_header(c, width, height, "تقرير الأرصدة (تكملة)")
        summary_y = y - summary_h - 15

    draw_rect(c, table_x, summary_y, table_width, summary_h,
              fill_color=COLOR_CARD, border_color=COLOR_GOLD,
              border_width=1.2)
    draw_rect(c, table_x, summary_y + summary_h - 3, table_width, 3,
              fill_color=COLOR_GOLD)

    col1_x = table_x + table_width * 0.83
    col2_x = table_x + table_width * 0.50
    col3_x = table_x + table_width * 0.17

    draw_text_center(c, "إجمالي لي",
                     col1_x, summary_y + 50,
                     size=11, color=COLOR_TEXT_GRAY)
    draw_text_center(c, "{:,.2f}".format(report_data['total_li']),
                     col1_x, summary_y + 22,
                     size=17, color=COLOR_GREEN)

    draw_text_center(c, "إجمالي عليّ",
                     col2_x, summary_y + 50,
                     size=11, color=COLOR_TEXT_GRAY)
    draw_text_center(c, "{:,.2f}".format(report_data['total_ali']),
                     col2_x, summary_y + 22,
                     size=17, color=COLOR_RED)

    net = report_data['net']
    if net > 0:
        net_label = "الصافي (لك)"
        net_color = COLOR_GREEN
    elif net < 0:
        net_label = "الصافي (عليك)"
        net_color = COLOR_RED
        net = abs(net)
    else:
        net_label = "الصافي"
        net_color = COLOR_TEXT_DARK

    draw_text_center(c, net_label,
                     col3_x, summary_y + 50,
                     size=11, color=COLOR_TEXT_GRAY)
    draw_text_center(c, "{:,.2f}".format(net),
                     col3_x, summary_y + 22,
                     size=17, color=net_color)

    sep1_x = table_x + table_width * 0.33
    sep2_x = table_x + table_width * 0.66
    draw_line(c, sep1_x, summary_y + 10, sep1_x, summary_y + summary_h - 10,
              color=COLOR_BORDER, width=0.5)
    draw_line(c, sep2_x, summary_y + 10, sep2_x, summary_y + summary_h - 10,
              color=COLOR_BORDER, width=0.5)

    draw_footer(c, width, print_datetime)
    c.showPage()
    c.save()
    return filepath


# ═══════════════════════════════════════════════════════════
#   5. كشف حساب مورد
# ═══════════════════════════════════════════════════════════
def generate_supplier_statement_pdf(supplier_name, rows,
                                     total_expenses, total_payments,
                                     balance, period_text=None,
                                     filename=None,
                                     opening=None, opening_year=None):
    register_font()
    _refresh_company_data()

    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = (supplier_name or "مورد").replace(' ', '_')
        filename = "كشف_مورد_{}_{}.pdf".format(safe_name, timestamp)

    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(_get_pdf_folder(), filename)

    c = canvas.Canvas(filepath, pagesize=A4)
    width, height = A4

    opening_val = _safe_opening(opening)
    has_opening = abs(opening_val) > 0.001

    if has_opening:
        year_txt = str(opening_year) if opening_year else ""
        opening_row = (
            "—", "—", "افتتاحي",
            "رصيد افتتاحي (سنة {})".format(year_txt),
            opening_val if opening_val > 0 else 0,
            abs(opening_val) if opening_val < 0 else 0,
        )
        rows = [opening_row] + list(rows)

    y = draw_statement_header_simple(c, width, height, "كشف حساب مورد",
                                     client_name=supplier_name,
                                     period_text=period_text)

    table_x = 30
    table_width = width - 60
    header_height = 30

    col_widths = [
        table_width * 0.14,
        table_width * 0.16,
        table_width * 0.14,
        table_width * 0.30,
        table_width * 0.13,
        table_width * 0.13,
    ]
    headers = ["التاريخ", "رقم المستند", "النوع",
               "البيان", "مدين (لك)", "دائن (عليك)"]

    x_right = table_x + table_width
    col_positions = []
    for w in col_widths:
        col_center = x_right - w / 2
        col_positions.append((x_right, col_center, w))
        x_right -= w

    def draw_table_header(y_top):
        header_y = y_top - header_height
        draw_rect(c, table_x, header_y, table_width, header_height,
                  fill_color=COLOR_HEADER)
        draw_rect(c, table_x, header_y - 2.5, table_width, 2.5,
                  fill_color=COLOR_GOLD)
        for i, h in enumerate(headers):
            _, col_center, _ = col_positions[i]
            draw_text_center(c, h, col_center, header_y + 10,
                             size=11, color=COLOR_TEXT_LIGHT)
        return header_y

    header_y = draw_table_header(y)
    current_y = header_y

    def new_page():
        draw_statement_footer(c, width)
        c.showPage()
        hy = draw_statement_header_simple(c, width, height,
                                           "كشف حساب مورد (تكملة)",
                                           client_name=supplier_name,
                                           period_text=period_text)
        return draw_table_header(hy)

    for idx, row in enumerate(rows):
        is_opening_row = (has_opening and idx == 0)

        date, doc_no, ttype, desc, debit, credit = row

        wrapped_lines = wrap_text(desc, 'Amiri', 10, col_widths[3] - 8)
        line_height = 13
        row_height = max(26, len(wrapped_lines) * line_height + 12)

        if current_y - row_height < 100:
            header_y = new_page()
            current_y = header_y

        current_y -= row_height
        row_y = current_y

        if is_opening_row:
            bg = COLOR_GOLD_LIGHT
        else:
            bg = COLOR_BG if idx % 2 == 0 else COLOR_CARD
        draw_rect(c, table_x, row_y, table_width, row_height, fill_color=bg)
        draw_line(c, table_x, row_y, table_x + table_width, row_y,
                  color=COLOR_LINE, width=0.3)

        values = [
            str(date or '—'),
            str(doc_no or '—'),
            str(ttype or '—'),
            None,
            "{:,.2f}".format(debit) if debit else "—",
            "{:,.2f}".format(credit) if credit else "—",
        ]

        for i, val in enumerate(values):
            if i == 3:
                continue
            _, col_center, _ = col_positions[i]
            if is_opening_row:
                color = COLOR_GOLD
            elif i == 4 and debit:
                color = COLOR_RED
            elif i == 5 and credit:
                color = COLOR_GREEN
            else:
                color = COLOR_TEXT_DARK
            text_y = row_y + (row_height / 2) - 4
            draw_text_center(c, str(val), col_center, text_y,
                             size=10, color=color)

        _, details_col_center, details_w = col_positions[3]
        details_x = details_col_center + (details_w / 2) - 4
        start_y = row_y + row_height - 15
        details_color = COLOR_GOLD if is_opening_row else COLOR_TEXT_DARK
        for i, line in enumerate(wrapped_lines):
            ly = start_y - (i * line_height)
            draw_text_right(c, line, details_x, ly,
                            size=10, color=details_color)

    c.setStrokeColor(_color(COLOR_BORDER))
    c.setLineWidth(0.8)
    c.rect(table_x, current_y, table_width,
           header_y + header_height - current_y, fill=0, stroke=1)

    current_y -= 15

    if current_y - 80 < 50:
        header_y = new_page()
        current_y = header_y - 15

    summary_height = 58
    summary_y = current_y - summary_height
    summary_x = 30
    summary_width = width - 60

    draw_rect(c, summary_x, summary_y, summary_width, summary_height,
              fill_color=COLOR_CARD, border_color=COLOR_GOLD, border_width=1.2)
    draw_rect(c, summary_x + summary_width - 3, summary_y, 3, summary_height,
              fill_color=COLOR_GOLD)

    mid1 = summary_x + summary_width * 0.66
    mid2 = summary_x + summary_width * 0.33

    draw_text_center(c, "إجمالي المشتريات",
                     summary_x + summary_width * 0.83, summary_y + 38,
                     size=11, color=COLOR_TEXT_GRAY)
    draw_text_center(c, "{:,.2f} ريال".format(total_expenses),
                     summary_x + summary_width * 0.83, summary_y + 14,
                     size=15, color=COLOR_RED)

    draw_text_center(c, "إجمالي المدفوع",
                     summary_x + summary_width * 0.50, summary_y + 38,
                     size=11, color=COLOR_TEXT_GRAY)
    draw_text_center(c, "{:,.2f} ريال".format(total_payments),
                     summary_x + summary_width * 0.50, summary_y + 14,
                     size=15, color=COLOR_GREEN)

    if balance > 0:
        status = "عليك: {:,.2f}".format(balance)
        status_color = COLOR_RED
    elif balance < 0:
        status = "لك: {:,.2f}".format(abs(balance))
        status_color = COLOR_GREEN
    else:
        status = "الحساب متوازن"
        status_color = COLOR_TEXT_DARK

    draw_text_center(c, "الرصيد",
                     summary_x + summary_width * 0.17, summary_y + 38,
                     size=11, color=COLOR_TEXT_GRAY)
    draw_text_center(c, status,
                     summary_x + summary_width * 0.17, summary_y + 14,
                     size=15, color=status_color)

    c.setStrokeColor(_color(COLOR_BORDER))
    c.setLineWidth(0.5)
    c.line(mid1, summary_y + 8, mid1, summary_y + summary_height - 8)
    c.line(mid2, summary_y + 8, mid2, summary_y + summary_height - 8)

    draw_statement_footer(c, width)
    c.showPage()
    c.save()
    return filepath


# ═══════════════════════════════════════════════════════════
#   6. كشف حساب مدين لي
# ═══════════════════════════════════════════════════════════
def generate_debtor_statement_pdf(debtor_name, rows,
                                    total_debit, total_credit,
                                    balance, period_text=None,
                                    filename=None,
                                    opening=None, opening_year=None):
    register_font()
    _refresh_company_data()

    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = (debtor_name or "مدين").replace(' ', '_')
        filename = "كشف_مدين_{}_{}.pdf".format(safe_name, timestamp)

    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(_get_pdf_folder(), filename)

    c = canvas.Canvas(filepath, pagesize=A4)
    width, height = A4

    opening_val = _safe_opening(opening)
    has_opening = abs(opening_val) > 0.001

    if has_opening:
        year_txt = str(opening_year) if opening_year else ""
        opening_row = (
            "—", "—", "افتتاحي",
            "رصيد افتتاحي (سنة {})".format(year_txt),
            opening_val if opening_val > 0 else 0,
            abs(opening_val) if opening_val < 0 else 0,
        )
        rows = [opening_row] + list(rows)

    y = draw_statement_header_simple(c, width, height, "كشف حساب مدين لي",
                                     client_name=debtor_name,
                                     period_text=period_text)

    table_x = 30
    table_width = width - 60
    header_height = 30

    col_widths = [
        table_width * 0.14,
        table_width * 0.16,
        table_width * 0.14,
        table_width * 0.30,
        table_width * 0.13,
        table_width * 0.13,
    ]
    headers = ["التاريخ", "رقم المستند", "النوع",
               "البيان", "مدين (قرض)", "دائن (سداد)"]

    x_right = table_x + table_width
    col_positions = []
    for w in col_widths:
        col_center = x_right - w / 2
        col_positions.append((x_right, col_center, w))
        x_right -= w

    def draw_table_header(y_top):
        header_y = y_top - header_height
        draw_rect(c, table_x, header_y, table_width, header_height,
                  fill_color=COLOR_HEADER)
        draw_rect(c, table_x, header_y - 2.5, table_width, 2.5,
                  fill_color=COLOR_GOLD)
        for i, h in enumerate(headers):
            _, col_center, _ = col_positions[i]
            draw_text_center(c, h, col_center, header_y + 10,
                             size=11, color=COLOR_TEXT_LIGHT)
        return header_y

    header_y = draw_table_header(y)
    current_y = header_y

    def new_page():
        draw_statement_footer(c, width)
        c.showPage()
        hy = draw_statement_header_simple(c, width, height,
                                           "كشف حساب مدين (تكملة)",
                                           client_name=debtor_name,
                                           period_text=period_text)
        return draw_table_header(hy)

    for idx, row in enumerate(rows):
        is_opening_row = (has_opening and idx == 0)

        date, doc_no, ttype, desc, debit, credit = row

        wrapped_lines = wrap_text(desc, 'Amiri', 10, col_widths[3] - 8)
        line_height = 13
        row_height = max(26, len(wrapped_lines) * line_height + 12)

        if current_y - row_height < 100:
            header_y = new_page()
            current_y = header_y

        current_y -= row_height
        row_y = current_y

        if is_opening_row:
            bg = COLOR_GOLD_LIGHT
        else:
            bg = COLOR_BG if idx % 2 == 0 else COLOR_CARD
        draw_rect(c, table_x, row_y, table_width, row_height, fill_color=bg)
        draw_line(c, table_x, row_y, table_x + table_width, row_y,
                  color=COLOR_LINE, width=0.3)

        values = [
            str(date or '—'),
            str(doc_no or '—'),
            str(ttype or '—'),
            None,
            "{:,.2f}".format(debit) if debit else "—",
            "{:,.2f}".format(credit) if credit else "—",
        ]

        for i, val in enumerate(values):
            if i == 3:
                continue
            _, col_center, _ = col_positions[i]
            if is_opening_row:
                color = COLOR_GOLD
            elif i == 4 and debit:
                color = COLOR_RED
            elif i == 5 and credit:
                color = COLOR_GREEN
            else:
                color = COLOR_TEXT_DARK
            text_y = row_y + (row_height / 2) - 4
            draw_text_center(c, str(val), col_center, text_y,
                             size=10, color=color)

        _, details_col_center, details_w = col_positions[3]
        details_x = details_col_center + (details_w / 2) - 4
        start_y = row_y + row_height - 15
        details_color = COLOR_GOLD if is_opening_row else COLOR_TEXT_DARK
        for i, line in enumerate(wrapped_lines):
            ly = start_y - (i * line_height)
            draw_text_right(c, line, details_x, ly,
                            size=10, color=details_color)

    c.setStrokeColor(_color(COLOR_BORDER))
    c.setLineWidth(0.8)
    c.rect(table_x, current_y, table_width,
           header_y + header_height - current_y, fill=0, stroke=1)

    current_y -= 15

    if current_y - 80 < 50:
        header_y = new_page()
        current_y = header_y - 15

    summary_height = 58
    summary_y = current_y - summary_height
    summary_x = 30
    summary_width = width - 60

    draw_rect(c, summary_x, summary_y, summary_width, summary_height,
              fill_color=COLOR_CARD, border_color=COLOR_GOLD, border_width=1.2)
    draw_rect(c, summary_x + summary_width - 3, summary_y, 3, summary_height,
              fill_color=COLOR_GOLD)

    mid1 = summary_x + summary_width * 0.66
    mid2 = summary_x + summary_width * 0.33

    draw_text_center(c, "إجمالي القروض",
                     summary_x + summary_width * 0.83, summary_y + 38,
                     size=11, color=COLOR_TEXT_GRAY)
    draw_text_center(c, "{:,.2f} ريال".format(total_debit),
                     summary_x + summary_width * 0.83, summary_y + 14,
                     size=15, color=COLOR_RED)

    draw_text_center(c, "إجمالي السداد",
                     summary_x + summary_width * 0.50, summary_y + 38,
                     size=11, color=COLOR_TEXT_GRAY)
    draw_text_center(c, "{:,.2f} ريال".format(total_credit),
                     summary_x + summary_width * 0.50, summary_y + 14,
                     size=15, color=COLOR_GREEN)

    if balance > 0:
        status = "مدين: {:,.2f}".format(balance)
        status_color = COLOR_RED
    elif balance < 0:
        status = "دائن: {:,.2f}".format(abs(balance))
        status_color = COLOR_GREEN
    else:
        status = "الحساب متوازن"
        status_color = COLOR_TEXT_DARK

    draw_text_center(c, "الرصيد",
                     summary_x + summary_width * 0.17, summary_y + 38,
                     size=11, color=COLOR_TEXT_GRAY)
    draw_text_center(c, status,
                     summary_x + summary_width * 0.17, summary_y + 14,
                     size=15, color=status_color)

    c.setStrokeColor(_color(COLOR_BORDER))
    c.setLineWidth(0.5)
    c.line(mid1, summary_y + 8, mid1, summary_y + summary_height - 8)
    c.line(mid2, summary_y + 8, mid2, summary_y + summary_height - 8)

    draw_statement_footer(c, width)
    c.showPage()
    c.save()
    return filepath