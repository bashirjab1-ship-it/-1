# -*- coding: utf-8 -*-
"""
وحدة سندات الدفع للموردين
============================
- SupplierPaymentScreen: تسجيل سداد لمورد (أنت مدين له)
- SupplierPaymentSelector: نافذة اختيار المورد
"""

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.popup import Popup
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
    show_popup,
)


# ========================================================
#          شاشة سند الدفع للمورد
# ========================================================
class SupplierPaymentScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.suppliers = []
        self.selected_supplier_id = None
        self.selected_supplier_name = None
        self.current_payment_id = None
        self.current_payment_no = ""
        self.last_saved_payment = None

        with self.canvas.before:
            Color(*BG_COLOR)
            self.bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        root = BoxLayout(orientation='vertical')
        self.scroll = ScrollView(size_hint=(1, 1))
        main = BoxLayout(orientation='vertical', padding=10, spacing=10,
                         size_hint_y=None)
        main.bind(minimum_height=main.setter('height'))

        # ===== العنوان + PDF =====
        header = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=95, spacing=10)
        title_card = make_title_card("سند دفع لمورد", height=95)
        title_card.size_hint_x = 0.65
        header.add_widget(title_card)
        print_btn = make_button("PDF", BTN_BLUE, size=40, height=None)
        print_btn.size_hint_y = None
        print_btn.height = 95
        print_btn.size_hint_x = 0.35
        print_btn.bind(on_release=self.print_pdf)
        header.add_widget(print_btn)
        main.add_widget(header)

        # ===== أزرار التنقل =====
        nav_bar = BoxLayout(orientation='horizontal',
                            size_hint_y=None, height=90, spacing=8)
        new_btn = make_button("+ جديد", BTN_GREEN, size=38, height=None)
        new_btn.size_hint_y = None
        new_btn.height = 90
        new_btn.bind(on_release=self.new_payment)
        nav_bar.add_widget(new_btn)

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

        # ===== رقم السند =====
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

        no_bar.add_widget(make_label("رقم السند:", size=36,
                                     color=TEXT_LIGHT, bold=True))
        self.payment_no_label = make_label("—", size=36,
                                            color=TEXT_LIGHT, bold=True)
        no_bar.add_widget(self.payment_no_label)
        main.add_widget(no_bar)

        # ===== كارت النموذج =====
        card = make_card(padding=[15, 12], spacing=10)
        card.size_hint_y = None
        card.height = 440

        FIELD_H = 90

        # المورد
        row = BoxLayout(orientation='horizontal',
                        size_hint_y=None, height=FIELD_H, spacing=8)
        lbl = make_label("المورد:", size=36, color=TITLE_DARK, height=FIELD_H)
        lbl.size_hint_x = None
        lbl.width = 160
        lbl.halign = 'right'
        lbl.valign = 'middle'
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        row.add_widget(lbl)

        self.supplier_btn = make_button("اختر المورد", BTN_BROWN,
                                         size=38, height=None)
        self.supplier_btn.size_hint_y = None
        self.supplier_btn.height = FIELD_H
        self.supplier_btn.bind(on_release=self.open_supplier_selector)
        row.add_widget(self.supplier_btn)
        card.add_widget(row)

        # التاريخ
        row = BoxLayout(orientation='horizontal',
                        size_hint_y=None, height=FIELD_H, spacing=8)
        lbl = make_label("التاريخ:", size=36, color=TITLE_DARK,
                         height=FIELD_H)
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
        self.amount.bind(text=self._on_amount_changed)
        row.add_widget(self.amount)
        card.add_widget(row)

        # الملاحظات
        row = BoxLayout(orientation='horizontal',
                        size_hint_y=None, height=FIELD_H, spacing=8)
        lbl = make_label("ملاحظات:", size=36, color=TITLE_DARK,
                         height=FIELD_H)
        lbl.size_hint_x = None
        lbl.width = 160
        lbl.halign = 'right'
        lbl.valign = 'middle'
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        row.add_widget(lbl)
        self.notes = make_input("ملاحظات (اختياري)", height=None)
        self.notes.size_hint_y = None
        self.notes.height = FIELD_H
        self.notes.font_size = 36
        row.add_widget(self.notes)
        card.add_widget(row)

        main.add_widget(card)

        # ===== صندوق الرصيد =====
        main.add_widget(make_section_header("الرصيد", height=45))

        balance_box = make_card(padding=[20, 15], spacing=10)
        balance_box.size_hint_y = None
        balance_box.height = 220

        self.lbl_balance_before = make_label(
            "رصيد المورد: —", size=38, color=TITLE_DARK,
            bold=True, height=65)
        balance_box.add_widget(self.lbl_balance_before)

        self.lbl_after_payment = make_label(
            "بعد السداد: —", size=38, color=BTN_GREEN,
            bold=True, height=65)
        balance_box.add_widget(self.lbl_after_payment)

        main.add_widget(balance_box)

        # ===== أزرار الحفظ والرجوع =====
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

    # ════════════════════════════════════════════════════════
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
        self.current_payment_id = None
        self.selected_supplier_id = None
        self.selected_supplier_name = None
        self.supplier_btn.text = ar("اختر المورد")
        self.supplier_btn._color.rgba = BTN_BROWN
        self.date.text = today_str()
        self.amount.text = ""
        self.notes.text = ""
        self.last_saved_payment = None
        self.lbl_balance_before.text = ar("رصيد المورد: —")
        self.lbl_after_payment.text = ar("بعد السداد: —")
        self.update_payment_no()

    def update_payment_no(self):
        if self.current_payment_id is not None:
            return
        try:
            next_no = db.get_next_supplier_payment_number()
            self.current_payment_no = next_no
            self.payment_no_label.text = ar(next_no)
        except Exception as e:
            print("خطأ:", e)

    # ════════════════════════════════════════════════════════
    def open_supplier_selector(self, *a):
        if not self.suppliers:
            show_popup("تنبيه", "لا يوجد موردون. أضف مورداً أولاً.")
            return
        selector = SupplierPaymentSelector(
            self.suppliers, self.on_supplier_selected)
        selector.open()

    def on_supplier_selected(self, sid, name):
        self.selected_supplier_id = sid
        self.selected_supplier_name = name
        self.supplier_btn.text = ar(name)
        self.supplier_btn._color.rgba = BTN_GREEN
        self._refresh_balance()

    def _refresh_balance(self):
        if not self.selected_supplier_id:
            self.lbl_balance_before.text = ar("رصيد المورد: —")
            self.lbl_after_payment.text = ar("بعد السداد: —")
            return
        try:
            bal = db.get_supplier_balance(self.selected_supplier_id)
            current_balance = bal['balance']
            self.lbl_balance_before.text = ar(
                "رصيد المورد: {}".format(fmt_money(current_balance)))
            
            try:
                paid = float(self.amount.text.strip() or 0)
            except ValueError:
                paid = 0.0
            
            new_balance = current_balance - paid
            self.lbl_after_payment.text = ar(
                "بعد السداد: {}".format(fmt_money(new_balance)))
            
            if new_balance < 0:
                self.lbl_after_payment.color = (0.65, 0.28, 0.22, 1)
            else:
                self.lbl_after_payment.color = BTN_GREEN
        except Exception as e:
            print("خطأ:", e)

    def _on_amount_changed(self, instance, text):
        self._refresh_balance()

    # ════════════════════════════════════════════════════════
    def save(self, *a):
        if not self.selected_supplier_id:
            show_popup("خطأ", "اختر المورد")
            return
    
        safe_date = normalize_date(self.date.text)
    
        # ✅ حماية: منع الحفظ في سنة مغلقة
        if db.is_year_closed(safe_date):
            show_popup(
                "سنة مغلقة",
                "السنة {} مغلقة مالياً.\n"
                "لا يمكن حفظ سندات دفع فيها.\n\n"
                "الحل: استخدم تاريخاً من السنة الحالية.".format(
                    safe_date[:4]))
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
    
        try:
            if self.current_payment_id is not None:
                db.update_supplier_payment(
                    self.current_payment_id,
                    self.selected_supplier_id,
                    safe_date,
                    round(amount, 2),
                    self.current_payment_no,
                    self.notes.text)
                show_popup("تم", "تم تحديث السند: {}".format(
                    self.current_payment_no))
            else:
                payment_no = db.get_next_supplier_payment_number()
                self.current_payment_no = payment_no
    
                payment_id = db.add_supplier_payment(
                    self.selected_supplier_id,
                    safe_date,
                    round(amount, 2),
                    payment_no,
                    self.notes.text)
                self.current_payment_id = payment_id
                self.payment_no_label.text = ar(payment_no)
    
                show_popup("تم", "تم حفظ السند: {}\nالمبلغ: {}".format(
                    payment_no, fmt_money(amount)))
    
            self.last_saved_payment = {
                'date': safe_date,
                'amount': round(amount, 2),
                'payment_no': self.current_payment_no,
                'notes': self.notes.text,
                'supplier_name': self.selected_supplier_name or "",
            }
            self._refresh_balance()
        except Exception as e:
            show_popup("خطأ", str(e))
            import traceback
            traceback.print_exc()

    # ════════════════════════════════════════════════════════
    def new_payment(self, *a):
        self._reset_to_new()
        show_popup("جديد", "جاهز لإدخال سند دفع جديد")

    def load_payment(self, payment_id):
        try:
            row = db.get_supplier_payment_by_id(payment_id)
            if not row:
                show_popup("خطأ", "لم يتم العثور على السند")
                return
            (pid, supplier_id, date, amount, payment_no, notes) = row
            self.current_payment_id = pid
            self.current_payment_no = payment_no or ""
            self.payment_no_label.text = ar(payment_no or "—")

            if supplier_id:
                sup = db.get_supplier_by_id(supplier_id)
                if sup:
                    self.selected_supplier_id = sup[0]
                    self.selected_supplier_name = sup[1]
                    self.supplier_btn.text = ar(sup[1])
                    self.supplier_btn._color.rgba = BTN_GREEN
            self.date.text = date or ""
            self.amount.text = fmt_money(amount or 0)
            self.notes.text = notes or ""
            self._refresh_balance()
            self.last_saved_payment = {
                'date': date or "",
                'amount': amount or 0,
                'payment_no': payment_no or "",
                'notes': notes or "",
                'supplier_name': self.selected_supplier_name or "",
            }
        except Exception as e:
            show_popup("خطأ", str(e))
            import traceback
            traceback.print_exc()

    def go_previous(self, *a):
        if self.current_payment_id is not None:
            prev_id, prev_no = db.get_previous_supplier_payment(
                self.current_payment_id)
            if prev_id is None:
                show_popup("تنبيه", "لا يوجد سند سابق")
                return
            self.load_payment(prev_id)
        else:
            last = db.get_last_supplier_payment()
            if last and last[0]:
                self.load_payment(last[0])
            else:
                show_popup("تنبيه", "لا توجد سندات محفوظة بعد")

    def go_next(self, *a):
        if self.current_payment_id is not None:
            next_id, next_no = db.get_next_supplier_payment(
                self.current_payment_id)
            if next_id is None:
                show_popup("تنبيه", "هذا آخر سند")
                return
            self.load_payment(next_id)
        else:
            show_popup("تنبيه", "أنت في سند جديد. احفظه أولاً.")

    def print_pdf(self, *a):
        if self.last_saved_payment is None:
            show_popup("تنبيه", "احفظ السند أولاً")
            return
        show_popup("قريباً", "سيتم إضافة توليد PDF لاحقاً")

    def back(self, *a):
        self.manager.current = 'main'


# ========================================================
#          نافذة اختيار المورد
# ========================================================
class SupplierPaymentSelector(Popup):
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
            sid, sname = s[0], s[1]
            # عرض رصيد المورد أيضاً
            try:
                bal = db.get_supplier_balance(sid)
                display = "{}  |  الرصيد: {}".format(
                    sname, fmt_money(bal['balance']))
            except Exception:
                display = sname

            btn = make_button(display, BTN_BLUE, size=FONT_INPUT,
                              height=None)
            btn.height = 80
            btn.size_hint_y = None
            btn.bind(on_release=lambda x, i=sid, n=sname:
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

    def select(self, sid, sname, callback):
        self.dismiss()
        callback(sid, sname)