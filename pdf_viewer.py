# -*- coding: utf-8 -*-
"""
مستعرض ملفات PDF داخل التطبيق
- يعرض الملفات من مجلد معيّن
- عند الضغط على ملف → يستدعي open_pdf()
"""
import os
from datetime import datetime

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp


# ============ الألوان ============
CARD_BG      = (0.87, 0.79, 0.65, 1)
CARD_BORDER  = (0.55, 0.42, 0.25, 1)
BTN_BLUE     = (0.30, 0.42, 0.65, 1)
BTN_GREEN    = (0.35, 0.50, 0.30, 1)
BTN_GOLD     = (0.72, 0.55, 0.20, 1)
BTN_RED      = (0.65, 0.28, 0.22, 1)
BTN_BROWN    = (0.55, 0.42, 0.25, 1)
TEXT_LIGHT   = (1, 1, 1, 1)
TEXT_DARK    = (0.20, 0.15, 0.10, 1)
HINT_COLOR   = (0.55, 0.48, 0.38, 1)


class PDFViewer(Popup):
    """مستعرض ملفات PDF داخل التطبيق."""
    
    def __init__(self, folder=None, ar_func=None, font_path='',
                 show_popup_func=None, **kwargs):
        super().__init__(**kwargs)
        
        if folder is None:
            folder = "/storage/emulated/0/الفواتير"
        
        self.folder = folder
        self.ar = ar_func if ar_func else (lambda x: x)
        self.font_path = font_path
        self.show_popup = show_popup_func
        
        # ===== إعدادات Popup =====
        self.title = self.ar("📄 ملفات الفواتير")
        self.title_font = font_path
        self.title_size = dp(20)
        self.title_color = TEXT_LIGHT
        self.size_hint = (0.95, 0.9)
        self.background_color = CARD_BG
        self.background = ''
        self.separator_color = BTN_GOLD
        
        # ===== المحتوى =====
        layout = BoxLayout(orientation='vertical',
                           padding=dp(10), spacing=dp(10))
        
        # عرض المسار
        path_label = Label(
            text=self.ar("المسار: " + folder),
            font_name=font_path,
            font_size=dp(13),
            color=HINT_COLOR,
            size_hint_y=None,
            height=dp(30),
        )
        layout.add_widget(path_label)
        
        # قائمة الملفات
        scroll = ScrollView(size_hint_y=0.9)
        
        self.files_container = GridLayout(
            cols=1,
            size_hint_y=None,
            spacing=dp(8),
            padding=[dp(5), dp(5)],
        )
        self.files_container.bind(
            minimum_height=self.files_container.setter('height'))
        
        scroll.add_widget(self.files_container)
        layout.add_widget(scroll)
        
        # أزرار التحكم
        btn_row = BoxLayout(size_hint_y=None, height=dp(60), spacing=dp(10))
        
        refresh_btn = self._make_btn("🔄 تحديث", BTN_GREEN)
        refresh_btn.bind(on_release=lambda x: self.load_files())
        btn_row.add_widget(refresh_btn)
        
        open_folder_btn = self._make_btn("📁 فتح المجلد", BTN_BLUE)
        open_folder_btn.bind(on_release=self.try_open_folder)
        btn_row.add_widget(open_folder_btn)
        
        close_btn = self._make_btn("× إغلاق", BTN_RED)
        close_btn.bind(on_release=lambda x: self.dismiss())
        btn_row.add_widget(close_btn)
        
        layout.add_widget(btn_row)
        
        self.content = layout
        
        # تحميل الملفات
        self.load_files()
    
    def _make_btn(self, text, color):
        btn = Button(
            text=self.ar(text),
            font_name=self.font_path,
            font_size=dp(16),
            background_color=color,
            background_normal='',
            background_down='',
            color=TEXT_LIGHT,
            size_hint_y=None,
            height=dp(60),
        )
        return btn
    
    def load_files(self):
        """تحميل قائمة ملفات PDF في المجلد."""
        self.files_container.clear_widgets()
        
        if not os.path.exists(self.folder):
            self._show_message("❌ المجلد غير موجود")
            return
        
        try:
            files = [f for f in os.listdir(self.folder) if f.endswith('.pdf')]
        except Exception as e:
            self._show_message("❌ خطأ في القراءة: " + str(e))
            return
        
        if not files:
            self._show_message("📭 لا توجد ملفات PDF")
            return
        
        # ترتيب حسب التاريخ (الأحدث أولاً)
        files.sort(
            key=lambda f: os.path.getmtime(os.path.join(self.folder, f)),
            reverse=True)
        
        for i, filename in enumerate(files):
            self._add_file_row(i + 1, filename)
    
    def _add_file_row(self, index, filename):
        """إضافة صف ملف واحد."""
        filepath = os.path.join(self.folder, filename)
        
        # معلومات الملف
        try:
            size = os.path.getsize(filepath)
            size_kb = size / 1024
            mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
            date_str = mtime.strftime("%Y-%m-%d %H:%M")
        except:
            size_kb = 0
            date_str = "—"
        
        # صف أفقي
        row = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=dp(80),
            spacing=dp(8),
        )
        
        # خلفية
        with row.canvas.before:
            Color(*CARD_BG)
            row._bg = RoundedRectangle(
                pos=row.pos, size=row.size,
                radius=[dp(6), dp(6), dp(6), dp(6)])
            Color(*CARD_BORDER)
            row._border = Line(
                rounded_rectangle=(row.x, row.y, row.width, row.height, dp(6)),
                width=1.5)
        
        def _update_bg(*args):
            row._bg.pos = row.pos
            row._bg.size = row.size
            row._border.rounded_rectangle = (
                row.x, row.y, row.width, row.height, dp(6))
        
        row.bind(pos=_update_bg, size=_update_bg)
        
        # رقم
        num_label = Label(
            text=str(index),
            font_name=self.font_path,
            font_size=dp(16),
            color=TEXT_DARK,
            bold=True,
            size_hint_x=None,
            width=dp(35),
        )
        row.add_widget(num_label)
        
        # اسم + تفاصيل
        info_box = BoxLayout(orientation='vertical', size_hint_x=1)
        
        name_label = Label(
            text=self.ar(filename),
            font_name=self.font_path,
            font_size=dp(13),
            color=TEXT_DARK,
            halign='right',
            valign='middle',
            size_hint_y=0.6,
        )
        name_label.bind(
            size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        info_box.add_widget(name_label)
        
        details_label = Label(
            text=self.ar("{} | {:.1f} KB".format(date_str, size_kb)),
            font_name=self.font_path,
            font_size=dp(11),
            color=HINT_COLOR,
            halign='right',
            valign='middle',
            size_hint_y=0.4,
        )
        details_label.bind(
            size=lambda s, v: setattr(s, 'text_size', (v[0], v[1])))
        info_box.add_widget(details_label)
        
        row.add_widget(info_box)
        
        # زر الفتح
        open_btn = Button(
            text=self.ar("فتح"),
            font_name=self.font_path,
            font_size=dp(14),
            background_color=BTN_BLUE,
            background_normal='',
            background_down='',
            color=TEXT_LIGHT,
            size_hint_x=None,
            width=dp(90),
        )
        open_btn.bind(
            on_release=lambda x, fp=filepath: self.open_file(fp))
        row.add_widget(open_btn)
        
        self.files_container.add_widget(row)
    
    def _show_message(self, text):
        """عرض رسالة."""
        msg = Label(
            text=self.ar(text),
            font_name=self.font_path,
            font_size=dp(15),
            color=HINT_COLOR,
            size_hint_y=None,
            height=dp(60),
        )
        self.files_container.add_widget(msg)
    
    def open_file(self, filepath):
        """فتح الملف عبر file_manager."""
        try:
            from file_manager import open_pdf
            success = open_pdf(filepath)
            
            if not success:
                self._show_file_path(filepath)
        except Exception as e:
            print("خطأ:", e)
            self._show_file_path(filepath)
    
    def _show_file_path(self, filepath):
        """عرض المسار عند فشل الفتح."""
        filename = os.path.basename(filepath)
        
        p = Popup(
            title=self.ar("📄 مسار الملف"),
            title_font=self.font_path,
            title_size=dp(18),
            title_color=TEXT_LIGHT,
            size_hint=(0.9, 0.5),
            background_color=CARD_BG,
            background='',
            separator_color=BTN_GOLD,
        )
        
        content = BoxLayout(orientation='vertical',
                            padding=dp(20), spacing=dp(15))
        
        content.add_widget(Label(
            text=self.ar(filename),
            font_name=self.font_path,
            font_size=dp(16),
            color=TEXT_DARK,
            bold=True,
            size_hint_y=None,
            height=dp(50),
        ))
        
        content.add_widget(Label(
            text=self.ar("الملف في:\n") + self.folder,
            font_name=self.font_path,
            font_size=dp(13),
            color=HINT_COLOR,
            size_hint_y=None,
            height=dp(80),
        ))
        
        close = Button(
            text=self.ar("× إغلاق"),
            font_name=self.font_path,
            font_size=dp(16),
            background_color=BTN_RED,
            background_normal='',
            background_down='',
            color=TEXT_LIGHT,
            size_hint_y=None,
            height=dp(60),
        )
        close.bind(on_release=lambda x: p.dismiss())
        content.add_widget(close)
        
        p.content = content
        p.open()
    
    def try_open_folder(self):
        """فتح المجلد في مدير ملفات خارجي."""
        try:
            from file_manager import open_folder
            success = open_folder(self.folder)
            if not success:
                self._show_folder_info()
        except Exception as e:
            print("خطأ:", e)
            self._show_folder_info()
    
    def _show_folder_info(self):
        """عرض المسار عند فشل فتح المجلد."""
        p = Popup(
            title=self.ar("📁 مسار المجلد"),
            title_font=self.font_path,
            title_size=dp(18),
            title_color=TEXT_LIGHT,
            size_hint=(0.9, 0.4),
            background_color=CARD_BG,
            background='',
            separator_color=BTN_GOLD,
        )
        
        content = BoxLayout(orientation='vertical',
                            padding=dp(20), spacing=dp(15))
        
        content.add_widget(Label(
            text=self.ar("افتح المسار يدوياً:\n\n") + self.folder,
            font_name=self.font_path,
            font_size=dp(14),
            color=TEXT_DARK,
        ))
        
        close = Button(
            text=self.ar("× إغلاق"),
            font_name=self.font_path,
            font_size=dp(16),
            background_color=BTN_RED,
            background_normal='',
            background_down='',
            color=TEXT_LIGHT,
            size_hint_y=None,
            height=dp(60),
        )
        close.bind(on_release=lambda x: p.dismiss())
        content.add_widget(close)
        
        p.content = content
        p.open()