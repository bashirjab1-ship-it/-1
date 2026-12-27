# -*- coding: utf-8 -*-
# -*- coding: utf-8 -*-
import os
from datetime import datetime

import arabic_reshaper
from bidi.algorithm import get_display

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.uix.scrollview import ScrollView
from kivy.factory import Factory
from kivy.graphics import Color, Rectangle, Line, RoundedRectangle
from kivy.clock import Clock

from kivy.app import App
from kivy.resources import resource_find

import database as db
import file_manager
import pdf_opener

# ============ مسار الخط (متوافق مع أندرويد والحاسوب) ============
def _pick_font_path():
    # 1) ابحث في موارد التطبيق (fonts/ المضمّنة في APK)
    for name in ('fonts/Amiri-Regular.ttf', 'fonts/Amiri-Bold.ttf'):
        p = resource_find(name)
        if p and os.path.exists(p):
            return p

    # 2) ابحث في user_data_dir (إذا نُسخ الخط يدوياً)
    try:
        app = App.get_running_app()
        if app:
            for sub in ('fonts', 'Fonts', 'Fonts/Amiri-1.001/Amiri-1.001'):
                p = os.path.join(app.user_data_dir, sub, 'Amiri-Regular.ttf')
                if os.path.exists(p):
                    return p
    except Exception:
        pass

    # 3) خطوط النظام (احتياطي)
    for p in (
        '/system/fonts/NotoNaskhArabic-Regular.ttf',
        '/system/fonts/DroidNaskh-Regular.ttf',
        '/system/fonts/NotoSansArabic-Regular.ttf',
    ):
        if os.path.exists(p):
            return p

    # 4) احتياطي أخير
    return 'arial.ttf'

FONT_PATH = _pick_font_path()

# ============ دالة التعريب ============
def ar(text):
    if not text:
        return ""
    try:
        return get_display(arabic_reshaper.reshape(str(text)))
    except Exception:
        return str(text)


# ✅ دالة التاريخ الحالي
def today_str():
    return datetime.now().strftime("%Y-%m-%d")


# ✅ تنسيق الأرقام المالية
def fmt_money(value):
    try:
        v = float(value)
        if v == int(v):
            return str(int(v))
        return "{:.2f}".format(v).rstrip('0').rstrip('.')
    except:
        return str(value)
def normalize_date(date_str):
        """يحوّل أي صيغة تاريخ إلى YYYY-MM-DD (مع أصفار بادئة)"""
        if not date_str or not str(date_str).strip():
            return today_str()
        s = str(date_str).strip().replace('/', '-').replace('.', '-')
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y%m%d"):
            try:
                return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
            except ValueError:
                pass
        parts = s.split('-')
        if len(parts) == 3 and all(p.isdigit() for p in parts):
            y, m, d = parts
            return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
        return s

# ============ 🎨 لوحة الألوان ============
BG_COLOR          = (0.94, 0.91, 0.84, 1)
CARD_BG           = (0.87, 0.79, 0.65, 1)
CARD_BORDER       = (0.55, 0.42, 0.25, 1)
TABLE_HEADER_BG   = (0.25, 0.20, 0.12, 1)
TABLE_BG          = (0.97, 0.95, 0.90, 1)

INPUT_BG          = (0.99, 0.98, 0.95, 1)
INPUT_BORDER      = (0.65, 0.55, 0.35, 1)
INPUT_FOCUS       = (0.85, 0.65, 0.15, 1)

BTN_GOLD          = (0.72, 0.55, 0.20, 1)
BTN_GREEN         = (0.35, 0.50, 0.30, 1)
BTN_BLUE          = (0.30, 0.42, 0.65, 1)
BTN_SECONDARY     = (0.45, 0.42, 0.38, 1)
BTN_RED           = (0.65, 0.28, 0.22, 1)
BTN_BROWN         = (0.55, 0.42, 0.25, 1)

TEXT_DARK         = (0.20, 0.15, 0.10, 1)
TEXT_LIGHT        = (1, 1, 1, 1)
TITLE_DARK        = (0.35, 0.25, 0.10, 1)
GOLD_TEXT         = (0.72, 0.55, 0.20, 1)
HINT_COLOR        = (0.55, 0.48, 0.38, 1)

# ============ 📏 أحجام الخطوط ============
FONT_TITLE_MAIN    = 40
FONT_TITLE_SCREEN  = 40
FONT_SECTION       = 40
FONT_BUTTON        = 40
FONT_INPUT         = 40
FONT_LABEL         = 40
FONT_TEXT          = 40
FONT_TOTAL         = 40
FONT_BALANCE       = 40

# ============ إصلاح القائمة المنسدلة ============
class ArabicSpinnerOption(SpinnerOption):
    def __init__(self, **kwargs):
        kwargs.setdefault('font_name', FONT_PATH)
        kwargs.setdefault('font_size', FONT_INPUT)
        kwargs.setdefault('background_color', BTN_BLUE)
        kwargs.setdefault('color', TEXT_LIGHT)
        kwargs.setdefault('height', 60)
        super().__init__(**kwargs)

Factory.register('ArabicSpinnerOption', cls=ArabicSpinnerOption)
Spinner.spinner_option_cls = ArabicSpinnerOption


# ============ 🎨 دوال مساعدة ============

def make_label(text, size=FONT_LABEL, color=TEXT_DARK, bold=False, height=None):
    kwargs = {
        'text': ar(text),
        'font_name': FONT_PATH,
        'font_size': size,
        'color': color,
        'bold': bold,
    }
    if height:
        kwargs['size_hint_y'] = None
        kwargs['height'] = height
    return Label(**kwargs)


def make_button(text, color=BTN_GOLD, size=FONT_BUTTON, height=0.1, radius=6):
    btn = Button(
        text=ar(text),
        font_name=FONT_PATH,
        font_size=size,
        background_color=(0, 0, 0, 0),
        background_normal='',
        background_down='',
        color=TEXT_LIGHT,
        size_hint_y=height,
    )
    
    with btn.canvas.before:
        btn._color = Color(*color)
        btn._rect = RoundedRectangle(
            pos=btn.pos, size=btn.size,
            radius=[radius, radius, radius, radius])
        
        btn._border_color = Color(*CARD_BORDER)
        btn._border_line = Line(
            rounded_rectangle=(btn.x, btn.y, btn.width, btn.height, radius),
            width=2)
    
    def update_rect(*args):
        btn._rect.pos = btn.pos
        btn._rect.size = btn.size
        btn._border_line.rounded_rectangle = (
            btn.x, btn.y, btn.width, btn.height, radius)
    
    btn.bind(pos=update_rect, size=update_rect)
    return btn


def make_input(hint, height=0.12, radius=6, readonly=False):
    ti = TextInput(
        hint_text=ar(hint) if not readonly else "",
        font_name=FONT_PATH,
        font_size=FONT_INPUT,
        multiline=False,
        readonly=readonly,
        background_color=(0, 0, 0, 0),
        foreground_color=TEXT_DARK,
        hint_text_color=HINT_COLOR,
        cursor_color=BTN_GOLD,
        cursor_width=3,
        size_hint_y=height,
        padding=[20, 20, 20, 20],
    )
    
    with ti.canvas.before:
        ti._bg_color = Color(*INPUT_BG)
        ti._bg_rect = RoundedRectangle(
            pos=ti.pos, size=ti.size,
            radius=[radius, radius, radius, radius])
        
        ti._border_color = Color(*INPUT_BORDER)
        ti._border_line = Line(
            rounded_rectangle=(ti.x, ti.y, ti.width, ti.height, radius),
            width=2)
    
    def update_canvas(*args):
        ti._bg_rect.pos = ti.pos
        ti._bg_rect.size = ti.size
        ti._border_line.rounded_rectangle = (
            ti.x, ti.y, ti.width, ti.height, radius)
    
    ti.bind(pos=update_canvas, size=update_canvas)
    
    def on_focus(instance, value):
        if value:
            ti._border_color.rgba = INPUT_FOCUS
        else:
            ti._border_color.rgba = INPUT_BORDER
    
    ti.bind(focus=on_focus)
    return ti


def make_readonly_input(text="", size=40, radius=6, text_color=None):
    """حقل إدخال للقراءة فقط (لرقم الفاتورة)"""
    if text_color is None:
        text_color = BTN_GOLD
    
    ti = TextInput(
        text=text,
        font_name=FONT_PATH,
        font_size=size,
        multiline=False,
        readonly=True,
        background_color=(0, 0, 0, 0),
        foreground_color=text_color,
        cursor_color=BTN_GOLD,
        size_hint_y=None,
        padding=[20, 20, 20, 20],
    )
    
    with ti.canvas.before:
        ti._bg_color = Color(*INPUT_BG)
        ti._bg_rect = RoundedRectangle(
            pos=ti.pos, size=ti.size,
            radius=[radius, radius, radius, radius])
        
        ti._border_color = Color(*CARD_BORDER)
        ti._border_line = Line(
            rounded_rectangle=(ti.x, ti.y, ti.width, ti.height, radius),
            width=2)
    
    def update_canvas(*args):
        ti._bg_rect.pos = ti.pos
        ti._bg_rect.size = ti.size
        ti._border_line.rounded_rectangle = (
            ti.x, ti.y, ti.width, ti.height, radius)
    
    ti.bind(pos=update_canvas, size=update_canvas)
    return ti


def make_card(padding=[15, 12], spacing=8, radius=8, bg_color=None):
    if bg_color is None:
        bg_color = CARD_BG
    
    card = BoxLayout(orientation='vertical', padding=padding, spacing=spacing)
    
    with card.canvas.before:
        card._bg_color = Color(*bg_color)
        card._bg_rect = RoundedRectangle(
            pos=card.pos, size=card.size,
            radius=[radius, radius, radius, radius])
        
        card._border_color = Color(*CARD_BORDER)
        card._border_line = Line(
            rounded_rectangle=(card.x, card.y, card.width, card.height, radius),
            width=2)
    
    def update_card(*args):
        card._bg_rect.pos = card.pos
        card._bg_rect.size = card.size
        card._border_line.rounded_rectangle = (
            card.x, card.y, card.width, card.height, radius)
    
    card.bind(pos=update_card, size=update_card)
    return card


def make_title_card(text, height=130):
    card = BoxLayout(orientation='vertical', size_hint_y=None, height=height,
                     padding=[20, 15])
    
    with card.canvas.before:
        Color(*CARD_BG)
        card._rect = RoundedRectangle(
            pos=card.pos, size=card.size,
            radius=[8, 8, 8, 8])
        Color(*CARD_BORDER)
        card._line = Line(
            rounded_rectangle=(card.x, card.y, card.width, card.height, 8),
            width=3)
    
    def update(*args):
        card._rect.pos = card.pos
        card._rect.size = card.size
        card._line.rounded_rectangle = (card.x, card.y, card.width, card.height, 8)
    
    card.bind(pos=update, size=update)
    
    card.add_widget(make_label(text, size=FONT_TITLE_MAIN,
                               color=TITLE_DARK, bold=True))
    return card


def make_section_header(text, height=45):
    box = BoxLayout(orientation='vertical', size_hint_y=None, height=height)
    
    with box.canvas.before:
        Color(*TABLE_HEADER_BG)
        box._rect = Rectangle(pos=box.pos, size=box.size)
    
    box.bind(
        pos=lambda s, v: setattr(box._rect, 'pos', v),
        size=lambda s, v: setattr(box._rect, 'size', v))
    
    box.add_widget(make_label(text, size=FONT_SECTION,
                              color=TEXT_LIGHT, bold=True))
    return box


def show_popup(title, message):
    p = Popup(title=ar(title),
              title_font=FONT_PATH,
              title_size=FONT_BUTTON,
              title_color=TEXT_LIGHT,
              content=Label(text=ar(message),
                            font_name=FONT_PATH,
                            font_size=FONT_INPUT,
                            color=TEXT_DARK),
              size_hint=(0.85, 0.4),
              background_color=CARD_BG,
              background='',
              separator_color=BTN_GOLD)
    p.open()



#                   الشاشة الرئيسية
# ========================================================
class MainScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        with self.canvas.before:
            Color(*BG_COLOR)
            self.bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(
            pos=lambda *a: setattr(self.bg, 'pos', self.pos),
            size=lambda *a: setattr(self.bg, 'size', self.size))

        # ============ التخطيط الأساسي ============
        root = BoxLayout(orientation='vertical')
        scroll = ScrollView(size_hint=(1, 1))

        main = BoxLayout(
            orientation='vertical',
            padding=15,
            spacing=12,
            size_hint_y=None,
        )
        main.bind(minimum_height=main.setter('height'))

        # ============ العنوان ============
        main.add_widget(make_title_card(
            "مكتب النورس للتخليص الجمركي والخدمات اللوجستية", height=120))

        # ══════════════════════════════════════════════
        #   القسم 1: الأطراف والمراكز
        # ══════════════════════════════════════════════
        main.add_widget(make_section_header(
            "📋 القسم الأول: الأطراف والمراكز", height=45))

        parties_card = make_card(padding=[12, 12], spacing=10)
        parties_card.size_hint_y = None
        parties_card.height = 250

        # ---- الصف 1: العملاء + الموردون ----
        row_p1 = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=100, spacing=10)

        b_clients = make_button("👤 العملاء", BTN_GREEN, size=36, height=None)
        b_clients.size_hint_y = None
        b_clients.height = 100
        b_clients.bind(on_release=self.go_client)
        row_p1.add_widget(b_clients)

        b_suppliers = make_button("👥 الموردون", BTN_BROWN, size=36, height=None)
        b_suppliers.size_hint_y = None
        b_suppliers.height = 100
        b_suppliers.bind(on_release=self.go_supplier)
        row_p1.add_widget(b_suppliers)

        parties_card.add_widget(row_p1)

        # ---- الصف 2: المدينون + المراكز ----
        row_p2 = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=100, spacing=10)

        b_debtors = make_button("مدينون قروض شخصيه", BTN_GOLD, size=36, height=None)
        b_debtors.size_hint_y = None
        b_debtors.height = 100
        b_debtors.bind(on_release=self.go_debtors)
        row_p2.add_widget(b_debtors)

        b_centers = make_button("🏢 المراكز", BTN_GREEN, size=36, height=None)
        b_centers.size_hint_y = None
        b_centers.height = 100
        b_centers.bind(on_release=self.go_center)
        row_p2.add_widget(b_centers)

        parties_card.add_widget(row_p2)

        main.add_widget(parties_card)

        # ══════════════════════════════════════════════
        #   القسم 2: العمليات اليومية
        # ══════════════════════════════════════════════
        main.add_widget(make_section_header(
            "📝 القسم الثاني: العمليات اليومية", height=45))

        operations_card = make_card(padding=[12, 12], spacing=10)
        operations_card.size_hint_y = None
        operations_card.height = 250

        # ---- الصف 1: فاتورة + مصاريف ----
        row_o1 = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=100, spacing=10)

        b_invoice = make_button("📄 فاتورة جديدة", BTN_BLUE, size=36, height=None)
        b_invoice.size_hint_y = None
        b_invoice.height = 100
        b_invoice.bind(on_release=self.go_invoice)
        row_o1.add_widget(b_invoice)

        b_expenses = make_button("💸 المصاريف", BTN_BLUE, size=36, height=None)
        b_expenses.size_hint_y = None
        b_expenses.height = 100
        b_expenses.bind(on_release=self.go_expenses)
        row_o1.add_widget(b_expenses)

        operations_card.add_widget(row_o1)

        # ---- الصف 2: سند قبض + سند دفع ----
        row_o2 = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=100, spacing=10)

        b_receipt = make_button("🧾 سند قبض", BTN_BLUE, size=36, height=None)
        b_receipt.size_hint_y = None
        b_receipt.height = 100
        b_receipt.bind(on_release=self.go_receipt)
        row_o2.add_widget(b_receipt)

        b_payment = make_button("💳 سند دفع", BTN_BROWN, size=36, height=None)
        b_payment.size_hint_y = None
        b_payment.height = 100
        b_payment.bind(on_release=self.go_supplier_payment)
        row_o2.add_widget(b_payment)

        operations_card.add_widget(row_o2)

        main.add_widget(operations_card)

        # ══════════════════════════════════════════════
        #   القسم 3: البحث والطباعة
        # ══════════════════════════════════════════════
        main.add_widget(make_section_header(
            "🔍 القسم الثالث: البحث والطباعة", height=45))

        search_card = make_card(padding=[12, 12], spacing=10)
        search_card.size_hint_y = None
        search_card.height = 250

        # ---- الصف 1: كشف حساب + بحث فاتورة ----
        row_s1 = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=100, spacing=10)

        b4 = make_button("📋 كشف حساب", BTN_GOLD, size=36, height=None)
        b4.size_hint_y = None
        b4.height = 100
        b4.bind(on_release=self.go_search)
        row_s1.add_widget(b4)

        b5 = make_button("🔍 بحث عن فاتورة", BTN_GOLD, size=36, height=None)
        b5.size_hint_y = None
        b5.height = 100
        b5.bind(on_release=self.go_invoice_search)
        row_s1.add_widget(b5)

        search_card.add_widget(row_s1)

        # ---- الصف 2: طباعة فاتورة + ملف الفواتير ----
        row_s2 = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=100, spacing=10)

        b_print = make_button("🖨️ طباعة فاتورة", BTN_GOLD, size=36, height=None)
        b_print.size_hint_y = None
        b_print.height = 100
        b_print.bind(on_release=self.go_invoice_search)
        row_s2.add_widget(b_print)

        b_files = make_button("📁 ملف الفواتير", BTN_GREEN, size=36, height=None)
        b_files.size_hint_y = None
        b_files.height = 100
        b_files.bind(on_release=self.open_files_folder)
        row_s2.add_widget(b_files)

        search_card.add_widget(row_s2)

        main.add_widget(search_card)

        # ══════════════════════════════════════════════
        #   القسم 4: التقارير والإدارة
        # ══════════════════════════════════════════════
        main.add_widget(make_section_header(
            "📊 القسم الرابع: التقارير والإدارة", height=45))

        reports_card = make_card(padding=[12, 12], spacing=10)
        reports_card.size_hint_y = None
        reports_card.height = 250

        # ---- الصف 1: تقرير الأرصدة + السنوات المالية ----
        row_r1 = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=100, spacing=10)

        b_report = make_button("📊 تقرير الأرصدة", BTN_GOLD, size=36, height=None)
        b_report.size_hint_y = None
        b_report.height = 100
        b_report.bind(on_release=self.go_balances_report)
        row_r1.add_widget(b_report)

        b_year = make_button("📅 السنوات المالية", BTN_GOLD, size=36, height=None)
        b_year.size_hint_y = None
        b_year.height = 100
        b_year.bind(on_release=self.go_fiscal_year)
        row_r1.add_widget(b_year)

        reports_card.add_widget(row_r1)

        # ---- الصف 2: استيراد CSV + تصدير CSV ----
        row_r2 = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=100, spacing=10)

        b_import_csv = make_button("📥 استيراد CSV", BTN_GREEN, size=36, height=None)
        b_import_csv.size_hint_y = None
        b_import_csv.height = 100
        b_import_csv.bind(on_release=self.import_csv_action)
        row_r2.add_widget(b_import_csv)

        b_export_csv = make_button("📤 تصدير CSV", BTN_BLUE, size=36, height=None)
        b_export_csv.size_hint_y = None
        b_export_csv.height = 100
        b_export_csv.bind(on_release=self.export_csv_action)
        row_r2.add_widget(b_export_csv)

        reports_card.add_widget(row_r2)

        # ---- الصف 3: إعدادات الشركة (زر كامل العرض) ----
        b_settings = make_button("⚙ إعدادات الشركة", BTN_GOLD, size=36, height=None)
        b_settings.size_hint_y = None
        b_settings.height = 80
        b_settings.bind(on_release=self.go_company_settings)
        reports_card.add_widget(b_settings)

        # ضبط ارتفاع البطاقة ليتسع للصفوف الثلاثة (3 × 100 + الفراغات)
        reports_card.height = 370

        main.add_widget(reports_card)

        # ══════════════════════════════════════════════
        #   زر الخروج
        # ══════════════════════════════════════════════
        main.add_widget(BoxLayout(size_hint_y=None, height=30))

        b_exit = make_button("× خروج", BTN_RED, size=FONT_BUTTON, height=None)
        b_exit.size_hint_y = None
        b_exit.height = 80
        b_exit.bind(on_release=self.exit_app)
        main.add_widget(b_exit)

        main.add_widget(BoxLayout(size_hint_y=None, height=30))

        scroll.add_widget(main)
        root.add_widget(scroll)

        self.add_widget(root)

    # ══════════════════════════════════════════════
    #   الانتقال إلى شاشة إعدادات الشركة
    # ══════════════════════════════════════════════
    def go_company_settings(self, *args):
        self.manager.current = 'company_settings'

    # ========================================================
    #   دوال التنقل
    # ========================================================
    def go_client(self, *a):
        self.manager.current = 'client'

    def go_invoice(self, *a):
        self.manager.current = 'invoice'

    def go_receipt(self, *a):
        self.manager.current = 'receipt'

    def go_search(self, *a):
        self.manager.current = 'search'

    def go_invoice_search(self, *a):
        self.manager.current = 'invoice_search'

    def go_center(self, *a):
        self.manager.current = 'center'

    def go_supplier(self, *a):
        self.manager.current = 'supplier'

    def go_expenses(self, *a):
        self.manager.current = 'expenses'

    def go_debtors(self, *a):
        self.manager.current = 'debtors'

    def go_supplier_payment(self, *a):
        self.manager.current = 'supplier_payment'

    def go_balances_report(self, *a):
        self.manager.current = 'balances_report'

    def go_fiscal_year(self, *a):
        self.manager.current = 'fiscal_year'

    def exit_app(self, *a):
        from kivy.app import App
        App.get_running_app().stop()

    def open_files_folder(self, *a):
        """فتح مستعرض ملفات PDF داخل التطبيق."""
        try:
            from file_browser import FileBrowserPopup
            from pdf_generator import PDF_FOLDER   # ✅ مسار آمن للـ APK

            viewer = FileBrowserPopup(
                path=PDF_FOLDER,
                ar_func=ar,
                font_path=FONT_PATH,
                show_popup_func=show_popup,
            )
            viewer.open()
        except Exception as e:
            print("خطأ:", e)
            import traceback
            traceback.print_exc()
            show_popup("خطأ", str(e))

    # ═══════════════════════════════════════════════════
    #   استيراد / تصدير CSV
    # ═══════════════════════════════════════════════════
    def import_csv_action(self, *args):
        from kivy.app import App
        App.get_running_app().import_csv()

    def export_csv_action(self, *args):
        from kivy.app import App
        App.get_running_app().export_csv()
    
    # ========================================================
   





# ========================================================
#              شاشة إدخال العملاء
# ========================================================
class ClientScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # حالة التنقل بين العملاء
        self.clients = []       # [{'id':.., 'name':..}, ...]
        self.current_index = -1

        with self.canvas.before:
            Color(*BG_COLOR)
            self.bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        main = BoxLayout(orientation='vertical', padding=10, spacing=6)

        # ============ الهيدر ============
        header = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=65, spacing=8)

        back_top = make_button("↩", BTN_BROWN, size=30, height=1)
        back_top.size_hint_x = 0.15
        back_top.bind(on_release=self.back)
        header.add_widget(back_top)

        title_card = make_title_card("إضافة عميل جديد", height=65)
        title_card.size_hint_x = 1.2
        header.add_widget(title_card)

        main.add_widget(header)

        # ============ شريط التنقل ============
        nav_bar = BoxLayout(orientation='horizontal',
                            size_hint_y=None, height=90, spacing=10)

        self.new_btn = make_button("+ جديد", BTN_GREEN, size=40, height=None)
        self.new_btn.size_hint_y = None
        self.new_btn.height = 90
        self.new_btn.bind(on_release=self.new_client)
        nav_bar.add_widget(self.new_btn)

        self.next_btn = make_button("التالي »", BTN_SECONDARY, size=40, height=None)
        self.next_btn.size_hint_y = None
        self.next_btn.height = 90
        self.next_btn.bind(on_release=self.go_next)
        nav_bar.add_widget(self.next_btn)

        self.prev_btn = make_button("« السابق", BTN_SECONDARY, size=40, height=None)
        self.prev_btn.size_hint_y = None
        self.prev_btn.height = 90
        self.prev_btn.bind(on_release=self.go_previous)
        nav_bar.add_widget(self.prev_btn)

        main.add_widget(nav_bar)

        # ============ كارت النموذج ============
        card = make_card(padding=[15, 10], spacing=4)
        card.size_hint_y = None
        card.height = 350

        form = GridLayout(cols=2, spacing=4, padding=[0, 0])
        form.size_hint_y = None
        form.bind(minimum_height=form.setter('height'))

        LABEL_SIZE = 30
        LABEL_WIDTH = 170

        self.inp_name = make_input("اسم العميل", height=None)
        self.inp_name.size_hint_y = None
        self.inp_name.height = 90
        self.inp_name.font_size = 40

        self.inp_phone = make_input("رقم الهاتف", height=None)
        self.inp_phone.size_hint_y = None
        self.inp_phone.height = 90
        self.inp_phone.font_size = 40

        self.inp_addr = make_input("العنوان", height=None)
        self.inp_addr.size_hint_y = None
        self.inp_addr.height = 90
        self.inp_addr.font_size = 40

        fields = [
            ("اسم العميل", self.inp_name),
            ("رقم الهاتف", self.inp_phone),
            ("العنوان", self.inp_addr),
        ]

        for label, widget in fields:
            lbl = make_label(label, size=LABEL_SIZE,
                             color=TITLE_DARK, height=90)
            lbl.size_hint_x = None
            lbl.width = LABEL_WIDTH
            lbl.halign = 'right'
            lbl.valign = 'middle'
            lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
            form.add_widget(lbl)

            widget.size_hint_x = 1.2
            form.add_widget(widget)

        card.add_widget(form)
        main.add_widget(card)

        # ============ أزرار الحفظ والرجوع ============
        btns = BoxLayout(size_hint_y=None, height=95, spacing=10)

        save = make_button("✓ حفظ", BTN_GOLD, size=40, height=None)
        save.size_hint_y = None
        save.height = 95
        save.bind(on_release=self.save)
        btns.add_widget(save)

        back = make_button("↩ رجوع", BTN_BROWN, size=40, height=None)
        back.size_hint_y = None
        back.height = 95
        back.bind(on_release=self.back)
        btns.add_widget(back)

        main.add_widget(btns)
        main.add_widget(BoxLayout(size_hint_y=1))

        self.add_widget(main)

    # ====================================================
    def _update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

    # ====================================================
    def on_enter(self):
        # تحميل قائمة العملاء فقط (بدون عرض أي عميل)
        try:
            raw = db.get_clients()  # [(id, name), ...]
        except Exception:
            raw = []
    
        self.clients = [{'id': r[0], 'name': r[1]} for r in raw]
    
        # ✅ دائماً ابدأ بنموذج جديد فارغ
        self.current_index = -1
        self._start_new_client()

    # ====================================================
    def _start_new_client(self):
        self.inp_name.text = ""
        self.inp_phone.text = ""
        self.inp_addr.text = ""
        self.current_index = -1

    # ====================================================
    def load_client(self, client):
        cid = client['id']
        try:
            full = db.get_client_by_id(cid)  # (id, name, phone, address)
        except Exception:
            full = None

        if full:
            self.inp_name.text = full[1] or ''
            self.inp_phone.text = full[2] or ''
            self.inp_addr.text = full[3] or ''
        else:
            self.inp_name.text = client.get('name', '') or ''
            self.inp_phone.text = ''
            self.inp_addr.text = ''

    # ====================================================
    def new_client(self, *a):
        self._start_new_client()
        show_popup("جديد", "جاهز لإدخال عميل جديد")

    def go_next(self, *a):
        if not self.clients:
            show_popup("تنبيه", "لا يوجد عملاء محفوظون")
            return
        if self.current_index >= len(self.clients) - 1:
            show_popup("تنبيه", "هذا آخر عميل")
            return
        self.current_index += 1
        self.load_client(self.clients[self.current_index])

    def go_previous(self, *a):
        if not self.clients:
            show_popup("تنبيه", "لا يوجد عملاء محفوظون")
            return
    
        # ✅ إذا كنا في نموذج جديد، اذهب لآخر عميل
        if self.current_index == -1:
            self.current_index = len(self.clients) - 1
            self.load_client(self.clients[self.current_index])
            return
    
        if self.current_index <= 0:
            show_popup("تنبيه", "هذا أول عميل")
            return
    
        self.current_index -= 1
        self.load_client(self.clients[self.current_index])

    # ====================================================
    def save(self, *a):
        
    
        
        name = self.inp_name.text.strip()
        if not name:
            show_popup("خطأ", "أدخل اسم العميل")
            return

        try:
            if self.current_index >= 0:
                # تعديل عميل موجود
                cid = self.clients[self.current_index]['id']
                db.update_client(
                    cid,
                    name,
                    self.inp_phone.text.strip(),
                    self.inp_addr.text.strip())

                self.clients[self.current_index]['name'] = name
                show_popup("تم", "تم تعديل بيانات العميل")

            else:
                # إضافة عميل جديد
                db.add_client(name,
                              self.inp_phone.text.strip(),
                              self.inp_addr.text.strip())

                # إعادة تحميل القائمة من DB
                raw = db.get_clients()
                self.clients = [{'id': r[0], 'name': r[1]} for r in raw]
                self.current_index = len(self.clients) - 1

                show_popup("تم", "تم حفظ العميل بنجاح")

        except Exception as e:
            show_popup("خطأ", str(e))
            import traceback
            traceback.print_exc()

    def back(self, *a):
        self.manager.current = 'main'
# ========================================================
#              شاشة إدخال المراكز
# ========================================================
class CenterScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # حالة التنقل بين المراكز
        self.centers = []       # [{'id':.., 'name':..}, ...]
        self.current_index = -1

        with self.canvas.before:
            Color(*BG_COLOR)
            self.bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        main = BoxLayout(orientation='vertical', padding=10, spacing=6)

        # ============ العنوان ============
        header = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=65, spacing=8)

        back_top = make_button("↩", BTN_BROWN, size=30, height=1)
        back_top.size_hint_x = 0.15
        back_top.bind(on_release=self.back)
        header.add_widget(back_top)

        title_card = make_title_card("إضافة مركز جديد", height=65)
        title_card.size_hint_x = 1.2
        header.add_widget(title_card)

        main.add_widget(header)

        # ============ شريط التنقل ============
        nav_bar = BoxLayout(orientation='horizontal',
                            size_hint_y=None, height=90, spacing=10)

        self.new_btn = make_button("+ جديد", BTN_GREEN, size=40, height=None)
        self.new_btn.size_hint_y = None
        self.new_btn.height = 90
        self.new_btn.bind(on_release=self.new_center)
        nav_bar.add_widget(self.new_btn)

        self.next_btn = make_button("التالي »", BTN_SECONDARY, size=40, height=None)
        self.next_btn.size_hint_y = None
        self.next_btn.height = 90
        self.next_btn.bind(on_release=self.go_next)
        nav_bar.add_widget(self.next_btn)

        self.prev_btn = make_button("« السابق", BTN_SECONDARY, size=40, height=None)
        self.prev_btn.size_hint_y = None
        self.prev_btn.height = 90
        self.prev_btn.bind(on_release=self.go_previous)
        nav_bar.add_widget(self.prev_btn)

        main.add_widget(nav_bar)

        # ============ حقل الإدخال ============
        card = make_card(padding=[15, 10], spacing=4)
        card.size_hint_y = None
        card.height = 200

        form = GridLayout(cols=2, spacing=4, padding=[0, 0])
        form.size_hint_y = None
        form.bind(minimum_height=form.setter('height'))

        self.inp_name = make_input("اسم المركز", height=None)
        self.inp_name.size_hint_y = None
        self.inp_name.height = 90
        self.inp_name.font_size = 40

        lbl = make_label("اسم المركز", size=30, color=TITLE_DARK, height=90)
        lbl.size_hint_x = None
        lbl.width = 170
        lbl.halign = 'right'
        lbl.valign = 'middle'
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        form.add_widget(lbl)

        self.inp_name.size_hint_x = 1.2
        form.add_widget(self.inp_name)

        card.add_widget(form)
        main.add_widget(card)

        # ============ أزرار الحفظ والرجوع ============
        btns = BoxLayout(size_hint_y=None, height=95, spacing=10)

        save = make_button("✓ حفظ", BTN_GOLD, size=40, height=None)
        save.size_hint_y = None
        save.height = 95
        save.bind(on_release=self.save)
        btns.add_widget(save)

        back = make_button("↩ رجوع", BTN_BROWN, size=40, height=None)
        back.size_hint_y = None
        back.height = 95
        back.bind(on_release=self.back)
        btns.add_widget(back)

        main.add_widget(btns)

        # ============ قائمة المراكز المسجلة ============
        main.add_widget(make_section_header("المراكز المسجلة", height=45))

        self.centers_scroll = ScrollView(size_hint=(1, 1))
        self.centers_container = GridLayout(cols=1, size_hint_y=None, spacing=6)
        self.centers_container.bind(
            minimum_height=self.centers_container.setter('height'))
        self.centers_scroll.add_widget(self.centers_container)
        main.add_widget(self.centers_scroll)

        self.add_widget(main)

    # ====================================================
    def _update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

    # ====================================================
    def on_enter(self):
        # تحميل قائمة المراكز في القائمة السفلية
        self.load_centers()
    
        # ✅ دائماً ابدأ بنموذج جديد فارغ
        self.current_index = -1
        self._start_new_center()

    # ====================================================
    def load_centers(self):
        self.centers_container.clear_widgets()
        try:
            raw = db.get_centers()  # [(id, name), ...]
        except Exception:
            raw = []

        # توحيد الشكل
        self.centers = []
        for item in raw:
            if isinstance(item, dict):
                self.centers.append(item)
            else:
                cid, cname = item[0], item[1]
                self.centers.append({'id': cid, 'name': cname})

        if not self.centers:
            self.centers_container.add_widget(make_label(
                "لا توجد مراكز مسجلة بعد",
                size=FONT_TEXT, color=HINT_COLOR, height=70))
            return

        for c in self.centers:
            cid = c['id']
            cname = c['name']
            row = BoxLayout(orientation='horizontal',
                            size_hint_y=None, height=75, spacing=6)

            lbl = make_label(cname, size=FONT_TEXT,
                             color=TEXT_DARK, height=75)
            lbl.size_hint_x = 0.75
            row.add_widget(lbl)

            del_btn = make_button("×", BTN_RED, size=40, height=None)
            del_btn.size_hint_y = None
            del_btn.height = 70
            del_btn.size_hint_x = 0.25
            del_btn.bind(on_release=lambda x, ci=cid, cn=cname: self.delete_center(ci, cn))
            row.add_widget(del_btn)

            self.centers_container.add_widget(row)

    # ====================================================
    def _start_new_center(self):
        self.inp_name.text = ""
        self.current_index = -1

    def load_center(self, center):
        self.inp_name.text = center.get('name', '') or ''

    # ====================================================
    def new_center(self, *a):
        self._start_new_center()
        show_popup("جديد", "جاهز لإدخال مركز جديد")

    def go_next(self, *a):
        if not self.centers:
            show_popup("تنبيه", "لا توجد مراكز محفوظة")
            return
        if self.current_index >= len(self.centers) - 1:
            show_popup("تنبيه", "هذا آخر مركز")
            return
        self.current_index += 1
        self.load_center(self.centers[self.current_index])

    def go_previous(self, *a):
        if not self.centers:
            show_popup("تنبيه", "لا توجد مراكز محفوظة")
            return
    
        # ✅ إذا كنا في نموذج جديد، اذهب لآخر مركز
        if self.current_index == -1:
            self.current_index = len(self.centers) - 1
            self.load_center(self.centers[self.current_index])
            return
    
        if self.current_index <= 0:
            show_popup("تنبيه", "هذا أول مركز")
            return
    
        self.current_index -= 1
        self.load_center(self.centers[self.current_index])

    # ====================================================
    def save(self, *a):
        name = self.inp_name.text.strip()
        if not name:
            show_popup("خطأ", "أدخل اسم المركز")
            return

        try:
            if self.current_index >= 0:
                # تعديل مركز موجود
                center = self.centers[self.current_index]
                db.update_center(center['id'], name)
                self.centers[self.current_index]['name'] = name

                show_popup("تم", "تم تعديل اسم المركز")
                self.load_centers()

            else:
                # إضافة مركز جديد
                db.add_center(name)
                show_popup("تم", "تم حفظ المركز بنجاح")

                self.load_centers()
                if self.centers:
                    self.current_index = len(self.centers) - 1
                    self.load_center(self.centers[self.current_index])
                else:
                    self.inp_name.text = ""

        except Exception as e:
            show_popup("خطأ", str(e))
            import traceback
            traceback.print_exc()

    # ====================================================
    def delete_center(self, center_id, center_name):
        from kivy.uix.popup import Popup

        content = BoxLayout(orientation='vertical', padding=20, spacing=15)
        content.add_widget(make_label(
            "هل تريد حذف: {}?".format(center_name),
            size=FONT_TEXT, color=TEXT_DARK, height=80))

        btns = BoxLayout(size_hint_y=None, height=80, spacing=10)

        popup = Popup(
            title=ar("تأكيد الحذف"),
            title_font=FONT_PATH,
            title_size=FONT_BUTTON,
            title_color=TEXT_LIGHT,
            content=content,
            size_hint=(0.85, 0.35),
            background_color=CARD_BG,
            background='',
            separator_color=BTN_GOLD)

        yes = make_button("نعم", BTN_RED, size=40, height=None)
        yes.size_hint_y = None
        yes.height = 80
        yes.bind(on_release=lambda x: [self._do_delete(center_id), popup.dismiss()])
        btns.add_widget(yes)

        no = make_button("لا", BTN_SECONDARY, size=40, height=None)
        no.size_hint_y = None
        no.height = 80
        no.bind(on_release=lambda x: popup.dismiss())
        btns.add_widget(no)

        content.add_widget(btns)
        popup.open()

    def _do_delete(self, center_id):
        try:
            db.delete_center(center_id)
            self.load_centers()

            if self.centers:
                self.current_index = min(self.current_index, len(self.centers) - 1)
                self.load_center(self.centers[self.current_index])
            else:
                self.current_index = -1
                self._start_new_center()

            show_popup("تم", "تم حذف المركز")
        except Exception as e:
            show_popup("خطأ", str(e))

    def back(self, *a):
        self.manager.current = 'main'

# ========================================================
#              شاشة إدخال الفاتورة (تصميم مضغوط)
# ========================================================

class InvoiceScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.clients = []
        self.selected_client_id = None
        self.selected_client_name = None
        self.centers = []
        self.selected_center_id = None
        self.selected_center_name = None
        self.last_saved_invoice = None
        self.current_invoice_no = ""
        self.current_invoice_id = None
        self.items = []
        self.drivers = []
        self.is_loading = False
        self._loading_center = False
        
        with self.canvas.before:
            Color(*BG_COLOR)
            self.bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)
        
        root = BoxLayout(orientation='vertical')
        self.scroll = ScrollView(size_hint=(1, 1))
        
        main = BoxLayout(orientation='vertical', padding=10, spacing=10,
                         size_hint_y=None)
        main.bind(minimum_height=main.setter('height'))
        
        # ========================================================
        #   الصف 1: العنوان + زر PDF
        # ========================================================
        header = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=95, spacing=10)
        
        title_card = make_title_card("فاتورة متعددة البنود", height=95)
        title_card.size_hint_x = 0.65
        header.add_widget(title_card)
        
        print_btn = make_button("PDF", BTN_BLUE, size=40, height=None)
        print_btn.size_hint_y = None
        print_btn.height = 95
        print_btn.size_hint_x = 0.35
        print_btn.bind(on_release=self.print_pdf)
        header.add_widget(print_btn)
        
        main.add_widget(header)
        
        # ========================================================
        #   الصف 2: أزرار التنقل
        # ========================================================
        nav_bar = BoxLayout(orientation='horizontal',
                            size_hint_y=None, height=90, spacing=10)
        
        self.new_btn = make_button("+ جديد", BTN_GREEN, size=40, height=None)
        self.new_btn.size_hint_y = None
        self.new_btn.height = 90
        self.new_btn.bind(on_release=self.new_invoice)
        nav_bar.add_widget(self.new_btn)
        
        self.next_btn = make_button("التالي »", BTN_SECONDARY, size=40, height=None)
        self.next_btn.size_hint_y = None
        self.next_btn.height = 90
        self.next_btn.bind(on_release=self.go_next)
        nav_bar.add_widget(self.next_btn)
        
        self.prev_btn = make_button("« السابق", BTN_SECONDARY, size=40, height=None)
        self.prev_btn.size_hint_y = None
        self.prev_btn.height = 90
        self.prev_btn.bind(on_release=self.go_previous)
        nav_bar.add_widget(self.prev_btn)
        
        main.add_widget(nav_bar)
        
        # ========================================================
        #   بطاقة المعلومات
        # ========================================================
        info_card = make_card(padding=[12, 10], spacing=8)
        info_card.size_hint_y = None
        info_card.height = 340
        
        FIELD_HEIGHT = 100
        
        # ---------- الصف A: رقم الفاتورة + اسم المركز + العميل ----------
        row_a = BoxLayout(orientation='horizontal',
                          size_hint_y=None, height=FIELD_HEIGHT,
                          spacing=8)
        
        self.invoice_no_label = make_readonly_input("—", size=30)
        self.invoice_no_label.height = FIELD_HEIGHT
        self.invoice_no_label.size_hint_x = 0.22
        row_a.add_widget(self.invoice_no_label)
        
        self.center_spinner = Spinner(
            text=ar("اختر المركز"),
            values=["—"],
            font_name=FONT_PATH,
            font_size=40,
            background_color=BTN_BROWN,
            background_normal='',
            background_down='',
            color=TEXT_LIGHT,
            size_hint_y=None,
            size_hint_x=0.38,
            height=FIELD_HEIGHT,
            option_cls=ArabicSpinnerOption,
        )
        self.center_spinner.bind(text=self.on_center_changed)
        row_a.add_widget(self.center_spinner)
        
        self.client_btn = make_button("اختر العميل", BTN_BROWN, size=40, height=None)
        self.client_btn.size_hint_y = None
        self.client_btn.height = FIELD_HEIGHT
        self.client_btn.size_hint_x = 0.40
        self.client_btn.bind(on_release=self.open_selector)
        row_a.add_widget(self.client_btn)
        
        info_card.add_widget(row_a)
        
        # ---------- الصف B: التاريخ + عدد القواطر + رقم البيان ----------
        row_b = BoxLayout(orientation='horizontal',
                          size_hint_y=None, height=FIELD_HEIGHT,
                          spacing=8)
        
        self.date = make_input("التاريخ", height=None)
        self.date.size_hint_y = None
        self.date.height = FIELD_HEIGHT
        self.date.font_size = 40
        self.date.size_hint_x = 0.30
        row_b.add_widget(self.date)
        
        self.qawakir = make_input("عدد القواطر", height=None)
        self.qawakir.size_hint_y = None
        self.qawakir.height = FIELD_HEIGHT
        self.qawakir.font_size = 40
        self.qawakir.size_hint_x = 0.30
        self.qawakir.input_filter = 'int'
        row_b.add_widget(self.qawakir)
        
        self.stmt = make_input("رقم البيان", height=None)
        self.stmt.size_hint_y = None
        self.stmt.height = FIELD_HEIGHT
        self.stmt.font_size = 40
        self.stmt.size_hint_x = 0.40
        row_b.add_widget(self.stmt)
        
        info_card.add_widget(row_b)
        
        # ---------- الصف C: الملاحظات ----------
        self.notes = make_input("ملاحظات", height=None)
        self.notes.size_hint_y = None
        self.notes.height = FIELD_HEIGHT
        self.notes.font_size = 40
        info_card.add_widget(self.notes)
        
        main.add_widget(info_card)
        
        # ========================================================
        #   🚚 قسم السائقين / القواطر
        # ========================================================
        main.add_widget(make_section_header("السائقين / القواطر", height=60))
        
        drivers_card = make_card(padding=[15, 12], spacing=8)
        drivers_card.size_hint_y = None
        
        self.drivers_container = BoxLayout(orientation='vertical',
                                            size_hint_y=None, spacing=8)
        self.drivers_container.bind(
            minimum_height=self.drivers_container.setter('height'))
        drivers_card.add_widget(self.drivers_container)
        
        def update_drivers_card_height(*args):
            drivers_card.height = self.drivers_container.height + 44
        
        self.drivers_container.bind(height=update_drivers_card_height)
        drivers_card.height = 110
        
        main.add_widget(drivers_card)
        
        # ========================================================
        #   قسم البنود
        # ========================================================
        main.add_widget(make_section_header("بنود الفاتورة", height=90))
        
        items_card = make_card(padding=[15, 12], spacing=8)
        items_card.size_hint_y = None
        
        self.items_container = BoxLayout(orientation='vertical',
                                          size_hint_y=None, spacing=8)
        self.items_container.bind(minimum_height=self.items_container.setter('height'))
        items_card.add_widget(self.items_container)
        
        def update_items_card_height(*args):
            items_card.height = self.items_container.height + 44
        
        self.items_container.bind(height=update_items_card_height)
        items_card.height = 110
        
        main.add_widget(items_card)
        
        # ========================================================
        #   صندوق الإجمالي
        # ========================================================
        total_bar = BoxLayout(orientation='horizontal',
                               size_hint_y=None, height=95,
                               padding=[25, 15], spacing=20)
        
        with total_bar.canvas.before:
            Color(*TABLE_HEADER_BG)
            total_bar._rect = RoundedRectangle(
                pos=total_bar.pos, size=total_bar.size,
                radius=[8, 8, 8, 8])
            Color(*BTN_GOLD)
            total_bar._border = Line(
                rounded_rectangle=(total_bar.x, total_bar.y,
                                   total_bar.width, total_bar.height, 8),
                width=3)
        
        def update_total_bar(*args):
            total_bar._rect.pos = total_bar.pos
            total_bar._rect.size = total_bar.size
            total_bar._border.rounded_rectangle = (
                total_bar.x, total_bar.y,
                total_bar.width, total_bar.height, 8)
        
        total_bar.bind(pos=update_total_bar, size=update_total_bar)
        
        total_bar.add_widget(make_label("الإجمالي:", size=40,
                                         color=BTN_GOLD, bold=True))
        self.total_label = make_label("0", size=36,
                                       color=BTN_GOLD, bold=True)
        total_bar.add_widget(self.total_label)
        
        main.add_widget(total_bar)
        
        # ========================================================
        #   أزرار الحفظ والرجوع
        # ========================================================
        btns = BoxLayout(size_hint_y=None, height=90, spacing=12)
        
        save = make_button("✓ حفظ", BTN_GOLD, size=40, height=None)
        save.size_hint_y = None
        save.height = 90
        save.bind(on_release=self.save)
        btns.add_widget(save)
        
        back = make_button("↩ رجوع", BTN_BROWN, size=40, height=None)
        back.size_hint_y = None
        back.height = 90
        back.bind(on_release=self.back)
        btns.add_widget(back)
        
        main.add_widget(btns)
        main.add_widget(BoxLayout(size_hint_y=None, height=20))
        
        self.scroll.add_widget(main)
        root.add_widget(self.scroll)
        self.add_widget(root)
    
    # ========================================================
    #   🎨 تحديث الخلفية
    # ========================================================
    
    # ========================================================
    #   🎨 تحديث الخلفية
    # ========================================================
    def _update_bg(self, *args):           # ← ✅ أضف الدالة هنا
        self.bg.pos = self.pos
        self.bg.size = self.size
    
    def _scroll_to_bottom(self, *args):    # ← ✅ في نفس المكان
        """تمرير ScrollView إلى الأسفل لعرض الصف الجديد"""
        try:
            self.scroll.scroll_y = 0.0
        except Exception as e:
            print("خطأ في التمرير:", e)
    
    # ========================================================
    #   👤 اختيار العميل
    # ========================================================
    
        
    def open_selector(self, *a):
        if not self.clients:
            show_popup("تنبيه", "لا يوجد عملاء. أضف عميلاً أولاً.")
            return
        selector = ClientSelector(self.clients, self.on_client_selected)
        selector.open()
    
    def on_client_selected(self, cid, name):
        self.selected_client_id = cid
        self.selected_client_name = name
        self.client_btn.text = ar(name)
        self.client_btn._color.rgba = BTN_GREEN
    
    # ========================================================
    #   🏢 المراكز
    # ========================================================
    def load_centers(self):
        try:
            self.centers = db.get_centers()
            self.centers_display = []
            values = []
            
            for cid, cname in self.centers:
                display = ar(cname)
                self.centers_display.append((cid, cname, display))
                values.append(display)
            
            self.center_spinner.values = values
        except Exception as e:
            print("❌ خطأ في تحميل المراكز:", e)
            import traceback
            traceback.print_exc()
    
    def on_center_selected(self, spinner, text):
        if self._loading_center:
            return
        
        if not text or text == ar("اختر المركز") or text == "—":
            self.selected_center_id = None
            self.selected_center_name = None
            return
        
        for cid, original, display in self.centers_display:
            if display == text or original == text:
                self.selected_center_id = cid
                self.selected_center_name = original
                spinner.background_color = BTN_GREEN
                return
        
        self.selected_center_id = None
        self.selected_center_name = None
    
    def on_center_changed(self, spinner, text):
        if self._loading_center:
            return
        
        if not text or text == ar("اختر المركز") or text == "—":
            self.selected_center_id = None
            self.selected_center_name = None
            return
        
        for cid, original, display in self.centers_display:
            if display == text or original == text:
                self.selected_center_id = cid
                self.selected_center_name = original
                spinner.background_color = BTN_GREEN
                return
        
        self.selected_center_id = None
        self.selected_center_name = None
    
    # ========================================================
    #   🚚 إدارة السائقين / القواطر
    # ========================================================
    def _scroll_to_bottom(self, *args):
        """تمرير ScrollView إلى الأسفل لعرض الصف الجديد"""
        try:
            Clock.schedule_once(self._do_scroll, 0.1)
        except Exception as e:
            print("خطأ في التمرير:", e)
    
    def _do_scroll(self, *args):
        """تنفيذ التمرير بعد تحديث الأبعاد"""
        try:
            self.scroll.scroll_y = 0.0
        except Exception as e:
            print("خطأ في التمرير:", e)
    
    def _scroll_to_widget(self, widget):
        """تمرير ScrollView لعرض widget معين (أفضل من scroll_y)"""
        try:
            def _do(dt):
                try:
                    content = self.scroll.children[0]
                    content_height = content.height
                    if content_height <= 0:
                        self.scroll.scroll_y = 0.0
                        return
                    
                    widget_top = widget.top
                    ratio = widget_top / content_height
                    new_scroll_y = 1.0 - ratio
                    new_scroll_y = max(0.0, min(1.0, new_scroll_y))
                    self.scroll.scroll_y = new_scroll_y
                except Exception as e:
                    self.scroll.scroll_y = 0.0
            
            Clock.schedule_once(_do, 0.2)
        except Exception as e:
            print("خطأ في التمرير:", e)
    
    def add_driver(self, *a, insert_after=None, scroll=True):
        row = BoxLayout(orientation='horizontal',
                        size_hint_y=None, height=90, spacing=6)
        
        driver_input = make_input("اسم السائق", height=None)
        driver_input.size_hint_y = None
        driver_input.height = 90
        driver_input.font_size = 35
        driver_input.size_hint_x = 1.0
        row.add_widget(driver_input)
        
        plate_input = make_input("رقم اللوحة", height=None)
        plate_input.size_hint_y = None
        plate_input.height = 90
        plate_input.font_size = 35
        plate_input.size_hint_x = 0.85
        row.add_widget(plate_input)
        
        goods_input = make_input("نوع البضاعة", height=None)
        goods_input.size_hint_y = None
        goods_input.height = 90
        goods_input.font_size = 35
        goods_input.size_hint_x = 0.85
        row.add_widget(goods_input)
        
        add_btn = make_button("+", BTN_GREEN, size=45, height=None)
        add_btn.size_hint_y = None
        add_btn.height = 90
        add_btn.size_hint_x = 0.14
        add_btn.bind(on_release=lambda x: self.add_driver())
        row.add_widget(add_btn)
        
        del_btn = make_button("×", BTN_RED, size=45, height=None)
        del_btn.size_hint_y = None
        del_btn.height = 90
        del_btn.size_hint_x = 0.14
        del_btn.bind(on_release=lambda x: self.remove_driver(row))
        row.add_widget(del_btn)
        
        driver_data = {
            'row': row,
            'driver': driver_input,
            'plate': plate_input,
            'goods': goods_input,
        }
        
        if insert_after is None:
            self.drivers.insert(0, driver_data)
        else:
            idx = None
            for i, item in enumerate(self.drivers):
                if item['row'] == insert_after:
                    idx = i
                    break
            if idx is not None:
                self.drivers.insert(idx + 1, driver_data)
            else:
                self.drivers.append(driver_data)
        
        self.rebuild_drivers_container()
        self.drivers_container.do_layout()
        return driver_data

    def add_driver_after(self, current_row):
        self.add_driver(insert_after=current_row)
    
    def rebuild_drivers_container(self):
        self.drivers_container.clear_widgets()
        for item in self.drivers:
            self.drivers_container.add_widget(item['row'])
    
    def remove_driver(self, row):
        if len(self.drivers) <= 1:
            show_popup("تنبيه", "يجب أن يبقى سائق واحد على الأقل")
            return
        
        self.drivers_container.remove_widget(row)
        for i, item in enumerate(self.drivers):
            if item['row'] == row:
                self.drivers.pop(i)
                break
    
    # ========================================================
    #   📋 إدارة البنود
    # ========================================================
    def add_item(self, *a, insert_after=None, scroll=True):
        row = BoxLayout(orientation='horizontal',
                        size_hint_y=None, height=95, spacing=8)
        
        desc_input = make_input("وصف البند", height=None)
        desc_input.size_hint_y = None
        desc_input.height = 95
        desc_input.font_size = 40
        desc_input.size_hint_x = 1.0
        row.add_widget(desc_input)
        
        amount_input = make_input("المبلغ", height=None)
        amount_input.size_hint_y = None
        amount_input.height = 95
        amount_input.font_size = 40
        amount_input.input_filter = 'float'
        amount_input.size_hint_x = 0.5
        amount_input.bind(text=self.update_total)
        row.add_widget(amount_input)
        
        add_btn = make_button("+", BTN_GREEN, size=55, height=None)
        add_btn.size_hint_y = None
        add_btn.height = 95
        add_btn.size_hint_x = 0.14
        add_btn.bind(on_release=lambda x: self.add_item())
        row.add_widget(add_btn)
        
        del_btn = make_button("×", BTN_RED, size=55, height=None)
        del_btn.size_hint_y = None
        del_btn.height = 95
        del_btn.size_hint_x = 0.14
        del_btn.bind(on_release=lambda x: self.remove_item(row))
        row.add_widget(del_btn)
        
        item_data = {
            'row': row,
            'desc': desc_input,
            'amount': amount_input,
        }
        
        if insert_after is None:
            self.items.insert(0, item_data)
        else:
            idx = None
            for i, item in enumerate(self.items):
                if item['row'] == insert_after:
                    idx = i
                    break
            if idx is not None:
                self.items.insert(idx + 1, item_data)
            else:
                self.items.append(item_data)
        
        self.rebuild_items_container()
        self.items_container.do_layout()
        self.update_total()
        return item_data

    def add_item_after(self, current_row):
        self.add_item(insert_after=current_row)
    
    def rebuild_items_container(self):
        self.items_container.clear_widgets()
        for item in self.items:
            self.items_container.add_widget(item['row'])
    
    def remove_item(self, row):
        if len(self.items) <= 1:
            show_popup("تنبيه", "يجب أن تبقى بنداً واحداً على الأقل")
            return
        
        self.items_container.remove_widget(row)
        for i, item in enumerate(self.items):
            if item['row'] == row:
                self.items.pop(i)
                break
        self.update_total()
    
    def update_total(self, *a):
        total = 0.0
        for item in self.items:
            val = item['amount'].text.strip()
            if val:
                try:
                    total += float(val)
                except ValueError:
                    pass
        self.total_label.text = ar(fmt_money(round(total, 2)))
    
    # ========================================================
    #   🔢 إدارة أرقام الفواتير
    # ========================================================
    def update_invoice_no(self):
        if self.current_invoice_id is not None:
            return
        try:
            next_no = db.get_next_invoice_number()
            self.current_invoice_no = next_no
            self.invoice_no_label.text = next_no
        except Exception as e:
            print("خطأ:", e)
    
    def on_enter(self):
        try:
            self.clients = db.get_clients()
            self.load_centers()
            self._reset_to_new()
        except Exception as e:
            print("خطأ:", e)
            import traceback
            traceback.print_exc()
    
    def _reset_to_new(self):
        self.current_invoice_id = None
        self.selected_client_id = None
        self.selected_client_name = None
        self.selected_center_id = None
        self.selected_center_name = None
        self.client_btn.text = ar("اختر العميل")
        self.client_btn._color.rgba = BTN_BROWN
        
        self._loading_center = True
        self.center_spinner.text = ar("اختر المركز")
        self.center_spinner.background_color = BTN_BROWN
        self._loading_center = False
        
        self.date.text = today_str()
        self.stmt.text = ""
        self.qawakir.text = ""
        self.notes.text = ""
        
        # البنود (بدون تمرير)
        self.items_container.clear_widgets()
        self.items = []
        self.update_total()
        self.add_item(scroll=False)
        
        # 🚚 السائقون (بدون تمرير)
        self.drivers_container.clear_widgets()
        self.drivers = []
        self.add_driver(scroll=False)
        
        self.last_saved_invoice = None
        self.update_invoice_no()
    
    def load_invoice(self, invoice_id):
        try:
            inv, items = db.get_invoice_by_id(invoice_id)
            if not inv:
                show_popup("خطأ", "لم يتم العثور على الفاتورة")
                return
            
            (iid, cid, date, amount, details,
             stmt_no, goods, invoice_no, previous, notes,
             qawakir_count, center_name) = inv
            
            self.is_loading = True
            self.current_invoice_id = iid
            self.current_invoice_no = invoice_no or ""
            
            self.invoice_no_label.text = invoice_no or "—"
            
            # ✅ تحميل العميل
            client_info = db.get_client_name_by_invoice(iid)
            if client_info and client_info[0]:
                self.selected_client_id = client_info[0]
                self.selected_client_name = client_info[1]
                self.client_btn.text = ar(client_info[1] or "—")
                self.client_btn._color.rgba = BTN_GREEN
            else:
                self.selected_client_id = None
                self.selected_client_name = None
                self.client_btn.text = ar("—")
                self.client_btn._color.rgba = BTN_BROWN
            
            # ✅ تحميل اسم المركز
            self._loading_center = True
            self.selected_center_name = center_name or None
            self.selected_center_id = None
            
            if center_name:
                self.center_spinner.text = ar(center_name)
                self.center_spinner.background_color = BTN_GREEN
                for cid_c, original, display in self.centers_display:
                    if original == center_name:
                        self.selected_center_id = cid_c
                        break
            else:
                self.center_spinner.text = ar("اختر المركز")
                self.center_spinner.background_color = BTN_BROWN
            
            self._loading_center = False
            
            # ✅ تحميل باقي الحقول
            self.date.text = date or ""
            self.stmt.text = stmt_no or ""
            self.qawakir.text = qawakir_count or ""
            self.notes.text = notes or ""
            
            # ✅ تحميل البنود
            self.items_container.clear_widgets()
            self.items = []
            if items:
                # ⚠️ نضيف بترتيب معكوس (لأن add_item يُضيف في الأعلى)
                for desc, amt in reversed(items):
                    self.add_item(scroll=False)
                    self.items[0]['desc'].text = desc or ""
                    self.items[0]['amount'].text = fmt_money(amt or 0)
            else:
                self.add_item(scroll=False)
            
            self.update_total()
            
            # 🚚 تحميل السائقين
            self.drivers_container.clear_widgets()
            self.drivers = []
            try:
                drivers_data = db.get_invoice_drivers(iid)
            except Exception:
                drivers_data = []
            
            if drivers_data:
                # ⚠️ نضيف بترتيب معكوس (لأن add_driver يُضيف في الأعلى)
                for drv_row in reversed(drivers_data):
                    _id, drv, plt, gds = drv_row
                    self.add_driver(scroll=False)
                    self.drivers[0]['driver'].text = drv or ""
                    self.drivers[0]['plate'].text = plt or ""
                    self.drivers[0]['goods'].text = gds or ""
            else:
                self.add_driver(scroll=False)
            
            self.last_saved_invoice = {
                'date': date or "",
                'amount': amount or 0,
                'statement_no': stmt_no or "",
                'invoice_no': invoice_no or "",
                'notes': notes or "",
                'qawakir_count': qawakir_count or "",
                'center_name': center_name or "",
                'items': [(d, a) for d, a in items] if items else [],
            }
            
            self.is_loading = False
        
        except Exception as e:
            self.is_loading = False
            self._loading_center = False
            print("خطأ في تحميل الفاتورة:", e)
            import traceback
            traceback.print_exc()
            show_popup("خطأ", str(e))
    
    def go_previous(self, *a):
        if self.current_invoice_id is not None:
            prev_id, prev_no = db.get_previous_invoice(self.current_invoice_id)
            if prev_id is None:
                show_popup("تنبيه", "لا توجد فاتورة سابقة")
                return
            self.load_invoice(prev_id)
        else:
            last = db.get_last_invoice()
            if last and last[0]:
                self.load_invoice(last[0])
            else:
                show_popup("تنبيه", "لا توجد فواتير محفوظة بعد")
    
    def go_next(self, *a):
        if self.current_invoice_id is not None:
            next_id, next_no = db.get_next_invoice(self.current_invoice_id)
            if next_id is None:
                show_popup("تنبيه", "لا توجد فاتورة تالية — أنت في آخر فاتورة")
                return
            self.load_invoice(next_id)
        else:
            show_popup("تنبيه",
                       "أنت في فاتورة جديدة.\nاحفظها أو اضغط (السابق) لعرض الفواتير المحفوظة")
    
    def new_invoice(self, *a):
        self._reset_to_new()
    
    
    def save(self, *a):
        safe_date = normalize_date(self.date.text)   # ← حسبناها
        # ✅ حماية: منع الحفظ في سنة مغلقة (استخدم safe_date)
        if safe_date and db.is_year_closed(safe_date):        # ← استبدل
            show_popup(
                "سنة مغلقة",
                "السنة {} مغلقة مالياً.\n"
                "لا يمكن حفظ فواتير فيها.\n\n"
                "الحل: استخدم تاريخاً من السنة الحالية.".format(
                    safe_date[:4]))                             # ← استبدل
            return
    
        if self.selected_client_id is None:
            show_popup("خطأ", "اختر العميل أولاً")
            return
        if self.selected_client_id is None:
            show_popup("خطأ", "اختر العميل أولاً")
            return
        
        valid_items = []
        for item in self.items:
            desc = item['desc'].text.strip()
            amount_str = item['amount'].text.strip()
            if desc and amount_str:
                try:
                    amount = float(amount_str)
                    if amount < 0:
                        show_popup("خطأ", "المبلغ لا يمكن أن يكون سالباً")
                        return
                    valid_items.append((desc, round(amount, 2)))
                except ValueError:
                    show_popup("خطأ",
                               "قيمة غير صحيحة في المبلغ:\n" + amount_str)
                    return
        
        if not valid_items:
            show_popup("خطأ", "أضف بنداً واحداً على الأقل")
            return
        
       
        
        try:
            total = round(sum(amount for _, amount in valid_items), 2)
            qawakir_count = self.qawakir.text.strip()
            center_name = self.selected_center_name or ""
            
            drivers_list = []
            for drv in self.drivers:
                drv_name = drv['driver'].text.strip()
                plt_num = drv['plate'].text.strip()
                gds_type = drv['goods'].text.strip()
                if drv_name or plt_num or gds_type:
                    drivers_list.append((drv_name, plt_num, gds_type))
            
            if not drivers_list:
                show_popup("تنبيه", "أضف سائقاً واحداً على الأقل")
                return
            
            if self.current_invoice_id is not None:
                invoice_id = self.current_invoice_id
                invoice_no = self.current_invoice_no
                
                db.update_invoice(
                    invoice_id,
                    self.selected_client_id,
                    self.date.text,
                    total,
                    "",
                    self.stmt.text,
                    "",
                    invoice_no,
                    0,
                    self.notes.text,
                    qawakir_count,
                    center_name)
                
                db.delete_invoice_items(invoice_id)
                for desc, amount in valid_items:
                    db.add_invoice_item(invoice_id, desc, amount)
                
                db.delete_invoice_drivers(invoice_id)
                for drv_name, plt_num, gds_type in drivers_list:
                    db.add_invoice_driver(invoice_id, drv_name, plt_num, gds_type)
                
                show_popup("تم", "تم تحديث الفاتورة: {}".format(invoice_no))
            
            else:
                invoice_no = db.get_next_invoice_number()
                self.current_invoice_no = invoice_no
                
                invoice_id = db.add_invoice(
                    self.selected_client_id,
                    self.date.text,
                    total,
                    "",
                    self.stmt.text,
                    "",
                    invoice_no,
                    0,
                    self.notes.text,
                    qawakir_count,
                    center_name)
                
                for desc, amount in valid_items:
                    db.add_invoice_item(invoice_id, desc, amount)
                
                db.delete_invoice_drivers(invoice_id)
                for drv_name, plt_num, gds_type in drivers_list:
                    db.add_invoice_driver(invoice_id, drv_name, plt_num, gds_type)
                
                self.current_invoice_id = invoice_id
                self.invoice_no_label.text = invoice_no
                
                show_popup("تم",
                           "تم حفظ الفاتورة: {}\nعدد القواطر: {}\nالإجمالي: {}".format(
                               invoice_no, qawakir_count or '—', fmt_money(total)))
            
            self.last_saved_invoice = {
                'date': self.date.text,
                'amount': total,
                'statement_no': self.stmt.text,
                'invoice_no': self.current_invoice_no,
                'notes': self.notes.text,
                'qawakir_count': qawakir_count,
                'center_name': center_name,
                'items': valid_items,
                'drivers': drivers_list,
            }
        
        except Exception as e:
            show_popup("خطأ", str(e))
            import traceback
            traceback.print_exc()
    
    def print_pdf(self, *a):
        # ═══════════════════════════════════════════════════════
        #  🔴 الجزء 1: قراءة الفاتورة من قاعدة البيانات
        #  (يبقى هنا — خاص بهذه الشاشة)
        # ═══════════════════════════════════════════════════════
        if self.current_invoice_id is not None:
            try:
                inv, items = db.get_invoice_by_id(self.current_invoice_id)
                if inv:
                    (iid, cid, date, amount, details,
                     stmt_no, goods, invoice_no, previous, notes,
                     qawakir_count, center_name) = inv
                    
                    try:
                        drivers_data = db.get_invoice_drivers(self.current_invoice_id)
                    except Exception:
                        drivers_data = []
                    
                    self.last_saved_invoice = {
                        'date': date or "",
                        'amount': amount or 0,
                        'statement_no': stmt_no or "",
                        'invoice_no': invoice_no or "",
                        'notes': notes or "",
                        'qawakir_count': qawakir_count or "",
                        'center_name': center_name or "",
                        'items': [(d, a) for d, a in items] if items else [],
                        'drivers': [
                            {'driver': r[1] or "", 'plate': r[2] or "",
                             'goods': r[3] or ""} for r in drivers_data
                        ] if drivers_data else [],
                    }
            except Exception as e:
                print("خطأ في قراءة الفاتورة:", e)
        
        # ═══════════════════════════════════════════════════════
        #  🔴 الجزء 2: التحقق من وجود بيانات
        # ═══════════════════════════════════════════════════════
        if self.last_saved_invoice is None:
            show_popup("تنبيه", "احفظ الفاتورة أولاً")
            return
        if not self.selected_client_name:
            show_popup("تنبيه", "لم يتم اختيار عميل")
            return
        
        # ═══════════════════════════════════════════════════════
        #  🟢 الجزء 3: التوليد + الفتح (موحّد عبر PDFHelper)
        # ═══════════════════════════════════════════════════════
        from pdf_helper import PDFHelper
        from pdf_generator import generate_invoice_pdf
        
        fname = PDFHelper.build_invoice_filename(
            self.selected_client_name,
            self.last_saved_invoice.get('statement_no'))
        
        PDFHelper.generate_and_open(
            generate_func=generate_invoice_pdf,
            filename=fname,
            ar_func=ar,
            font_path=FONT_PATH,
            make_button_func=make_button,
            show_popup_func=show_popup,
            invoice_data=self.last_saved_invoice,
            client_name=self.selected_client_name,
        )
    
    def back(self, *a):
        self.manager.current = 'main'





# ========================================================
#              شاشة سند القبض
# ========================================================
# ========================================================
#              شاشة سند القبض (موحّدة: عميل + مدين لي)
# ========================================================
class ReceiptScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # ─── الحالة ───
        self.clients = []
        self.debtors = []
        self.receipts = []          # قائمة موحّدة للتنقل
        self.current_index = -1
        self.current_receipt_type = "client"  # 'client' أو 'debtor'
        self.selected_party_id = None
        self.selected_party_name = None
        self.current_receipt_no = ""
        self.last_saved_receipt = None

        with self.canvas.before:
            Color(*BG_COLOR)
            self.bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        main = BoxLayout(orientation='vertical', padding=10, spacing=6)

        # ============ الهيدر ============
        header = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=90, spacing=8)

        title_card = make_title_card("سند قبض", height=95)
        title_card.size_hint_x = 0.65
        header.add_widget(title_card)

        print_btn = make_button("PDF", BTN_BLUE, size=40, height=None)
        print_btn.size_hint_y = None
        print_btn.height = 95
        print_btn.size_hint_x = 0.35
        print_btn.bind(on_release=self.print_pdf)
        header.add_widget(print_btn)

        main.add_widget(header)

        # ============ شريط التنقل ============
        nav_bar = BoxLayout(orientation='horizontal',
                            size_hint_y=None, height=90, spacing=10)

        self.new_btn = make_button("+ جديد", BTN_GREEN, size=40, height=None)
        self.new_btn.size_hint_y = None
        self.new_btn.height = 90
        self.new_btn.bind(on_release=self.new_receipt)
        nav_bar.add_widget(self.new_btn)

        self.next_btn = make_button("التالي »", BTN_SECONDARY, size=40, height=None)
        self.next_btn.size_hint_y = None
        self.next_btn.height = 90
        self.next_btn.bind(on_release=self.go_next)
        nav_bar.add_widget(self.next_btn)

        self.prev_btn = make_button("« السابق", BTN_SECONDARY, size=40, height=None)
        self.prev_btn.size_hint_y = None
        self.prev_btn.height = 90
        self.prev_btn.bind(on_release=self.go_previous)
        nav_bar.add_widget(self.prev_btn)

        main.add_widget(nav_bar)

        # ============ شريط رقم السند ============
        receipt_bar = BoxLayout(
            orientation='horizontal',
            size_hint_y=None, height=90,
            padding=[20, 10], spacing=15,
        )

        with receipt_bar.canvas.before:
            Color(*BTN_GOLD)
            receipt_bar._rect = RoundedRectangle(
                pos=receipt_bar.pos, size=receipt_bar.size,
                radius=[8, 8, 8, 8])
            Color(*CARD_BORDER)
            receipt_bar._border = Line(
                rounded_rectangle=(receipt_bar.x, receipt_bar.y,
                                   receipt_bar.width, receipt_bar.height, 8),
                width=2)

        def update_bar(*args):
            receipt_bar._rect.pos = receipt_bar.pos
            receipt_bar._rect.size = receipt_bar.size
            receipt_bar._border.rounded_rectangle = (
                receipt_bar.x, receipt_bar.y,
                receipt_bar.width, receipt_bar.height, 8)

        receipt_bar.bind(pos=update_bar, size=update_bar)

        receipt_bar.add_widget(make_label(
            "رقم السند:", size=40, color=TEXT_LIGHT, bold=True))

        self.receipt_no_label = make_label(
            "—", size=38, color=TEXT_LIGHT, bold=True)
        receipt_bar.add_widget(self.receipt_no_label)

        main.add_widget(receipt_bar)

        # ============ كارت النموذج ============
        card = make_card(padding=[15, 10], spacing=4)
        card.size_hint_y = None
        card.height = 540

        form = GridLayout(cols=2, spacing=4, padding=[0, 0])
        form.size_hint_y = None
        form.bind(minimum_height=form.setter('height'))

        LABEL_SIZE = 36
        LABEL_WIDTH = 170

        # ─── نوع الطرف ───
        self.party_type_spinner = Spinner(
            text=ar("عميل"),
            values=[ar("عميل"), ar("مدين لي")],
            font_name=FONT_PATH,
            font_size=38,
            background_color=BTN_BLUE,
            background_normal='',
            background_down='',
            color=TEXT_LIGHT,
            size_hint_y=None,
            height=90,
            option_cls=ArabicSpinnerOption,
        )
        self.party_type_spinner.bind(text=self.on_party_type_changed)

        # ─── زر اختيار الطرف ───
        self.party_btn = make_button("اختر العميل", BTN_BROWN,
                                      size=38, height=None)
        self.party_btn.size_hint_y = None
        self.party_btn.height = 90
        self.party_btn.bind(on_release=self.open_party_selector)

        # ─── التاريخ ───
        self.date = make_input("التاريخ", height=None)
        self.date.size_hint_y = None
        self.date.height = 90
        self.date.font_size = 38

        # ─── المبلغ ───
        self.amount = make_input("المبلغ", height=None)
        self.amount.size_hint_y = None
        self.amount.height = 90
        self.amount.font_size = 38
        self.amount.input_filter = 'float'
        self.amount.bind(text=self._on_amount_changed)

        # ─── الملاحظات ───
        self.notes = make_input("ملاحظات / البيان", height=None)
        self.notes.size_hint_y = None
        self.notes.height = 90
        self.notes.font_size = 36

        fields = [
            ("نوع الطرف", self.party_type_spinner),
            ("الطرف", self.party_btn),
            ("التاريخ", self.date),
            ("المبلغ", self.amount),
            ("ملاحظات", self.notes),
        ]

        for label, widget in fields:
            lbl = make_label(label, size=LABEL_SIZE,
                             color=TITLE_DARK, height=90)
            lbl.size_hint_x = None
            lbl.width = LABEL_WIDTH
            lbl.halign = 'right'
            lbl.valign = 'middle'
            lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
            form.add_widget(lbl)

            widget.size_hint_x = 1.2
            form.add_widget(widget)

        card.add_widget(form)
        main.add_widget(card)

        # ============ صندوق الرصيد ============
        main.add_widget(make_section_header("الرصيد", height=45))

        balance_box = make_card(padding=[20, 15], spacing=10)
        balance_box.size_hint_y = None
        balance_box.height = 220

        self.lbl_balance_before = make_label(
            "الرصيد الحالي: —", size=38, color=TITLE_DARK,
            bold=True, height=65)
        balance_box.add_widget(self.lbl_balance_before)

        self.lbl_after_payment = make_label(
            "بعد الاستلام: —", size=38, color=BTN_GREEN,
            bold=True, height=65)
        balance_box.add_widget(self.lbl_after_payment)

        main.add_widget(balance_box)

        # ============ أزرار الحفظ والرجوع ============
        btns = BoxLayout(size_hint_y=None, height=105, spacing=10)

        save = make_button("✓ حفظ", BTN_GOLD, size=40, height=None)
        save.size_hint_y = None
        save.height = 95
        save.bind(on_release=self.save)
        btns.add_widget(save)

        back = make_button("↩ رجوع", BTN_BROWN, size=40, height=None)
        back.size_hint_y = None
        back.height = 95
        back.bind(on_release=self.back)
        btns.add_widget(back)

        main.add_widget(btns)
        main.add_widget(BoxLayout(size_hint_y=1))

        self.add_widget(main)

    # ====================================================
    def _update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

    # ====================================================
    def on_enter(self):
        try:
            self.clients = db.get_clients()
            self.debtors = db.get_debtors()
            self.receipts = db.get_all_receipts_unified()
        except Exception as e:
            print("خطأ:", e)
            import traceback
            traceback.print_exc()
            self.clients = []
            self.debtors = []
            self.receipts = []

        self.current_index = -1
        self._start_new_receipt()

    # ====================================================
    def _start_new_receipt(self):
        self.current_receipt_type = "client"
        self.party_type_spinner.text = ar("عميل")
        self.party_type_spinner.background_color = BTN_BLUE
    
        self.selected_party_id = None
        self.selected_party_name = None
        self.party_btn.text = ar("اختر العميل")
        self.party_btn._color.rgba = BTN_BROWN
    
        self.date.text = today_str()
        self.amount.text = ""
        self.notes.text = ""
    
        self.lbl_balance_before.text = ar("الرصيد الحالي: —")
        self.lbl_after_payment.text = ar("بعد الاستلام: —")
        self.lbl_after_payment.color = BTN_GREEN
    
        # ✅ تصفير كامل لضمان "سند جديد"
        self.last_saved_receipt = None
        self.current_index = -1
        self.current_receipt_no = ""
    
        self.update_receipt_no()

    # ====================================================
    def update_receipt_no(self):
        try:
            if self.current_receipt_type == "client":
                next_no = db.get_next_receipt_number()
            else:
                next_no = db.get_next_credit_number()
            self.current_receipt_no = next_no
            self.receipt_no_label.text = ar(next_no)
        except Exception as e:
            print("خطأ:", e)
    def _locate_by_id(self, saved_id):
        """يضبط current_index باستخدام id (المفتاح الرئيسي الحقيقي)"""
        self.current_index = -1
        if saved_id is None:
            return
        for i, r in enumerate(self.receipts):
            if (r['id'] == saved_id and
                    r['type'] == self.current_receipt_type):
                self.current_index = i
                self.current_receipt_no = r['receipt_no']
                return
        print("WARNING: لم يُعثر على id:", saved_id,
              "| type:", self.current_receipt_type)
    # ====================================================
    def on_party_type_changed(self, spinner, text):
        if not text:
            return

        if text == ar("عميل"):
            self.current_receipt_type = "client"
            spinner.background_color = BTN_BLUE
            self.party_btn.text = ar("اختر العميل")
        else:
            self.current_receipt_type = "debtor"
            spinner.background_color = BTN_GOLD
            self.party_btn.text = ar("اختر المدين")

        self.selected_party_id = None
        self.selected_party_name = None
        self.party_btn._color.rgba = BTN_BROWN

        self.lbl_balance_before.text = ar("الرصيد الحالي: —")
        self.lbl_after_payment.text = ar("بعد الاستلام: —")
        self.lbl_after_payment.color = BTN_GREEN

        self.update_receipt_no()

    # ====================================================
    def open_party_selector(self, *a):
        if self.current_receipt_type == "client":
            if not self.clients:
                show_popup("تنبيه", "لا يوجد عملاء. أضف عميلاً أولاً.")
                return
            selector = ClientSelector(self.clients, self.on_party_selected)
        else:
            if not self.debtors:
                show_popup("تنبيه", "لا يوجد مدينون. أضف مديناً أولاً.")
                return
            debtors_simple = [(d[0], d[1]) for d in self.debtors]
            selector = DebtorSimpleSelector(debtors_simple,
                                             self.on_party_selected)
        selector.open()

    def on_party_selected(self, pid, name):
        self.selected_party_id = pid
        self.selected_party_name = name
        prefix = "العميل" if self.current_receipt_type == "client" else "المدين"
        self.party_btn.text = ar("{}: {}".format(prefix, name))
        self.party_btn._color.rgba = BTN_GREEN
        self._refresh_balance()

    # ====================================================
    def _on_amount_changed(self, instance, text):
        self._refresh_balance()

    def _refresh_balance(self):
        if not self.selected_party_id:
            self.lbl_balance_before.text = ar("الرصيد الحالي: —")
            self.lbl_after_payment.text = ar("بعد الاستلام: —")
            self.lbl_after_payment.color = BTN_GREEN
            return

        try:
            if self.current_receipt_type == "client":
                bal = db.get_client_balance(self.selected_party_id)
                current = bal['balance']
            else:
                bal = db.get_debtor_balance(self.selected_party_id)
                current = bal['balance']

            self.lbl_balance_before.text = ar(
                "الرصيد الحالي: {}".format(fmt_money(current)))

            try:
                paid = float(self.amount.text.strip() or 0)
            except ValueError:
                paid = 0.0

            new_balance = current - paid

            self.lbl_after_payment.text = ar(
                "بعد الاستلام: {}".format(fmt_money(new_balance)))

            if new_balance < 0:
                self.lbl_after_payment.color = (0.65, 0.28, 0.22, 1)
            else:
                self.lbl_after_payment.color = BTN_GREEN

        except Exception as e:
            print("خطأ:", e)
            self.lbl_balance_before.text = ar("الرصيد الحالي: —")
            self.lbl_after_payment.text = ar("بعد الاستلام: —")

    # ====================================================
    def save(self, *a):
        if self.date.text.strip() and db.is_year_closed(self.date.text):
            show_popup(
                "سنة مغلقة",
                "السنة {} مغلقة مالياً.\n"
                "لا يمكن حفظ سندات فيها.\n\n"
                "الحل: استخدم تاريخاً من السنة الحالية.".format(
                    self.date.text[:4]))
            return
    
        amount_str = self.amount.text.strip()
        if not amount_str:
            show_popup("خطأ", "أدخل المبلغ")
            return
        try:
            amount = float(amount_str)
            if amount <= 0:
                show_popup("خطأ", "المبلغ يجب أن يكون أكبر من صفر")
                return
        except ValueError:
            show_popup("خطأ", "قيمة المبلغ غير صحيحة")
            return
    
        if not self.date.text.strip():
            show_popup("خطأ", "أدخل التاريخ")
            return
    
        try:
            # ─── تعديل سند موجود ───
            if self.current_index >= 0 and self.current_receipt_no:
                self._update_existing_receipt(amount)
                return
    
            # ─── سند جديد ───
            saved_id = None
    
            if self.current_receipt_type == "client":
                receipt_no = self.current_receipt_no
                saved_id = db.add_receipt(
                    self.selected_party_id,
                    self.date.text,
                    round(amount, 2),
                    self.notes.text,
                    receipt_no)
                show_popup("تم", "تم حفظ سند القبض: {}".format(receipt_no))
            else:
                txn_no = db.get_next_credit_number()
                self.current_receipt_no = txn_no
                self.receipt_no_label.text = ar(txn_no)
                saved_id = db.add_debtor_transaction(
                    self.selected_party_id,
                    self.date.text,
                    round(amount, 2),
                    txn_type="credit",
                    description=self.notes.text,
                    txn_no=txn_no)
                show_popup("تم", "تم حفظ سداد المدين: {}".format(txn_no))
    
            self.last_saved_receipt = {
                'type': self.current_receipt_type,
                'date': self.date.text,
                'amount': round(amount, 2),
                'notes': self.notes.text,
                'receipt_no': self.current_receipt_no,
                'party_name': self.selected_party_name or "",
            }
    
            # ✅ إعادة تحميل + ضبط المؤشر بالـ id
            self.receipts = db.get_all_receipts_unified()
            self._locate_by_id(saved_id)
            self._refresh_balance()
    
        except Exception as e:
            show_popup("خطأ", str(e))
            import traceback
            traceback.print_exc()

    def _update_existing_receipt(self, amount):
        try:
            if not (0 <= self.current_index < len(self.receipts)):
                show_popup("خطأ", "لم يتم العثور على السند المطلوب تعديله")
                return
    
            r = self.receipts[self.current_index]
    
            if r['type'] == 'client':
                db.update_receipt(
                    r['id'],
                    self.selected_party_id,
                    self.date.text,
                    round(amount, 2),
                    self.notes.text)
                show_popup("تم", "تم تعديل سند القبض: {}".format(
                    r['receipt_no']))
            else:
                db.update_debtor_transaction(
                    r['id'],
                    self.selected_party_id,
                    self.date.text,
                    round(amount, 2),
                    txn_type="credit",
                    description=self.notes.text,
                    txn_no=r['receipt_no'])
                show_popup("تم", "تم تعديل سداد المدين: {}".format(
                    r['receipt_no']))
    
            self.last_saved_receipt = {
                'type': r['type'],
                'date': self.date.text,
                'amount': round(amount, 2),
                'notes': self.notes.text,
                'receipt_no': r['receipt_no'],
                'party_name': self.selected_party_name or "",
            }
    
            saved_id = r['id']
            self.receipts = db.get_all_receipts_unified()
            self._locate_by_id(saved_id)
            self._refresh_balance()
    
        except Exception as e:
            show_popup("خطأ", str(e))
            import traceback
            traceback.print_exc()

    # ====================================================
    def load_receipt(self, receipt):
        rtype = receipt['type']

        if rtype == 'client':
            self.current_receipt_type = "client"
            self.party_type_spinner.text = ar("عميل")
            self.party_type_spinner.background_color = BTN_BLUE
            prefix = "العميل"
        else:
            self.current_receipt_type = "debtor"
            self.party_type_spinner.text = ar("مدين لي")
            self.party_type_spinner.background_color = BTN_GOLD
            prefix = "المدين"

        self.selected_party_id = receipt['party_id']
        self.selected_party_name = receipt['party_name']
        self.party_btn.text = ar("{}: {}".format(
            prefix, receipt['party_name']))
        self.party_btn._color.rgba = BTN_GREEN

        self.date.text = receipt['date'] or ""
        self.amount.text = str(receipt['amount'] or 0)
        self.notes.text = receipt['notes'] or ""

        self.current_receipt_no = receipt['receipt_no']
        self.receipt_no_label.text = ar(receipt['receipt_no'])

        self.last_saved_receipt = {
            'type': rtype,
            'date': receipt['date'],
            'amount': receipt['amount'],
            'notes': receipt['notes'],
            'receipt_no': receipt['receipt_no'],
            'party_name': receipt['party_name'],
        }

        # تحديث الرصيد بعد تحميل السند
        self._refresh_balance()

    # ====================================================
    def new_receipt(self, *a):
        self._start_new_receipt()
        show_popup("جديد", "جاهز لإدخال سند قبض جديد")

    def go_next(self, *a):
        if not self.receipts:
            show_popup("تنبيه", "لا توجد سندات محفوظة")
            return
        if self.current_index >= len(self.receipts) - 1:
            show_popup("تنبيه", "هذا آخر سند")
            return
        self.current_index += 1
        self.load_receipt(self.receipts[self.current_index])

    def go_previous(self, *a):
        if not self.receipts:
            show_popup("تنبيه", "لا توجد سندات محفوظة")
            return

        if self.current_index == -1:
            self.current_index = len(self.receipts) - 1
            self.load_receipt(self.receipts[self.current_index])
            return

        if self.current_index <= 0:
            show_popup("تنبيه", "هذا أول سند")
            return

        self.current_index -= 1
        self.load_receipt(self.receipts[self.current_index])

    # ====================================================
    def print_pdf(self, *a):
        if self.last_saved_receipt is None:
            show_popup("تنبيه", "احفظ السند أولاً")
            return
        show_popup("قريباً", "سيتم إضافة توليد PDF لاحقاً")

    def back(self, *a):
        self.manager.current = 'main'


# ========================================================
#   نافذة اختيار مدين بسيطة (id, name)
# ========================================================
class DebtorSimpleSelector(Popup):
    def __init__(self, debtors, on_select, **kwargs):
        super().__init__(**kwargs)
        self.title = ar("اختر المدين")
        self.title_font = FONT_PATH
        self.title_size = FONT_BUTTON
        self.title_color = TEXT_LIGHT
        self.size_hint = (0.92, 0.85)
        self.background_color = CARD_BG
        self.background = ''
        self.separator_color = BTN_GOLD

        layout = BoxLayout(orientation='vertical', padding=15, spacing=10)
        scroll = ScrollView()
        list_layout = GridLayout(cols=1, size_hint_y=None, spacing=8)
        list_layout.bind(minimum_height=list_layout.setter('height'))

        for d in debtors:
            did, dname = d[0], d[1]
            btn = make_button(dname, BTN_GOLD, size=FONT_INPUT,
                              height=None)
            btn.height = 75
            btn.size_hint_y = None
            btn.bind(on_release=lambda x, i=did, n=dname:
                     self.select(i, n, on_select))
            list_layout.add_widget(btn)

        scroll.add_widget(list_layout)
        layout.add_widget(scroll)

        cancel = make_button("× إلغاء", BTN_RED, size=FONT_BUTTON,
                             height=None)
        cancel.height = 65
        cancel.size_hint_y = None
        cancel.bind(on_release=lambda x: self.dismiss())
        layout.add_widget(cancel)
        self.content = layout

    def select(self, did, dname, callback):
        self.dismiss()
        callback(did, dname)


# ========================================================
#              نافذة اختيار الفاتورة
# ========================================================
class InvoiceSelector(Popup):
    def __init__(self, invoices, on_select, **kwargs):
        super().__init__(**kwargs)
        self.title = ar("اختر الفاتورة")
        self.title_font = FONT_PATH
        self.title_size = FONT_BUTTON
        self.title_color = TEXT_LIGHT
        self.size_hint = (0.92, 0.85)
        self.background_color = CARD_BG
        self.background = ''
        self.separator_color = BTN_GOLD
        
        layout = BoxLayout(orientation='vertical', padding=15, spacing=10)
        
        scroll = ScrollView()
        list_layout = GridLayout(cols=1, size_hint_y=None, spacing=8)
        list_layout.bind(minimum_height=list_layout.setter('height'))
        
        for inv in invoices:
            invoice_id, invoice_no, date, amount, details, goods, notes = inv
            display = "{} | {} | {}".format(invoice_no, date or "",
                                             fmt_money(amount or 0))
            btn = make_button(display, BTN_BLUE, size=FONT_INPUT, height=None)
            btn.height = 70
            btn.size_hint_y = None
            btn.bind(on_release=lambda x, iid=invoice_id: self.select(iid, on_select))
            list_layout.add_widget(btn)
        
        scroll.add_widget(list_layout)
        layout.add_widget(scroll)
        
        cancel = make_button("× إلغاء", BTN_RED, size=FONT_BUTTON, height=None)
        cancel.height = 65
        cancel.size_hint_y = None
        cancel.bind(on_release=lambda x: self.dismiss())
        layout.add_widget(cancel)
        
        self.content = layout
    
    def select(self, invoice_id, callback):
        self.dismiss()
        callback(invoice_id)

# شاشة كشف الحساب
 #========================================================
# ========================================================
#    شاشة كشف الحساب الموحّد (عميل / مورد / مدين لي)
# ========================================================
class SearchScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.current_party_type = "client"
        self.parties_list = []
        self.selected_party_id = None
        self.selected_party_name = None
        self.current_statement = None
        self.selected_year = None       # ✅ جديد

        with self.canvas.before:
            Color(*BG_COLOR)
            self.bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        root = BoxLayout(orientation='vertical')
        self.scroll = ScrollView(size_hint=(1, 1))

        main = BoxLayout(orientation='vertical', padding=10, spacing=10,
                         size_hint_y=None)
        main.bind(minimum_height=main.setter('height'))

        # ══════════════════════════════════════════════
        #   الهيدر
        # ══════════════════════════════════════════════
        header = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=90, spacing=10)

        title_card = make_title_card("كشف حساب", height=95)
        title_card.size_hint_x = 0.65
        header.add_widget(title_card)

        print_btn = make_button("PDF", BTN_BLUE, size=40, height=None)
        print_btn.size_hint_y = None
        print_btn.height = 95
        print_btn.size_hint_x = 0.35
        print_btn.bind(on_release=self.print_pdf)
        header.add_widget(print_btn)

        main.add_widget(header)

        # ══════════════════════════════════════════════
        #   بطاقة التحكم
        # ══════════════════════════════════════════════
        control_card = make_card(padding=[15, 12], spacing=10)
        control_card.size_hint_y = None
        control_card.height = 680       # ✅ زيادة 100 لصف السنة

        UNIFORM_HEIGHT = 95
        LABEL_WIDTH = 180

        # ─── نوع الحساب ───
        type_row = BoxLayout(orientation='horizontal',
                             size_hint_y=None,
                             height=UNIFORM_HEIGHT, spacing=8)
        lbl_type = make_label("نوع الحساب:", size=36,
                              color=TITLE_DARK, height=UNIFORM_HEIGHT)
        lbl_type.size_hint_x = None
        lbl_type.width = LABEL_WIDTH
        lbl_type.halign = 'right'
        lbl_type.valign = 'middle'
        lbl_type.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        type_row.add_widget(lbl_type)

        self.party_type_spinner = Spinner(
            text=ar("عميل"),
            values=[ar("عميل"), ar("مورد"), ar("مدين لي")],
            font_name=FONT_PATH,
            font_size=36,
            background_color=BTN_BLUE,
            background_normal='',
            background_down='',
            color=TEXT_LIGHT,
            size_hint_y=None,
            height=UNIFORM_HEIGHT,
            option_cls=ArabicSpinnerOption,
        )
        self.party_type_spinner.bind(text=self.on_party_type_changed)
        type_row.add_widget(self.party_type_spinner)
        control_card.add_widget(type_row)

        # ─── الطرف ───
        party_row = BoxLayout(orientation='horizontal',
                              size_hint_y=None,
                              height=UNIFORM_HEIGHT, spacing=8)
        lbl_party = make_label("الطرف:", size=36,
                               color=TITLE_DARK, height=UNIFORM_HEIGHT)
        lbl_party.size_hint_x = None
        lbl_party.width = LABEL_WIDTH
        lbl_party.halign = 'right'
        lbl_party.valign = 'middle'
        lbl_party.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        party_row.add_widget(lbl_party)

        self.party_btn = make_button("اختر العميل", BTN_BROWN,
                                      size=36, height=None)
        self.party_btn.size_hint_y = None
        self.party_btn.height = UNIFORM_HEIGHT
        self.party_btn.bind(on_release=self.open_selector)
        party_row.add_widget(self.party_btn)
        control_card.add_widget(party_row)

        # ══════════════════════════════════════════════
        #   🆕 السنة (اختيار سريع)
        # ══════════════════════════════════════════════
        year_row = BoxLayout(orientation='horizontal',
                             size_hint_y=None,
                             height=UNIFORM_HEIGHT, spacing=8)
        lbl_year = make_label("السنة:", size=36,
                              color=TITLE_DARK, height=UNIFORM_HEIGHT)
        lbl_year.size_hint_x = None
        lbl_year.width = LABEL_WIDTH
        lbl_year.halign = 'right'
        lbl_year.valign = 'middle'
        lbl_year.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        year_row.add_widget(lbl_year)

        self.year_spinner = Spinner(
            text=ar("كل السنوات"),
            values=[ar("كل السنوات")],
            font_name=FONT_PATH,
            font_size=34,
            background_color=BTN_GREEN,
            background_normal='',
            background_down='',
            color=TEXT_LIGHT,
            size_hint_y=None,
            height=UNIFORM_HEIGHT,
            option_cls=ArabicSpinnerOption,
        )
        self.year_spinner.bind(text=self.on_year_changed)
        year_row.add_widget(self.year_spinner)
        control_card.add_widget(year_row)

        # ─── من تاريخ ───
        date_from_row = BoxLayout(orientation='horizontal',
                                  size_hint_y=None,
                                  height=UNIFORM_HEIGHT, spacing=8)
        lbl_from = make_label("من تاريخ:", size=36,
                              color=TITLE_DARK, height=UNIFORM_HEIGHT)
        lbl_from.size_hint_x = None
        lbl_from.width = LABEL_WIDTH
        lbl_from.halign = 'right'
        lbl_from.valign = 'middle'
        lbl_from.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        date_from_row.add_widget(lbl_from)

        self.date_from = make_input("اتركه فارغاً للكشف الكامل", height=None)
        self.date_from.size_hint_y = None
        self.date_from.height = UNIFORM_HEIGHT
        self.date_from.font_size = 34
        date_from_row.add_widget(self.date_from)
        control_card.add_widget(date_from_row)

        # ─── إلى تاريخ ───
        date_to_row = BoxLayout(orientation='horizontal',
                                size_hint_y=None,
                                height=UNIFORM_HEIGHT, spacing=8)
        lbl_to = make_label("إلى تاريخ:", size=36,
                            color=TITLE_DARK, height=UNIFORM_HEIGHT)
        lbl_to.size_hint_x = None
        lbl_to.width = LABEL_WIDTH
        lbl_to.halign = 'right'
        lbl_to.valign = 'middle'
        lbl_to.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        date_to_row.add_widget(lbl_to)

        self.date_to = make_input("التاريخ الحالي", height=None)
        self.date_to.size_hint_y = None
        self.date_to.height = UNIFORM_HEIGHT
        self.date_to.font_size = 34
        self.date_to.text = datetime.now().strftime("%Y-%m-%d")
        date_to_row.add_widget(self.date_to)
        control_card.add_widget(date_to_row)

        # ─── زر عرض كشف الحساب ───
        btn = make_button("عرض كشف الحساب", BTN_GOLD,
                           size=40, height=None)
        btn.size_hint_y = None
        btn.height = UNIFORM_HEIGHT
        btn.bind(on_release=self.show_stmt)
        control_card.add_widget(btn)

        main.add_widget(control_card)

        # ══════════════════════════════════════════════
        #   جدول النتائج
        # ══════════════════════════════════════════════
        self.result = GridLayout(cols=7, size_hint_y=None, spacing=2)
        self.result.bind(minimum_height=self.result.setter('height'))
        main.add_widget(self.result)

        # ══════════════════════════════════════════════
        #   صندوق الرصيد
        # ══════════════════════════════════════════════
        self.balance_box = BoxLayout(orientation='vertical',
                                     size_hint_y=None, height=250,
                                     spacing=10, padding=[20, 15])

        with self.balance_box.canvas.before:
            Color(*CARD_BG)
            self.balance_bg = RoundedRectangle(
                pos=self.balance_box.pos, size=self.balance_box.size,
                radius=[8, 8, 8, 8])
            Color(*CARD_BORDER)
            self.balance_line = Line(
                rounded_rectangle=(self.balance_box.x, self.balance_box.y,
                                   self.balance_box.width,
                                   self.balance_box.height, 8),
                width=3)

        def update_balance_bg(*args):
            self.balance_bg.pos = self.balance_box.pos
            self.balance_bg.size = self.balance_box.size
            self.balance_line.rounded_rectangle = (
                self.balance_box.x, self.balance_box.y,
                self.balance_box.width, self.balance_box.height, 8)

        self.balance_box.bind(pos=update_balance_bg, size=update_balance_bg)

        self.lbl_total1 = make_label("إجمالي المدين: 0",
                                      size=36,
                                      color=TITLE_DARK, height=75)
        self.lbl_total2 = make_label("إجمالي الدائن: 0",
                                      size=36,
                                      color=TITLE_DARK, height=75)
        self.lbl_balance = make_label("الرصيد: 0",
                                       size=40,
                                       color=TITLE_DARK,
                                       bold=True, height=70)

        self.balance_box.add_widget(self.lbl_total1)
        self.balance_box.add_widget(self.lbl_total2)
        self.balance_box.add_widget(self.lbl_balance)

        main.add_widget(self.balance_box)

        main.add_widget(BoxLayout(size_hint_y=None, height=15))

        back = make_button("↩ رجوع", BTN_BROWN, size=40, height=None)
        back.size_hint_y = None
        back.height = 95
        back.bind(on_release=self.back)
        main.add_widget(back)

        main.add_widget(BoxLayout(size_hint_y=None, height=20))

        self.scroll.add_widget(main)
        root.add_widget(self.scroll)

        self.add_widget(root)

    # ====================================================
    def _update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

    # ====================================================
    def on_enter(self):
        try:
            self.current_party_type = "client"
            self.party_type_spinner.text = ar("عميل")
            self.party_type_spinner.background_color = BTN_BLUE

            self.parties_list = db.get_clients()
            self.selected_party_id = None
            self.selected_party_name = None
            self.party_btn.text = ar("اختر العميل")
            self.party_btn._color.rgba = BTN_BROWN

            self.date_from.text = ""
            self.date_to.text = datetime.now().strftime("%Y-%m-%d")

            # ✅ تحديث قائمة السنوات
            self._refresh_year_spinner()

            self.result.clear_widgets()
            self._reset_balance_labels()
            self.current_statement = None
        except Exception as e:
            print("خطأ:", e)
            import traceback
            traceback.print_exc()

    # ✅ دالة جديدة
    def _refresh_year_spinner(self):
        """تحديث قائمة السنوات في الـ spinner"""
        try:
            available_years = db.get_available_years() or []
        except Exception:
            available_years = []

        values = [ar("كل السنوات")]
        for y in available_years:
            is_current = False
            try:
                fy = db.get_current_fiscal_year()
                is_current = fy and fy[1] == y
            except Exception:
                pass

            if is_current:
                values.append(ar("{} (الحالية)".format(y)))
            else:
                values.append(ar(str(y)))

        self.year_spinner.values = values
        self.year_spinner.text = ar("كل السنوات")
        self.selected_year = None

    # ✅ دالة جديدة
    def on_year_changed(self, spinner, text):
        """عند اختيار سنة: يضبط date_from و date_to تلقائياً"""
        if not text:
            return

        plain = ar("كل السنوات")
        if text == plain or text == "كل السنوات":
            self.selected_year = None
            self.date_from.text = ""
            self.date_to.text = datetime.now().strftime("%Y-%m-%d")
        else:
            try:
                digits = ''.join(ch for ch in text if ch.isdigit())
                if len(digits) >= 4:
                    year = int(digits[:4])
                    self.selected_year = year
                    self.date_from.text = "{}-01-01".format(year)
                    self.date_to.text = "{}-12-31".format(year)
                else:
                    self.selected_year = None
            except Exception:
                self.selected_year = None

    def _reset_balance_labels(self):
        self.lbl_total1.text = ar("إجمالي المدين: 0")
        self.lbl_total2.text = ar("إجمالي الدائن: 0")
        self.lbl_balance.text = ar("الرصيد: 0")
        self.lbl_balance.color = TITLE_DARK

    # ====================================================
    def on_party_type_changed(self, spinner, text):
        if not text:
            return

        try:
            if text == ar("عميل"):
                self.current_party_type = "client"
                spinner.background_color = BTN_BLUE
                self.parties_list = db.get_clients()
                self.party_btn.text = ar("اختر العميل")

            elif text == ar("مورد"):
                self.current_party_type = "supplier"
                spinner.background_color = BTN_BROWN
                self.parties_list = db.get_suppliers()
                self.party_btn.text = ar("اختر المورد")

            else:  # مدين لي
                self.current_party_type = "debtor"
                spinner.background_color = BTN_GOLD
                debtors = db.get_debtors()
                self.parties_list = [(d[0], d[1]) for d in debtors]
                self.party_btn.text = ar("اختر المدين")

            self.selected_party_id = None
            self.selected_party_name = None
            self.party_btn._color.rgba = BTN_BROWN

            self.result.clear_widgets()
            self._reset_balance_labels()
            self.current_statement = None
        except Exception as e:
            print("خطأ:", e)

    # ====================================================
    def open_selector(self, *a):
        if not self.parties_list:
            labels = {'client': "عملاء", 'supplier': "موردين", 'debtor': "مدينين"}
            show_popup("تنبيه", "لا يوجد {} محفوظون".format(
                labels.get(self.current_party_type, "أطراف")))
            return
        selector = ClientSelector(self.parties_list, self.on_party_selected)
        selector.open()

    def on_party_selected(self, pid, name):
        self.selected_party_id = pid
        self.selected_party_name = name
        prefix = {
            'client': "العميل",
            'supplier': "المورد",
            'debtor': "المدين",
        }.get(self.current_party_type, "")
        self.party_btn.text = ar("{}: {}".format(prefix, name))
        self.party_btn._color.rgba = BTN_GREEN

    # ====================================================
    def show_stmt(self, *a):
        if self.selected_party_id is None:
            show_popup("خطأ", "اختر الطرف أولاً")
            return

        pid = self.selected_party_id
        date_from = normalize_date(self.date_from.text) if self.date_from.text.strip() else None
        date_to = normalize_date(self.date_to.text) if self.date_to.text.strip() else None

        if date_from and date_to and date_from > date_to:
            show_popup("خطأ", "تاريخ البداية بعد تاريخ النهاية")
            return

        self.result.clear_widgets()

        try:
            if self.current_party_type == "client":
                self._show_client_statement(pid, date_from, date_to)
            elif self.current_party_type == "supplier":
                self._show_supplier_statement(pid, date_from, date_to)
            else:
                self._show_debtor_statement(pid, date_from, date_to)
        except Exception as e:
            print("خطأ:", e)
            import traceback
            traceback.print_exc()
            show_popup("خطأ", str(e))

    # ─── عميل ───
    def _show_client_statement(self, cid, date_from, date_to):
        headers = ["التاريخ", "رقم المستند", "رقم البيان",
                   "المركز", "التفاصيل", "المبلغ", "النوع"]
        self.result.cols = 7

        for h in headers:
            self.result.add_widget(make_label(
                h, size=32, color=TITLE_DARK, bold=True, height=95))

        # ✅ استخدام النسخة مع الافتتاحي
        opening, opening_year, rows = db.get_client_statement_with_opening(
            cid, date_from=date_from, date_to=date_to)

        # ✅ سطر الرصيد الافتتاحي (إن وُجد)
        if opening and abs(opening) > 0.001:
            opening_values = [
                "—", "—", "—", "—",
                "رصيد افتتاحي (سنة {})".format(opening_year or ""),
                fmt_money(opening),
                "افتتاحي",
            ]
            for item in opening_values:
                self.result.add_widget(make_label(
                    str(item), size=28, color=BTN_GOLD,
                    bold=True, height=95))

        if not rows:
            self.result.add_widget(make_label(
                "لا توجد حركات في هذه الفترة", size=32,
                color=TEXT_DARK, height=95))
        else:
            for row in rows:
                for item in row:
                    self.result.add_widget(make_label(
                        fmt_money(item) if isinstance(item, (int, float))
                        else str(item),
                        size=28, color=TEXT_DARK, height=95))

        bal = db.get_client_balance(cid, date_from=date_from, date_to=date_to)
        self.lbl_total1.text = ar(
            "إجمالي الفواتير: {}".format(fmt_money(bal['invoices'])))
        self.lbl_total2.text = ar(
            "إجمالي السندات: {}".format(fmt_money(bal['receipts'])))

        # ✅ الرصيد = الافتتاحي + حركة الفترة
        balance = opening + bal['balance']
        self._set_balance_label(balance)

        self.current_statement = {
            'party_type': 'client',
            'client_name': self.selected_party_name,
            'rows': rows,
            'opening': opening,
            'opening_year': opening_year,
            'total_invoices': bal['invoices'],
            'total_receipts': bal['receipts'],
            'balance': balance,
            'period_text': self._build_period_text(date_from, date_to),
        }

    # ─── مورد ───
    def _show_supplier_statement(self, sid, date_from, date_to):
        headers = ["التاريخ", "رقم المستند", "النوع",
                   "البيان", "مدين (مشتريات)", "دائن (مدفوع)", "—"]
        self.result.cols = 7

        for h in headers:
            self.result.add_widget(make_label(
                h, size=30, color=TITLE_DARK, bold=True, height=95))

        # ✅ استخدام النسخة مع الافتتاحي
        opening, opening_year, rows = db.get_supplier_statement_with_opening(
            sid, date_from=date_from, date_to=date_to)

        # ✅ سطر الرصيد الافتتاحي
        if opening and abs(opening) > 0.001:
            opening_values = [
                "—", "—",
                "افتتاحي",
                "رصيد افتتاحي (سنة {})".format(opening_year or ""),
                fmt_money(opening) if opening > 0 else "—",
                fmt_money(abs(opening)) if opening < 0 else "—",
                "—",
            ]
            for item in opening_values:
                self.result.add_widget(make_label(
                    str(item), size=28, color=BTN_GOLD,
                    bold=True, height=95))

        if not rows:
            self.result.add_widget(make_label(
                "لا توجد حركات في هذه الفترة", size=32,
                color=TEXT_DARK, height=95))
        else:
            for row in rows:
                date, doc_no, ttype, desc, debit, credit = row
                values = [date, doc_no, ttype, desc,
                          fmt_money(debit) if debit else "—",
                          fmt_money(credit) if credit else "—",
                          "—"]
                for item in values:
                    self.result.add_widget(make_label(
                        str(item), size=28, color=TEXT_DARK, height=95))

        bal = db.get_supplier_balance_period(sid,
                                              date_from=date_from,
                                              date_to=date_to)
        self.lbl_total1.text = ar(
            "إجمالي المشتريات: {}".format(fmt_money(bal['expenses'])))
        self.lbl_total2.text = ar(
            "إجمالي المدفوع: {}".format(fmt_money(bal['payments'])))

        balance = opening + bal['balance']
        self._set_balance_label(balance)

        self.current_statement = {
            'party_type': 'supplier',
            'supplier_name': self.selected_party_name,
            'rows': rows,
            'opening': opening,
            'opening_year': opening_year,
            'total_invoices': bal['expenses'],
            'total_receipts': bal['payments'],
            'balance': balance,
            'period_text': self._build_period_text(date_from, date_to),
        }

    # ─── مدين ───
    def _show_debtor_statement(self, did, date_from, date_to):
        headers = ["التاريخ", "رقم المستند", "النوع",
                   "البيان", "مدين (قرض)", "دائن (سداد)", "—"]
        self.result.cols = 7

        for h in headers:
            self.result.add_widget(make_label(
                h, size=30, color=TITLE_DARK, bold=True, height=95))

        # ✅ استخدام النسخة مع الافتتاحي
        opening, opening_year, rows = db.get_debtor_statement_with_opening(
            did, date_from=date_from, date_to=date_to)

        # ✅ سطر الرصيد الافتتاحي
        if opening and abs(opening) > 0.001:
            opening_values = [
                "—", "—",
                "افتتاحي",
                "رصيد افتتاحي (سنة {})".format(opening_year or ""),
                fmt_money(opening) if opening > 0 else "—",
                fmt_money(abs(opening)) if opening < 0 else "—",
                "—",
            ]
            for item in opening_values:
                self.result.add_widget(make_label(
                    str(item), size=28, color=BTN_GOLD,
                    bold=True, height=95))

        if not rows:
            self.result.add_widget(make_label(
                "لا توجد حركات في هذه الفترة", size=32,
                color=TEXT_DARK, height=95))
        else:
            for row in rows:
                date, doc_no, ttype, desc, debit, credit = row
                values = [date, doc_no, ttype, desc,
                          fmt_money(debit) if debit else "—",
                          fmt_money(credit) if credit else "—",
                          "—"]
                for item in values:
                    self.result.add_widget(make_label(
                        str(item), size=28, color=TEXT_DARK, height=95))

        bal = db.get_debtor_balance_period(did,
                                            date_from=date_from,
                                            date_to=date_to)
        self.lbl_total1.text = ar(
            "إجمالي القروض: {}".format(fmt_money(bal['debit'])))
        self.lbl_total2.text = ar(
            "إجمالي السداد: {}".format(fmt_money(bal['credit'])))

        balance = opening + bal['balance']
        self._set_balance_label(balance)

        self.current_statement = {
            'party_type': 'debtor',
            'debtor_name': self.selected_party_name,
            'rows': rows,
            'opening': opening,
            'opening_year': opening_year,
            'total_invoices': bal['debit'],
            'total_receipts': bal['credit'],
            'balance': balance,
            'period_text': self._build_period_text(date_from, date_to),
        }

    def _set_balance_label(self, balance):
        if balance > 0:
            self.lbl_balance.text = ar(
                "الرصيد (مدين): {}".format(fmt_money(balance)))
            self.lbl_balance.color = (0.70, 0.15, 0.15, 1)
        elif balance < 0:
            self.lbl_balance.text = ar(
                "الرصيد (دائن): {}".format(fmt_money(abs(balance))))
            self.lbl_balance.color = (0.20, 0.50, 0.20, 1)
        else:
            self.lbl_balance.text = ar("الحساب متوازن")
            self.lbl_balance.color = TITLE_DARK

    def _build_period_text(self, date_from, date_to):
        if date_from and date_to:
            return "الفترة:  من {}  إلى  {}".format(date_from, date_to)
        elif date_from:
            return "الفترة:  من {}  حتى الآن".format(date_from)
        elif date_to:
            return "الفترة:  من البداية  إلى  {}".format(date_to)
        else:
            return "الفترة:  كشف كامل بدون فلترة"

    # ====================================================
    def print_pdf(self, *a):
        if self.current_statement is None:
            show_popup("تنبيه", "اعرض كشف الحساب أولاً")
            return
    
        from pdf_helper import PDFHelper
        import pdf_generator
    
        st = self.current_statement
        party_type = st.get('party_type', 'client')
    
        try:
            if party_type == 'client':
                name = st.get('client_name', '')
                fname = PDFHelper.build_statement_filename(name)
                PDFHelper.generate_and_open(
                    generate_func=pdf_generator.generate_statement_pdf,
                    filename=fname,
                    ar_func=ar,
                    font_path=FONT_PATH,
                    make_button_func=make_button,
                    show_popup_func=show_popup,
                    client_name=name,
                    rows=st['rows'],
                    total_invoices=st['total_invoices'],
                    total_receipts=st['total_receipts'],
                    balance=st['balance'],
                    period_text=st.get('period_text', ''),
                    opening=st.get('opening', 0),                # ✅ جديد
                    opening_year=st.get('opening_year'),         # ✅ جديد
                )
    
            elif party_type == 'supplier':
                name = st.get('supplier_name', '')
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                safe = (name or "مورد").replace(' ', '_')
                fname = "كشف_مورد_{}_{}.pdf".format(safe, timestamp)
                PDFHelper.generate_and_open(
                    generate_func=pdf_generator.generate_supplier_statement_pdf,
                    filename=fname,
                    ar_func=ar,
                    font_path=FONT_PATH,
                    make_button_func=make_button,
                    show_popup_func=show_popup,
                    supplier_name=name,
                    rows=st['rows'],
                    total_expenses=st['total_invoices'],
                    total_payments=st['total_receipts'],
                    balance=st['balance'],
                    period_text=st.get('period_text', ''),
                    opening=st.get('opening', 0),                # ✅ جديد
                    opening_year=st.get('opening_year'),         # ✅ جديد
                )
    
            else:  # debtor
                name = st.get('debtor_name', '')
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                safe = (name or "مدين").replace(' ', '_')
                fname = "كشف_مدين_{}_{}.pdf".format(safe, timestamp)
                PDFHelper.generate_and_open(
                    generate_func=pdf_generator.generate_debtor_statement_pdf,
                    filename=fname,
                    ar_func=ar,
                    font_path=FONT_PATH,
                    make_button_func=make_button,
                    show_popup_func=show_popup,
                    debtor_name=name,
                    rows=st['rows'],
                    total_debit=st['total_invoices'],
                    total_credit=st['total_receipts'],
                    balance=st['balance'],
                    period_text=st.get('period_text', ''),
                    opening=st.get('opening', 0),                # ✅ جديد
                    opening_year=st.get('opening_year'),         # ✅ جديد
                )
        except Exception as e:
            show_popup("خطأ", str(e))
            import traceback
            traceback.print_exc()

    def back(self, *a):
        self.manager.current = 'main'


# ========================================================
#      شاشة بحث الفواتير - بالعميل ثم رقم البيان
# ========================================================
class InvoiceSearchScreen(Screen):
    """
    شاشة بحث متدرجة:
    1. اختيار العميل
    2. اختيار المركز
    3. اختيار السنة (جديد)
    4. عرض أرقام البيانات
    5. اختيار رقم بيان لعرض الفاتورة
    """
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.clients = []
        self.selected_client_id = None
        self.selected_client_name = None
        self.selected_invoice_data = None
        self.selected_center_id = None
        self.selected_center_name = None
        self.selected_year = None       # ✅ جديد

        with self.canvas.before:
            Color(*BG_COLOR)
            self.bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        main_layout = BoxLayout(orientation='vertical', padding=12, spacing=10)

        # ========================================================
        #   الصف 1: العنوان + PDF
        # ========================================================
        header = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=95, spacing=10)

        title_card = make_title_card("بحث عن فاتورة", height=95)
        title_card.size_hint_x = 0.65
        header.add_widget(title_card)

        print_btn = make_button("PDF", BTN_BLUE, size=FONT_BUTTON, height=None)
        print_btn.size_hint_y = None
        print_btn.height = 95
        print_btn.size_hint_x = 0.35
        print_btn.bind(on_release=self.print_pdf)
        header.add_widget(print_btn)

        main_layout.add_widget(header)

        # ========================================================
        #   الصف 2: اختيار العميل
        # ========================================================
        control_card = make_card(padding=[15, 12], spacing=8)
        control_card.size_hint_y = None
        control_card.height = 120

        self.client_btn = make_button("اختر العميل", BTN_BROWN,
                                       size=FONT_INPUT, height=None)
        self.client_btn.size_hint_y = None
        self.client_btn.height = 95
        self.client_btn.bind(on_release=self.open_client_selector)
        control_card.add_widget(self.client_btn)

        main_layout.add_widget(control_card)

        # ========================================================
        #   الصف 3: اختيار المركز
        # ========================================================
        center_card = make_card(padding=[15, 12], spacing=8)
        center_card.size_hint_y = None
        center_card.height = 120

        self.center_btn = make_button("اختر المركز", BTN_BROWN,
                                       size=FONT_INPUT, height=None)
        self.center_btn.size_hint_y = None
        self.center_btn.height = 95
        self.center_btn.disabled = True      # معطّل حتى يُختار العميل
        self.center_btn.bind(on_release=self.open_center_selector)
        center_card.add_widget(self.center_btn)

        main_layout.add_widget(center_card)

        # ══════════════════════════════════════════════════════
        #   🆕 الصف 4: اختيار السنة
        # ══════════════════════════════════════════════════════
        year_card = make_card(padding=[15, 12], spacing=8)
        year_card.size_hint_y = None
        year_card.height = 120

        self.year_spinner = Spinner(
            text=ar("كل السنوات"),
            values=[ar("كل السنوات")],
            font_name=FONT_PATH,
            font_size=34,
            background_color=BTN_GREEN,
            background_normal='',
            background_down='',
            color=TEXT_LIGHT,
            size_hint_y=None,
            height=95,
            option_cls=ArabicSpinnerOption,
        )
        self.year_spinner.bind(text=self.on_year_changed)
        year_card.add_widget(self.year_spinner)

        main_layout.add_widget(year_card)

        # ========================================================
        #   قسم أرقام البيانات
        # ========================================================
        main_layout.add_widget(make_section_header("أرقام البيانات", height=45))

        self.statements_card = make_card(padding=[10, 10], spacing=6)
        self.statements_card.size_hint_y = None
        self.statements_card.height = 100

        self.statements_scroll = ScrollView(size_hint_y=None, height=200)

        self.statements_container = GridLayout(cols=3, size_hint_y=None,
                                                spacing=6, padding=[5, 5])
        self.statements_container.bind(
            minimum_height=self.statements_container.setter('height'))

        self.statements_scroll.add_widget(self.statements_container)
        self.statements_card.add_widget(self.statements_scroll)

        main_layout.add_widget(self.statements_card)

        # ========================================================
        #   قسم التفاصيل
        # ========================================================
        main_layout.add_widget(make_section_header("تفاصيل الفاتورة", height=45))

        self.details_scroll = ScrollView(size_hint_y=1)

        self.details_box = GridLayout(cols=2, size_hint_y=None,
                                       spacing=4, padding=[10, 10])
        self.details_box.bind(minimum_height=self.details_box.setter('height'))
        self.details_scroll.add_widget(self.details_box)

        main_layout.add_widget(self.details_scroll)

        # ========================================================
        #   زر الرجوع
        # ========================================================
        back = make_button("↩ رجوع", BTN_BROWN, size=FONT_BUTTON, height=None)
        back.size_hint_y = None
        back.height = 95
        back.bind(on_release=self.back)
        main_layout.add_widget(back)

        self.add_widget(main_layout)

        self._show_empty_statements()
        self._show_empty_details()

    def _update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

    # ========================================================
    #   رسائل البداية
    # ========================================================
    def _show_empty_statements(self):
        self.statements_container.clear_widgets()
        msg = make_label(
            "اختر العميل ثم المركز لعرض أرقام البيانات",
            size=FONT_LABEL, color=HINT_COLOR, height=60)
        self.statements_container.add_widget(msg)

    def _show_no_statements(self):
        self.statements_container.clear_widgets()
        msg = make_label(
            "لا توجد بيانات لهذا العميل في هذا المركز",
            size=FONT_LABEL, color=HINT_COLOR, height=60)
        self.statements_container.add_widget(msg)

    def _show_empty_details(self):
        self.details_box.clear_widgets()
        msg = make_label(
            "اختر رقم بيان من الأعلى لعرض تفاصيل الفاتورة",
            size=FONT_LABEL, color=HINT_COLOR, height=60)
        self.details_box.add_widget(msg)
        self.details_box.add_widget(Label(size_hint_y=None, height=60))

    def _show_no_statements(self):
        self.statements_container.clear_widgets()
        msg = make_label(
            "لا توجد فواتير لهذا العميل",
            size=FONT_LABEL, color=HINT_COLOR, height=60)
        self.statements_container.add_widget(msg)

    # ========================================================
    def on_enter(self):
        try:
            self.clients = db.get_clients()
            self.selected_client_id = None
            self.selected_client_name = None
            self.selected_center_id = None
            self.selected_center_name = None
            self.selected_invoice_data = None
            self.selected_year = None

            # تصفير زر العميل
            self.client_btn.text = ar("اختر العميل")
            self.client_btn._color.rgba = BTN_BROWN

            # تصفير زر المركز وتعطيله
            self.center_btn.text = ar("اختر المركز")
            self.center_btn._color.rgba = BTN_BROWN
            self.center_btn.disabled = True

            # ✅ تحديث قائمة السنوات
            self._refresh_year_spinner()

            self._show_empty_statements()
            self._show_empty_details()
        except Exception as e:
            print("خطأ:", e)
            import traceback
            traceback.print_exc()

    # ✅ دالة جديدة
    def _refresh_year_spinner(self):
        """تحديث قائمة السنوات في الـ spinner"""
        try:
            available_years = db.get_available_years() or []
        except Exception:
            available_years = []

        values = [ar("كل السنوات")]
        for y in available_years:
            is_current = False
            try:
                fy = db.get_current_fiscal_year()
                is_current = fy and fy[1] == y
            except Exception:
                pass

            if is_current:
                values.append(ar("{} (الحالية)".format(y)))
            else:
                values.append(ar(str(y)))

        self.year_spinner.values = values
        self.year_spinner.text = ar("كل السنوات")
        self.selected_year = None

    # ✅ دالة جديدة
    def on_year_changed(self, spinner, text):
        """عند تغيير السنة: يعيد تحميل البيانات"""
        if not text:
            return

        plain = ar("كل السنوات")
        if text == plain or text == "كل السنوات":
            self.selected_year = None
        else:
            try:
                digits = ''.join(ch for ch in text if ch.isdigit())
                if len(digits) >= 4:
                    self.selected_year = int(digits[:4])
                else:
                    self.selected_year = None
            except Exception:
                self.selected_year = None

        # إذا كان العميل والمركز مختارين، أعد التحميل
        if self.selected_client_id and self.selected_center_name:
            self.load_statement_numbers()

    # ========================================================
    #   اختيار العميل
    # ========================================================
    def open_client_selector(self, *a):
        if not self.clients:
            show_popup("تنبيه", "لا يوجد عملاء. أضف عميلاً أولاً.")
            return
        selector = ClientSelector(self.clients, self.on_client_selected)
        selector.open()

    def on_client_selected(self, cid, name):
        self.selected_client_id = cid
        self.selected_client_name = name
        self.client_btn.text = ar("العميل: {}".format(name))
        self.client_btn._color.rgba = BTN_GREEN

        # تفعيل زر المركز وتصفيره
        self.selected_center_id = None
        self.selected_center_name = None
        self.center_btn.text = ar("اختر المركز")
        self.center_btn._color.rgba = BTN_BROWN
        self.center_btn.disabled = False

        # لا نعرض الفواتير بعد — ننتظر اختيار المركز
        self._show_empty_statements()
        self.selected_invoice_data = None
        self._show_empty_details()

    # ========================================================
    #   اختيار المركز
    # ========================================================
    def open_center_selector(self, *a):
        if not self.selected_client_id:
            show_popup("تنبيه", "اختر العميل أولاً")
            return

        # جلب مراكز هذا العميل فقط (مع مراعاة السنة إن اختيرت)
        try:
            import sqlite3
            conn = sqlite3.connect(db.DB_PATH)
            c = conn.cursor()

            # ✅ إذا اختيرت سنة، فلترة المراكز بها
            if self.selected_year:
                start = "{}-01-01".format(self.selected_year)
                end = "{}-12-31".format(self.selected_year)
                c.execute('''SELECT DISTINCT center_name
                             FROM invoices
                             WHERE client_id = ?
                               AND center_name IS NOT NULL
                               AND center_name != ''
                               AND date >= ?
                               AND date <= ?
                             ORDER BY center_name ASC''',
                          (self.selected_client_id, start, end))
            else:
                c.execute('''SELECT DISTINCT center_name
                             FROM invoices
                             WHERE client_id = ?
                               AND center_name IS NOT NULL
                               AND center_name != ''
                             ORDER BY center_name ASC''',
                          (self.selected_client_id,))

            rows = c.fetchall()
            conn.close()
        except Exception as e:
            print("خطأ:", e)
            rows = []

        if not rows:
            show_popup("تنبيه", "لا توجد مراكز لهذا العميل")
            return

        # نبني قائمة المراكز — الاسم هو المُعرّف
        centers = [{'id': r[0], 'name': r[0]} for r in rows]
        selector = CenterSelector(centers, self.on_center_selected)
        selector.open()

    def on_center_selected(self, center_id, center_name):
        self.selected_center_id = center_name
        self.selected_center_name = center_name
        self.center_btn.text = ar("المركز: {}".format(center_name))
        self.center_btn._color.rgba = BTN_GREEN

        # الآن نعرض أرقام البيانات
        self.load_statement_numbers()
        self.selected_invoice_data = None
        self._show_empty_details()

    # ========================================================
    #   تحميل أرقام البيانات
    # ========================================================
    def load_statement_numbers(self):
        self.statements_container.clear_widgets()

        # تحقق: يجب اختيار العميل والمركز معاً
        if not self.selected_client_id or not self.selected_center_name:
            self._show_empty_statements()
            return

        try:
            import sqlite3
            conn = sqlite3.connect(db.DB_PATH)
            c = conn.cursor()

            # ✅ فلترة بالعميل + المركز + السنة (اختياري)
            if self.selected_year:
                start = "{}-01-01".format(self.selected_year)
                end = "{}-12-31".format(self.selected_year)
                c.execute('''SELECT id, statement_no, invoice_no, date, amount
                             FROM invoices
                             WHERE client_id = ?
                               AND center_name = ?
                               AND statement_no IS NOT NULL
                               AND statement_no != ''
                               AND date >= ?
                               AND date <= ?
                             ORDER BY CAST(statement_no AS INTEGER) ASC, id ASC''',
                          (self.selected_client_id,
                           self.selected_center_name,
                           start, end))
            else:
                c.execute('''SELECT id, statement_no, invoice_no, date, amount
                             FROM invoices
                             WHERE client_id = ?
                               AND center_name = ?
                               AND statement_no IS NOT NULL
                               AND statement_no != ''
                             ORDER BY CAST(statement_no AS INTEGER) ASC, id ASC''',
                          (self.selected_client_id, self.selected_center_name))

            rows = c.fetchall()
            conn.close()

            if not rows:
                self._show_no_statements()
                return

            n = len(rows)
            rows_count = (n + 2) // 3
            new_height = max(100, rows_count * 75 + 20)

            self.statements_card.height = new_height
            self.statements_scroll.height = new_height - 20

            for (invoice_id, stmt_no, inv_no, date, amount) in rows:
                display = "{}".format(stmt_no or "—")
                btn = make_button(display, BTN_GOLD, size=32, height=None)
                btn.size_hint_y = None
                btn.height = 65
                btn.bind(
                    on_release=lambda x, iid=invoice_id: self.load_selected_invoice(iid))
                self.statements_container.add_widget(btn)

        except Exception as e:
            print("خطأ:", e)
            import traceback
            traceback.print_exc()
            self._show_no_statements()

    # ========================================================
    #   عرض الفاتورة المختارة
    # ========================================================
    def load_selected_invoice(self, invoice_id):
        try:
            inv, items = db.get_invoice_by_id(invoice_id)
            if not inv:
                show_popup("خطأ", "لم يتم العثور على الفاتورة")
                return

            # ✅ 12 عنصراً (بما فيها center_name)
            (iid, cid, date, amount, details,
             stmt, goods, invoice_no, previous, notes,
             qawakir_count, center_name) = inv

            self.details_box.clear_widgets()

            rows = [
                ("رقم الفاتورة", invoice_no or ""),
                ("رقم البيان", stmt or ""),
                ("التاريخ", date or ""),
                ("اسم العميل", self.selected_client_name or ""),
                ("اسم المركز", center_name or "—"),
                ("عدد القواكر", qawakir_count or "—"),
                ("ملاحظات", notes or ""),
            ]

            for label, value in rows:
                self.details_box.add_widget(make_label(
                    label, size=FONT_LABEL, color=TITLE_DARK,
                    bold=True, height=55))
                self.details_box.add_widget(make_label(
                    value, size=FONT_TEXT, color=TEXT_DARK, height=55))

            # ─── فاصل ───
            sep1 = make_label("─── بنود الفاتورة ───", size=FONT_LABEL,
                              color=GOLD_TEXT, bold=True, height=50)
            self.details_box.add_widget(sep1)
            self.details_box.add_widget(make_label(
                "", size=FONT_LABEL, color=TEXT_DARK, height=50))

            if items:
                self.details_box.add_widget(make_label(
                    "الوصف", size=FONT_LABEL, color=TEXT_LIGHT,
                    bold=True, height=45))
                self.details_box.add_widget(make_label(
                    "المبلغ", size=FONT_LABEL, color=TEXT_LIGHT,
                    bold=True, height=45))

                for desc, amt in items:
                    self.details_box.add_widget(make_label(
                        desc or "", size=FONT_TEXT,
                        color=TEXT_DARK, height=50))
                    self.details_box.add_widget(make_label(
                        fmt_money(amt or 0), size=FONT_TEXT,
                        color=TEXT_DARK, height=50))
            else:
                self.details_box.add_widget(make_label(
                    "لا توجد بنود", size=FONT_LABEL,
                    color=HINT_COLOR, height=50))
                self.details_box.add_widget(make_label(
                    "", size=FONT_LABEL, color=TEXT_DARK, height=50))

            # ─── السائقون ───
            try:
                drivers_data = db.get_invoice_drivers(invoice_id)
            except Exception:
                drivers_data = []

            if drivers_data:
                sep_drv = make_label("─── السائقون / القواطر ───",
                                     size=FONT_LABEL, color=GOLD_TEXT,
                                     bold=True, height=50)
                self.details_box.add_widget(sep_drv)
                self.details_box.add_widget(make_label(
                    "", size=FONT_LABEL, color=TEXT_DARK, height=50))

                self.details_box.add_widget(make_label(
                    "السائق", size=FONT_LABEL, color=TEXT_LIGHT,
                    bold=True, height=45))
                self.details_box.add_widget(make_label(
                    "اللوحة / البضاعة", size=FONT_LABEL, color=TEXT_LIGHT,
                    bold=True, height=45))

                for drv_row in drivers_data:
                    _id, drv, plt, gds = drv_row
                    self.details_box.add_widget(make_label(
                        drv or "—", size=FONT_TEXT,
                        color=TEXT_DARK, height=50))
                    self.details_box.add_widget(make_label(
                        "{} / {}".format(plt or "—", gds or "—"),
                        size=FONT_TEXT, color=TEXT_DARK, height=50))

            # ─── الإجمالي ───
            sep2 = make_label("─── الإجمالي ───", size=FONT_LABEL,
                              color=GOLD_TEXT, bold=True, height=50)
            self.details_box.add_widget(sep2)
            self.details_box.add_widget(make_label(
                "", size=FONT_LABEL, color=TEXT_DARK, height=50))

            self.details_box.add_widget(make_label(
                "الإجمالي:", size=FONT_TOTAL, color=TITLE_DARK,
                bold=True, height=60))
            self.details_box.add_widget(make_label(
                fmt_money(amount or 0), size=FONT_TOTAL,
                color=BTN_GOLD, bold=True, height=60))

            # ✅ حفظ للطباعة
            self.selected_invoice_data = {
                'date': date or "",
                'amount': amount or 0,
                'details': details or "",
                'statement_no': stmt or "",
                'goods': goods or "",
                'invoice_no': invoice_no or "",
                'previous': previous or 0,
                'notes': notes or "",
                'qawakir_count': qawakir_count or "",
                'center_name': center_name or "",
                'items': [(d, a) for d, a in items] if items else [],
                'drivers': [
                    {'driver': r[1] or "", 'plate': r[2] or "",
                     'goods': r[3] or ""} for r in drivers_data
                ] if drivers_data else [],
            }

        except Exception as e:
            print("خطأ:", e)
            import traceback
            traceback.print_exc()
            show_popup("خطأ", str(e))

    # ========================================================
    #   طباعة PDF
    # ========================================================
    def print_pdf(self, *a):
        if self.selected_invoice_data is None:
            show_popup("تنبيه", "اختر فاتورة أولاً")
            return

        from pdf_helper import PDFHelper
        from pdf_generator import generate_invoice_pdf

        fname = PDFHelper.build_search_filename(
            self.selected_client_name or "",
            self.selected_invoice_data.get('statement_no'))

        PDFHelper.generate_and_open(
            generate_func=generate_invoice_pdf,
            filename=fname,
            ar_func=ar,
            font_path=FONT_PATH,
            make_button_func=make_button,
            show_popup_func=show_popup,
            invoice_data=self.selected_invoice_data,
            client_name=self.selected_client_name or "",
        )

    def back(self, *a):
        self.manager.current = 'main'

class CenterSelector(Popup):
    def __init__(self, centers, callback, **kwargs):
        super().__init__(**kwargs)
        self.title = ar("اختر المركز")
        self.title_font = FONT_PATH
        self.title_size = FONT_BUTTON
        self.title_color = TEXT_LIGHT
        self.size_hint = (0.9, 0.7)
        self.background_color = CARD_BG
        self.background = ''
        self.separator_color = BTN_GOLD
        self.callback = callback

        root = BoxLayout(orientation='vertical', padding=10, spacing=6)

        scroll = ScrollView()
        container = GridLayout(cols=1, size_hint_y=None, spacing=6)
        container.bind(minimum_height=container.setter('height'))

        for c in centers:
            btn = make_button(c['name'], BTN_SECONDARY,
                              size=FONT_BUTTON, height=None)
            btn.size_hint_y = None
            btn.height = 80
            btn.bind(on_release=lambda x, cid=c['id'], cn=c['name']:
                     self._select(cid, cn))
            container.add_widget(btn)

        scroll.add_widget(container)
        root.add_widget(scroll)

        close = make_button("إغلاق", BTN_RED, size=FONT_BUTTON, height=None)
        close.size_hint_y = None
        close.height = 80
        close.bind(on_release=lambda x: self.dismiss())
        root.add_widget(close)

        self.content = root

    def _select(self, cid, cname):
        self.dismiss()
        self.callback(cid, cname)
# ========================================================
#              نافذة اختيار العميل
# ========================================================
class ClientSelector(Popup):
    def __init__(self, clients, on_select, **kwargs):
        super().__init__(**kwargs)
        self.title = ar("اختر العميل")
        self.title_font = FONT_PATH
        self.title_size = FONT_BUTTON
        self.title_color = TEXT_LIGHT
        self.size_hint = (0.92, 0.85)
        self.background_color = CARD_BG
        self.background = ''
        self.separator_color = BTN_GOLD
        
        layout = BoxLayout(orientation='vertical', padding=15, spacing=10)
        
        scroll = ScrollView()
        list_layout = GridLayout(cols=1, size_hint_y=None, spacing=8)
        list_layout.bind(minimum_height=list_layout.setter('height'))
        
        for c in clients:
            btn = make_button(c[1], BTN_BLUE, size=FONT_INPUT, height=None)
            btn.height = 70
            btn.size_hint_y = None
            btn.bind(on_release=lambda x, cid=c[0], name=c[1]: self.select(cid, name, on_select))
            list_layout.add_widget(btn)
        
        scroll.add_widget(list_layout)
        layout.add_widget(scroll)
        
        cancel = make_button("× إلغاء", BTN_RED, size=FONT_BUTTON, height=None)
        cancel.height = 65
        cancel.size_hint_y = None
        cancel.bind(on_release=lambda x: self.dismiss())
        layout.add_widget(cancel)
        
        self.content = layout
    
    def select(self, cid, name, callback):
        self.dismiss()
        callback(cid, name)