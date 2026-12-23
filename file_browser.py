# -*- coding: utf-8 -*-
"""
مستعرض ملفات مدمج يعمل في Pydroid 3 و APK
عند اختيار ملف PDF → يحاول فتحه تلقائياً
"""
import os
import logging

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.metrics import dp
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle, Line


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


class FileBrowserContent(BoxLayout):
    """
    مستعرض ملفات مدمج.
    - يعرض المجلدات والملفات
    - عند الضغط على مجلد → يدخله
    - عند الضغط على ملف PDF → يستدعي on_select
    """
    
    def __init__(self, path, ar_func, font_path,
                 on_select=None, **kwargs):
        super().__init__(**kwargs)
        self.path = path
        self.ar = ar_func
        self.font_path = font_path
        self.on_select = on_select
        self.orientation = 'vertical'
        
        # زر اختيار PDF فقط (فلتر)
        self.show_only_pdf = True
        
        Clock.schedule_once(lambda dt: self.populate(), 0.1)
    
    def populate(self):
        """عرض محتويات المجلد الحالي."""
        self.clear_widgets()
        
        # ===== شريط المعلومات =====
        info_bar = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=dp(50),
            spacing=dp(5),
        )
        
        # زر الرجوع
        if self.path != '/storage/emulated/0' and self.path != '/':
            back_btn = Button(
                text=self.ar("↩ رجوع"),
                font_name=self.font_path,
                font_size=dp(15),
                background_color=BTN_BROWN,
                background_normal='',
                color=TEXT_LIGHT,
                size_hint_x=0.25,
            )
            back_btn.bind(on_release=lambda x: self.go_up())
            info_bar.add_widget(back_btn)
        
        # مسار المجلد
        path_label = Button(
            text=self.ar(os.path.basename(self.path) or self.path),
            font_name=self.font_path,
            font_size=dp(12),
            background_color=(0.95, 0.95, 0.95, 1),
            background_normal='',
            color=TEXT_DARK,
            size_hint_x=0.75,
        )
        info_bar.add_widget(path_label)
        
        self.add_widget(info_bar)
        
        # ===== قائمة الملفات =====
        scroll = ScrollView(size_hint_y=1)
        grid = GridLayout(
            cols=1,
            size_hint_y=None,
            spacing=dp(5),
            padding=[dp(3), dp(3)],
        )
        grid.bind(minimum_height=grid.setter('height'))
        
        # ===== جلب الملفات =====
        if not os.path.exists(self.path):
            msg = Label(
                text=self.ar("❌ المجلد غير موجود"),
                font_name=self.font_path,
                font_size=dp(14),
                color=BTN_RED,
                size_hint_y=None,
                height=dp(60),
            )
            grid.add_widget(msg)
        else:
            try:
                items = os.listdir(self.path)
            except PermissionError:
                msg = Label(
                    text=self.ar("🔒 لا يمكن الوصول للمجلد"),
                    font_name=self.font_path,
                    font_size=dp(14),
                    color=BTN_RED,
                    size_hint_y=None,
                    height=dp(60),
                )
                grid.add_widget(msg)
                items = []
            
            # ترتيب: المجلدات أولاً، ثم الملفات
            dirs = []
            files = []
            for item in items:
                if item.startswith('.'):
                    continue
                full = os.path.join(self.path, item)
                if os.path.isdir(full):
                    dirs.append(item)
                else:
                    if self.show_only_pdf:
                        if item.lower().endswith('.pdf'):
                            files.append(item)
                    else:
                        files.append(item)
            
            dirs.sort()
            files.sort(reverse=True)  # الأحدث أولاً
            
            # عرض المجلدات
            for d in dirs:
                self._add_item(grid, d, is_dir=True)
            
            # عرض الملفات
            for f in files:
                self._add_item(grid, f, is_dir=False)
            
            # إذا فارغ
            if not dirs and not files:
                msg = Label(
                    text=self.ar("📭 لا توجد ملفات PDF"),
                    font_name=self.font_path,
                    font_size=dp(14),
                    color=HINT_COLOR,
                    size_hint_y=None,
                    height=dp(60),
                )
                grid.add_widget(msg)
        
        scroll.add_widget(grid)
        self.add_widget(scroll)
    
    def _add_item(self, grid, item, is_dir):
        """إضافة زر لملف أو مجلد."""
        full_path = os.path.join(self.path, item)
        
        # ألوان
        if is_dir:
            bg = (0.2, 0.4, 0.7, 1)     # أزرق
            color = TEXT_LIGHT
            icon = "📁 "
            height = dp(55)
        else:
            bg = (0.9, 0.85, 0.75, 1)   # ذهبي فاتح
            color = TEXT_DARK
            icon = "📄 "
            height = dp(60)
        
        # الاسم
        display_name = item[:45] + "..." if len(item) > 45 else item
        
        btn = Button(
            text=self.ar(icon + display_name),
            font_name=self.font_path,
            font_size=dp(14),
            background_color=bg,
            background_normal='',
            background_down='',
            color=color,
            size_hint_y=None,
            height=height,
            halign='right',
            padding=[dp(10), 0],
        )
        btn.bind(
            on_release=lambda x, p=full_path, d=is_dir:
                self.item_clicked(p, d)
        )
        grid.add_widget(btn)
    
    def item_clicked(self, path, is_dir):
        """عند الضغط على عنصر."""
        if is_dir:
            self.path = path
            self.populate()
        else:
            # ملف → استدعِ الدالة
            if self.on_select:
                self.on_select(path)
    
    def go_up(self):
        """الصعود لمجلد أعلى."""
        parent = os.path.dirname(self.path)
        if parent and parent != self.path:
            self.path = parent
            self.populate()


# ========================================================
#              نافذة مستعرض الملفات
# ========================================================
class FileBrowserPopup(Popup):
    """نافذة منبثقة لمستعرض الملفات."""
    
    def __init__(self, path, ar_func, font_path,
                 show_popup_func=None, **kwargs):
        super().__init__(**kwargs)
        
        self.ar = ar_func
        self.font_path = font_path
        self.show_popup = show_popup_func
        
        # إعدادات النافذة
        self.title = self.ar("📄 ملفات الفواتير")
        self.title_font = font_path
        self.title_size = dp(20)
        self.title_color = TEXT_LIGHT
        self.size_hint = (0.96, 0.92)
        self.background_color = CARD_BG
        self.background = ''
        self.separator_color = BTN_GOLD
        
        # ===== المحتوى =====
        layout = BoxLayout(
            orientation='vertical',
            padding=dp(8),
            spacing=dp(8),
        )
        
        # مستعرض الملفات
        self.browser = FileBrowserContent(
            path=path,
            ar_func=ar_func,
            font_path=font_path,
            on_select=self.on_file_selected,
        )
        layout.add_widget(self.browser)
        
        # ===== أزرار التحكم =====
        btn_row = BoxLayout(
            size_hint_y=None,
            height=dp(55),
            spacing=dp(8),
        )
        
        # زر تحديث
        refresh_btn = Button(
            text=self.ar("🔄 تحديث"),
            font_name=font_path,
            font_size=dp(15),
            background_color=BTN_GREEN,
            background_normal='',
            color=TEXT_LIGHT,
        )
        refresh_btn.bind(on_release=lambda x: self.browser.populate())
        btn_row.add_widget(refresh_btn)
        
        # زر فتح المجلد في مدير ملفات
        folder_btn = Button(
            text=self.ar("📁 المدير"),
            font_name=font_path,
            font_size=dp(15),
            background_color=BTN_BLUE,
            background_normal='',
            color=TEXT_LIGHT,
        )
        folder_btn.bind(on_release=self.try_open_in_manager)
        btn_row.add_widget(folder_btn)
        
        # زر إغلاق
        close_btn = Button(
            text=self.ar("× إغلاق"),
            font_name=font_path,
            font_size=dp(15),
            background_color=BTN_RED,
            background_normal='',
            color=TEXT_LIGHT,
        )
        close_btn.bind(on_release=lambda x: self.dismiss())
        btn_row.add_widget(close_btn)
        
        layout.add_widget(btn_row)
        
        self.content = layout
    
    def on_file_selected(self, filepath):
        """عند اختيار ملف PDF."""
        try:
            # 1. حاول فتح الملف
            from file_manager import open_pdf
            success = open_pdf(filepath)
            
            if success:
                # في APK: يُفتح بنجاح
                self.dismiss()
                if self.show_popup:
                    self.show_popup(
                        "✅ تم الفتح",
                        "تم فتح الملف في القارئ")
            else:
                # في Pydroid: يعرض المسار
                self._show_file_path(filepath)
        except Exception as e:
            print("خطأ:", e)
            self._show_file_path(filepath)
    
    def _show_file_path(self, filepath):
        """عرض مسار الملف عند فشل الفتح."""
        filename = os.path.basename(filepath)
        
        if not self.show_popup:
            return
        
        msg = (
            "📄 " + filename + "\n\n"
            "الملف محفوظ في:\n" + self.browser.path +
            "\n\n⚠️ Pydroid 3 لا يستطيع فتح PDF تلقائياً.\n"
            "افتحه يدوياً من مدير الملفات."
        )
        self.show_popup("📄 مسار الملف", msg)
    
    def try_open_in_manager(self):
        """فتح المجلد الحالي في مدير ملفات خارجي."""
        try:
            from file_manager import open_folder
            success = open_folder(self.browser.path)
            if not success:
                if self.show_popup:
                    self.show_popup(
                        "📁 مسار المجلد",
                        "افتح هذا المسار يدوياً:\n\n" + self.browser.path)
        except Exception as e:
            print("خطأ:", e)