# -*- coding: utf-8 -*-
"""
شاشة إعدادات الشركة + إعدادات الدخول
- خلفية كحلية داكنة
- نصوص الحقول بيضاء (تظهر بوضوح على الخلفية الداكنة)
- حفظ في قاعدة البيانات مباشرة
"""
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle

import database as db
from screens import ar, FONT_PATH


class CompanySettingsScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.name = 'company_settings'

        # ═══════ الألوان ═══════
        BG_COLOR_DARK = (0.06, 0.17, 0.30, 1)      # كحلي داكن (الخلفية)
        LABEL_COLOR = (1, 1, 1, 1)                 # أبيض (نصوص الحقول)
        TITLE_COLOR = (0.79, 0.63, 0.15, 1)        # ذهبي (العنوان)
        SECTION_COLOR = (0.91, 0.85, 0.66, 1)      # ذهبي فاتح (الفواصل)
        INPUT_BG = (0.95, 0.95, 0.97, 1)           # خلفية الحقل (فاتحة)
        INPUT_FG = (0.06, 0.17, 0.30, 1)           # نص الحقل (كحلي داكن)
        SAVE_BTN_BG = (0.72, 0.55, 0.20, 1)        # ذهبي (زر الحفظ)
        SAVE_BTN_FG = (0.06, 0.17, 0.30, 1)        # نص كحلي على الذهبي

        # ═══════ الخلفية الكحلية الداكنة ═══════
        with self.canvas.before:
            Color(*BG_COLOR_DARK)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(
            pos=lambda *a: setattr(self._bg, 'pos', self.pos),
            size=lambda *a: setattr(self._bg, 'size', self.size),
        )

        # ═══════ التخطيط الجذري ═══════
        root = BoxLayout(orientation='vertical',
                         padding=dp(10), spacing=dp(8))

        # ─── الشريط العلوي: رجوع + عنوان ───
        top = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))

        back_btn = Button(
            text=ar("← رجوع"),
            font_name=FONT_PATH,
            font_size=dp(14),
            size_hint_x=None,
            width=dp(80),
            background_color=(0.4, 0.4, 0.4, 1),
            background_normal='',
            color=(1, 1, 1, 1),
        )
        back_btn.bind(on_release=lambda x: setattr(
            self.manager, 'current', 'main'))
        top.add_widget(back_btn)

        top.add_widget(Label(
            text=ar("إعدادات الشركة"),
            font_name=FONT_PATH,
            font_size=dp(18),
            bold=True,
            color=TITLE_COLOR,
        ))
        top.add_widget(Label(size_hint_x=None, width=dp(80)))
        root.add_widget(top)

        # ─── ScrollView للنموذج ───
        scroll = ScrollView()
        form = BoxLayout(orientation='vertical', padding=dp(10),
                         spacing=dp(8), size_hint_y=None)
        form.bind(minimum_height=form.setter('height'))

        # ─── قراءة الإعدادات الحالية ───
        try:
            current = db.get_all_settings()
        except Exception:
            current = {}

        # ═══════ حقول الشركة ═══════
        self.fields = {}
        labels_map = [
            ('company_name_ar', 'الاسم الكامل للشركة (عربي)'),
            ('company_name_ar_short', 'الاسم المختصر (عربي)'),
            ('company_name_ar_line1', 'السطر الأول (عربي) — يظهر يمين الترويسة'),
            ('company_name_ar_line2', 'السطر الثاني (عربي)'),
            ('company_name_en', 'الاسم (إنجليزي) — يظهر يسار الترويسة'),
            ('company_name_en_sub', 'السطر الثاني (إنجليزي)'),
            ('company_phone_1', 'رقم الهاتف الأول'),        # 🆕
            ('company_phone_2', 'رقم الهاتف الثاني'),       # 🆕
        ]

        for key, label in labels_map:
            form.add_widget(Label(
                text=ar(label),
                font_name=FONT_PATH,
                font_size=dp(13),
                color=LABEL_COLOR,          # ✅ أبيض
                size_hint_y=None,
                height=dp(22),
                halign='right',
                text_size=(dp(350), None),
            ))
            ti = TextInput(
                text=current.get(key, ''),
                font_name=FONT_PATH,
                font_size=dp(14),
                multiline=False,
                size_hint_y=None,
                height=dp(40),
                background_color=INPUT_BG,   # ✅ خلفية فاتحة
                foreground_color=INPUT_FG,   # ✅ نص كحلي داكن
            )
            form.add_widget(ti)
            self.fields[key] = ti

        # ═══════ فاصل إعدادات الدخول ═══════
        form.add_widget(Label(
            text=ar("══════ إعدادات الدخول ══════"),
            font_name=FONT_PATH,
            font_size=dp(14),
            color=SECTION_COLOR,            # ✅ ذهبي فاتح
            size_hint_y=None,
            height=dp(35),
        ))

        # ─── زر تفعيل/تعطيل الدخول ───
        login_enabled_val = current.get('login_enabled', '0')
        self.login_enabled_btn = Button(
            text=self._login_enabled_text(login_enabled_val),
            font_name=FONT_PATH,
            font_size=dp(14),
            size_hint_y=None,
            height=dp(45),
            background_color=(0.35, 0.50, 0.30, 1)
            if login_enabled_val == '1'
            else (0.65, 0.28, 0.22, 1),
            background_normal='',
            color=(1, 1, 1, 1),
        )
        self.login_enabled_btn._enabled = (login_enabled_val == '1')
        self.login_enabled_btn.bind(on_release=self.toggle_login_enabled)
        form.add_widget(self.login_enabled_btn)

        # ─── اسم المستخدم ───
        form.add_widget(Label(
            text=ar("اسم المستخدم"),
            font_name=FONT_PATH,
            font_size=dp(13),
            color=LABEL_COLOR,
            size_hint_y=None,
            height=dp(22),
        ))
        self.username_input = TextInput(
            text=current.get('login_username', 'admin'),
            font_name=FONT_PATH,
            font_size=dp(14),
            multiline=False,
            size_hint_y=None,
            height=dp(40),
            background_color=INPUT_BG,
            foreground_color=INPUT_FG,
        )
        form.add_widget(self.username_input)

        # ─── كلمة المرور ───
        form.add_widget(Label(
            text=ar("كلمة المرور"),
            font_name=FONT_PATH,
            font_size=dp(13),
            color=LABEL_COLOR,
            size_hint_y=None,
            height=dp(22),
        ))
        self.password_input = TextInput(
            text=current.get('login_password', 'admin'),
            font_name=FONT_PATH,
            font_size=dp(14),
            password=True,
            multiline=False,
            size_hint_y=None,
            height=dp(40),
            background_color=INPUT_BG,
            foreground_color=INPUT_FG,
        )
        form.add_widget(self.password_input)

        # ═══════ زر الحفظ ═══════
        save_btn = Button(
            text=ar("💾 حفظ الإعدادات"),
            font_name=FONT_PATH,
            font_size=dp(16),
            size_hint_y=None,
            height=dp(50),
            background_color=SAVE_BTN_BG,
            background_normal='',
            color=SAVE_BTN_FG,
        )
        save_btn.bind(on_release=self.save_settings)
        form.add_widget(save_btn)

        scroll.add_widget(form)
        root.add_widget(scroll)
        self.add_widget(root)

    # ══════════════════════════════════════════════
    #   نصوص زر تفعيل الدخول
    # ══════════════════════════════════════════════
    def _login_enabled_text(self, val):
        return ar("🔒 الدخول مفعّل (اضغط لتعطيله)") if val == '1' \
            else ar("🔓 الدخول معطّل (اضغط لتفعيله)")

    # ══════════════════════════════════════════════
    #   تبديل حالة تفعيل الدخول
    # ══════════════════════════════════════════════
    def toggle_login_enabled(self, *a):
        btn = self.login_enabled_btn
        btn._enabled = not btn._enabled
        if btn._enabled:
            btn.text = ar("🔒 الدخول مفعّل (اضغط لتعطيله)")
            btn.background_color = (0.35, 0.50, 0.30, 1)
        else:
            btn.text = ar("🔓 الدخول معطّل (اضغط لتفعيله)")
            btn.background_color = (0.65, 0.28, 0.22, 1)

    # ══════════════════════════════════════════════
    #   حفظ الإعدادات
    # ══════════════════════════════════════════════
    def save_settings(self, *a):
        try:
            # حقول الشركة
            for key, ti in self.fields.items():
                db.set_setting(key, ti.text)

            # إعدادات الدخول
            db.set_setting(
                'login_enabled',
                '1' if self.login_enabled_btn._enabled else '0'
            )
            db.set_setting(
                'login_username',
                self.username_input.text.strip() or 'admin'
            )
            db.set_setting(
                'login_password',
                self.password_input.text or 'admin'
            )

            self._show_popup(
                ar("✅ تم الحفظ"),
                ar("تم حفظ الإعدادات بنجاح")
            )
        except Exception as e:
            self._show_popup(ar("خطأ"), str(e))

    # ══════════════════════════════════════════════
    #   نافذة Popup للرسالة
    # ══════════════════════════════════════════════
    def _show_popup(self, title, msg):
        Popup(
            title=title,
            title_font=FONT_PATH,
            content=Label(
                text=msg,
                font_name=FONT_PATH,
                font_size=dp(14),
            ),
            size_hint=(0.8, 0.3),
        ).open()