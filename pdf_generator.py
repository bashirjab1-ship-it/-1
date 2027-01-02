# -*- coding: utf-8 -*-
import os
from datetime import datetime

import arabic_reshaper
from bidi.algorithm import get_display

from fpdf import FPDF


# ═══════════════════════════════════════════════════════════
#   بيانات الشركة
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
#   مسار الخطوط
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
    global FONT_PATH, FONT_BOLD_PATH
    if FONT_PATH is None:
        FONT_PATH = _get_pdf_font(bold=False)
    if FONT_BOLD_PATH is None:
        FONT_BOLD_PATH = _get_pdf_font(bold=True) or FONT_PATH


# ═══════════════════════════════════════════════════════════
#   مجلد الحفظ
# ═══════════════════════════════════════════════════════════
PDF_FOLDER = None


def _get_pdf_folder():
    global PDF_FOLDER
    if PDF_FOLDER:
        try:
            os.makedirs(PDF_FOLDER, exist_ok=True)
            return PDF_FOLDER
        except Exception:
            PDF_FOLDER = None

    candidates = []
    try:
        import database as db
        db._init_paths()
        if db.DB_FOLDER:
            candidates.append(os.path.join(db.DB_FOLDER, "الفواتير"))
    except Exception as e:
        print("⚠️ تعذر تحديد مجلد PDF من DB:", e)

    candidates.append("/storage/emulated/0/الفواتير")

    try:
        from android.storage import app_storage_path
        candidates.append(os.path.join(app_storage_path(), "الفواتير"))
    except Exception:
        pass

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

    PDF_FOLDER = os.getcwd()
    return PDF_FOLDER


# ═══════════════════════════════════════════════════════════
#   الألوان — hex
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


def _hex(c):
    """'#RRGGBB' → (r,g,b)"""
    if isinstance(c, str):
        c = c.lstrip('#')
        return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))
    return c


# ═══════════════════════════════════════════════════════════
#   دالة التعريب
# ═══════════════════════════════════════════════════════════
def ar_pdf(text):
    if text is None or text == "":
        return ""
    try:
        return get_display(arabic_reshaper.reshape(str(text)))
    except Exception:
        return str(text)


# ═══════════════════════════════════════════════════════════
#   فئة PDF موسّعة
# ═══════════════════════════════════════════════════════════
class ARPDF(FPDF):
    def __init__(self, orientation="P", *args, **kwargs):
        super().__init__(orientation=orientation, unit="mm",
                         format="A4", *args, **kwargs)
        _ensure_fonts()
        self.registered = False
        self.set_auto_page_break(False)
        self.set_margins(0, 0, 0)

    def register_ar_fonts(self):
        if self.registered:
            return
        if FONT_PATH:
            self.add_font("Amiri", "", FONT_PATH)
        else:
            print("⚠️ لم يُعثر على خط عربي")
        if FONT_BOLD_PATH and FONT_BOLD_PATH != FONT_PATH:
            try:
                self.add_font("Amiri-Bold", "", FONT_BOLD_PATH)
            except Exception as e:
                print("⚠️ تعذر تسجيل الخط العريض:", e)
        self.registered = True

    def _apply_font(self, size=12, bold=False):
        family = "Amiri-Bold" if (bold and FONT_BOLD_PATH != FONT_PATH) else "Amiri"
        self.set_font(family, "", size)

    # ─────────────────────────────────────────────
    #   نصوص (محاذاة يدوية — متوافقة مع كل إصدارات fpdf2)
    # ─────────────────────────────────────────────
    def text_right(self, x, y, text, size=12, color=COLOR_TEXT_DARK, bold=False):
        """النص ينتهي عند x (محاذاة يمين)"""
        self._apply_font(size=size, bold=bold)
        self.set_text_color(*_hex(color))
        s = ar_pdf(text)
        w = self.get_string_width(s)
        self.text(x - w, y, s)
    
    def text_left(self, x, y, text, size=12, color=COLOR_TEXT_DARK, bold=False):
        """النص يبدأ من x (محاذاة يسار)"""
        self._apply_font(size=size, bold=bold)
        self.set_text_color(*_hex(color))
        self.text(x, y, ar_pdf(text))
    
    def text_center(self, x, y, text, size=12, color=COLOR_TEXT_DARK, bold=False):
        """النص يتمركز حول x"""
        self._apply_font(size=size, bold=bold)
        self.set_text_color(*_hex(color))
        s = ar_pdf(text)
        w = self.get_string_width(s)
        self.text(x - w / 2, y, s)

    def string_width(self, text, size, bold=False):
        self._apply_font(size=size, bold=bold)
        return self.get_string_width(ar_pdf(text))

    def rect_fill(self, x, y, w, h, color):
        self.set_fill_color(*_hex(color))
        self.rect(x, y, w, h, style="F")

    def rect_border(self, x, y, w, h, color, width=0.3):
        self.set_draw_color(*_hex(color))
        self.set_line_width(width)
        self.rect(x, y, w, h, style="D")

    def rect_both(self, x, y, w, h, fill=None, border=None, width=0.3):
        if fill:
            self.set_fill_color(*_hex(fill))
        if border:
            self.set_draw_color(*_hex(border))
            self.set_line_width(width)
        if fill and border:
            style = "DF"
        elif fill:
            style = "F"
        else:
            style = "D"
        self.rect(x, y, w, h, style=style)

    def line_h(self, x1, y, x2, color=COLOR_LINE, width=0.2):
        self.set_draw_color(*_hex(color))
        self.set_line_width(width)
        self.line(x1, y, x2, y)

    def line_v(self, x, y1, y2, color=COLOR_LINE, width=0.2):
        self.set_draw_color(*_hex(color))
        self.set_line_width(width)
        self.line(x, y1, x, y2)

    def line_any(self, x1, y1, x2, y2, color=COLOR_LINE, width=0.2):
        self.set_draw_color(*_hex(color))
        self.set_line_width(width)
        self.line(x1, y1, x2, y2)

    def circle_fill(self, cx, cy, r, fill, border=None, width=0.4):
        self.set_fill_color(*_hex(fill))
        if border:
            self.set_draw_color(*_hex(border))
            self.set_line_width(width)
            self.ellipse(cx - r, cy - r, 2 * r, 2 * r, style="DF")
        else:
            self.ellipse(cx - r, cy - r, 2 * r, 2 * r, style="F")


# ═══════════════════════════════════════════════════════════
#   التفاف النص
# ═══════════════════════════════════════════════════════════
def wrap_text(pdf, text, size, max_width, bold=False):
    if not text:
        return [""]
    reshaped = ar_pdf(str(text))
    words = reshaped.split()
    lines = []
    cur = ""
    for w in words:
        test = (cur + " " + w) if cur else w
        if pdf.string_width(test, size, bold) <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ═══════════════════════════════════════════════════════════
#   الشعار
# ═══════════════════════════════════════════════════════════
def draw_logo(pdf, cx, cy, r=11):
    pdf.circle_fill(cx, cy, r, COLOR_GOLD, COLOR_HEADER, 0.5)
    pdf.text_center(cx, cy + 4, "ن", size=18, color=COLOR_TEXT_LIGHT)


# ═══════════════════════════════════════════════════════════
#   رأس الصفحة
# ═══════════════════════════════════════════════════════════
def draw_header(pdf, title):
    W = pdf.w
    header_h = 27
    pdf.rect_fill(0, 0, W, header_h, COLOR_HEADER)
    pdf.rect_fill(0, header_h, W, 1, COLOR_GOLD)

    draw_logo(pdf, W / 2, 13, r=7)

    pdf.text_right(W / 2 - 12, 11, COMPANY_NAME_AR_LINE1,
                   size=15, color=COLOR_TEXT_LIGHT)
    pdf.text_right(W / 2 - 12, 19, COMPANY_NAME_AR_LINE2,
                   size=10, color=COLOR_GOLD_LIGHT)

    pdf.text_left(W / 2 + 12, 11, COMPANY_NAME_EN,
                  size=13, color=COLOR_GOLD)
    pdf.text_left(W / 2 + 12, 19, COMPANY_NAME_EN_SUB,
                  size=9, color=COLOR_GOLD_LIGHT)

    title_y = header_h + 1
    title_h = 11
    pdf.rect_fill(0, title_y, W, title_h, COLOR_CARD)
    pdf.line_h(0, title_y, W, COLOR_GOLD, 0.3)
    pdf.line_h(0, title_y + title_h, W, COLOR_GOLD, 0.3)
    pdf.text_center(W / 2, title_y + 7, title,
                    size=15, color=COLOR_HEADER)
    return title_y + title_h + 4


# ═══════════════════════════════════════════════════════════
#   تذييل
# ═══════════════════════════════════════════════════════════
def draw_footer(pdf, print_datetime=None):
    if print_datetime is None:
        print_datetime = datetime.now().strftime("%Y-%m-%d  %H:%M")
    W, H = pdf.w, pdf.h
    pdf.line_h(14, H - 14, W - 14, COLOR_GOLD, 0.3)
    pdf.text_center(W / 2, H - 9, COMPANY_NAME_AR,
                    size=10, color=COLOR_TEXT_GRAY)
    pdf.text_center(W / 2, H - 5, COMPANY_PHONE,
                    size=9, color=COLOR_TEXT_GRAY)
    pdf.text_left(14, H - 5, "تاريخ الطباعة: " + print_datetime,
                  size=8, color=COLOR_TEXT_GRAY)


# ═══════════════════════════════════════════════════════════
#   بطاقة معلومات الفاتورة
# ═══════════════════════════════════════════════════════════
def draw_unified_info_card(pdf, x, y_top, width, invoice_data, client_name):
    card_h = 26
    pdf.rect_both(x, y_top, width, card_h,
                  fill=COLOR_CARD, border=COLOR_GOLD, width=0.5)
    pdf.rect_fill(x + width - 1.5, y_top, 1.5, card_h, COLOR_GOLD)

    line1_y = y_top + 8
    right_x = x + width - 6

    pdf.text_right(right_x, line1_y, "العميل",
                   size=8, color=COLOR_TEXT_GRAY)
    pdf.text_right(right_x, line1_y + 7, client_name or '—',
                   size=13, color=COLOR_TEXT_DARK)

    sep_x = x + width * 0.50
    pdf.line_v(sep_x, line1_y - 1, line1_y + 10, COLOR_BORDER, 0.2)

    left_x = x + 6
    inv_no = str(invoice_data.get('invoice_no', '') or '—')
    pdf.text_left(left_x, line1_y, "رقم الفاتورة",
                  size=8, color=COLOR_TEXT_GRAY)
    pdf.text_left(left_x, line1_y + 7, inv_no,
                  size=12, color=COLOR_TEXT_DARK)

    sep_y = y_top + 16
    pdf.line_h(x + 3, sep_y, x + width - 6, COLOR_BORDER, 0.15)

    col_w = (width - 12) / 4.0
    fields = [
        ("التاريخ", str(invoice_data.get('date', '') or '—')),
        ("رقم البيان", str(invoice_data.get('statement_no', '') or '—')),
        ("المركز", str(invoice_data.get('center_name', '') or '—')),
        ("عدد القواطر", str(invoice_data.get('qawakir_count', '') or '—')),
    ]
    for i, (label, value) in enumerate(fields):
        cx = x + width - 6 - (col_w * (i + 0.5))
        pdf.text_center(cx, sep_y + 3.5, label,
                        size=8, color=COLOR_TEXT_GRAY)
        pdf.text_center(cx, sep_y + 8.5, value,
                        size=10, color=COLOR_TEXT_DARK)
        if i < len(fields) - 1:
            sx = x + width - 6 - (col_w * (i + 1))
            pdf.line_v(sx, sep_y + 1.5, y_top + card_h - 1.5,
                       COLOR_BORDER, 0.1)

    return y_top + card_h + 3


def draw_compact_table_header(pdf, x, y_top, width, headers, widths, height=9):
    pdf.rect_fill(x, y_top, width, height, COLOR_HEADER)
    pdf.rect_fill(x, y_top + height, width, 0.9, COLOR_GOLD)

    x_right = x + width
    centers = []
    for w in widths:
        centers.append(x_right - w / 2)
        x_right -= w

    for i, h in enumerate(headers):
        pdf.text_center(centers[i], y_top + height - 3, h,
                        size=10, color=COLOR_TEXT_LIGHT)
    return y_top + height, centers


# ═══════════════════════════════════════════════════════════
#   1. الفاتورة
# ═══════════════════════════════════════════════════════════
def generate_invoice_pdf(invoice_data, client_name, filename=None):
    _refresh_company_data()

    print_datetime = datetime.now().strftime("%Y-%m-%d  %H:%M")
    if filename is None:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe = (client_name or "عميل").replace(' ', '_')
        filename = "فاتورة_{}_{}.pdf".format(safe, ts)
    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(_get_pdf_folder(), filename)

    pdf = ARPDF()
    pdf.register_ar_fonts()
    pdf.add_page()

    W, H = pdf.w, pdf.h
    margin = 10
    table_x = margin
    table_w = W - margin * 2
    row_h = 9
    header_h = 9
    bottom_limit = H - 22

    y = draw_header(pdf, "فـاتــورة")
    y = draw_unified_info_card(pdf, table_x, y, table_w, invoice_data, client_name)

    items = invoice_data.get('items', []) or []
    drivers = invoice_data.get('drivers', []) or []

    col_ratios = [0.07, 0.48, 0.29, 0.16]
    col_w = [table_w * r for r in col_ratios]
    headers = ["م", "البيان / الوصف", "التفاصيل", "المبلغ"]

    if y + header_h > bottom_limit - 20:
        draw_footer(pdf, print_datetime)
        pdf.add_page()
        y = draw_header(pdf, "فـاتــورة (تكملة)")

    y, centers = draw_compact_table_header(pdf, table_x, y, table_w,
                                            headers, col_w, header_h)
    table_top = y

    for idx, item in enumerate(items):
        if isinstance(item, dict):
            desc = item.get('desc', '') or item.get('description', '')
            details = item.get('details', '') or ''
            amount = item.get('amount', 0) or 0
        elif isinstance(item, (tuple, list)):
            desc = item[0] if len(item) > 0 else ''
            amount = item[1] if len(item) > 1 else 0
            details = ''
        else:
            desc, amount, details = str(item), '', ''

        if y + row_h > bottom_limit:
            pdf.rect_border(table_x, table_top, table_w, y - table_top,
                            COLOR_BORDER, 0.3)
            draw_footer(pdf, print_datetime)
            pdf.add_page()
            y = draw_header(pdf, "فـاتــورة (تكملة)")
            y, centers = draw_compact_table_header(pdf, table_x, y, table_w,
                                                    headers, col_w, header_h)
            table_top = y

        bg = COLOR_BG if idx % 2 == 0 else COLOR_CARD
        pdf.rect_fill(table_x, y, table_w, row_h, bg)
        pdf.line_h(table_x, y + row_h, table_x + table_w, COLOR_LINE, 0.1)

        try:
            amount_str = "{:,.2f}".format(float(amount))
        except (ValueError, TypeError):
            amount_str = str(amount)

        row = [str(idx + 1), str(desc), str(details), amount_str]
        for i, val in enumerate(row):
            color = COLOR_HEADER if i == 3 else COLOR_TEXT_DARK
            pdf.text_center(centers[i], y + row_h - 3, val,
                            size=10, color=color)
        y += row_h

    if drivers:
        drv_ratios = [0.52, 0.30, 0.18]
        drv_w = [table_w * r for r in drv_ratios]
        drv_headers = ["نوع البضاعة", "اسم السائق", "رقم اللوحة"]

        def draw_drv_header(y_top):
            pdf.rect_fill(table_x, y_top, table_w, row_h, COLOR_GOLD)
            pdf.rect_fill(table_x, y_top + row_h, table_w, 0.7, COLOR_HEADER)
            x_right = table_x + table_w
            ctrs = []
            for w in drv_w:
                ctrs.append(x_right - w / 2)
                x_right -= w
            for i, h in enumerate(drv_headers):
                pdf.text_center(ctrs[i], y_top + row_h - 3, h,
                                size=10, color=COLOR_HEADER)
            return y_top + row_h, ctrs

        if y + row_h > bottom_limit:
            pdf.rect_border(table_x, table_top, table_w, y - table_top,
                            COLOR_BORDER, 0.3)
            draw_footer(pdf, print_datetime)
            pdf.add_page()
            y = draw_header(pdf, "فـاتــورة (تكملة السائقين)")
            y, centers = draw_compact_table_header(pdf, table_x, y, table_w,
                                                    headers, col_w, header_h)
            table_top = y

        y, drv_ctrs = draw_drv_header(y)

        for idx_d, drv in enumerate(drivers):
            if y + row_h > bottom_limit:
                pdf.rect_border(table_x, table_top, table_w, y - table_top,
                                COLOR_BORDER, 0.3)
                draw_footer(pdf, print_datetime)
                pdf.add_page()
                y = draw_header(pdf, "فـاتــورة (تكملة السائقين)")
                y, drv_ctrs = draw_drv_header(y)

            if isinstance(drv, dict):
                d_name = drv.get('driver', '') or '—'
                d_plate = drv.get('plate', '') or '—'
                d_goods = drv.get('goods', '') or '—'
            else:
                d_name = drv[0] if len(drv) > 0 else '—'
                d_plate = drv[1] if len(drv) > 1 else '—'
                d_goods = drv[2] if len(drv) > 2 else '—'

            bg = COLOR_BG if idx_d % 2 == 0 else COLOR_CARD
            pdf.rect_fill(table_x, y, table_w, row_h, bg)
            pdf.line_h(table_x, y + row_h, table_x + table_w, COLOR_LINE, 0.1)

            row = [str(d_goods), str(d_name), str(d_plate)]
            for i, val in enumerate(row):
                pdf.text_center(drv_ctrs[i], y + row_h - 3, val,
                                size=10, color=COLOR_TEXT_DARK)
            y += row_h

    pdf.rect_border(table_x, table_top, table_w, y - table_top,
                    COLOR_BORDER, 0.3)

    total = invoice_data.get('amount', 0) or 0
    if y + 20 > bottom_limit:
        draw_footer(pdf, print_datetime)
        pdf.add_page()
        y = draw_header(pdf, "ملخص الفاتورة")

    y += 4
    total_h = 15
    pdf.rect_fill(table_x + 0.5, y + 0.7, table_w, total_h, COLOR_LINE)
    pdf.rect_both(table_x, y, table_w, total_h,
                  fill=COLOR_HEADER, border=COLOR_GOLD, width=0.5)
    pdf.rect_fill(table_x, y + total_h - 1.2, table_w, 1.2, COLOR_GOLD)

    try:
        total_str = "{:,.2f}".format(float(total))
    except (ValueError, TypeError):
        total_str = str(total)

    pdf.text_right(table_x + table_w - 7, y + 10, "الإجمالي الكلي",
                   size=13, color=COLOR_GOLD_LIGHT)
    pdf.text_left(table_x + 7, y + 10.5, total_str,
                  size=18, color=COLOR_TEXT_LIGHT)
    pdf.text_center(table_x + table_w / 2, y + 10, "فقط لا غير",
                    size=10, color=COLOR_GOLD_LIGHT)
    y += total_h + 3

    notes_text = invoice_data.get('notes', '')
    if notes_text and str(notes_text).strip():
        notes = str(notes_text).strip()
        max_chars = 100
        notes_lines = [notes[i:i + max_chars]
                       for i in range(0, len(notes), max_chars)]
        line_h = 5
        notes_h = max(10, len(notes_lines) * line_h + 4)

        if y + notes_h > bottom_limit:
            draw_footer(pdf, print_datetime)
            pdf.add_page()
            y = draw_header(pdf, "فـاتــورة (تكملة الملاحظات)")

        title_w = 24
        body_w = table_w - title_w - 0.7
        pdf.rect_both(table_x + body_w + 0.7, y, title_w, notes_h,
                      fill=COLOR_GOLD, border=COLOR_GOLD, width=0.3)
        pdf.text_center(table_x + body_w + 0.7 + title_w / 2, y + notes_h / 2 + 1,
                        "ملاحظات", size=10, color=COLOR_HEADER)
        pdf.rect_both(table_x, y, body_w, notes_h,
                      fill='#FFF9E6', border=COLOR_GOLD, width=0.3)
        for i, line in enumerate(notes_lines):
            ly = y + 5 + (i * line_h)
            pdf.text_right(table_x + body_w - 4, ly, line,
                           size=9, color=COLOR_TEXT_DARK)

    draw_footer(pdf, print_datetime)
    pdf.output(filepath)
    return filepath


# ═══════════════════════════════════════════════════════════
#   2. سند القبض
# ═══════════════════════════════════════════════════════════
def generate_receipt_pdf(receipt_data, client_name, filename=None):
    _refresh_company_data()
    print_datetime = datetime.now().strftime("%Y-%m-%d  %H:%M")
    if filename is None:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe = (client_name or "عميل").replace(' ', '_')
        filename = "سند_قبض_{}_{}.pdf".format(safe, ts)
    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(_get_pdf_folder(), filename)

    pdf = ARPDF()
    pdf.register_ar_fonts()
    pdf.add_page()

    W, H = pdf.w, pdf.h
    y = draw_header(pdf, "سـنـد قـبـض")
    y += 5

    box_x = 14
    box_w = W - 28
    box_h = 55
    pdf.rect_both(box_x, y, box_w, box_h,
                  fill=COLOR_CARD, border=COLOR_GOLD, width=0.5)
    pdf.rect_fill(box_x + box_w - 1.5, y, 1.5, box_h, COLOR_GOLD)

    right_x = W - 20
    pdf.text_right(right_x, y + 8, "التاريخ:",
                   size=10, color=COLOR_TEXT_GRAY)
    pdf.text_right(right_x - 20, y + 8,
                   str(receipt_data.get('date', '') or '—'),
                   size=11, color=COLOR_TEXT_DARK)
    pdf.line_h(box_x + 5, y + 13, right_x, COLOR_BORDER, 0.2)

    pdf.text_right(right_x, y + 24, "اسم العميل:",
                   size=10, color=COLOR_TEXT_GRAY)
    pdf.text_right(right_x - 30, y + 24, client_name or '—',
                   size=14, color=COLOR_TEXT_DARK)
    pdf.line_h(box_x + 5, y + 30, right_x, COLOR_BORDER, 0.2)

    if receipt_data.get('notes'):
        pdf.text_right(right_x, y + 42, "البيان:",
                       size=10, color=COLOR_TEXT_GRAY)
        pdf.text_right(right_x - 20, y + 42,
                       str(receipt_data['notes']),
                       size=11, color=COLOR_TEXT_DARK)

    y += box_h + 6

    amount = receipt_data.get('amount', 0) or 0
    amount_h = 24
    pdf.rect_both(box_x, y, box_w, amount_h,
                  fill=COLOR_HEADER, border=COLOR_GOLD, width=0.6)
    pdf.rect_fill(box_x, y + amount_h - 1.5, box_w, 1.5, COLOR_GOLD)

    pdf.text_right(W - 20, y + 11, "المبلغ المستلم:",
                   size=12, color=COLOR_GOLD_LIGHT)
    try:
        amt_str = "{:,.2f} ريال".format(float(amount))
    except (ValueError, TypeError):
        amt_str = "{} ريال".format(amount)
    pdf.text_left(box_x + 8, y + 15, amt_str,
                  size=17, color=COLOR_TEXT_LIGHT)

    y += amount_h + 15

    pdf.text_center(50, y, "توقيع المستلم",
                    size=10, color=COLOR_TEXT_DARK)
    pdf.line_h(28, y + 5, 72, COLOR_BORDER, 0.3)
    pdf.text_center(W - 50, y, "توقيع أمين الصندوق",
                    size=10, color=COLOR_TEXT_DARK)
    pdf.line_h(W - 72, y + 5, W - 28, COLOR_BORDER, 0.3)

    draw_footer(pdf, print_datetime)
    pdf.output(filepath)
    return filepath


# ═══════════════════════════════════════════════════════════
#   رأس/تذييل كشوف الحساب
# ═══════════════════════════════════════════════════════════
def draw_statement_header_simple(pdf, title,
                                  client_name=None, period_text=None):
    W = pdf.w
    header_h = 20
    pdf.rect_fill(0, 0, W, header_h, COLOR_HEADER)
    pdf.rect_fill(0, header_h, W, 0.8, COLOR_GOLD)

    draw_logo(pdf, W / 2, 10, r=5)

    pdf.text_right(W / 2 - 9, 8, COMPANY_NAME_AR_LINE1,
                   size=12, color=COLOR_TEXT_LIGHT)
    pdf.text_right(W / 2 - 9, 14.5, COMPANY_NAME_AR_LINE2,
                   size=9, color=COLOR_GOLD_LIGHT)
    pdf.text_left(W / 2 + 9, 8, COMPANY_NAME_EN,
                  size=11, color=COLOR_GOLD)
    pdf.text_left(W / 2 + 9, 14.5, COMPANY_NAME_EN_SUB,
                  size=8, color=COLOR_GOLD_LIGHT)
    pdf.text_left(15, 10, COMPANY_PHONE_SHORT,
                  size=8, color=COLOR_GOLD_LIGHT)

    title_y = header_h + 0.8
    title_h = 11
    pdf.rect_fill(0, title_y, W, title_h, COLOR_CARD)
    pdf.line_h(0, title_y, W, COLOR_GOLD, 0.3)
    pdf.line_h(0, title_y + title_h, W, COLOR_GOLD, 0.3)

    pdf.text_right(W - 15, title_y + 6, title,
                   size=14, color=COLOR_HEADER)
    if client_name:
        pdf.text_right(W - 70, title_y + 6, "|  " + client_name,
                       size=12, color=COLOR_GOLD)
    if period_text:
        pdf.text_left(15, title_y + 6, period_text,
                      size=10, color=COLOR_TEXT_GRAY)

    return title_y + title_h + 3


def draw_statement_footer(pdf):
    print_datetime = datetime.now().strftime("%Y-%m-%d  %H:%M")
    W, H = pdf.w, pdf.h
    pdf.line_h(10, H - 9, W - 10, COLOR_GOLD, 0.3)
    pdf.text_right(W - 12, H - 5, COMPANY_NAME_AR,
                   size=9, color=COLOR_TEXT_GRAY)
    pdf.text_center(W / 2, H - 5, COMPANY_PHONE,
                    size=9, color=COLOR_TEXT_GRAY)
    pdf.text_left(12, H - 5, "تاريخ الطباعة: " + print_datetime,
                  size=8, color=COLOR_TEXT_GRAY)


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
    _refresh_company_data()
    if filename is None:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe = (client_name or "عميل").replace(' ', '_')
        filename = "كشف_حساب_{}_{}.pdf".format(safe, ts)
    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(_get_pdf_folder(), filename)

    pdf = ARPDF()
    pdf.register_ar_fonts()
    pdf.add_page()

    W, H = pdf.w, pdf.h
    bottom_limit = H - 20

    reordered = []
    for row in rows:
        if len(row) >= 7:
            date, doc_no, stmt_no, center, desc, amount, rtype = row[:7]
            reordered.append((date, doc_no, rtype, stmt_no,
                              center, desc, amount))
        else:
            reordered.append(row)
    rows = reordered

    opening_val = _safe_opening(opening)
    has_opening = abs(opening_val) > 0.001
    if has_opening:
        year_txt = str(opening_year) if opening_year else ""
        opening_row = (
            "—", "—", "افتتاحي", "—", "—",
            "رصيد افتتاحي (سنة {})".format(year_txt),
            "{:,.2f}".format(abs(opening_val)),
        )
        rows = [opening_row] + list(rows)

    y = draw_statement_header_simple(pdf, "كشف حساب عميل",
                                     client_name=client_name,
                                     period_text=period_text)

    table_x = 10
    table_w = W - 20
    header_h = 10

    col_w = [
        table_w * 0.13, table_w * 0.15, table_w * 0.11,
        table_w * 0.10, table_w * 0.12, table_w * 0.27, table_w * 0.12,
    ]
    headers = ["التاريخ", "رقم المستند", "النوع",
               "رقم البيان", "المركز", "التفاصيل", "المبلغ"]

    x_right = table_x + table_w
    col_pos = []
    for w in col_w:
        col_pos.append((x_right, x_right - w / 2, w))
        x_right -= w

    def draw_header_row(y_top):
        pdf.rect_fill(table_x, y_top, table_w, header_h, COLOR_HEADER)
        pdf.rect_fill(table_x, y_top + header_h, table_w, 0.8, COLOR_GOLD)
        for i, h in enumerate(headers):
            pdf.text_center(col_pos[i][1], y_top + header_h - 3.5, h,
                            size=9, color=COLOR_TEXT_LIGHT)
        return y_top + header_h

    y = draw_header_row(y)
    table_top = y

    def new_page(title):
        pdf.rect_border(table_x, table_top, table_w, y - table_top,
                        COLOR_BORDER, 0.3)
        draw_statement_footer(pdf)
        pdf.add_page()
        ny = draw_statement_header_simple(pdf, title,
                                           client_name=client_name,
                                           period_text=period_text)
        return draw_header_row(ny)

    for idx, row in enumerate(rows):
        is_opening = has_opening and idx == 0
        details = row[5] if len(row) > 5 and row[5] else "—"
        wrapped = wrap_text(pdf, details, 9, col_w[5] - 3)
        line_h = 4.5
        row_h = max(9, len(wrapped) * line_h + 4)

        if y + row_h > bottom_limit:
            y = new_page("كشف حساب (تكملة)")
            table_top = y

        bg = COLOR_GOLD_LIGHT if is_opening else (
            COLOR_BG if idx % 2 == 0 else COLOR_CARD)
        pdf.rect_fill(table_x, y, table_w, row_h, bg)
        pdf.line_h(table_x, y + row_h, table_x + table_w, COLOR_LINE, 0.1)

        for i, item in enumerate(row):
            if i == 5:
                continue
            if item is None or item == "":
                item = "—"
            if is_opening:
                color = COLOR_GOLD
            elif i == 2:
                color = COLOR_GREEN if "سند" in str(item) else COLOR_RED
            else:
                color = COLOR_TEXT_DARK
            if i == 6 and isinstance(item, (int, float)):
                item = "{:,.2f}".format(item)
            pdf.text_center(col_pos[i][1], y + row_h / 2 + 1, str(item),
                            size=9, color=color)

        details_x = col_pos[5][0] - 1.5
        start_y = y + 4.5
        d_color = COLOR_GOLD if is_opening else COLOR_TEXT_DARK
        for i, line in enumerate(wrapped):
            pdf.text_right(details_x, start_y + i * line_h, line,
                           size=9, color=d_color)

        y += row_h

    pdf.rect_border(table_x, table_top, table_w, y - table_top,
                    COLOR_BORDER, 0.3)
    y += 5

    if y + 22 > bottom_limit:
        draw_statement_footer(pdf)
        pdf.add_page()
        y = draw_statement_header_simple(pdf, "ملخص الحساب",
                                          client_name=client_name,
                                          period_text=period_text) + 5

    summary_h = 20
    summary_x = 10
    summary_w = W - 20
    pdf.rect_both(summary_x, y, summary_w, summary_h,
                  fill=COLOR_CARD, border=COLOR_GOLD, width=0.5)
    pdf.rect_fill(summary_x + summary_w - 1.2, y, 1.2, summary_h, COLOR_GOLD)

    mid1 = summary_x + summary_w * 0.66
    mid2 = summary_x + summary_w * 0.33

    pdf.text_center(summary_x + summary_w * 0.83, y + 6,
                    "إجمالي الفواتير", size=9, color=COLOR_TEXT_GRAY)
    pdf.text_center(summary_x + summary_w * 0.83, y + 14,
                    "{:,.2f} ريال".format(total_invoices),
                    size=12, color=COLOR_TEXT_DARK)

    pdf.text_center(summary_x + summary_w * 0.50, y + 6,
                    "إجمالي السندات", size=9, color=COLOR_TEXT_GRAY)
    pdf.text_center(summary_x + summary_w * 0.50, y + 14,
                    "{:,.2f} ريال".format(total_receipts),
                    size=12, color=COLOR_TEXT_DARK)

    if balance > 0:
        status = "عليكم: {:,.2f}".format(balance)
        sc = COLOR_RED
    elif balance < 0:
        status = "لكم: {:,.2f}".format(abs(balance))
        sc = COLOR_GREEN
    else:
        status = "الحساب متوازن"
        sc = COLOR_TEXT_DARK

    pdf.text_center(summary_x + summary_w * 0.17, y + 6,
                    "الرصيد النهائي", size=9, color=COLOR_TEXT_GRAY)
    pdf.text_center(summary_x + summary_w * 0.17, y + 14,
                    status, size=12, color=sc)

    pdf.line_v(mid1, y + 2, y + summary_h - 2, COLOR_BORDER, 0.2)
    pdf.line_v(mid2, y + 2, y + summary_h - 2, COLOR_BORDER, 0.2)

    draw_statement_footer(pdf)
    pdf.output(filepath)
    return filepath


# ═══════════════════════════════════════════════════════════
#   4. تقرير الأرصدة (عرضي)
# ═══════════════════════════════════════════════════════════
def generate_balances_pdf(report_data, filename=None):
    _refresh_company_data()
    print_datetime = datetime.now().strftime("%Y-%m-%d  %H:%M")

    if filename is None:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = "تقرير_الأرصدة_{}.pdf".format(ts)
    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(_get_pdf_folder(), filename)

    pdf = ARPDF(orientation="L")
    pdf.register_ar_fonts()
    pdf.add_page()

    W, H = pdf.w, pdf.h

    header_h = 20
    pdf.rect_fill(0, 0, W, header_h, COLOR_HEADER)
    pdf.rect_fill(0, header_h, W, 0.8, COLOR_GOLD)
    draw_logo(pdf, W / 2, 10, r=5)

    pdf.text_right(W / 2 - 9, 8, COMPANY_NAME_AR_LINE1,
                   size=12, color=COLOR_TEXT_LIGHT)
    pdf.text_right(W / 2 - 9, 14.5, COMPANY_NAME_AR_LINE2,
                   size=9, color=COLOR_GOLD_LIGHT)
    pdf.text_left(W / 2 + 9, 8, COMPANY_NAME_EN,
                  size=11, color=COLOR_GOLD)
    pdf.text_left(W / 2 + 9, 14.5, COMPANY_NAME_EN_SUB,
                  size=8, color=COLOR_GOLD_LIGHT)
    pdf.text_left(15, 8, COMPANY_PHONE_SHORT,
                  size=8, color=COLOR_GOLD_LIGHT)
    pdf.text_left(15, 14, "تاريخ الطباعة: " + print_datetime,
                  size=8, color=COLOR_GOLD_LIGHT)

    title_y = header_h + 0.8
    title_h = 11
    pdf.rect_fill(0, title_y, W, title_h, COLOR_CARD)
    pdf.line_h(0, title_y, W, COLOR_GOLD, 0.3)
    pdf.line_h(0, title_y + title_h, W, COLOR_GOLD, 0.3)
    pdf.text_center(W / 2, title_y + 6, "تقرير الأرصدة",
                    size=15, color=COLOR_HEADER)

    y = title_y + title_h + 3

    table_x = 10
    table_w = W - 20
    sec_w = table_w / 3.0
    name_w = sec_w * 0.50
    debit_w = sec_w * 0.25
    credit_w = sec_w * 0.25

    sec_clients_x = table_x + table_w - sec_w
    sec_debtors_x = table_x + table_w - 2 * sec_w
    sec_suppliers_x = table_x

    sec_header_h = 13
    col_header_h = 10

    def draw_section_header(x_sec, title, subtitle):
        pdf.rect_fill(x_sec, y, sec_w, sec_header_h, COLOR_HEADER)
        pdf.rect_fill(x_sec, y + sec_header_h, sec_w, 0.7, COLOR_GOLD)
        pdf.text_center(x_sec + sec_w / 2, y + 5.5, title,
                        size=12, color=COLOR_TEXT_LIGHT)
        pdf.text_center(x_sec + sec_w / 2, y + 11, subtitle,
                        size=8, color=COLOR_GOLD_LIGHT)

    draw_section_header(sec_clients_x, "العملاء", "(لك عليهم)")
    draw_section_header(sec_debtors_x, "المدينون لي", "(ديون شخصية)")
    draw_section_header(sec_suppliers_x, "الموردون", "(عليّ لهم)")
    y += sec_header_h + 0.7

    def draw_sub_headers(x_sec):
        x_name = x_sec + sec_w - name_w
        x_debit = x_name - debit_w
        x_credit = x_debit - credit_w
        pdf.rect_both(x_name, y, name_w, col_header_h,
                      fill=COLOR_CARD, border=COLOR_BORDER, width=0.2)
        pdf.text_center(x_name + name_w / 2, y + col_header_h - 3.5, "الاسم",
                        size=9, color=COLOR_HEADER)
        pdf.rect_both(x_debit, y, debit_w, col_header_h,
                      fill='#E8F5E9', border=COLOR_BORDER, width=0.2)
        pdf.text_center(x_debit + debit_w / 2, y + col_header_h - 3.5, "مدين",
                        size=9, color=COLOR_GREEN)
        pdf.rect_both(x_credit, y, credit_w, col_header_h,
                      fill='#FFEBEE', border=COLOR_BORDER, width=0.2)
        pdf.text_center(x_credit + credit_w / 2, y + col_header_h - 3.5, "دائن",
                        size=9, color=COLOR_RED)
        return (x_name, x_debit, x_credit)

    cols_clients = draw_sub_headers(sec_clients_x)
    cols_debtors = draw_sub_headers(sec_debtors_x)
    cols_suppliers = draw_sub_headers(sec_suppliers_x)
    y += col_header_h

    row_h = 9
    clients = report_data.get('clients_debit', [])
    debtors = report_data.get('debtors_debit', [])
    suppliers = report_data.get('suppliers_credit', [])
    max_rows = max(len(clients), len(debtors), len(suppliers), 1)

    def draw_row(x_sec_cols, name, bal, is_supplier, i):
        x_name, x_debit, x_credit = x_sec_cols
        bg = COLOR_BG if i % 2 == 0 else COLOR_CARD
        pdf.rect_both(x_name, y, name_w, row_h,
                      fill=bg, border=COLOR_BORDER, width=0.15)
        if name:
            pdf.text_right(x_name + name_w - 2, y + row_h / 2 + 1, name,
                           size=9, color=COLOR_TEXT_DARK)

        if bal is None or bal == 0:
            d_val, c_val = 0, 0
        elif not is_supplier:
            d_val, c_val = (bal, 0) if bal > 0 else (0, abs(bal))
        else:
            d_val, c_val = (0, bal) if bal > 0 else (abs(bal), 0)

        pdf.rect_both(x_debit, y, debit_w, row_h,
                      fill=bg, border=COLOR_BORDER, width=0.15)
        if d_val:
            try:
                v = "{:,.2f}".format(d_val)
            except Exception:
                v = str(d_val)
            pdf.text_center(x_debit + debit_w / 2, y + row_h / 2 + 1, v,
                            size=8, color=COLOR_GREEN)
        pdf.rect_both(x_credit, y, credit_w, row_h,
                      fill=bg, border=COLOR_BORDER, width=0.15)
        if c_val:
            try:
                v = "{:,.2f}".format(c_val)
            except Exception:
                v = str(c_val)
            pdf.text_center(x_credit + credit_w / 2, y + row_h / 2 + 1, v,
                            size=8, color=COLOR_RED)

    for i in range(max_rows):
        if i < len(clients):
            n, b = clients[i]
            draw_row(cols_clients, n, b, False, i)
        else:
            draw_row(cols_clients, None, 0, False, i)
        if i < len(debtors):
            n, b = debtors[i]
            draw_row(cols_debtors, n, b, False, i)
        else:
            draw_row(cols_debtors, None, 0, False, i)
        if i < len(suppliers):
            n, b = suppliers[i]
            draw_row(cols_suppliers, n, b, True, i)
        else:
            draw_row(cols_suppliers, None, 0, True, i)
        y += row_h

    total_h = 11
    def draw_total(cols_xyz, items, is_supplier):
        x_name, x_debit, x_credit = cols_xyz
        td, tc = 0, 0
        for _, bal in items:
            if bal is None or bal == 0:
                continue
            if not is_supplier:
                if bal > 0:
                    td += bal
                else:
                    tc += abs(bal)
            else:
                if bal > 0:
                    tc += bal
                else:
                    td += abs(bal)
        bg = '#FFF9E6'
        pdf.rect_both(x_name, y, name_w, total_h,
                      fill=bg, border=COLOR_GOLD, width=0.3)
        pdf.text_center(x_name + name_w / 2, y + total_h / 2 + 1,
                        "الإجمالي", size=9, color=COLOR_HEADER)
        pdf.rect_both(x_debit, y, debit_w, total_h,
                      fill=bg, border=COLOR_GOLD, width=0.3)
        if td:
            try:
                v = "{:,.2f}".format(td)
            except Exception:
                v = str(td)
            pdf.text_center(x_debit + debit_w / 2, y + total_h / 2 + 1,
                            v, size=8, color=COLOR_GREEN)
        pdf.rect_both(x_credit, y, credit_w, total_h,
                      fill=bg, border=COLOR_GOLD, width=0.3)
        if tc:
            try:
                v = "{:,.2f}".format(tc)
            except Exception:
                v = str(tc)
            pdf.text_center(x_credit + credit_w / 2, y + total_h / 2 + 1,
                            v, size=8, color=COLOR_RED)

    draw_total(cols_clients, clients, False)
    draw_total(cols_debtors, debtors, False)
    draw_total(cols_suppliers, suppliers, True)
    y += total_h + 6

    summary_h = 22
    if y + summary_h > H - 20:
        draw_footer(pdf, print_datetime)
        pdf.add_page()
        y = draw_header(pdf, "تقرير الأرصدة (تكملة)")

    pdf.rect_both(table_x, y, table_w, summary_h,
                  fill=COLOR_CARD, border=COLOR_GOLD, width=0.5)
    pdf.rect_fill(table_x, y, table_w, 1.2, COLOR_GOLD)

    col1_x = table_x + table_w * 0.83
    col2_x = table_x + table_w * 0.50
    col3_x = table_x + table_w * 0.17

    total_li = report_data.get('total_li', 0)
    total_ali = report_data.get('total_ali', 0)
    net = report_data.get('net', 0)

    pdf.text_center(col1_x, y + 7, "إجمالي لي",
                    size=9, color=COLOR_TEXT_GRAY)
    pdf.text_center(col1_x, y + 16, "{:,.2f}".format(total_li),
                    size=14, color=COLOR_GREEN)

    pdf.text_center(col2_x, y + 7, "إجمالي عليّ",
                    size=9, color=COLOR_TEXT_GRAY)
    pdf.text_center(col2_x, y + 16, "{:,.2f}".format(total_ali),
                    size=14, color=COLOR_RED)

    if net > 0:
        label, color, val = "الصافي (لك)", COLOR_GREEN, net
    elif net < 0:
        label, color, val = "الصافي (عليك)", COLOR_RED, abs(net)
    else:
        label, color, val = "الصافي", COLOR_TEXT_DARK, 0

    pdf.text_center(col3_x, y + 7, label,
                    size=9, color=COLOR_TEXT_GRAY)
    pdf.text_center(col3_x, y + 16, "{:,.2f}".format(val),
                    size=14, color=color)

    sep1 = table_x + table_w * 0.33
    sep2 = table_x + table_w * 0.66
    pdf.line_v(sep1, y + 2, y + summary_h - 2, COLOR_BORDER, 0.2)
    pdf.line_v(sep2, y + 2, y + summary_h - 2, COLOR_BORDER, 0.2)

    draw_footer(pdf, print_datetime)
    pdf.output(filepath)
    return filepath


# ═══════════════════════════════════════════════════════════
#   5. كشف مورد
# ═══════════════════════════════════════════════════════════
def generate_supplier_statement_pdf(supplier_name, rows,
                                     total_expenses, total_payments,
                                     balance, period_text=None,
                                     filename=None,
                                     opening=None, opening_year=None):
    _refresh_company_data()
    if filename is None:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe = (supplier_name or "مورد").replace(' ', '_')
        filename = "كشف_مورد_{}_{}.pdf".format(safe, ts)
    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(_get_pdf_folder(), filename)

    pdf = ARPDF()
    pdf.register_ar_fonts()
    pdf.add_page()

    W, H = pdf.w, pdf.h
    bottom_limit = H - 20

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

    y = draw_statement_header_simple(pdf, "كشف حساب مورد",
                                     client_name=supplier_name,
                                     period_text=period_text)

    table_x = 10
    table_w = W - 20
    header_h = 10

    col_w = [
        table_w * 0.14, table_w * 0.16, table_w * 0.14,
        table_w * 0.30, table_w * 0.13, table_w * 0.13,
    ]
    headers = ["التاريخ", "رقم المستند", "النوع",
               "البيان", "مدين (لك)", "دائن (عليك)"]

    x_right = table_x + table_w
    col_pos = []
    for w in col_w:
        col_pos.append((x_right, x_right - w / 2, w))
        x_right -= w

    def draw_header_row(y_top):
        pdf.rect_fill(table_x, y_top, table_w, header_h, COLOR_HEADER)
        pdf.rect_fill(table_x, y_top + header_h, table_w, 0.8, COLOR_GOLD)
        for i, h in enumerate(headers):
            pdf.text_center(col_pos[i][1], y_top + header_h - 3.5, h,
                            size=9, color=COLOR_TEXT_LIGHT)
        return y_top + header_h

    y = draw_header_row(y)
    table_top = y

    def new_page():
        pdf.rect_border(table_x, table_top, table_w, y - table_top,
                        COLOR_BORDER, 0.3)
        draw_statement_footer(pdf)
        pdf.add_page()
        ny = draw_statement_header_simple(pdf, "كشف حساب مورد (تكملة)",
                                           client_name=supplier_name,
                                           period_text=period_text)
        return draw_header_row(ny)

    for idx, row in enumerate(rows):
        is_opening = has_opening and idx == 0
        date, doc_no, ttype, desc, debit, credit = row

        wrapped = wrap_text(pdf, desc, 9, col_w[3] - 3)
        line_h = 4.5
        row_h = max(9, len(wrapped) * line_h + 4)

        if y + row_h > bottom_limit:
            y = new_page()
            table_top = y

        bg = COLOR_GOLD_LIGHT if is_opening else (
            COLOR_BG if idx % 2 == 0 else COLOR_CARD)
        pdf.rect_fill(table_x, y, table_w, row_h, bg)
        pdf.line_h(table_x, y + row_h, table_x + table_w, COLOR_LINE, 0.1)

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
            if is_opening:
                color = COLOR_GOLD
            elif i == 4 and debit:
                color = COLOR_RED
            elif i == 5 and credit:
                color = COLOR_GREEN
            else:
                color = COLOR_TEXT_DARK
            pdf.text_center(col_pos[i][1], y + row_h / 2 + 1, str(val),
                            size=9, color=color)

        details_x = col_pos[3][0] - 1.5
        d_color = COLOR_GOLD if is_opening else COLOR_TEXT_DARK
        for i, line in enumerate(wrapped):
            pdf.text_right(details_x, y + 4.5 + i * line_h, line,
                           size=9, color=d_color)

        y += row_h

    pdf.rect_border(table_x, table_top, table_w, y - table_top,
                    COLOR_BORDER, 0.3)
    y += 5

    if y + 22 > bottom_limit:
        pdf.add_page()
        y = draw_statement_header_simple(pdf, "كشف حساب مورد",
                                          client_name=supplier_name,
                                          period_text=period_text) + 5

    summary_h = 20
    summary_x = 10
    summary_w = W - 20
    pdf.rect_both(summary_x, y, summary_w, summary_h,
                  fill=COLOR_CARD, border=COLOR_GOLD, width=0.5)
    pdf.rect_fill(summary_x + summary_w - 1.2, y, 1.2, summary_h, COLOR_GOLD)

    mid1 = summary_x + summary_w * 0.66
    mid2 = summary_x + summary_w * 0.33

    pdf.text_center(summary_x + summary_w * 0.83, y + 6,
                    "إجمالي المشتريات", size=9, color=COLOR_TEXT_GRAY)
    pdf.text_center(summary_x + summary_w * 0.83, y + 14,
                    "{:,.2f} ريال".format(total_expenses),
                    size=12, color=COLOR_RED)

    pdf.text_center(summary_x + summary_w * 0.50, y + 6,
                    "إجمالي المدفوع", size=9, color=COLOR_TEXT_GRAY)
    pdf.text_center(summary_x + summary_w * 0.50, y + 14,
                    "{:,.2f} ريال".format(total_payments),
                    size=12, color=COLOR_GREEN)

    if balance > 0:
        status = "عليك: {:,.2f}".format(balance)
        sc = COLOR_RED
    elif balance < 0:
        status = "لك: {:,.2f}".format(abs(balance))
        sc = COLOR_GREEN
    else:
        status = "الحساب متوازن"
        sc = COLOR_TEXT_DARK

    pdf.text_center(summary_x + summary_w * 0.17, y + 6,
                    "الرصيد", size=9, color=COLOR_TEXT_GRAY)
    pdf.text_center(summary_x + summary_w * 0.17, y + 14,
                    status, size=12, color=sc)

    pdf.line_v(mid1, y + 2, y + summary_h - 2, COLOR_BORDER, 0.2)
    pdf.line_v(mid2, y + 2, y + summary_h - 2, COLOR_BORDER, 0.2)

    draw_statement_footer(pdf)
    pdf.output(filepath)
    return filepath


# ═══════════════════════════════════════════════════════════
#   6. كشف مدين لي
# ═══════════════════════════════════════════════════════════
def generate_debtor_statement_pdf(debtor_name, rows,
                                    total_debit, total_credit,
                                    balance, period_text=None,
                                    filename=None,
                                    opening=None, opening_year=None):
    _refresh_company_data()
    if filename is None:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe = (debtor_name or "مدين").replace(' ', '_')
        filename = "كشف_مدين_{}_{}.pdf".format(safe, ts)
    filename = filename.replace('/', '_').replace('\\', '_')
    filepath = os.path.join(_get_pdf_folder(), filename)

    pdf = ARPDF()
    pdf.register_ar_fonts()
    pdf.add_page()

    W, H = pdf.w, pdf.h
    bottom_limit = H - 20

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

    y = draw_statement_header_simple(pdf, "كشف حساب مدين لي",
                                     client_name=debtor_name,
                                     period_text=period_text)

    table_x = 10
    table_w = W - 20
    header_h = 10

    col_w = [
        table_w * 0.14, table_w * 0.16, table_w * 0.14,
        table_w * 0.30, table_w * 0.13, table_w * 0.13,
    ]
    headers = ["التاريخ", "رقم المستند", "النوع",
               "البيان", "مدين (قرض)", "دائن (سداد)"]

    x_right = table_x + table_w
    col_pos = []
    for w in col_w:
        col_pos.append((x_right, x_right - w / 2, w))
        x_right -= w

    def draw_header_row(y_top):
        pdf.rect_fill(table_x, y_top, table_w, header_h, COLOR_HEADER)
        pdf.rect_fill(table_x, y_top + header_h, table_w, 0.8, COLOR_GOLD)
        for i, h in enumerate(headers):
            pdf.text_center(col_pos[i][1], y_top + header_h - 3.5, h,
                            size=9, color=COLOR_TEXT_LIGHT)
        return y_top + header_h

    y = draw_header_row(y)
    table_top = y

    def new_page():
        pdf.rect_border(table_x, table_top, table_w, y - table_top,
                        COLOR_BORDER, 0.3)
        draw_statement_footer(pdf)
        pdf.add_page()
        ny = draw_statement_header_simple(pdf, "كشف حساب مدين (تكملة)",
                                           client_name=debtor_name,
                                           period_text=period_text)
        return draw_header_row(ny)

    for idx, row in enumerate(rows):
        is_opening = has_opening and idx == 0
        date, doc_no, ttype, desc, debit, credit = row

        wrapped = wrap_text(pdf, desc, 9, col_w[3] - 3)
        line_h = 4.5
        row_h = max(9, len(wrapped) * line_h + 4)

        if y + row_h > bottom_limit:
            y = new_page()
            table_top = y

        bg = COLOR_GOLD_LIGHT if is_opening else (
            COLOR_BG if idx % 2 == 0 else COLOR_CARD)
        pdf.rect_fill(table_x, y, table_w, row_h, bg)
        pdf.line_h(table_x, y + row_h, table_x + table_w, COLOR_LINE, 0.1)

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
            if is_opening:
                color = COLOR_GOLD
            elif i == 4 and debit:
                color = COLOR_RED
            elif i == 5 and credit:
                color = COLOR_GREEN
            else:
                color = COLOR_TEXT_DARK
            pdf.text_center(col_pos[i][1], y + row_h / 2 + 1, str(val),
                            size=9, color=color)

        details_x = col_pos[3][0] - 1.5
        d_color = COLOR_GOLD if is_opening else COLOR_TEXT_DARK
        for i, line in enumerate(wrapped):
            pdf.text_right(details_x, y + 4.5 + i * line_h, line,
                           size=9, color=d_color)

        y += row_h

    pdf.rect_border(table_x, table_top, table_w, y - table_top,
                    COLOR_BORDER, 0.3)
    y += 5

    if y + 22 > bottom_limit:
        pdf.add_page()
        y = draw_statement_header_simple(pdf, "كشف حساب مدين",
                                          client_name=debtor_name,
                                          period_text=period_text) + 5

    summary_h = 20
    summary_x = 10
    summary_w = W - 20
    pdf.rect_both(summary_x, y, summary_w, summary_h,
                  fill=COLOR_CARD, border=COLOR_GOLD, width=0.5)
    pdf.rect_fill(summary_x + summary_w - 1.2, y, 1.2, summary_h, COLOR_GOLD)

    mid1 = summary_x + summary_w * 0.66
    mid2 = summary_x + summary_w * 0.33

    pdf.text_center(summary_x + summary_w * 0.83, y + 6,
                    "إجمالي القروض", size=9, color=COLOR_TEXT_GRAY)
    pdf.text_center(summary_x + summary_w * 0.83, y + 14,
                    "{:,.2f} ريال".format(total_debit),
                    size=12, color=COLOR_RED)

    pdf.text_center(summary_x + summary_w * 0.50, y + 6,
                    "إجمالي السداد", size=9, color=COLOR_TEXT_GRAY)
    pdf.text_center(summary_x + summary_w * 0.50, y + 14,
                    "{:,.2f} ريال".format(total_credit),
                    size=12, color=COLOR_GREEN)

    if balance > 0:
        status = "مدين: {:,.2f}".format(balance)
        sc = COLOR_RED
    elif balance < 0:
        status = "دائن: {:,.2f}".format(abs(balance))
        sc = COLOR_GREEN
    else:
        status = "الحساب متوازن"
        sc = COLOR_TEXT_DARK

    pdf.text_center(summary_x + summary_w * 0.17, y + 6,
                    "الرصيد", size=9, color=COLOR_TEXT_GRAY)
    pdf.text_center(summary_x + summary_w * 0.17, y + 14,
                    status, size=12, color=sc)

    pdf.line_v(mid1, y + 2, y + summary_h - 2, COLOR_BORDER, 0.2)
    pdf.line_v(mid2, y + 2, y + summary_h - 2, COLOR_BORDER, 0.2)

    draw_statement_footer(pdf)
    pdf.output(filepath)
    return filepath