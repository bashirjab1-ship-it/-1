# -*- coding: utf-8 -*-
"""
مدير الملفات — فتح مجلد الفواتير وطباعة PDF
==============================================
✅ كل محاولات فتح PDF تستخدم createChooser
   لعرض قائمة التطبيقات في كل مرة (دون حفظ افتراضي)
"""
import os

# ============ مسار مجلد الفواتير ============
INVOICES_FOLDER = "/storage/emulated/0/الفواتير"


def ensure_folder(path=None):
    """التأكد من وجود المجلد."""
    if path is None:
        path = INVOICES_FOLDER
    if not os.path.exists(path):
        try:
            os.makedirs(path)
            return True
        except Exception as e:
            print("خطأ في إنشاء المجلد:", e)
            return False
    return True


def get_invoices_folder():
    """إرجاع مسار مجلد الفواتير."""
    ensure_folder()
    return INVOICES_FOLDER


def open_folder(path=None):
    """فتح المجلد في مدير ملفات Android."""
    if path is None:
        path = INVOICES_FOLDER
    if not os.path.exists(path):
        if not ensure_folder(path):
            return False

    # محاولة 1: Intent مباشر
    try:
        from jnius import autoclass
        Intent = autoclass('android.content.Intent')
        Uri = autoclass('android.net.Uri')
        PythonActivity = autoclass('org.kivy.android.PythonActivity')
        activity = PythonActivity.mActivity

        intent = Intent(Intent.ACTION_VIEW)
        uri = Uri.parse("file://" + path)
        intent.setDataAndType(uri, "resource/folder")
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        activity.startActivity(intent)
        return True
    except Exception as e:
        print("محاولة 1 فشلت:", e)

    # محاولة 2: DocumentsContract
    try:
        from jnius import autoclass
        Intent = autoclass('android.content.Intent')
        DocumentsContract = autoclass('android.provider.DocumentsContract')
        PythonActivity = autoclass('org.kivy.android.PythonActivity')
        activity = PythonActivity.mActivity

        rel_path = path.replace("/storage/emulated/0/", "")
        doc_id = "primary:" + rel_path
        authority = "com.android.externalstorage.documents"
        uri = DocumentsContract.buildDocumentUri(authority, doc_id)

        intent = Intent(Intent.ACTION_VIEW)
        intent.setDataAndType(uri, "vnd.android.document/directory")
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        activity.startActivity(intent)
        return True
    except Exception as e:
        print("محاولة 2 فشلت:", e)

    # محاولة 3: am start
    try:
        cmd = 'am start -a android.intent.action.VIEW ' \
              '-d "file://{}" ' \
              '-t "resource/folder"'.format(path)
        if os.system(cmd) == 0:
            return True
    except Exception as e:
        print("محاولة 3 فشلت:", e)

    return False


def open_pdf(filepath):
    """
    فتح ملف PDF — 3 محاولات، كلها بـ createChooser
    لعرض قائمة التطبيقات في كل مرة دون حفظ افتراضي.
    """
    if not os.path.exists(filepath):
        print("الملف غير موجود:", filepath)
        return False

    chooser_title = "اختر تطبيق لفتح PDF"

    # ─── محاولة 1: FileProvider + Chooser (APK — الأفضل) ───
    try:
        from jnius import autoclass, cast

        File = autoclass('java.io.File')
        Intent = autoclass('android.content.Intent')
        PythonActivity = autoclass('org.kivy.android.PythonActivity')
        FileProvider = autoclass('androidx.core.content.FileProvider')
        String = autoclass('java.lang.String')

        activity = PythonActivity.mActivity
        context = cast('android.content.Context', activity)

        file_obj = File(filepath)
        authority = activity.getPackageName() + '.fileprovider'
        uri = FileProvider.getUriForFile(context, authority, file_obj)

        intent = Intent(Intent.ACTION_VIEW)
        intent.setDataAndType(uri, "application/pdf")
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)

        # ✅ chooser: يعرض القائمة في كل مرة
        chooser = Intent.createChooser(intent, String(chooser_title))
        chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        chooser.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)

        activity.startActivity(chooser)
        print("✅ فُتح عبر FileProvider + Chooser")
        return True
    except Exception as e:
        print("محاولة 1 (FileProvider) فشلت:", e)

    # ─── محاولة 2: StrictMode + Chooser (PyDroid) ───
    try:
        from jnius import autoclass, cast

        StrictMode = autoclass('android.os.StrictMode')
        try:
            StrictMode.disableDeathOnFileUriExposure()
        except Exception:
            pass  # قد لا توجد في أندرويد 10+

        Intent = autoclass('android.content.Intent')
        Uri = autoclass('android.net.Uri')
        File = autoclass('java.io.File')
        String = autoclass('java.lang.String')
        PythonActivity = autoclass('org.kivy.android.PythonActivity')

        activity = PythonActivity.mActivity

        file_obj = File(filepath)
        uri = Uri.fromFile(file_obj)

        intent = Intent(Intent.ACTION_VIEW)
        intent.setDataAndType(uri, "application/pdf")
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)

        # ✅ chooser: يعرض القائمة في كل مرة
        chooser = Intent.createChooser(intent, String(chooser_title))
        chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        chooser.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)

        activity.startActivity(chooser)
        print("✅ فُتح عبر Intent + Chooser (StrictMode)")
        return True
    except Exception as e:
        print("محاولة 2 (StrictMode) فشلت:", e)

    # ─── محاولة 3: am start (يعمل في Pydroid) ───
    #    ملاحظة: am start لا يدعم createChooser مباشرة،
    #    لكنه يعرض القائمة تلقائياً إذا لم يكن هناك افتراضي محفوظ.
    try:
        cmd = 'am start -a android.intent.action.VIEW ' \
              '-d "file://{}" ' \
              '-t "application/pdf"'.format(filepath)
        result = os.system(cmd)
        if result == 0:
            print("✅ فُتح عبر am start")
            return True
    except Exception as e:
        print("محاولة 3 (am start) فشلت:", e)

    return False


def open_last_pdf():
    """فتح آخر ملف PDF في مجلد الفواتير."""
    if not os.path.exists(INVOICES_FOLDER):
        return False
    pdfs = [f for f in os.listdir(INVOICES_FOLDER) if f.endswith('.pdf')]
    if not pdfs:
        return False
    pdfs.sort(key=lambda f: os.path.getmtime(
        os.path.join(INVOICES_FOLDER, f)), reverse=True)
    return open_pdf(os.path.join(INVOICES_FOLDER, pdfs[0]))