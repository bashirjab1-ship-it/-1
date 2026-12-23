# -*- coding: utf-8 -*-
"""
وحدة الموردين والمصاريف
============================
تحتوي على:
- SupplierScreen: إدارة الموردين
- ExpensesScreen: إدخال المصاريف (نقد / آجل / مختلط)
- SupplierSelector: نافذة اختيار المورد

تعتمد على:
- database.py: الدوال الجديدة (add_supplier, get_suppliers, ...)
- screens.py: الدوال المساعدة (make_button, make_input, make_label, ...)
"""

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.spinner import Spinner
from kivy.uix.scrollview import ScrollView
from kivy.graphics import Color, Rectangle, Line, RoundedRectangle
from kivy.uix.textinput import TextInput
from kivy.clock import Clock
import database as db

# ============ استيراد الدوال المساعدة من screens.py ============
from screens import (
    ar, fmt_money, today_str, normalize_date, 
    FONT_PATH,
    BG_COLOR, CARD_BG, CARD_BORDER,
    TABLE_HEADER_BG, TABLE_BG,
    INPUT_BG, INPUT_BORDER, INPUT_FOCUS,
    BTN_GOLD, BTN_GREEN, BTN_BLUE, BTN_SECONDARY, BTN_RED, BTN_BROWN,
    TEXT_DARK, TEXT_LIGHT, TITLE_DARK, GOLD_TEXT, HINT_COLOR,
    FONT_TITLE_MAIN, FONT_TITLE_SCREEN, FONT_SECTION, FONT_BUTTON,
    FONT_INPUT, FONT_LABEL, FONT_TEXT, FONT_TOTAL, FONT_BALANCE,
    make_label, make_button, make_input, make_readonly_input,
    make_card, make_title_card, make_section_header,
    show_popup, ArabicSpinnerOption,
)


# ========================================================
#              شاشة إدخال الموردين
# ========================================================
class SupplierScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.suppliers = []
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

        title_card = make_title_card("إضافة مورد جديد", height=65)
        title_card.size_hint_x = 1.2
        header.add_widget(title_card)

        main.add_widget(header)

        # ============ شريط التنقل ============
        nav_bar = BoxLayout(orientation='horizontal',
                            size_hint_y=None, height=90, spacing=10)

        self.new_btn = make_button("+ جديد", BTN_GREEN, size=40, height=None)
        self.new_btn.size_hint_y = None
        self.new_btn.height = 90
        self.new_btn.bind(on_release=self.new_supplier)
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

        self.inp_name = make_input("اسم المورد", height=None)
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
            ("اسم المورد", self.inp_name),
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

    def _update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

    def on_enter(self):
        try:
            raw = db.get_suppliers()
        except Exception:
            raw = []

        self.suppliers = [{'id': r[0], 'name': r[1]} for r in raw]
        self.current_index = -1
        self._start_new_supplier()

    def _start_new_supplier(self):
        self.inp_name.text = ""
        self.inp_phone.text = ""
        self.inp_addr.text = ""
        self.current_index = -1

    def load_supplier(self, supplier):
        sid = supplier['id']
        try:
            full = db.get_supplier_by_id(sid)
        except Exception:
            full = None

        if full:
            self.inp_name.text = full[1] or ''
            self.inp_phone.text = full[2] or ''
            self.inp_addr.text = full[3] or ''
        else:
            self.inp_name.text = supplier.get('name', '') or ''
            self.inp_phone.text = ''
            self.inp_addr.text = ''

    def new_supplier(self, *a):
        self._start_new_supplier()
        show_popup("جديد", "جاهز لإدخال مورد جديد")

    def go_next(self, *a):
        if not self.suppliers:
            show_popup("تنبيه", "لا يوجد موردون محفوظون")
            return
        if self.current_index >= len(self.suppliers) - 1:
            show_popup("تنبيه", "هذا آخر مورد")
            return
        self.current_index += 1
        self.load_supplier(self.suppliers[self.current_index])

    def go_previous(self, *a):
        if not self.suppliers:
            show_popup("تنبيه", "لا يوجد موردون محفوظون")
            return

        if self.current_index == -1:
            self.current_index = len(self.suppliers) - 1
            self.load_supplier(self.suppliers[self.current_index])
            return

        if self.current_index <= 0:
            show_popup("تنبيه", "هذا أول مورد")
            return

        self.current_index -= 1
        self.load_supplier(self.suppliers[self.current_index])

    def save(self, *a):
        name = self.inp_name.text.strip()
        if not name:
            show_popup("خطأ", "أدخل اسم المورد")
            return
    
        try:
            if self.current_index >= 0:
                sid = self.suppliers[self.current_index]['id']
                db.update_supplier(
                    sid,
                    name,
                    self.inp_phone.text.strip(),
                    self.inp_addr.text.strip())
    
                self.suppliers[self.current_index]['name'] = name
                show_popup("تم", "تم تعديل بيانات المورد")
    
            else:
                db.add_supplier(name,
                                self.inp_phone.text.strip(),
                                self.inp_addr.text.strip())
    
                raw = db.get_suppliers()
                self.suppliers = [{'id': r[0], 'name': r[1]} for r in raw]
                self.current_index = len(self.suppliers) - 1
    
                show_popup("تم", "تم حفظ المورد بنجاح")
    
        except Exception as e:
            show_popup("خطأ", str(e))
            import traceback
            traceback.print_exc()

    def back(self, *a):
        self.manager.current = 'main'


# ========================================================
#              شاشة المصاريف
# ========================================================
class ExpensesScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.suppliers = []
        self.selected_supplier_id = None
        self.selected_supplier_name = None
        self.current_expense_id = None
        self.current_expense_no = ""
        self.last_saved_expense = None
        self.is_loading = False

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
        #   الصف 1: العنوان + PDF
        # ══════════════════════════════════════════════
        header = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=95, spacing=10)

        title_card = make_title_card("مصروف", height=95)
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
        #   الصف 2: أزرار التنقل + زر الإضافة
        # ══════════════════════════════════════════════
        nav_bar = BoxLayout(orientation='horizontal',
                            size_hint_y=None, height=90, spacing=8)

        self.new_btn = make_button("+ إضافة", BTN_GREEN, size=40, height=None)
        self.new_btn.size_hint_y = None
        self.new_btn.height = 90
        self.new_btn.bind(on_release=self.new_expense)
        nav_bar.add_widget(self.new_btn)

        self.next_btn = make_button("التالي »", BTN_SECONDARY, size=38, height=None)
        self.next_btn.size_hint_y = None
        self.next_btn.height = 90
        self.next_btn.bind(on_release=self.go_next)
        nav_bar.add_widget(self.next_btn)

        self.prev_btn = make_button("« السابق", BTN_SECONDARY, size=38, height=None)
        self.prev_btn.size_hint_y = None
        self.prev_btn.height = 90
        self.prev_btn.bind(on_release=self.go_previous)
        nav_bar.add_widget(self.prev_btn)

        main.add_widget(nav_bar)

        # ══════════════════════════════════════════════
        #   شريط رقم المصروف
        # ══════════════════════════════════════════════
        no_bar = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=80,
                           padding=[20, 10], spacing=15)

        with no_bar.canvas.before:
            Color(*BTN_GOLD)
            no_bar._rect = RoundedRectangle(
                pos=no_bar.pos, size=no_bar.size,
                radius=[8, 8, 8, 8])
            Color(*CARD_BORDER)
            no_bar._border = Line(
                rounded_rectangle=(no_bar.x, no_bar.y,
                                   no_bar.width, no_bar.height, 8),
                width=2)

        def _upd_no_bar(*args):
            no_bar._rect.pos = no_bar.pos
            no_bar._rect.size = no_bar.size
            no_bar._border.rounded_rectangle = (
                no_bar.x, no_bar.y, no_bar.width, no_bar.height, 8)
        no_bar.bind(pos=_upd_no_bar, size=_upd_no_bar)

        no_bar.add_widget(make_label("رقم المصروف:", size=36,
                                     color=TEXT_LIGHT, bold=True))
        self.expense_no_label = make_label("—", size=36,
                                            color=TEXT_LIGHT, bold=True)
        no_bar.add_widget(self.expense_no_label)

        main.add_widget(no_bar)

        # ══════════════════════════════════════════════
        #   بطاقة المعلومات الأساسية
        # ══════════════════════════════════════════════
        info_card = make_card(padding=[15, 12], spacing=10)
        info_card.size_hint_y = None
        info_card.height = 470

        FIELD_HEIGHT = 90

        # ─── التاريخ ───
        date_row = BoxLayout(orientation='horizontal',
                             size_hint_y=None, height=FIELD_HEIGHT, spacing=8)
        lbl = make_label("التاريخ:", size=36, color=TITLE_DARK, height=FIELD_HEIGHT)
        lbl.size_hint_x = None
        lbl.width = 160
        lbl.halign = 'right'
        lbl.valign = 'middle'
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        date_row.add_widget(lbl)

        self.date = make_input("", height=None)
        self.date.size_hint_y = None
        self.date.height = FIELD_HEIGHT
        self.date.font_size = 38
        date_row.add_widget(self.date)
        info_card.add_widget(date_row)

        # ─── نوع المصروف (نص حر) ───
        cat_row = BoxLayout(orientation='horizontal',
                            size_hint_y=None, height=FIELD_HEIGHT, spacing=8)
        lbl = make_label("نوع المصروف:", size=36, color=TITLE_DARK,
                         height=FIELD_HEIGHT)
        lbl.size_hint_x = None
        lbl.width = 160
        lbl.halign = 'right'
        lbl.valign = 'middle'
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        cat_row.add_widget(lbl)

        self.category_input = make_input("مثال: وقود، كهرباء، صيانة...",
                                          height=None)
        self.category_input.size_hint_y = None
        self.category_input.height = FIELD_HEIGHT
        self.category_input.font_size = 36
        cat_row.add_widget(self.category_input)
        info_card.add_widget(cat_row)

        # ─── الوصف ───
        desc_row = BoxLayout(orientation='horizontal',
                             size_hint_y=None, height=FIELD_HEIGHT, spacing=8)
        lbl = make_label("الوصف:", size=36, color=TITLE_DARK, height=FIELD_HEIGHT)
        lbl.size_hint_x = None
        lbl.width = 160
        lbl.halign = 'right'
        lbl.valign = 'middle'
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        desc_row.add_widget(lbl)

        self.description = make_input("تفاصيل المصروف", height=None)
        self.description.size_hint_y = None
        self.description.height = FIELD_HEIGHT
        self.description.font_size = 36
        desc_row.add_widget(self.description)
        info_card.add_widget(desc_row)

        # ─── المبلغ ───
        amount_row = BoxLayout(orientation='horizontal',
                               size_hint_y=None, height=FIELD_HEIGHT, spacing=8)
        lbl = make_label("المبلغ:", size=36, color=TITLE_DARK, bold=True,
                         height=FIELD_HEIGHT)
        lbl.size_hint_x = None
        lbl.width = 160
        lbl.halign = 'right'
        lbl.valign = 'middle'
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        amount_row.add_widget(lbl)

        self.amount = make_input("0", height=None)
        self.amount.size_hint_y = None
        self.amount.height = FIELD_HEIGHT
        self.amount.font_size = 38
        self.amount.input_filter = 'float'
        self.amount.bind(text=self._on_amount_changed)
        amount_row.add_widget(self.amount)
        info_card.add_widget(amount_row)

        main.add_widget(info_card)

        # ══════════════════════════════════════════════
        #   قسم الدفع
        # ══════════════════════════════════════════════
        main.add_widget(make_section_header("الدفع", height=60))

        pay_card = make_card(padding=[15, 12], spacing=10)
        pay_card.size_hint_y = None
        pay_card.height = 420

        # ─── نوع الدفع ───
        type_row = BoxLayout(orientation='horizontal',
                             size_hint_y=None, height=FIELD_HEIGHT, spacing=8)
        lbl = make_label("نوع الدفع:", size=36, color=TITLE_DARK, height=FIELD_HEIGHT)
        lbl.size_hint_x = None
        lbl.width = 160
        lbl.halign = 'right'
        lbl.valign = 'middle'
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        type_row.add_widget(lbl)

        self.pay_type_spinner = Spinner(
            text=ar("نقد"),
            values=[ar("نقد"), ar("آجل"), ar("مختلط")],
            font_name=FONT_PATH,
            font_size=38,
            background_color=BTN_GREEN,
            background_normal='',
            background_down='',
            color=TEXT_LIGHT,
            size_hint_y=None,
            height=FIELD_HEIGHT,
            option_cls=ArabicSpinnerOption,
        )
        self.pay_type_spinner.bind(text=self.on_pay_type_changed)
        type_row.add_widget(self.pay_type_spinner)
        pay_card.add_widget(type_row)

        # ─── المورد (اختياري) ───
        sup_row = BoxLayout(orientation='horizontal',
                            size_hint_y=None, height=FIELD_HEIGHT, spacing=8)
        lbl = make_label("المورد:", size=36, color=TITLE_DARK, height=FIELD_HEIGHT)
        lbl.size_hint_x = None
        lbl.width = 160
        lbl.halign = 'right'
        lbl.valign = 'middle'
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        sup_row.add_widget(lbl)

        self.supplier_btn = make_button("اختر المورد (اختياري)", BTN_BROWN,
                                        size=34, height=None)
        self.supplier_btn.size_hint_y = None
        self.supplier_btn.height = FIELD_HEIGHT
        self.supplier_btn.bind(on_release=self.open_supplier_selector)
        sup_row.add_widget(self.supplier_btn)
        pay_card.add_widget(sup_row)

        # ─── المدفوع نقداً ───
        cash_row = BoxLayout(orientation='horizontal',
                             size_hint_y=None, height=FIELD_HEIGHT, spacing=8)
        lbl = make_label("المدفوع نقداً:", size=36, color=TITLE_DARK,
                         height=FIELD_HEIGHT)
        lbl.size_hint_x = None
        lbl.width = 160
        lbl.halign = 'right'
        lbl.valign = 'middle'
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        cash_row.add_widget(lbl)

        self.paid_cash = make_input("يُملأ تلقائياً", height=None)
        self.paid_cash.size_hint_y = None
        self.paid_cash.height = FIELD_HEIGHT
        self.paid_cash.font_size = 38
        self.paid_cash.input_filter = 'float'
        self.paid_cash.bind(text=self._on_cash_changed)
        cash_row.add_widget(self.paid_cash)
        pay_card.add_widget(cash_row)

        # ─── المتبقي (آجل) ───
        credit_row = BoxLayout(orientation='horizontal',
                               size_hint_y=None, height=FIELD_HEIGHT, spacing=8)
        lbl = make_label("المتبقي (آجل):", size=36, color=TITLE_DARK,
                         height=FIELD_HEIGHT)
        lbl.size_hint_x = None
        lbl.width = 160
        lbl.halign = 'right'
        lbl.valign = 'middle'
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        credit_row.add_widget(lbl)

        self.paid_credit = make_input("", height=None)
        self.paid_credit.size_hint_y = None
        self.paid_credit.height = FIELD_HEIGHT
        self.paid_credit.font_size = 38
        self.paid_credit.readonly = True
        credit_row.add_widget(self.paid_credit)
        pay_card.add_widget(credit_row)

        main.add_widget(pay_card)

        # ══════════════════════════════════════════════
        #   أزرار الحفظ والرجوع
        # ══════════════════════════════════════════════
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

    def _update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

    def on_enter(self):
        try:
            self.suppliers = db.get_suppliers()
            self._reset_to_new()
        except Exception as e:
            print("خطأ:", e)
            import traceback
            traceback.print_exc()

    def _reset_to_new(self):
        self.current_expense_id = None
        self.date.text = today_str()
        self.description.text = ""
        self.category_input.text = ""
        self.amount.text = ""

        self.pay_type_spinner.text = ar("نقد")
        self.pay_type_spinner.background_color = BTN_GREEN

        self.selected_supplier_id = None
        self.selected_supplier_name = None
        self.supplier_btn.text = ar("اختر المورد (اختياري)")
        self.supplier_btn._color.rgba = BTN_BROWN

        self.paid_cash.text = ""
        self.paid_credit.text = ""

        self.last_saved_expense = None
        self.update_expense_no()

    def update_expense_no(self):
        if self.current_expense_id is not None:
            return
        try:
            next_no = db.get_next_expense_number()
            self.current_expense_no = next_no
            self.expense_no_label.text = ar(next_no)
        except Exception as e:
            print("خطأ:", e)

    def open_supplier_selector(self, *a):
        if not self.suppliers:
            show_popup("تنبيه", "لا يوجد موردون. أضف مورداً أولاً.")
            return
        selector = SupplierSelector(self.suppliers, self.on_supplier_selected)
        selector.open()

    def on_supplier_selected(self, sid, name):
        self.selected_supplier_id = sid
        self.selected_supplier_name = name
        self.supplier_btn.text = ar(name)
        self.supplier_btn._color.rgba = BTN_GREEN

    def _get_amount(self):
        try:
            return float(self.amount.text.strip() or 0)
        except ValueError:
            return 0.0

    def _on_amount_changed(self, instance, text):
        if self.pay_type_spinner.text == ar("نقد"):
            self.paid_cash.text = fmt_money(self._get_amount())
        self._refresh_credit_field()

    def on_pay_type_changed(self, spinner, text):
        if not text:
            return

        if text == ar("نقد"):
            spinner.background_color = BTN_GREEN
            self.paid_cash.readonly = False
            self.paid_cash.text = fmt_money(self._get_amount())

        elif text == ar("آجل"):
            spinner.background_color = BTN_RED
            self.paid_cash.readonly = False
            self.paid_cash.text = "0"

        elif text == ar("مختلط"):
            spinner.background_color = BTN_GOLD
            self.paid_cash.readonly = False
            self.paid_cash.text = ""

        self._refresh_credit_field()

    def _on_cash_changed(self, instance, text):
        self._refresh_credit_field()

    def _refresh_credit_field(self):
        total = self._get_amount()
        try:
            cash = float(self.paid_cash.text.strip() or 0)
        except ValueError:
            cash = 0.0
        credit = max(0.0, total - cash)
        self.paid_credit.text = fmt_money(round(credit, 2))

    def save(self, *a):
        safe_date = normalize_date(self.date.text)
    
        # ✅ حماية: منع الحفظ في سنة مغلقة
        if db.is_year_closed(safe_date):
            show_popup(
                "سنة مغلقة",
                "السنة {} مغلقة مالياً.\n"
                "لا يمكن حفظ مصاريف فيها.\n\n"
                "الحل: استخدم تاريخاً من السنة الحالية.".format(
                    safe_date[:4]))
            return
    
        try:
            amount = float(self.amount.text.strip() or 0)
        except ValueError:
            show_popup("خطأ", "قيمة المبلغ غير صحيحة")
            return
    
        if amount <= 0:
            show_popup("خطأ", "أدخل مبلغاً أكبر من صفر")
            return
    
        if not self.date.text.strip():
            show_popup("خطأ", "أدخل التاريخ")
            return
    
        # ─── نوع المصروف (إجباري) ───
        category = self.category_input.text.strip()
        if not category:
            show_popup("خطأ", "أدخل نوع المصروف")
            return
    
        pay_text = self.pay_type_spinner.text
        if pay_text == ar("نقد"):
            payment_type = "cash"
            cash = amount
            credit = 0
        elif pay_text == ar("آجل"):
            payment_type = "credit"
            cash = 0
            credit = amount
        else:
            payment_type = "mixed"
            try:
                cash = float(self.paid_cash.text.strip() or 0)
            except ValueError:
                cash = 0.0
            if cash < 0:
                show_popup("خطأ", "المدفوع نقداً لا يمكن أن يكون سالباً")
                return
            if cash > amount:
                show_popup("خطأ", "المدفوع نقداً أكبر من المبلغ")
                return
            credit = round(amount - cash, 2)
    
        if payment_type in ('credit', 'mixed') and not self.selected_supplier_id:
            show_popup("خطأ",
                       "المورد إجباري في حالة الآجل أو المختلط.\n"
                       "اختر المورد أو غيّر نوع الدفع إلى نقد.")
            return
    
        try:
            if self.current_expense_id is not None:
                expense_id = self.current_expense_id
                expense_no = self.current_expense_no
    
                db.update_expense(
                    expense_id,
                    safe_date,
                    category,
                    self.description.text,
                    round(amount, 2),
                    payment_type,
                    self.selected_supplier_id,
                    expense_no,
                    "",
                    paid_cash=round(cash, 2),
                    paid_credit=round(credit, 2))
    
                show_popup("تم", "تم تحديث المصروف: {}".format(expense_no))
    
            else:
                expense_no = db.get_next_expense_number()
                self.current_expense_no = expense_no
    
                expense_id = db.add_expense(
                    safe_date,
                    category,
                    self.description.text,
                    round(amount, 2),
                    payment_type,
                    self.selected_supplier_id,
                    expense_no,
                    "",
                    paid_cash=round(cash, 2),
                    paid_credit=round(credit, 2))
    
                self.current_expense_id = expense_id
                self.expense_no_label.text = ar(expense_no)
    
                msg = "تم حفظ المصروف: {}\nالمبلغ: {}".format(
                    expense_no, fmt_money(amount))
                if payment_type == "mixed":
                    msg += "\nنقد: {}\nآجل: {}".format(
                        fmt_money(cash), fmt_money(credit))
                elif payment_type == "credit":
                    msg += "\nآجل: {}".format(fmt_money(credit))
                show_popup("تم", msg)
    
            self.last_saved_expense = {
                'date': safe_date,
                'category': category,
                'description': self.description.text,
                'amount': round(amount, 2),
                'paid_cash': round(cash, 2),
                'paid_credit': round(credit, 2),
                'payment_type': payment_type,
                'expense_no': self.current_expense_no,
                'supplier_name': self.selected_supplier_name or "",
            }
    
        except Exception as e:
            show_popup("خطأ", str(e))
            import traceback
            traceback.print_exc()

    def new_expense(self, *a):
        self._reset_to_new()
        show_popup("جديد", "جاهز لإدخال مصروف جديد")

    def load_expense(self, expense_id):
        try:
            row = db.get_expense_by_id(expense_id)
            if not row:
                show_popup("خطأ", "لم يتم العثور على المصروف")
                return

            (eid, date, category, description, amount,
 payment_type, supplier_id, expense_no, notes,
 paid_cash_db, paid_credit_db) = row

            self.is_loading = True
            self.current_expense_id = eid
            self.current_expense_no = expense_no or ""
            self.expense_no_label.text = ar(expense_no or "—")

            self.date.text = date or ""
            self.description.text = description or ""
            self.category_input.text = category or ""
            self.amount.text = fmt_money(amount or 0)

            if supplier_id:
                sup = db.get_supplier_by_id(supplier_id)
                if sup:
                    self.selected_supplier_id = sup[0]
                    self.selected_supplier_name = sup[1]
                    self.supplier_btn.text = ar(sup[1])
                    self.supplier_btn._color.rgba = BTN_GREEN
            else:
                self.selected_supplier_id = None
                self.selected_supplier_name = None
                self.supplier_btn.text = ar("اختر المورد (اختياري)")
                self.supplier_btn._color.rgba = BTN_BROWN

            if payment_type == "cash":
                self.pay_type_spinner.text = ar("نقد")
                self.pay_type_spinner.background_color = BTN_GREEN
                self.paid_cash.text = fmt_money(amount)
            elif payment_type == "credit":
                self.pay_type_spinner.text = ar("آجل")
                self.pay_type_spinner.background_color = BTN_RED
                self.paid_cash.text = "0"
            else:
                self.pay_type_spinner.text = ar("مختلط")
                self.pay_type_spinner.background_color = BTN_GOLD
                self.paid_cash.text = fmt_money(paid_cash_db or 0)

            self._refresh_credit_field()

            self.last_saved_expense = {
                'date': date or "",
                'category': category or "",
                'description': description or "",
                'amount': amount or 0,
                'payment_type': payment_type or "cash",
                'expense_no': expense_no or "",
                'supplier_name': self.selected_supplier_name or "",
            }

            self.is_loading = False

        except Exception as e:
            self.is_loading = False
            print("خطأ:", e)
            import traceback
            traceback.print_exc()
            show_popup("خطأ", str(e))

    def go_previous(self, *a):
        if self.current_expense_id is not None:
            prev_id, prev_no = db.get_previous_expense(self.current_expense_id)
            if prev_id is None:
                show_popup("تنبيه", "لا يوجد مصروف سابق")
                return
            self.load_expense(prev_id)
        else:
            last = db.get_last_expense()
            if last and last[0]:
                self.load_expense(last[0])
            else:
                show_popup("تنبيه", "لا توجد مصاريف محفوظة بعد")

    def go_next(self, *a):
        if self.current_expense_id is not None:
            next_id, next_no = db.get_next_expense(self.current_expense_id)
            if next_id is None:
                show_popup("تنبيه", "هذا آخر مصروف")
                return
            self.load_expense(next_id)
        else:
            show_popup("تنبيه",
                       "أنت في مصروف جديد.\nاحفظه أو اضغط (السابق) لعرض المصاريف المحفوظة")

    def print_pdf(self, *a):
        if self.last_saved_expense is None:
            show_popup("تنبيه", "احفظ المصروف أولاً")
            return
        show_popup("قريباً", "سيتم إضافة توليد PDF في الخطوة التالية")

    def back(self, *a):
        self.manager.current = 'main'


# ========================================================
#          نافذة اختيار المورد
# ========================================================
class SupplierSelector(Popup):
    def __init__(self, suppliers, on_select, **kwargs):
        super().__init__(**kwargs)
        self.title = ar("اختر المورد")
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

        for s in suppliers:
            btn = make_button(s[1], BTN_BLUE, size=FONT_INPUT, height=None)
            btn.height = 70
            btn.size_hint_y = None
            btn.bind(on_release=lambda x, sid=s[0], name=s[1]: self.select(sid, name, on_select))
            list_layout.add_widget(btn)

        scroll.add_widget(list_layout)
        layout.add_widget(scroll)

        cancel = make_button("× إلغاء", BTN_RED, size=FONT_BUTTON, height=None)
        cancel.height = 65
        cancel.size_hint_y = None
        cancel.bind(on_release=lambda x: self.dismiss())
        layout.add_widget(cancel)

        self.content = layout

    def select(self, sid, name, callback):
        self.dismiss()
        callback(sid, name)