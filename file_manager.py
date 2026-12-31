# -*- coding: utf-8 -*-
"""
مدير الملفات — فتح مجلد الفواتير وطباعة PDF
==============================================
✅ كل محاولات فتح PDF تستخدم createChooser
   لعرض قائمة التطبيقات في كل مرة (دون حفظ افتراضي)
"""
# -*- coding: utf-8 -*-
import os

def _resolve_invoices_folder():
    primary = "/storage/emulated/0/الفواتير"
    try:
        os.makedirs(primary, exist_ok=True)
        return primary
    except Exception:
        try:
            from android.storage import app_storage_path
            fallback = os.path.join(app_storage_path(), "الفواتير")
        except Exception:
            fallback = os.path.join(os.path.dirname(os.path.abspath(__file__)), "الفواتير")
        os.makedirs(fallback, exist_ok=True)
        return fallback

INVOICES_FOLDER = _resolve_invoices_folder()


def ensure_folder(path=None):
    """التأكد من وجود المجلد."""
    global INVOICES_FOLDER
    if path is None:
        INVOICES_FOLDER = _resolve_invoices_folder()
        path = INVOICES_FOLDER
    if not os.path.exists(path):
        try:
            os.makedirs(path, exist_ok=True)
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


def open_report(filepath):
    """فتح تقرير (HTML أو PDF) مع createChooser."""
    if not os.path.exists(filepath):
        print("الملف غير موجود:", filepath)
        return False

    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".html":
        mime = "text/html"
        chooser_title = "اختر متصفحاً لفتح التقرير"
    elif ext == ".pdf":
        mime = "application/pdf"
        chooser_title = "اختر تطبيق لفتح PDF"
    else:
        print("نوع ملف غير مدعوم:", ext)
        return False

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
        file_obj = File(filepath)
        authority = activity.getPackageName() + '.fileprovider'
        uri = FileProvider.getUriForFile(context, authority, file_obj)

        intent = Intent(Intent.ACTION_VIEW)
        intent.setDataAndType(uri, mime)
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)

        chooser = Intent.createChooser(intent, String(chooser_title))
        chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        chooser.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        activity.startActivity(chooser)
        print("✅ فُتح عبر FileProvider + Chooser:", filepath)
        return True
    except Exception as e:
        print("محاولة 1 فشلت:", e)

    # ─── محاولة 2: StrictMode + Chooser ───
    try:
        from jnius import autoclass, cast
        StrictMode = autoclass('android.os.StrictMode')
        try:
            StrictMode.disableDeathOnFileUriExposure()
        except Exception:
            pass

        Intent = autoclass('android.content.Intent')
        Uri = autoclass('android.net.Uri')
        File = autoclass('java.io.File')
        String = autoclass('java.lang.String')
        PythonActivity = autoclass('org.kivy.android.PythonActivity')

        activity = PythonActivity.mActivity
        file_obj = File(filepath)
        uri = Uri.fromFile(file_obj)

        intent = Intent(Intent.ACTION_VIEW)
        intent.setDataAndType(uri, mime)
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)

        chooser = Intent.createChooser(intent, String(chooser_title))
        chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        chooser.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        activity.startActivity(chooser)
        print("✅ فُتح عبر Intent + Chooser (StrictMode)")
        return True
    except Exception as e:
        print("محاولة 2 فشلت:", e)

    # ─── محاولة 3: am start ───
    try:
        cmd = 'am start -a android.intent.action.VIEW -d "file://{}" -t "{}"'.format(filepath, mime)
        if os.system(cmd) == 0:
            print("✅ فُتح عبر am start")
            return True
    except Exception as e:
        print("محاولة 3 فشلت:", e)

    return False


def open_pdf(filepath):
    """للتوافق مع الكود القديم."""
    return open_report(filepath)


def open_last_report():
    """فتح آخر ملف تقرير (HTML أو PDF)."""
    if not os.path.exists(INVOICES_FOLDER):
        return False
    files = [f for f in os.listdir(INVOICES_FOLDER)
             if f.lower().endswith(('.pdf', '.html'))]
    if not files:
        return False
    files.sort(key=lambda f: os.path.getmtime(
        os.path.join(INVOICES_FOLDER, f)), reverse=True)
    return open_report(os.path.join(INVOICES_FOLDER, files[0]))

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