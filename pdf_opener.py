# -*- coding: utf-8 -*-
"""
فتح ملفات PDF — يعمل في APK و PyDroid
=======================================
آلية العمل (3 محاولات متتالية):
1. FileProvider + Chooser (APK Buildozer — الأفضل والأكثر أماناً)
2. Intent مباشر + Chooser (PyDroid — مع StrictMode)
3. webbrowser (fallback أخير)

✅ كل المحاولات تستخدم createChooser لعرض قائمة التطبيقات في كل مرة
   دون أن يتذكر أندرويد تطبيقاً افتراضياً.
"""
import os


def try_open_pdf(file_path, show_popup_callback=None):
    """محاولة فتح ملف تقرير (HTML أو PDF)."""
    if not file_path:
        if show_popup_callback:
            show_popup_callback("خطأ", "لم يتم تحديد ملف")
        return False

    if not os.path.exists(file_path):
        if show_popup_callback:
            show_popup_callback("خطأ", "الملف غير موجود:\n" + file_path)
        return False

    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".html":
        mime = "text/html"
        chooser_title = "اختر متصفحاً لفتح التقرير"
    elif ext == ".pdf":
        mime = "application/pdf"
        chooser_title = "اختر تطبيق لفتح PDF"
    else:
        if show_popup_callback:
            show_popup_callback("خطأ", "نوع الملف غير مدعوم: " + ext)
        return False

    from kivy.utils import platform

    if platform == 'android':
        # ─── محاولة 1: FileProvider + Chooser ───
        try:
            from jnius import autoclass, cast
            File = autoclass('java.io.File')
            Intent = autoclass('android.content.Intent')
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            FileProvider = autoclass('androidx.core.content.FileProvider')
            String = autoclass('java.lang.String')

            activity = PythonActivity.mActivity
            context = cast('android.content.Context', activity)
            file_obj = File(file_path)
            authority = activity.getPackageName() + '.fileprovider'
            uri = FileProvider.getUriForFile(context, authority, file_obj)

            intent = Intent(Intent.ACTION_VIEW)
            intent.setDataAndType(uri, mime)
            intent.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)

            chooser = Intent.createChooser(intent, String(chooser_title))
            chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            chooser.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            activity.startActivity(chooser)
            print("✅ فُتح عبر FileProvider + Chooser")
            return True
        except Exception as e:
            print("⚠️ FileProvider فشل:", e)

        # ─── محاولة 2: StrictMode + Chooser ───
        try:
            from jnius import autoclass, cast
            StrictMode = autoclass('android.os.StrictMode')
            try:
                StrictMode.disableDeathOnFileUriExposure()
            except Exception:
                pass

            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            Intent = autoclass('android.content.Intent')
            Uri = autoclass('android.net.Uri')
            File = autoclass('java.io.File')
            String = autoclass('java.lang.String')

            file_obj = File(file_path)
            uri = Uri.fromFile(file_obj)

            intent = Intent(Intent.ACTION_VIEW)
            intent.setDataAndType(uri, mime)
            intent.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)

            chooser = Intent.createChooser(intent, String(chooser_title))
            chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            chooser.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            current_activity = cast('android.app.Activity', PythonActivity.mActivity)
            current_activity.startActivity(chooser)
            print("✅ فُتح عبر Intent + Chooser (StrictMode)")
            return True
        except Exception as e:
            print("⚠️ Intent + Chooser فشل:", e)

        # ─── محاولة 3: webbrowser ───
        try:
            import webbrowser
            url = 'file://' + file_path
            if webbrowser.open(url):
                print("✅ فُتح عبر المتصفح")
                return True
        except Exception as e:
            print("⚠️ webbrowser فشل:", e)

        return False
    else:
        try:
            import subprocess
            if platform == 'macosx':
                subprocess.Popen(['open', file_path])
            elif platform == 'win':
                os.startfile(file_path)
            else:
                subprocess.Popen(['xdg-open', file_path])
            return True
        except Exception as e:
            print("فشل فتح الملف:", e)
            return False

   


def show_pdf_dialog(file_path, ar_func, font_path,
                    make_button_func, show_popup_func=None):
    """
    عرض نافذة سؤال: فتح الملف أم لا؟
    """
    from kivy.uix.popup import Popup
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.label import Label
    from kivy.metrics import dp

    content = BoxLayout(orientation='vertical',
                        spacing=dp(12), padding=dp(20))

    # أيقونة النجاح
    content.add_widget(Label(
        text="✓",
        font_size=dp(50),
        color=(0.25, 0.65, 0.35, 1),
        size_hint_y=None,
        height=dp(60),
    ))

    # رسالة النجاح
    content.add_widget(Label(
        text=ar_func("تم إنشاء الفاتورة بنجاح"),
        font_name=font_path,
        font_size=dp(18),
        bold=True,
        color=(0.25, 0.65, 0.35, 1),
        size_hint_y=None,
        height=dp(40),
    ))

    # المسار
    content.add_widget(Label(
        text=ar_func("المسار:") + "\n" + file_path,
        font_name=font_path,
        font_size=dp(11),
        color=(0.4, 0.4, 0.45, 1),
        size_hint_y=None,
        height=dp(80),
        halign='center',
    ))

    # سؤال
    content.add_widget(Label(
        text=ar_func("هل تريد فتح الملف الآن؟"),
        font_name=font_path,
        font_size=dp(14),
        bold=True,
        color=(0.1, 0.1, 0.4, 1),
        size_hint_y=None,
        height=dp(35),
    ))

    # الأزرار
    buttons = BoxLayout(size_hint_y=None, height=dp(60),
                        spacing=dp(12))

    popup = Popup(
        title='',
        content=content,
        size_hint=(0.9, 0.6),
        auto_dismiss=False,
        separator_color=(0.72, 0.55, 0.20, 1),
    )

    open_btn = make_button_func("نعم، فتح", (0.35, 0.50, 0.30, 1),
                                 size=dp(16), height=None)
    open_btn.size_hint_y = None
    open_btn.height = dp(60)

    def on_open(*a):
        popup.dismiss()
        success = try_open_pdf(file_path, show_popup_func)
        if not success and show_popup_func:
            show_popup_func(
                "📄 مسار الفاتورة",
                "الملف محفوظ في:\n\n" + file_path +
                "\n\n⚠️ لم نتمكن من فتحه تلقائياً.\n"
                "افتحه يدوياً من مدير الملفات.")
    open_btn.bind(on_release=on_open)
    buttons.add_widget(open_btn)

    close_btn = make_button_func("لا، إغلاق", (0.65, 0.28, 0.22, 1),
                                  size=dp(16), height=None)
    close_btn.size_hint_y = None
    close_btn.height = dp(60)
    close_btn.bind(on_release=lambda x: popup.dismiss())
    buttons.add_widget(close_btn)

    content.add_widget(buttons)
    popup.open()
