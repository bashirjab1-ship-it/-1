# -*- coding: utf-8 -*-
"""
وحدة إدارة السنوات المالية
============================
تحتوي على:
- FiscalYearScreen: شاشة إدارة السنوات (فتح سنة، عرض أرشيف، الأرصدة)

تعتمد على:
- database.py: دوال السنوات (init_year_management, start_new_year, ...)
- screens.py: الدوال المساعدة (make_label, make_button, ...)
"""

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.popup import Popup
from kivy.uix.spinner import Spinner
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.graphics import Color, Rectangle, Line, RoundedRectangle
from kivy.clock import Clock
from datetime import datetime

import database as db

from screens import (
    ar, fmt_money, today_str,
    FONT_PATH,
    BG_COLOR, CARD_BG, CARD_BORDER, TABLE_HEADER_BG,
    BTN_GOLD, BTN_GREEN, BTN_BLUE, BTN_SECONDARY, BTN_RED, BTN_BROWN,
    TEXT_DARK, TEXT_LIGHT, TITLE_DARK, GOLD_TEXT, HINT_COLOR,
    FONT_BUTTON, FONT_INPUT, FONT_LABEL, FONT_TEXT, FONT_TITLE_MAIN,
    make_label, make_button, make_input, make_card,
    make_title_card, make_section_header,
    show_popup, ArabicSpinnerOption,
)


# ========================================================
#          شاشة إدارة السنوات المالية
# ========================================================
class FiscalYearScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # تهيئة الجداول عند أول فتح
        try:
            db.init_year_management()
        except Exception as e:
            print("خطأ في تهيئة السنوات:", e)

        # ─── الخلفية ───
        with self.canvas.before:
            Color(*BG_COLOR)
            self.bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        # ─── التخطيط الأساسي ───
        root = BoxLayout(orientation='vertical')
        self.scroll = ScrollView(size_hint=(1, 1))
        main = BoxLayout(orientation='vertical', padding=10, spacing=10,
                         size_hint_y=None)
        main.bind(minimum_height=main.setter('height'))

        # ══════════════════════════════════════════════
        #   الهيدر: العنوان + زر الرجوع
        # ══════════════════════════════════════════════
        header = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=95, spacing=10)

        back_top = make_button("↩", BTN_BROWN, size=36, height=None)
        back_top.size_hint_y = None
        back_top.height = 95
        back_top.size_hint_x = 0.15
        back_top.bind(on_release=self.back)
        header.add_widget(back_top)

        title_card = make_title_card("إدارة السنوات المالية", height=95)
        title_card.size_hint_x = 0.85
        header.add_widget(title_card)

        main.add_widget(header)

        # ══════════════════════════════════════════════
        #   بطاقة السنة الحالية
        # ══════════════════════════════════════════════
        main.add_widget(make_section_header("السنة الحالية", height=45))

        current_card = make_card(padding=[20, 15], spacing=8)
        current_card.size_hint_y = None
        current_card.height = 200

        self.lbl_current_year = make_label(
            "—", size=42, color=BTN_GREEN, bold=True, height=70)
        current_card.add_widget(self.lbl_current_year)

        self.lbl_current_dates = make_label(
            "—", size=32, color=TEXT_DARK, height=50)
        current_card.add_widget(self.lbl_current_dates)

        self.lbl_current_status = make_label(
            "—", size=32, color=TEXT_DARK, height=50)
        current_card.add_widget(self.lbl_current_status)

        main.add_widget(current_card)

        # ══════════════════════════════════════════════
        #   أزرار الإجراءات
        # ══════════════════════════════════════════════
        main.add_widget(make_section_header("الإجراءات", height=45))

        actions_card = make_card(padding=[15, 15], spacing=10)
        actions_card.size_hint_y = None
        actions_card.height = 480

        # الصف 1: فتح سنة جديدة + عرض الأرصدة
        row_1 = BoxLayout(orientation='horizontal',
                          size_hint_y=None, height=100, spacing=10)

        b_new_year = make_button("📅 فتح سنة جديدة", BTN_GREEN,
                                  size=36, height=None)
        b_new_year.size_hint_y = None
        b_new_year.height = 100
        b_new_year.bind(on_release=self.open_new_year_popup)
        row_1.add_widget(b_new_year)

        b_openings = make_button("💰 الأرصدة الافتتاحية", BTN_GOLD,
                                  size=32, height=None)
        b_openings.size_hint_y = None
        b_openings.height = 100
        b_openings.bind(on_release=self.show_opening_balances)
        row_1.add_widget(b_openings)

        actions_card.add_widget(row_1)

        # الصف 2: أرشيف سنة
        row_2 = BoxLayout(orientation='horizontal',
                          size_hint_y=None, height=100, spacing=10)

        b_archive = make_button("🗂️ عرض أرشيف سنة", BTN_BLUE,
                                 size=36, height=None)
        b_archive.size_hint_y = None
        b_archive.height = 100
        b_archive.bind(on_release=self.show_archive_popup)
        row_2.add_widget(b_archive)

        actions_card.add_widget(row_2)

        # الصف 3: تحديث
        row_3 = BoxLayout(orientation='horizontal',
                          size_hint_y=None, height=100, spacing=10)

        b_refresh = make_button("🔄 تحديث البيانات", BTN_BROWN,
                                 size=36, height=None)
        b_refresh.size_hint_y = None
        b_refresh.height = 100
        b_refresh.bind(on_release=lambda *a: self.refresh())
        row_3.add_widget(b_refresh)

        actions_card.add_widget(row_3)

        main.add_widget(actions_card)

        # ══════════════════════════════════════════════
        #   جدول السنوات المسجلة
        # ══════════════════════════════════════════════
        main.add_widget(make_section_header("السنوات المسجلة", height=45))

        self.years_container = BoxLayout(orientation='vertical',
                                          size_hint_y=None, spacing=6)
        self.years_container.bind(
            minimum_height=self.years_container.setter('height'))
        main.add_widget(self.years_container)

        main.add_widget(BoxLayout(size_hint_y=None, height=20))

        # ══════════════════════════════════════════════
        #   زر الرجوع السفلي
        # ══════════════════════════════════════════════
        back = make_button("↩ رجوع", BTN_BROWN, size=40, height=None)
        back.size_hint_y = None
        back.height = 90
        back.bind(on_release=self.back)
        main.add_widget(back)

        main.add_widget(BoxLayout(size_hint_y=None, height=20))

        self.scroll.add_widget(main)
        root.add_widget(self.scroll)
        self.add_widget(root)

    # ════════════════════════════════════════════════════════
    def _update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

    # ════════════════════════════════════════════════════════
    def on_enter(self):
        self.refresh()

    # ════════════════════════════════════════════════════════
    def refresh(self):
        """تحديث كل البيانات في الشاشة"""
        try:
            self._refresh_current_card()
            self._refresh_years_list()
        except Exception as e:
            print("خطأ في التحديث:", e)
            import traceback
            traceback.print_exc()

    # ════════════════════════════════════════════════════════
    def _refresh_current_card(self):
        """تحديث بطاقة السنة الحالية"""
        try:
            fy = db.get_current_fiscal_year()
            if fy:
                year = fy[1]
                start = fy[2]
                end = fy[3]

                self.lbl_current_year.text = ar("سنة {}".format(year))
                self.lbl_current_year.color = BTN_GREEN
                self.lbl_current_dates.text = ar(
                    "من {}  إلى  {}".format(start, end))
                self.lbl_current_status.text = ar("✅ مفتوحة — العمل جارٍ")
                self.lbl_current_status.color = BTN_GREEN
            else:
                self.lbl_current_year.text = ar("لا توجد سنة مفتوحة")
                self.lbl_current_year.color = BTN_RED
                self.lbl_current_dates.text = ar("—")
                self.lbl_current_status.text = ar(
                    "⚠️ يجب فتح سنة جديدة للبدء")
                self.lbl_current_status.color = BTN_RED
        except Exception as e:
            print("خطأ:", e)

    # ════════════════════════════════════════════════════════
    def _refresh_years_list(self):
        """تحديث قائمة السنوات"""
        self.years_container.clear_widgets()

        try:
            years = db.get_year_list()
        except Exception as e:
            print("خطأ:", e)
            years = []

        if not years:
            self.years_container.add_widget(make_label(
                "لا توجد سنوات مسجلة",
                size=FONT_TEXT, color=HINT_COLOR, height=80))
            return

        for row in years:
            _id, year, start, end, is_closed, closed_at = row

            # صف السنة
            year_row = BoxLayout(orientation='horizontal',
                                  size_hint_y=None, height=100, spacing=8)

            # حالة السنة
            if is_closed:
                status_text = "🔒 مغلقة"
                status_color = BTN_RED
            else:
                status_text = "🟢 مفتوحة"
                status_color = BTN_GREEN

            # زر السنة (يعرض اسم السنة + الحالة)
            info_text = "سنة {}   |   {}   |   {} → {}".format(
                year, status_text, start, end)

            info_lbl = make_label(
                info_text, size=30, color=TEXT_DARK, height=100)
            info_lbl.size_hint_x = 0.75
            info_lbl.halign = 'right'
            info_lbl.valign = 'middle'
            info_lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
            year_row.add_widget(info_lbl)

            # زر عرض الأرشيف
            archive_btn = make_button("عرض", BTN_BLUE, size=32, height=None)
            archive_btn.size_hint_y = None
            archive_btn.height = 90
            archive_btn.size_hint_x = 0.25
            archive_btn.bind(
                on_release=lambda x, y=year: self.show_year_archive(y))
            year_row.add_widget(archive_btn)

            self.years_container.add_widget(year_row)

    # ════════════════════════════════════════════════════════
    #   فتح سنة جديدة — مع تحذير قوي وتأكيد نهائي
    # ════════════════════════════════════════════════════════
    def open_new_year_popup(self, *a):
        """نافذة فتح سنة جديدة — تحذير قوي"""
        try:
            fy = db.get_current_fiscal_year()
            suggested = (fy[1] + 1) if fy else datetime.now().year + 1
            current_year = fy[1] if fy else None
        except Exception:
            suggested = datetime.now().year + 1
            current_year = None

        content = BoxLayout(orientation='vertical', padding=12, spacing=8)

        # ══════════════════════════════════════════════
        #   ⚠️ التحذير القوي (خلفية حمراء فاتحة)
        # ══════════════════════════════════════════════
        warn_card = make_card(padding=[15, 12], spacing=6,
                               bg_color=(0.97, 0.88, 0.88, 1))
        warn_card.size_hint_y = None
        warn_card.height = 400

        warn_card.add_widget(make_label(
            "⚠️ تحذير مهم جداً",
            size=34, color=(0.75, 0.15, 0.15, 1),
            bold=True, height=55))

        warn_card.add_widget(make_label(
            "سيتم تنفيذ العمليات التالية نهائياً:",
            size=24, color=(0.55, 0.10, 0.10, 1),
            bold=True, height=45))

        warn_card.add_widget(make_label(
            "• ترحيل جميع الأرصدة إلى السنة الجديدة",
            size=22, color=TEXT_DARK, height=38))

        warn_card.add_widget(make_label(
            "• إغلاق سنة {} نهائياً".format(current_year or ""),
            size=22, color=TEXT_DARK, height=38))

        warn_card.add_widget(make_label(
            "• فتح السنة الجديدة",
            size=22, color=TEXT_DARK, height=38))

        warn_card.add_widget(make_label(
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
            size=18, color=(0.75, 0.15, 0.15, 1),
            height=25))

        warn_card.add_widget(make_label(
            "🚫 لا يمكن التراجع بعد التأكيد!",
            size=26, color=(0.75, 0.15, 0.15, 1),
            bold=True, height=50))

        warn_card.add_widget(make_label(
            "🚫 لن تتمكن من التعديل على سنة {}".format(current_year or ""),
            size=20, color=(0.65, 0.10, 0.10, 1),
            bold=True, height=42))

        warn_card.add_widget(make_label(
            "🚫 لن تتمكن من الحذف أو التراجع",
            size=20, color=(0.65, 0.10, 0.10, 1),
            bold=True, height=42))

        content.add_widget(warn_card)

        # ══════════════════════════════════════════════
        #   حقول الإدخال
        # ══════════════════════════════════════════════
        content.add_widget(make_label(
            "السنة الجديدة:", size=30, color=TITLE_DARK,
            bold=True, height=50))

        year_input = make_input("مثال: 2028", height=None)
        year_input.size_hint_y = None
        year_input.height = 80
        year_input.font_size = 36
        year_input.text = str(suggested)
        year_input.input_filter = 'int'
        content.add_widget(year_input)

        content.add_widget(make_label(
            "تاريخ البداية (YYYY-MM-DD):", size=28, color=TITLE_DARK,
            bold=True, height=45))

        start_input = make_input("YYYY-MM-DD", height=None)
        start_input.size_hint_y = None
        start_input.height = 80
        start_input.font_size = 34
        start_input.text = "{}-01-01".format(suggested)
        content.add_widget(start_input)

        # ══════════════════════════════════════════════
        #   الأزرار
        # ══════════════════════════════════════════════
        btns = BoxLayout(size_hint_y=None, height=95, spacing=10)

        popup = Popup(
            title=ar("⚠️ فتح سنة جديدة"),
            title_font=FONT_PATH,
            title_size=FONT_BUTTON,
            title_color=TEXT_LIGHT,
            content=content,
            size_hint=(0.95, 0.92),
            background_color=CARD_BG,
            background='',
            separator_color=(0.75, 0.15, 0.15, 1),  # خط فاصل أحمر
        )

        def do_open(*args):
            """بعد الضغط على 'متابعة' — نطلب تأكيداً نهائياً"""
            try:
                new_year = int(year_input.text.strip())
                start_date = start_input.text.strip()

                # تحقق من صيغة التاريخ
                datetime.strptime(start_date, "%Y-%m-%d")

                # تحقق: السنة الجديدة أكبر
                if current_year and new_year <= current_year:
                    show_popup(
                        "خطأ",
                        "السنة الجديدة يجب أن تكون أكبر من {}".format(
                            current_year))
                    return

            except ValueError as e:
                show_popup("خطأ", "قيمة غير صحيحة: {}".format(e))
                return
            except Exception as e:
                show_popup("خطأ", str(e))
                return

            # ✅ طلب تأكيد نهائي
            popup.dismiss()
            self._final_confirm(
                new_year, start_date, current_year=current_year)

        cancel_btn = make_button("× إلغاء", BTN_RED, size=36, height=None)
        cancel_btn.size_hint_y = None
        cancel_btn.height = 95
        cancel_btn.bind(on_release=lambda x: popup.dismiss())
        btns.add_widget(cancel_btn)

        confirm_btn = make_button("⚠️ متابعة للترحيل",
                                    (0.75, 0.15, 0.15, 1),
                                    size=32, height=None)
        confirm_btn.size_hint_y = None
        confirm_btn.height = 95
        confirm_btn.bind(on_release=do_open)
        btns.add_widget(confirm_btn)

        content.add_widget(btns)
        popup.open()

    # ════════════════════════════════════════════════════════
    #   تأكيد نهائي قبل الترحيل
    # ════════════════════════════════════════════════════════
    def _final_confirm(self, new_year, start_date, current_year=None):
        """نافذة تأكيد نهائية — لا يمكن التراجع"""
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)

        # تحذير نهائي
        final_warn = make_card(padding=[15, 12], spacing=8,
                                bg_color=(0.97, 0.88, 0.88, 1))
        final_warn.size_hint_y = None
        final_warn.height = 380

        final_warn.add_widget(make_label(
            "🚫 تأكيد نهائي",
            size=38, color=(0.75, 0.15, 0.15, 1),
            bold=True, height=65))

        final_warn.add_widget(make_label(
            "أنت على وشك:",
            size=26, color=TEXT_DARK, bold=True, height=45))

        final_warn.add_widget(make_label(
            "🔴 إغلاق سنة {} نهائياً".format(current_year or ""),
            size=24, color=(0.75, 0.15, 0.15, 1), height=45))

        final_warn.add_widget(make_label(
            "🔴 ترحيل أرصدة إلى سنة {}".format(new_year),
            size=24, color=(0.75, 0.15, 0.15, 1), height=45))

        final_warn.add_widget(make_label(
            "🔴 فتح سنة {}".format(new_year),
            size=24, color=(0.75, 0.15, 0.15, 1), height=45))

        final_warn.add_widget(make_label(
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
            size=18, color=(0.75, 0.15, 0.15, 1), height=25))

        final_warn.add_widget(make_label(
            "🚫 لن يمكنك التراجع!",
            size=26, color=(0.75, 0.15, 0.15, 1),
            bold=True, height=45))

        final_warn.add_widget(make_label(
            "🚫 لن يمكنك التعديل!",
            size=26, color=(0.75, 0.15, 0.15, 1),
            bold=True, height=45))

        final_warn.add_widget(make_label(
            "🚫 لن يمكنك الحذف!",
            size=26, color=(0.75, 0.15, 0.15, 1),
            bold=True, height=45))

        content.add_widget(final_warn)

        # الأزرار
        btns = BoxLayout(size_hint_y=None, height=110, spacing=10)

        popup = Popup(
            title=ar("🚫 تأكيد نهائي"),
            title_font=FONT_PATH,
            title_size=FONT_BUTTON,
            title_color=TEXT_LIGHT,
            content=content,
            size_hint=(0.95, 0.85),
            background_color=CARD_BG,
            background='',
            separator_color=(0.75, 0.15, 0.15, 1),
        )

        def execute():
            """التنفيذ الفعلي"""
            try:
                popup.dismiss()

                # تنفيذ الترحيل
                db.start_new_year(new_year, start_date)

                # تحديث الشاشة
                self.refresh()

                # رسالة نجاح
                show_popup(
                    "✅ نجاح",
                    "تم فتح السنة {} بنجاح\n\n"
                    "• ترحيل الأرصدة ✅\n"
                    "• إغلاق سنة {} ✅\n"
                    "• فتح سنة {} ✅\n\n"
                    "يمكنك الآن العمل على سنة {}".format(
                        new_year, current_year or "", new_year, new_year))

            except Exception as e:
                show_popup("خطأ", str(e))
                import traceback
                traceback.print_exc()

        # زر إلغاء
        cancel_btn = make_button("❌ إلغاء", BTN_BROWN,
                                   size=36, height=None)
        cancel_btn.size_hint_y = None
        cancel_btn.height = 110
        cancel_btn.bind(on_release=lambda x: popup.dismiss())
        btns.add_widget(cancel_btn)

        # زر تنفيذ (أحمر)
        execute_btn = make_button("✓ نعم، ترحيل نهائي",
                                    (0.75, 0.15, 0.15, 1),
                                    size=30, height=None)
        execute_btn.size_hint_y = None
        execute_btn.height = 110
        execute_btn.bind(on_release=lambda x: execute())
        btns.add_widget(execute_btn)

        content.add_widget(btns)
        popup.open()

    # ════════════════════════════════════════════════════════
    #   عرض الأرصدة الافتتاحية
    # ════════════════════════════════════════════════════════
    def show_opening_balances(self, *a):
        """عرض أرصدة السنة الحالية المرحّلة"""
        try:
            fy = db.get_current_fiscal_year()
            if not fy:
                show_popup("تنبيه", "لا توجد سنة مفتوحة")
                return

            year = fy[1]
            balances = db.get_opening_balances(year)

            if not balances:
                show_popup(
                    "لا توجد أرصدة افتتاحية",
                    "السنة {} بدأت من الصفر\n"
                    "(هذه أول سنة، أو لم يتم الترحيل بعد)".format(year))
                return

            # نافذة عرض
            content = BoxLayout(orientation='vertical',
                                 padding=15, spacing=8)

            content.add_widget(make_label(
                "الأرصدة الافتتاحية لسنة {}".format(year),
                size=30, color=TITLE_DARK, bold=True, height=60))

            # ScrollView
            scroll = ScrollView()

            list_box = GridLayout(cols=3, size_hint_y=None,
                                   spacing=6, padding=[5, 5])
            list_box.bind(minimum_height=list_box.setter('height'))

            # رأس الجدول
            list_box.add_widget(make_label(
                "النوع", size=28, color=TEXT_LIGHT,
                bold=True, height=50))
            list_box.add_widget(make_label(
                "الاسم", size=28, color=TEXT_LIGHT,
                bold=True, height=50))
            list_box.add_widget(make_label(
                "الرصيد", size=28, color=TEXT_LIGHT,
                bold=True, height=50))

            type_ar = {
                'client': 'عميل',
                'debtor': 'مدين',
                'supplier': 'مورد',
            }

            for ptype, pid, pname, bal, notes in balances:
                label_type = type_ar.get(ptype, ptype)
                list_box.add_widget(make_label(
                    label_type, size=26, color=TEXT_DARK, height=55))
                list_box.add_widget(make_label(
                    pname or "—", size=26, color=TEXT_DARK, height=55))

                # لون حسب الإشارة
                color = BTN_GREEN if bal >= 0 else BTN_RED
                list_box.add_widget(make_label(
                    fmt_money(bal), size=26, color=color,
                    bold=True, height=55))

            scroll.add_widget(list_box)
            content.add_widget(scroll)

            # زر إغلاق
            close_btn = make_button("إغلاق", BTN_BROWN,
                                     size=36, height=None)
            close_btn.size_hint_y = None
            close_btn.height = 80

            popup = Popup(
                title=ar("الأرصدة الافتتاحية"),
                title_font=FONT_PATH,
                title_size=FONT_BUTTON,
                title_color=TEXT_LIGHT,
                content=content,
                size_hint=(0.95, 0.85),
                background_color=CARD_BG,
                background='',
                separator_color=BTN_GOLD,
            )

            close_btn.bind(on_release=lambda x: popup.dismiss())
            content.add_widget(close_btn)

            popup.open()

        except Exception as e:
            show_popup("خطأ", str(e))
            import traceback
            traceback.print_exc()

    # ════════════════════════════════════════════════════════
    #   عرض أرشيف سنة (اختيار)
    # ════════════════════════════════════════════════════════
    def show_archive_popup(self, *a):
        """نافذة اختيار سنة لعرض أرشيفها"""
        try:
            years = db.get_available_years()
        except Exception:
            years = []

        if not years:
            show_popup("تنبيه", "لا توجد سنوات مسجلة")
            return

        content = BoxLayout(orientation='vertical', padding=15, spacing=10)

        content.add_widget(make_label(
            "اختر السنة:", size=30, color=TITLE_DARK,
            bold=True, height=55))

        # Spinner
        year_spinner = Spinner(
            text=str(years[0]),
            values=[str(y) for y in years],
            font_name=FONT_PATH,
            font_size=36,
            background_color=BTN_BLUE,
            background_normal='',
            background_down='',
            color=TEXT_LIGHT,
            size_hint_y=None,
            height=90,
            option_cls=ArabicSpinnerOption,
        )
        content.add_widget(year_spinner)

        btns = BoxLayout(size_hint_y=None, height=90, spacing=10)

        popup = Popup(
            title=ar("عرض أرشيف"),
            title_font=FONT_PATH,
            title_size=FONT_BUTTON,
            title_color=TEXT_LIGHT,
            content=content,
            size_hint=(0.85, 0.5),
            background_color=CARD_BG,
            background='',
            separator_color=BTN_GOLD,
        )

        def do_open(*args):
            try:
                year = int(year_spinner.text)
                popup.dismiss()
                self.show_year_archive(year)
            except Exception as e:
                show_popup("خطأ", str(e))

        cancel = make_button("× إلغاء", BTN_RED, size=36, height=None)
        cancel.size_hint_y = None
        cancel.height = 90
        cancel.bind(on_release=lambda x: popup.dismiss())
        btns.add_widget(cancel)

        confirm = make_button("عرض", BTN_GREEN, size=36, height=None)
        confirm.size_hint_y = None
        confirm.height = 90
        confirm.bind(on_release=do_open)
        btns.add_widget(confirm)

        content.add_widget(btns)
        popup.open()

    # ════════════════════════════════════════════════════════
    #   عرض أرشيف سنة معينة
    # ════════════════════════════════════════════════════════
    def show_year_archive(self, year):
        """عرض ملخص سنة كامل"""
        try:
            summary = db.get_year_summary(year)
        except Exception as e:
            show_popup("خطأ", "فشل تحميل السنة: {}".format(e))
            return

        content = BoxLayout(orientation='vertical', padding=15, spacing=8)

        # العنوان
        content.add_widget(make_label(
            "أرشيف سنة {}".format(year),
            size=34, color=TITLE_DARK, bold=True, height=60))

        # تفاصيل العملاء
        content.add_widget(make_label(
            "— العملاء —", size=30, color=GOLD_TEXT, bold=True, height=50))
        content.add_widget(make_label(
            "الفواتير: {}".format(fmt_money(summary['invoices'])),
            size=28, color=TEXT_DARK, height=45))
        content.add_widget(make_label(
            "سندات القبض: {}".format(fmt_money(summary['receipts'])),
            size=28, color=TEXT_DARK, height=45))
        content.add_widget(make_label(
            "صافي العملاء: {}".format(fmt_money(summary['client_net'])),
            size=30, color=BTN_GREEN, bold=True, height=50))

        # تفاصيل الموردين
        content.add_widget(make_label(
            "— الموردون —", size=30, color=GOLD_TEXT, bold=True, height=50))
        content.add_widget(make_label(
            "المصاريف: {}".format(fmt_money(summary['expenses'])),
            size=28, color=TEXT_DARK, height=45))
        content.add_widget(make_label(
            "سندات الدفع: {}".format(fmt_money(summary['supplier_payments'])),
            size=28, color=TEXT_DARK, height=45))
        content.add_widget(make_label(
            "صافي الموردين: {}".format(fmt_money(summary['supplier_net'])),
            size=30, color=BTN_RED, bold=True, height=50))

        # الأزرار
        btns = BoxLayout(size_hint_y=None, height=90, spacing=10)

        popup = Popup(
            title=ar("أرشيف سنة {}".format(year)),
            title_font=FONT_PATH,
            title_size=FONT_BUTTON,
            title_color=TEXT_LIGHT,
            content=content,
            size_hint=(0.92, 0.85),
            background_color=CARD_BG,
            background='',
            separator_color=BTN_GOLD,
        )

        # زر عرض الفواتير
        def go_to_search(*args):
            popup.dismiss()
            # الانتقال لشاشة كشف الحساب
            try:
                search_screen = self.manager.get_screen('search')
                if search_screen:
                    # نضبط السنة في الشاشة
                    if hasattr(search_screen, 'date_from'):
                        search_screen.date_from.text = "{}-01-01".format(year)
                        search_screen.date_to.text = "{}-12-31".format(year)
                    self.manager.current = 'search'
            except Exception as e:
                print("خطأ:", e)

        view_btn = make_button("📋 كشوفات السنة", BTN_BLUE,
                                size=32, height=None)
        view_btn.size_hint_y = None
        view_btn.height = 90
        view_btn.bind(on_release=go_to_search)
        btns.add_widget(view_btn)

        close_btn = make_button("إغلاق", BTN_BROWN, size=34, height=None)
        close_btn.size_hint_y = None
        close_btn.height = 90
        close_btn.bind(on_release=lambda x: popup.dismiss())
        btns.add_widget(close_btn)

        content.add_widget(btns)
        popup.open()

    # ════════════════════════════════════════════════════════
    def back(self, *a):
        self.manager.current = 'main'