# -*- coding: utf-8 -*-
"""
تقرير الأرصدة — يجمع كل الأرصدة غير الصفرية
يدعم اختيار سنة معينة أو عرض كل الحركات.
"""

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.graphics import Color, Rectangle, Line, RoundedRectangle
from kivy.clock import Clock
import database as db
from datetime import datetime
from screens import (
    ar, fmt_money, today_str,
    FONT_PATH,
    BG_COLOR, CARD_BG, CARD_BORDER, TABLE_HEADER_BG,
    BTN_GOLD, BTN_GREEN, BTN_BLUE, BTN_SECONDARY, BTN_RED, BTN_BROWN,
    TEXT_DARK, TEXT_LIGHT, TITLE_DARK, GOLD_TEXT, HINT_COLOR,
    FONT_BUTTON, FONT_INPUT, FONT_LABEL, FONT_TEXT, FONT_TITLE_MAIN,
    make_label, make_button, make_card, make_title_card,
    make_section_header, show_popup,
    ArabicSpinnerOption,
)


class BalancesReportScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.report_data = None
        self.selected_year = None       # None = كل الحركات
        self.available_years = []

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
        title_card = make_title_card("تقرير الأرصدة", height=95)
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
        #   🆕 اختيار السنة
        # ══════════════════════════════════════════════
        year_card = make_card(padding=[15, 12], spacing=8)
        year_card.size_hint_y = None
        year_card.height = 145

        year_row = BoxLayout(orientation='horizontal',
                             size_hint_y=None, height=95, spacing=10)

        lbl_year = make_label("السنة:", size=34, color=TITLE_DARK,
                              height=95)
        lbl_year.size_hint_x = None
        lbl_year.width = 130
        lbl_year.halign = 'right'
        lbl_year.valign = 'middle'
        lbl_year.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        year_row.add_widget(lbl_year)

        self.year_spinner = Spinner(
            text=ar("كل الحركات"),
            values=[ar("كل الحركات")],
            font_name=FONT_PATH,
            font_size=34,
            background_color=BTN_BLUE,
            background_normal='',
            background_down='',
            color=TEXT_LIGHT,
            size_hint_y=None,
            height=95,
            option_cls=ArabicSpinnerOption,
        )
        self.year_spinner.bind(text=self.on_year_changed)
        year_row.add_widget(self.year_spinner)

        year_card.add_widget(year_row)
        main.add_widget(year_card)

        # ===== بطاقة الإجماليات =====
        main.add_widget(make_section_header("الإجماليات", height=45))

        totals_card = make_card(padding=[20, 15], spacing=8)
        totals_card.size_hint_y = None
        totals_card.height = 340

        self.lbl_total_clients = make_label(
            "من العملاء: 0", size=36, color=TEXT_DARK, height=55)
        totals_card.add_widget(self.lbl_total_clients)

        self.lbl_total_debtors = make_label(
            "من المدينين: 0", size=36, color=TEXT_DARK, height=55)
        totals_card.add_widget(self.lbl_total_debtors)

        self.lbl_total_li = make_label(
            "إجمالي لي: 0", size=38, color=BTN_GREEN,
            bold=True, height=60)
        totals_card.add_widget(self.lbl_total_li)

        self.lbl_total_suppliers = make_label(
            "للموردين: 0", size=36, color=TEXT_DARK, height=55)
        totals_card.add_widget(self.lbl_total_suppliers)

        self.lbl_total_ali = make_label(
            "إجمالي عليّ: 0", size=38, color=BTN_RED,
            bold=True, height=60)
        totals_card.add_widget(self.lbl_total_ali)

        self.lbl_net = make_label(
            "الصافي: 0", size=38, color=BTN_GOLD,
            bold=True, height=60)
        totals_card.add_widget(self.lbl_net)

        main.add_widget(totals_card)

        # ===== التفاصيل =====
        main.add_widget(make_section_header("التفاصيل", height=45))

        self.details_container = BoxLayout(orientation='vertical',
                                            size_hint_y=None, spacing=8)
        self.details_container.bind(
            minimum_height=self.details_container.setter('height'))
        main.add_widget(self.details_container)

        main.add_widget(BoxLayout(size_hint_y=None, height=20))

        # ===== زر الرجوع =====
        back = make_button("↩ رجوع", BTN_BROWN, size=40, height=None)
        back.size_hint_y = None
        back.height = 90
        back.bind(on_release=self.back)
        main.add_widget(back)
        main.add_widget(BoxLayout(size_hint_y=None, height=20))

        self.scroll.add_widget(main)
        root.add_widget(self.scroll)
        self.add_widget(root)

    def _update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

    # ════════════════════════════════════════════════════════
    #   عند الدخول
    # ════════════════════════════════════════════════════════
    def on_enter(self):
        try:
            # 1. تحديث قائمة السنوات في الـ spinner
            self._refresh_year_spinner()

            # 2. افتراضياً: كل الحركات
            self.selected_year = None
            self.year_spinner.text = ar("كل الحركات")

            # 3. تحميل البيانات
            self._reload()
        except Exception as e:
            print("خطأ:", e)
            import traceback
            traceback.print_exc()
            show_popup("خطأ", str(e))

    def _refresh_year_spinner(self):
        """تحديث قائمة السنوات في الـ spinner"""
        try:
            self.available_years = db.get_available_years() or []
        except Exception:
            self.available_years = []

        values = [ar("كل الحركات")]
        for y in self.available_years:
            # هل هذه السنة الحالية؟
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

    # ════════════════════════════════════════════════════════
    #   تغيير السنة
    # ════════════════════════════════════════════════════════
    def on_year_changed(self, spinner, text):
        if not text:
            return

        # هل اختار "كل الحركات"؟
        plain = ar("كل الحركات")
        if text == plain or text == "كل الحركات":
            self.selected_year = None
        else:
            # استخراج السنة من النص (مثل "2026" أو "2026 (الحالية)")
            try:
                digits = ''.join(ch for ch in text if ch.isdigit())
                if len(digits) >= 4:
                    self.selected_year = int(digits[:4])
                else:
                    self.selected_year = None
            except Exception:
                self.selected_year = None

        self._reload()

    # ════════════════════════════════════════════════════════
    #   تحميل البيانات
    # ════════════════════════════════════════════════════════
    def _reload(self):
        try:
            if self.selected_year is None:
                self.report_data = db.get_all_balances_summary()
            else:
                self.report_data = db.get_balances_summary_by_year(
                    self.selected_year)
            self.refresh_ui()
        except Exception as e:
            print("خطأ:", e)
            import traceback
            traceback.print_exc()
            show_popup("خطأ", str(e))

    # ════════════════════════════════════════════════════════
    #   تحديث الواجهة
    # ════════════════════════════════════════════════════════
    def refresh_ui(self):
        if not self.report_data:
            return
        r = self.report_data

        # الإجماليات
        self.lbl_total_clients.text = ar(
            "من العملاء: {}".format(fmt_money(r['total_clients'])))
        self.lbl_total_debtors.text = ar(
            "من المدينين: {}".format(fmt_money(r['total_debtors'])))
        self.lbl_total_li.text = ar(
            "إجمالي لي: {}".format(fmt_money(r['total_li'])))
        self.lbl_total_suppliers.text = ar(
            "للموردين: {}".format(fmt_money(r['total_suppliers'])))
        self.lbl_total_ali.text = ar(
            "إجمالي عليّ: {}".format(fmt_money(r['total_ali'])))

        net = r['net']
        if net > 0:
            self.lbl_net.text = ar(
                "الصافي (لك): {}".format(fmt_money(net)))
            self.lbl_net.color = BTN_GREEN
        elif net < 0:
            self.lbl_net.text = ar(
                "الصافي (عليك): {}".format(fmt_money(abs(net))))
            self.lbl_net.color = BTN_RED
        else:
            self.lbl_net.text = ar("الصافي: 0")
            self.lbl_net.color = BTN_GOLD

        # التفاصيل
        self.details_container.clear_widgets()

        # العملاء
        if r['clients_debit']:
            self.details_container.add_widget(self._make_section_label(
                "العملاء المدينون لي"))
            for name, bal in r['clients_debit']:
                self.details_container.add_widget(
                    self._make_row(name, bal, BTN_GREEN))

        # المدينون
        if r['debtors_debit']:
            self.details_container.add_widget(self._make_section_label(
                "المدينون لي"))
            for name, bal in r['debtors_debit']:
                self.details_container.add_widget(
                    self._make_row(name, bal, BTN_GREEN))

        # الموردون
        if r['suppliers_credit']:
            self.details_container.add_widget(self._make_section_label(
                "الموردون (عليّ لهم)"))
            for name, bal in r['suppliers_credit']:
                self.details_container.add_widget(
                    self._make_row(name, bal, BTN_RED))

        if (not r['clients_debit'] and not r['debtors_debit']
                and not r['suppliers_credit']):
            self.details_container.add_widget(make_label(
                "لا توجد أرصدة معلقة — كل الحسابات مسددة",
                size=FONT_TEXT, color=HINT_COLOR, height=100))

    def _make_section_label(self, text):
        return make_label(text, size=36, color=GOLD_TEXT,
                          bold=True, height=55)

    def _make_row(self, name, balance, color):
        row = BoxLayout(orientation='horizontal',
                        size_hint_y=None, height=65, spacing=8)
        lbl = make_label(name, size=34, color=TEXT_DARK, height=65)
        lbl.size_hint_x = 0.6
        lbl.halign = 'right'
        lbl.valign = 'middle'
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        row.add_widget(lbl)

        val = make_label(fmt_money(balance), size=34, color=color,
                         bold=True, height=65)
        val.size_hint_x = 0.4
        row.add_widget(val)
        return row

    # ════════════════════════════════════════════════════════
    #   PDF
    # ════════════════════════════════════════════════════════
    def print_pdf(self, *a):
        if not self.report_data:
            show_popup("تنبيه", "لا توجد بيانات")
            return

        try:
            from pdf_helper import PDFHelper
            from pdf_generator import generate_balances_pdf

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            if self.selected_year:
                fname = "تقرير_الأرصدة_{}_{}.pdf".format(
                    self.selected_year, timestamp)
            else:
                fname = "تقرير_الأرصدة_{}.pdf".format(timestamp)

            PDFHelper.generate_and_open(
                generate_func=generate_balances_pdf,
                filename=fname,
                ar_func=ar,
                font_path=FONT_PATH,
                make_button_func=make_button,
                show_popup_func=show_popup,
                report_data=self.report_data,
            )
        except Exception as e:
            show_popup("خطأ", str(e))
            import traceback
            traceback.print_exc()

    def back(self, *a):
        self.manager.current = 'main'