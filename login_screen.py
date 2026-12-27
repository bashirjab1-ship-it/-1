# -*- coding: utf-8 -*-
"""شاشة تسجيل الدخول"""
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle

from screens import ar, FONT_PATH


class LoginScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.name = 'login'

        with self.canvas.before:
            Color(0.06, 0.17, 0.30, 1)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        root = BoxLayout(orientation='vertical',
                         padding=dp(30), spacing=dp(15))

        root.add_widget(Label(
            text=ar("نظام النبيل للمحاسبة"),
            font_name=FONT_PATH,
            font_size=dp(22),
            bold=True,
            color=(0.79, 0.63, 0.15, 1),
            size_hint_y=None,
            height=dp(50),
        ))

        root.add_widget(Label(
            text=ar("أدخل بيانات الدخول"),
            font_name=FONT_PATH,
            font_size=dp(14),
            color=(0.9, 0.9, 0.9, 1),
            size_hint_y=None,
            height=dp(30),
        ))

        root.add_widget(Label(
            text=ar("اسم المستخدم"),
            font_name=FONT_PATH,
            font_size=dp(13),
            color=(0.9, 0.9, 0.9, 1),
            size_hint_y=None,
            height=dp(25),
        ))
        self.username_input = TextInput(
            font_name=FONT_PATH,
            font_size=dp(16),
            multiline=False,
            size_hint_y=None,
            height=dp(45),
            background_color=(1, 1, 1, 1),
            foreground_color=(0.06, 0.17, 0.30, 1),
        )
        root.add_widget(self.username_input)

        root.add_widget(Label(
            text=ar("كلمة المرور"),
            font_name=FONT_PATH,
            font_size=dp(13),
            color=(0.9, 0.9, 0.9, 1),
            size_hint_y=None,
            height=dp(25),
        ))
        self.password_input = TextInput(
            font_name=FONT_PATH,
            font_size=dp(16),
            password=True,
            multiline=False,
            size_hint_y=None,
            height=dp(45),
            background_color=(1, 1, 1, 1),
            foreground_color=(0.06, 0.17, 0.30, 1),
        )
        root.add_widget(self.password_input)

        self.error_label = Label(
            text="",
            font_name=FONT_PATH,
            font_size=dp(13),
            color=(0.9, 0.3, 0.3, 1),
            size_hint_y=None,
            height=dp(25),
        )
        root.add_widget(self.error_label)

        login_btn = Button(
            text=ar("تسجيل الدخول"),
            font_name=FONT_PATH,
            font_size=dp(16),
            size_hint_y=None,
            height=dp(50),
            background_color=(0.35, 0.50, 0.30, 1),
            background_normal='',
            color=(1, 1, 1, 1),
        )
        login_btn.bind(on_release=self.do_login)
        root.add_widget(login_btn)

        root.add_widget(Label(size_hint_y=1))
        self.add_widget(root)

    def _update_bg(self, *a):
        self._bg.pos = self.pos
        self._bg.size = self.size

    def do_login(self, *a):
        import database as db
        try:
            settings = db.get_all_settings()
            if settings.get('login_enabled', '0') != '1':
                self.go_main()
                return

            user = settings.get('login_username', 'admin')
            pwd = settings.get('login_password', 'admin')

            if self.username_input.text.strip() == user and self.password_input.text == pwd:
                self.error_label.text = ""
                self.go_main()
            else:
                self.error_label.text = ar("بيانات الدخول غير صحيحة")
        except Exception as e:
            self.error_label.text = ar("خطأ:") + " " + str(e)

    def go_main(self):
        self.manager.current = 'main'