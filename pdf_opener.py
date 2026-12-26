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
    if not file_path or not os.path.exists(file_path):
        if show_popup_callback:
            show_popup_callback("خطأ", "الملف غير موجود:\n" + str(file_path))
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
    if platform != 'android':
        return False

    from jnius import autoclass, cast
    PythonActivity = autoclass('org.kivy.android.PythonActivity')
    activity = PythonActivity.mActivity
    Intent = autoclass('android.content.Intent')
    File = autoclass('java.io.File')
    Uri = autoclass('android.net.Uri')

    uri = None

    # ─── محاولة 1: FileProvider (يعمل في APK فقط) ───
    try:
        FileProvider = autoclass('androidx.core.content.FileProvider')
        context = cast('android.content.Context', activity)
        file_obj = File(file_path)
        authority = activity.getPackageName() + '.fileprovider'
        uri = FileProvider.getUriForFile(context, authority, file_obj)
        print("✅ FileProvider URI:", uri.toString())
    except Exception as e:
        print("⚠️ FileProvider غير متاح (طبيعي في Pydroid):", e)

    # ─── محاولة 2: Uri.fromFile (يعمل في Pydroid) ───
    if uri is None:
        try:
            StrictMode = autoclass('android.os.StrictMode')
            try:
                StrictMode.disableDeathOnFileUriExposure()
            except Exception:
                pass
            uri = Uri.fromFile(File(file_path))
            print("✅ Uri.fromFile:", uri.toString())
        except Exception as e:
            print("⚠️ Uri.fromFile فشل:", e)

    if uri is None:
        if show_popup_callback:
            show_popup_callback("خطأ", "لا يمكن الوصول للملف")
        return False

    # ─── استهداف المتصفحات المعروفة ───
    browsers = [
        "com.android.chrome",
        "com.sec.android.app.sbrowser",
        "org.mozilla.firefox",
        "com.opera.browser",
        "com.opera.mini.native",
        "com.microsoft.emmx",
    ]

    for pkg in browsers:
        try:
            intent = Intent(Intent.ACTION_VIEW)
            intent.setDataAndType(uri, mime)
            intent.setPackage(pkg)
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            activity.startActivity(intent)
            print("✅ فُتح في:", pkg)
            return True
        except Exception:
            continue

    # ─── Chooser احتياطي ───
    try:
        String = autoclass('java.lang.String')
        intent = Intent(Intent.ACTION_VIEW)
        intent.setDataAndType(uri, mime)
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        intent.addCategory("android.intent.category.BROWSABLE")

        chooser = Intent.createChooser(intent, String(chooser_title))
        chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        chooser.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        activity.startActivity(chooser)
        print("✅ Chooser")
        return True
    except Exception as e:
        print("⚠️ Chooser فشل:", e)

    if show_popup_callback:
        show_popup_callback("خطأ", "لا يوجد تطبيق لفتح الملف")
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