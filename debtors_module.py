# -*- coding: utf-8 -*-
"""
وحدة المدينين لي (القروض والسلف)
=================================
- DebtorScreen: إدارة المدينين (إضافة/تعديل/حذف)
- DebtorTransactionScreen: تسجيل قرض جديد فقط (debit)
- DebtorSelector: نافذة اختيار مدين

ملاحظة: السداد يتم من شاشة سند القبض (ReceiptScreen) الموحّدة.
"""

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.popup import Popup
from kivy.uix.spinner import Spinner
from kivy.uix.scrollview import ScrollView
from kivy.graphics import Color, Rectangle, Line, RoundedRectangle
import database as db

from screens import (
    ar, fmt_money, today_str, normalize_date,   # ← أضف normalize_date
   
    FONT_PATH,
    BG_COLOR, CARD_BG, CARD_BORDER,
    BTN_GOLD, BTN_GREEN, BTN_BLUE, BTN_SECONDARY, BTN_RED, BTN_BROWN,
    TEXT_DARK, TEXT_LIGHT, TITLE_DARK, GOLD_TEXT, HINT_COLOR,
    FONT_BUTTON, FONT_INPUT, FONT_LABEL, FONT_TEXT,
    make_label, make_button, make_input, make_card,
    make_title_card, make_section_header,
    show_popup, ArabicSpinnerOption,
)


# ========================================================
#          شاشة إدارة المدينين
# ========================================================
class DebtorScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.debtors = []
        self.current_index = -1

        with self.canvas.before:
            Color(*BG_COLOR)
            self.bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        main = BoxLayout(orientation='vertical', padding=10, spacing=6)

        # ===== الهيدر =====
        header = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=65, spacing=8)
        back_top = make_button("↩", BTN_BROWN, size=30, height=1)
        back_top.size_hint_x = 0.15
        back_top.bind(on_release=self.back)
        header.add_widget(back_top)
        title_card = make_title_card("مدين لي", height=65)
        title_card.size_hint_x = 1.2
        header.add_widget(title_card)
        main.add_widget(header)

        # ===== شريط التنقل =====
        nav_bar = BoxLayout(orientation='horizontal',
                            size_hint_y=None, height=90, spacing=8)
        new_btn = make_button("+ جديد", BTN_GREEN, size=38, height=None)
        new_btn.size_hint_y = None
        new_btn.height = 90
        new_btn.bind(on_release=self.new_debtor)
        nav_bar.add_widget(new_btn)

        txn_btn = make_button("💰 قرض جديد", BTN_GOLD, size=38, height=None)
        txn_btn.size_hint_y = None
        txn_btn.height = 90
        txn_btn.bind(on_release=self.goto_transactions)
        nav_bar.add_widget(txn_btn)

        next_btn = make_button("التالي »", BTN_SECONDARY, size=36, height=None)
        next_btn.size_hint_y = None
        next_btn.height = 90
        next_btn.bind(on_release=self.go_next)
        nav_bar.add_widget(next_btn)

        prev_btn = make_button("« السابق", BTN_SECONDARY, size=36, height=None)
        prev_btn.size_hint_y = None
        prev_btn.height = 90
        prev_btn.bind(on_release=self.go_previous)
        nav_bar.add_widget(prev_btn)

        main.add_widget(nav_bar)

        # ===== كارت النموذج =====
        card = make_card(padding=[15, 10], spacing=8)
        card.size_hint_y = None
        card.height = 440

        form = GridLayout(cols=2, spacing=4, padding=[0, 0])
        form.size_hint_y = None
        form.bind(minimum_height=form.setter('height'))

        FIELD_H = 85
        LABEL_W = 150

        self.inp_name = make_input("اسم المدين", height=None)
        self.inp_name.size_hint_y = None
        self.inp_name.height = FIELD_H
        self.inp_name.font_size = 36

        self.inp_phone = make_input("رقم الهاتف", height=None)
        self.inp_phone.size_hint_y = None
        self.inp_phone.height = FIELD_H
        self.inp_phone.font_size = 36

        self.inp_addr = make_input("العنوان", height=None)
        self.inp_addr.size_hint_y = None
        self.inp_addr.height = FIELD_H
        self.inp_addr.font_size = 36

        self.inp_notes = make_input("ملاحظات", height=None)
        self.inp_notes.size_hint_y = None
        self.inp_notes.height = FIELD_H
        self.inp_notes.font_size = 36

        fields = [
            ("اسم المدين", self.inp_name),
            ("رقم الهاتف", self.inp_phone),
            ("العنوان", self.inp_addr),
            ("ملاحظات", self.inp_notes),
        ]

        for lbl_text, widget in fields:
            lbl = make_label(lbl_text, size=30, color=TITLE_DARK,
                             height=FIELD_H)
            lbl.size_hint_x = None
            lbl.width = LABEL_W
            lbl.halign = 'right'
            lbl.valign = 'middle'
            lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
            form.add_widget(lbl)
            widget.size_hint_x = 1.2
            form.add_widget(widget)

        card.add_widget(form)
        main.add_widget(card)

        # ===== قائمة المدينين =====
        main.add_widget(make_section_header("المدينون المسجلون", height=45))

        self.debtors_scroll = ScrollView(size_hint=(1, 1))
        self.debtors_container = GridLayout(cols=1, size_hint_y=None,
                                             spacing=6, padding=[5, 5])
        self.debtors_container.bind(
            minimum_height=self.debtors_container.setter('height'))
        self.debtors_scroll.add_widget(self.debtors_container)
        main.add_widget(self.debtors_scroll)

        # ===== أزرار الحفظ والرجوع =====
        btns = BoxLayout(size_hint_y=None, height=90, spacing=10)
        save = make_button("✓ حفظ", BTN_GOLD, size=38, height=None)
        save.size_hint_y = None
        save.height = 90
        save.bind(on_release=self.save)
        btns.add_widget(save)
        back = make_button("↩ رجوع", BTN_BROWN, size=38, height=None)
        back.size_hint_y = None
        back.height = 90
        back.bind(on_release=self.back)
        btns.add_widget(back)
        main.add_widget(btns)

        self.add_widget(main)

    def _update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

    def on_enter(self):
        self.load_debtors()
        self.current_index = -1
        self._start_new_debtor()

    def load_debtors(self):
        self.debtors_container.clear_widgets()
        try:
            self.debtors = db.get_debtors()
        except Exception as e:
            print("خطأ:", e)
            self.debtors = []

        if not self.debtors:
            self.debtors_container.add_widget(make_label(
                "لا يوجد مدينون بعد", size=FONT_TEXT,
                color=HINT_COLOR, height=70))
            return

        for d in self.debtors:
            did, dname, dbalance = d
            row = BoxLayout(orientation='horizontal',
                            size_hint_y=None, height=100, spacing=6)

            info = "{}  |  الرصيد: {}".format(dname, fmt_money(dbalance or 0))
            lbl = make_label(info, size=FONT_TEXT, color=TEXT_DARK,
                             height=100)
            lbl.size_hint_x = 0.85
            lbl.halign = 'right'
            lbl.valign = 'middle'
            lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
            row.add_widget(lbl)

            del_btn = make_button("×", BTN_RED, size=40, height=None)
            del_btn.size_hint_y = None
            del_btn.height = 95
            del_btn.size_hint_x = 0.15
            del_btn.bind(on_release=lambda x, i=did, n=dname: self.delete_debtor(i, n))
            row.add_widget(del_btn)

            self.debtors_container.add_widget(row)

    def _start_new_debtor(self):
        self.inp_name.text = ""
        self.inp_phone.text = ""
        self.inp_addr.text = ""
        self.inp_notes.text = ""
        self.current_index = -1

    def load_debtor(self, debtor):
        did = debtor[0]
        try:
            full = db.get_debtor_by_id(did)
        except Exception:
            full = None
        if full:
            self.inp_name.text = full[1] or ''
            self.inp_phone.text = full[2] or ''
            self.inp_addr.text = full[3] or ''
            self.inp_notes.text = full[4] or ''

    def new_debtor(self, *a):
        self._start_new_debtor()
        show_popup("جديد", "جاهز لإدخال مدين جديد")

    def go_next(self, *a):
        if not self.debtors:
            show_popup("تنبيه", "لا يوجد مدينون محفوظون")
            return
        if self.current_index >= len(self.debtors) - 1:
            show_popup("تنبيه", "هذا آخر مدين")
            return
        self.current_index += 1
        self.load_debtor(self.debtors[self.current_index])

    def go_previous(self, *a):
        if not self.debtors:
            show_popup("تنبيه", "لا يوجد مدينون محفوظون")
            return
        if self.current_index == -1:
            self.current_index = len(self.debtors) - 1
            self.load_debtor(self.debtors[self.current_index])
            return
        if self.current_index <= 0:
            show_popup("تنبيه", "هذا أول مدين")
            return
        self.current_index -= 1
        self.load_debtor(self.debtors[self.current_index])

    def save(self, *a):
        # ─── التحقق من الحقول ───
        name = self.inp_name.text.strip()
        if not name:
            show_popup("خطأ", "أدخل اسم المدين")
            return
    
        phone = self.inp_phone.text.strip()
        addr  = self.inp_addr.text.strip()
        notes = self.inp_notes.text.strip()
    
        try:
            if self.current_index >= 0 and self.current_index < len(self.debtors):
                # ─── تعديل مدين موجود ───
                did = self.debtors[self.current_index][0]
                db.update_debtor(did, name, phone, addr, notes)
                show_popup("تم", "تم تعديل بيانات المدين:\n{}".format(name))
            else:
                # ─── إضافة مدين جديد ───
                db.add_debtor(name, phone, addr, notes)
                show_popup("تم", "تم إضافة المدين:\n{}".format(name))
    
            # تحديث القائمة وتفريغ النموذج
            self.load_debtors()
            self._start_new_debtor()
    
        except Exception as e:
            show_popup("خطأ", str(e))
            import traceback
            traceback.print_exc()

    def delete_debtor(self, did, dname):
        content = BoxLayout(orientation='vertical', padding=20, spacing=15)
        content.add_widget(make_label(
            "هل تريد حذف: {}?".format(dname),
            size=FONT_TEXT, color=TEXT_DARK, height=80))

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

        btns = BoxLayout(size_hint_y=None, height=80, spacing=10)
        yes = make_button("نعم", BTN_RED, size=38, height=None)
        yes.size_hint_y = None
        yes.height = 80
        yes.bind(on_release=lambda x: [self._do_delete(did), popup.dismiss()])
        btns.add_widget(yes)
        no = make_button("لا", BTN_SECONDARY, size=38, height=None)
        no.size_hint_y = None
        no.height = 80
        no.bind(on_release=lambda x: popup.dismiss())
        btns.add_widget(no)
        content.add_widget(btns)
        popup.open()

    def _do_delete(self, did):
        try:
            db.delete_debtor(did)
            self.load_debtors()
            show_popup("تم", "تم حذف المدين")
        except Exception as e:
            show_popup("خطأ", str(e))

    def goto_transactions(self, *a):
        self.manager.current = 'debtor_transaction'

    def back(self, *a):
        self.manager.current = 'main'


# ========================================================
#   شاشة تسجيل قرض جديد (debit فقط)
# ========================================================
class DebtorTransactionScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.debtors = []
        self.selected_debtor_id = None
        self.selected_debtor_name = None
        self.current_txn_id = None
        self.current_txn_no = ""

        with self.canvas.before:
            Color(*BG_COLOR)
            self.bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        root = BoxLayout(orientation='vertical')
        self.scroll = ScrollView(size_hint=(1, 1))
        main = BoxLayout(orientation='vertical', padding=10, spacing=10,
                         size_hint_y=None)
        main.bind(minimum_height=main.setter('height'))

        # ===== العنوان =====
        header = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=95, spacing=10)
        title_card = make_title_card("تفاصيل قرض جديد", height=95)
        title_card.size_hint_x = 1.0
        header.add_widget(title_card)
        main.add_widget(header)

        # ===== رقم القرض =====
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

        no_bar.add_widget(make_label("رقم القرض:", size=36,
                                     color=TEXT_LIGHT, bold=True))
        self.txn_no_label = make_label("—", size=36,
                                        color=TEXT_LIGHT, bold=True)
        no_bar.add_widget(self.txn_no_label)
        main.add_widget(no_bar)

        # ===== النموذج =====
        card = make_card(padding=[15, 12], spacing=10)
        card.size_hint_y = None
        card.height = 440

        FIELD_H = 90

        # المدين
        row = BoxLayout(orientation='horizontal',
                        size_hint_y=None, height=FIELD_H, spacing=8)
        lbl = make_label("المدين:", size=36, color=TITLE_DARK, height=FIELD_H)
        lbl.size_hint_x = None
        lbl.width = 160
        lbl.halign = 'right'
        lbl.valign = 'middle'
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        row.add_widget(lbl)

        self.debtor_btn = make_button("اختر المدين", BTN_BROWN,
                                       size=38, height=None)
        self.debtor_btn.size_hint_y = None
        self.debtor_btn.height = FIELD_H
        self.debtor_btn.bind(on_release=self.open_debtor_selector)
        row.add_widget(self.debtor_btn)
        card.add_widget(row)

        # التاريخ
        row = BoxLayout(orientation='horizontal',
                        size_hint_y=None, height=FIELD_H, spacing=8)
        lbl = make_label("التاريخ:", size=36, color=TITLE_DARK, height=FIELD_H)
        lbl.size_hint_x = None
        lbl.width = 160
        lbl.halign = 'right'
        lbl.valign = 'middle'
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        row.add_widget(lbl)
        self.date = make_input("", height=None)
        self.date.size_hint_y = None
        self.date.height = FIELD_H
        self.date.font_size = 38
        row.add_widget(self.date)
        card.add_widget(row)

        # المبلغ
        row = BoxLayout(orientation='horizontal',
                        size_hint_y=None, height=FIELD_H, spacing=8)
        lbl = make_label("المبلغ:", size=36, color=TITLE_DARK, bold=True,
                         height=FIELD_H)
        lbl.size_hint_x = None
        lbl.width = 160
        lbl.halign = 'right'
        lbl.valign = 'middle'
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        row.add_widget(lbl)
        self.amount = make_input("0", height=None)
        self.amount.size_hint_y = None
        self.amount.height = FIELD_H
        self.amount.font_size = 38
        self.amount.input_filter = 'float'
        row.add_widget(self.amount)
        card.add_widget(row)

        # البيان / الملاحظات
        row = BoxLayout(orientation='horizontal',
                        size_hint_y=None, height=FIELD_H, spacing=8)
        lbl = make_label("البيان:", size=36, color=TITLE_DARK, height=FIELD_H)
        lbl.size_hint_x = None
        lbl.width = 160
        lbl.halign = 'right'
        lbl.valign = 'middle'
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        row.add_widget(lbl)
        self.description = make_input("تفاصيل سبب القرض", height=None)
        self.description.size_hint_y = None
        self.description.height = FIELD_H
        self.description.font_size = 36
        row.add_widget(self.description)
        card.add_widget(row)

        main.add_widget(card)

        # ===== أزرار =====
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
            self.debtors = db.get_debtors()
        except Exception:
            self.debtors = []
        self._reset_to_new()

    def _reset_to_new(self):
        self.current_txn_id = None
        self.selected_debtor_id = None
        self.selected_debtor_name = None
        self.debtor_btn.text = ar("اختر المدين")
        self.debtor_btn._color.rgba = BTN_BROWN
        self.date.text = today_str()
        self.amount.text = ""
        self.description.text = ""
        self.update_txn_no()

    def update_txn_no(self):
        if self.current_txn_id is not None:
            return
        try:
            self.current_txn_no = db.get_next_debit_number()
            self.txn_no_label.text = ar(self.current_txn_no)
        except Exception as e:
            print("خطأ:", e)

    def open_debtor_selector(self, *a):
        if not self.debtors:
            show_popup("تنبيه", "لا يوجد مدينون. أضف مديناً أولاً.")
            return
        # نمرّر فقط (id, name)
        debtors_simple = [(d[0], d[1]) for d in self.debtors]
        selector = DebtorSelector(debtors_simple, self.on_debtor_selected)
        selector.open()

    def on_debtor_selected(self, did, name):
        self.selected_debtor_id = did
        self.selected_debtor_name = name
        self.debtor_btn.text = ar(name)
        self.debtor_btn._color.rgba = BTN_GREEN

    def save(self, *a):
        if not self.selected_debtor_id:
            show_popup("خطأ", "اختر المدين")
            return
        try:
            amount = float(self.amount.text.strip() or 0)
        except ValueError:
            show_popup("خطأ", "المبلغ غير صحيح")
            return
        if amount <= 0:
            show_popup("خطأ", "أدخل مبلغاً أكبر من صفر")
            return
        if not self.date.text.strip():
            show_popup("خطأ", "أدخل التاريخ")
            return

        txn_type = "debit"  # دائماً قرض

        try:
            if self.current_txn_id is not None:
                db.update_debtor_transaction(
                    self.current_txn_id,
                    self.selected_debtor_id,
                    self.date.text,
                    round(amount, 2),
                    txn_type,
                    self.description.text,
                    self.current_txn_no)
                show_popup("تم", "تم تحديث القرض: {}".format(
                    self.current_txn_no))
            else:
                db.add_debtor_transaction(
                    self.selected_debtor_id,
                    self.date.text,
                    round(amount, 2),
                    txn_type,
                    self.description.text,
                    self.current_txn_no)
                self.current_txn_id = None  # يبقى نموذج جديد
                show_popup("تم", "تم حفظ القرض: {}\nالمبلغ: {}".format(
                    self.current_txn_no, fmt_money(amount)))
                # بعد الحفظ، نبدأ قرضاً جديداً بنفس المدين
                self._reset_to_new()
                self.selected_debtor_id = None
                self.selected_debtor_name = None
        except Exception as e:
            show_popup("خطأ", str(e))
            import traceback
            traceback.print_exc()

    def back(self, *a):
        self.manager.current = 'debtors'


# ========================================================
#          نافذة اختيار المدين
# ========================================================
class DebtorSelector(Popup):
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
            btn = make_button(dname, BTN_BLUE, size=FONT_INPUT,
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