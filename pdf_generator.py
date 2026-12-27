# -*- coding: utf-8 -*-
"""
مولّد تقارير وفواتير - النبيل لخدمات الشحن والتخليص الجمركي
يُخرج ملفات HTML مطابقة لهوية التصميم (كحلي + ذهبي) قابلة للحفظ والطباعة كـ PDF على أندرويد
مع دعم تلقائي لـ reportlab إن وُجد (اختياري) + قراءة الإعدادات من قاعدة البيانات.
"""
import os
from datetime import datetime
from html import escape

from kivy.app import App

try:
    from reportlab.pdfgen import canvas  # noqa: F401
    HAS_REPORTLAB = True
except Exception:
    HAS_REPORTLAB = False


# ============ بيانات الشركة (قيم افتراضية احتياطية) ============
COMPANY_NAME_AR = "النبيل لخدمات الشحن والتخليص الجمركي"
COMPANY_NAME_AR_SHORT = "النبيل للشحن والتخليص"
COMPANY_NAME_AR_LINE1 = "النبيل لخدمات الشحن"
COMPANY_NAME_AR_LINE2 = "والتخليص الجمركي"
COMPANY_NAME_EN = "AL-NABEEL"
COMPANY_NAME_EN_SUB = "Shipping & Customs Clearance"
COMPANY_PHONE = "هاتف: 777400606  |  730200033"
COMPANY_PHONE_SHORT = "777400606 | 730200033"


# ============ مجلد حفظ الملفات ============
INVOICES_FOLDER = "/storage/emulated/0/الفواتير"


def _get_pdf_folder():
    folder = INVOICES_FOLDER
    try:
        os.makedirs(folder, exist_ok=True)
    except Exception:
        try:
            app = App.get_running_app()
            folder = os.path.join(app.user_data_dir, "PDFs") if app else "PDFs"
            os.makedirs(folder, exist_ok=True)
        except Exception:
            folder = "PDFs"
            os.makedirs(folder, exist_ok=True)
    return folder


PDF_FOLDER = _get_pdf_folder()


# ============ قراءة إعدادات الشركة من قاعدة البيانات ============
def _get_company_settings():
    try:
        import database as db
        s = db.get_all_settings()
        return {
            'name_ar': s.get('company_name_ar') or COMPANY_NAME_AR,
            'name_ar_short': s.get('company_name_ar_short') or COMPANY_NAME_AR_SHORT,
            'name_ar_line1': s.get('company_name_ar_line1') or COMPANY_NAME_AR_LINE1,
            'name_ar_line2': s.get('company_name_ar_line2') or COMPANY_NAME_AR_LINE2,
            'name_en': s.get('company_name_en') or COMPANY_NAME_EN,
            'name_en_sub': s.get('company_name_en_sub') or COMPANY_NAME_EN_SUB,
            'phone': s.get('company_phone') or COMPANY_PHONE,
            'phone_short': s.get('company_phone_short') or COMPANY_PHONE_SHORT,
            'phone1': s.get('company_phone_1') or '',     # 🆕
            'phone2': s.get('company_phone_2') or '',     # 🆕
            'logo_path': s.get('company_logo_path') or '',
        }
    except Exception as e:
        print("❌ _get_company_settings فشلت:", e)
        return {
            'name_ar': COMPANY_NAME_AR,
            'name_ar_short': COMPANY_NAME_AR_SHORT,
            'name_ar_line1': COMPANY_NAME_AR_LINE1,
            'name_ar_line2': COMPANY_NAME_AR_LINE2,
            'name_en': COMPANY_NAME_EN,
            'name_en_sub': COMPANY_NAME_EN_SUB,
            'phone': COMPANY_PHONE,
            'phone_short': COMPANY_PHONE_SHORT,
            'phone1': '',
            'phone2': '',
            'logo_path': '',
        }


# ============ دوال مساعدة ============
def _safe_opening(opening):
    """تحويل آمن لقيمة الرصيد الافتتاحي إلى float"""
    try:
        return float(opening) if opening is not None else 0.0
    except (TypeError, ValueError):
        return 0.0


def _fmt_num(v, default="—"):
    """تنسيق رقم بفواصل آلاف"""
    if v is None or v == "":
        return default
    try:
        return "{:,.2f}".format(float(v))
    except (TypeError, ValueError):
        return escape(str(v))


def _esc(v, default="—"):
    """تهريب نص للـ HTML مع افتراضي"""
    if v is None or v == "":
        return default
    return escape(str(v))


def _build_filepath(prefix, client_name=None, filename=None, ext=".html"):
    folder = _get_pdf_folder()
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if client_name:
            safe_name = str(client_name).replace(" ", "_")
            base = "{}_{}_{}".format(prefix, safe_name, timestamp)
        else:
            base = "{}_{}".format(prefix, timestamp)
    else:
        base = os.path.splitext(str(filename))[0]
    base = base.replace("/", "_").replace("\\", "_")
    return os.path.join(folder, base + ext)


# ============ قالب HTML العام ============
def _render_html_document(title, subtitle, body_html, landscape_mode=False):
    now_str = datetime.now().strftime("%Y-%m-%d  %H:%M")
    page_size = "A4 landscape" if landscape_mode else "A4 portrait"
    landscape_cls = " landscape" if landscape_mode else ""

    # ✅ قراءة الإعدادات من قاعدة البيانات
    cs = _get_company_settings()

    # ✅ استخراج رقمي الهاتف منفصلين من الحقل الكامل
    # الحقل الكامل مثلاً: "هاتف: 777400606  |  730200033"
    # نستخرج الأرقام فقط
    import re as _re
    raw_phone = cs.get('phone', '') or ''
    phones = _re.findall(r'\d{6,}', raw_phone)
    # ✅ استخدام الحقول المنفصلة للهاتف
    phone1 = (cs.get('phone1') or '').strip()
    phone2 = (cs.get('phone2') or '').strip()
    
    # احتياطي: إذا فارغة، حاول الـ regex من company_phone
    if not phone1 and not phone2:
        import re as _re
        raw_phone = cs.get('phone', '') or ''
        candidates = _re.findall(r'\d[\d\s\-]*\d', raw_phone)
        clean_nums = [_re.sub(r'\D', '', c) for c in candidates]
        clean_nums = [n for n in clean_nums if len(n) >= 4]
        phone1 = clean_nums[0] if len(clean_nums) > 0 else ''
        phone2 = clean_nums[1] if len(clean_nums) > 1 else ''
    
    print(f"📞 phone1={phone1!r}, phone2={phone2!r}")
    # ✅ الشعار: صورة مخصصة إن وُجدت، وإلا الدائرة الذهبية بحرف "ن"
    logo_path = cs.get('logo_path', '').strip()
    if logo_path and os.path.exists(logo_path):
        logo_url = "file://" + logo_path.replace("\\", "/")
        logo_html = (
            "<div class='logo' style='background:#FFFFFF; padding:0; "
            "overflow:hidden'>"
            "<img src='{url}' style='width:100%; height:100%; "
            "object-fit:cover; border-radius:50%' />"
            "</div>"
        ).format(url=escape(logo_url))
    else:
        logo_html = "<div class='logo'>ن</div>"

    return """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
  @page {{ size: {page_size}; margin: 9.88mm; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 0;
    background: #F8FAFC;
    color: #0F2C4C;
    font-family: "Tahoma", "Arial", "Segoe UI", sans-serif;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .toolbar {{
    position: sticky; top: 0; z-index: 10;
    display: flex; gap: 10px; justify-content: center;
    padding: 8px;
    background: #EEF2F7;
    border-bottom: 2px solid #C9A227;
  }}
  .btn {{
    background: #0F2C4C; color: #FFFFFF;
    border: 1px solid #C9A227;
    padding: 7px 18px; border-radius: 6px;
    font-size: 10pt; cursor: pointer; font-family: inherit;
  }}
  .btn:hover {{ background: #1a3f66; }}

  .sheet {{
    width: 210mm;
    min-height: 297mm;
    margin: 12px auto;
    background: #FFFFFF;
    border: 1px solid #B8C4D4;
    box-shadow: 0 4px 16px rgba(15, 44, 76, 0.08);
    position: relative;
  }}
  .sheet.landscape {{
    width: 297mm;
    min-height: 210mm;
  }}

  /* ===== رأس الصفحة ===== */
  .header {{
    background: #0F2C4C;
    color: #FFFFFF;
    height: 32mm;
    padding: 0 16px;
    border-bottom: 3px solid #C9A227;
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    align-items: center;
    gap: 12px;
  }}
  .header-right {{ text-align: right; line-height: 1.5; }}
  .header-right .ar1 {{ font-size: 12.75pt; font-weight: bold; color: #FFFFFF; }}
  .header-right .ar-phone {{ font-size: 8.25pt; color: #E8D9A8; }}
  .logo {{
    width: 46px; height: 46px; border-radius: 50%;
    background: #C9A227; color: #FFFFFF;
    border: 1.5px solid #E8D9A8;
    display: flex; align-items: center; justify-content: center;
    font-size: 16pt; font-weight: bold;
  }}
  .header-left {{ text-align: left; line-height: 1.5; }}
  .header-left .en1 {{ font-size: 11.25pt; font-weight: bold; color: #C9A227; }}
  .header-left .en-phone {{ font-size: 8.25pt; color: #E8D9A8; }}

  .title-bar {{
    background: #EEF2F7; color: #0F2C4C;
    height: 11.3mm;
    display: flex; align-items: center; justify-content: center;
    text-align: center;
    font-size: 13.5pt; font-weight: bold;
    border-top: 1px solid #C9A227;
    border-bottom: 1px solid #C9A227;
  }}

  .content {{ padding: 2.1mm 9.88mm 9.88mm; }}

  .info-card {{
    background: #EEF2F7;
    border: 1.2px solid #C9A227;
    border-right: 4px solid #C9A227;
    height: 25.4mm;
    padding: 2mm 14px;
    margin-top: 2.1mm;
    display: flex; flex-direction: column; justify-content: center;
  }}
  .info-top {{
    display: flex; justify-content: space-between;
    align-items: center;
    border-bottom: 0.6px solid #B8C4D4;
    padding-bottom: 4px; margin-bottom: 4px;
    gap: 10px;
  }}
  .info-top .lbl {{ font-size: 7.5pt; color: #5A6B7D; display: block; }}
  .info-top .val-client {{ font-size: 12.75pt; font-weight: bold; }}
  .info-top .val-inv {{ font-size: 11.25pt; font-weight: bold; }}
  .info-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 4px; text-align: center;
  }}
  .info-grid small {{
    display: block; color: #5A6B7D;
    font-size: 7.5pt;
  }}
  .info-grid span {{ font-size: 9.75pt; font-weight: bold; }}

  table {{
    width: 100%; border-collapse: collapse;
    margin-top: 1.4mm;
    font-size: 9pt;
  }}
  th {{
    background: #0F2C4C; color: #FFFFFF;
    height: 9.17mm;
    padding: 0 5px;
    border: 0.5px solid #C9A227;
    font-weight: bold;
  }}
  td {{
    height: 9.17mm;
    padding: 0 5px;
    border: 0.4px solid #D6DEE8;
    text-align: center; vertical-align: middle;
  }}
  tbody tr:nth-child(even) td {{ background: #EEF2F7; }}
  tbody tr:nth-child(odd) td {{ background: #F8FAFC; }}

  .drivers-table {{
    width: 100%; border-collapse: collapse;
    margin-top: 1.4mm; font-size: 9pt;
    border-top: 2px solid #0F2C4C;
  }}
  .drivers-table thead th {{
    background: #C9A227 !important;
    color: #0F2C4C !important;
    font-weight: bold; text-align: center;
    height: 9.17mm; padding: 0 5px;
    border: 0.8px solid #0F2C4C !important;
  }}
  .drivers-table td {{
    text-align: center; height: 9.17mm;
    padding: 0 5px;
    border: 0.4px solid #B8C4D4 !important;
    background: #F8FAFC;
  }}
  .drivers-table tbody tr:nth-child(even) td {{ background: #EEF2F7; }}

  tr.opening td {{
    background: #E8D9A8 !important;
    color: #C9A227 !important;
    font-weight: bold;
    border-top: 0.8px solid #C9A227;
  }}

  .total-box {{
    margin-top: 3.5mm;
    background: #0F2C4C; color: #FFFFFF;
    border: 1.2px solid #C9A227;
    border-top: 3px solid #C9A227;
    height: 14.8mm; padding: 0 18px;
    display: flex; justify-content: space-between; align-items: center;
    font-size: 11.25pt; gap: 10px;
  }}
  .total-box .lbl {{ color: #E8D9A8; }}
  .total-box .mid {{ color: #E8D9A8; font-size: 8.25pt; }}
  .total-box .total-amt {{ color: #FFFFFF; font-size: 16.5pt; font-weight: bold; }}

  .notes-wrapper {{
    display: grid;
    grid-template-columns: 24mm 1fr;
    margin-top: 2.8mm;
    min-height: 9.9mm;
    border: 0.6px solid #C9A227;
  }}
  .notes-label {{
    background: #C9A227; color: #0F2C4C;
    font-weight: bold; font-size: 9.75pt;
    display: flex; align-items: center; justify-content: center;
    padding: 0 4px;
  }}
  .notes-content {{
    background: #FFF9E6; padding: 4px 14px;
    font-size: 9pt; color: #0F2C4C;
    text-align: right; line-height: 1.6;
    display: flex; align-items: center;
  }}

  .summary-grid {{
    display: grid; grid-template-columns: repeat(3, 1fr);
    margin-top: 3.5mm;
    min-height: 20.5mm;
    background: #EEF2F7;
    border: 1.2px solid #C9A227;
    border-right: 3px solid #C9A227;
  }}
  .summary-card {{
    padding: 2mm 8px; text-align: center;
    border-left: 0.5px solid #B8C4D4;
    display: flex; flex-direction: column; justify-content: center;
  }}
  .summary-card:last-child {{ border-left: none; }}
  .summary-card small {{
    display: block; color: #5A6B7D;
    font-size: 8.25pt; margin-bottom: 4px;
  }}
  .summary-card strong {{ font-size: 11.25pt; }}

  .red {{ color: #C0392B !important; }}
  .green {{ color: #1E8449 !important; }}
  .gold {{ color: #C9A227 !important; }}
  .dark {{ color: #0F2C4C !important; }}

  .sig-grid {{
    display: flex; justify-content: space-around;
    margin-top: 26mm; text-align: center; gap: 20px;
  }}
  .sig-line {{
    width: 50mm;
    border-top: 1px solid #B8C4D4;
    padding-top: 2mm;
    color: #0F2C4C; font-size: 9pt;
  }}

  .footer {{
    border-top: 1px solid #C9A227;
    height: 14mm;
    padding: 0 16px;
    display: flex; justify-content: space-between; align-items: center;
    font-size: 7.5pt; color: #5A6B7D;
    background: #F8FAFC; gap: 10px;
  }}

  .cols-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 2mm; }}
  .col-panel table {{ font-size: 7.5pt; margin-top: 1mm; }}
  .col-panel th {{ height: 8mm; padding: 0 3px; font-size: 8.25pt; }}
  .col-panel td {{ height: 8mm; padding: 0 3px; font-size: 7.5pt; }}
  .scroll-x {{ overflow-x: auto; }}

  @media print {{
    .toolbar {{ display: none; }}
    .sheet {{ margin: 0; box-shadow: none; border: none;
              width: auto; min-height: auto; }}
    body {{ background: #FFFFFF; }}
    .scroll-x {{ overflow: visible; }}
  }}
</style>
</head>
<body>
  <div class="toolbar">
    <button class="btn" onclick="window.print()">🖨 طباعة / حفظ PDF</button>
  </div>
  <div class="sheet{landscape_cls}">
    <div class="header">
      <div class="header-right">
        <div class="ar1">{COMPANY_NAME_AR_LINE1}</div>
        <div class="ar-phone">{AR_PHONE_1}</div>
        <div class="ar-phone">{AR_PHONE_2}</div>
      </div>
      {logo_html}
      <div class="header-left">
        <div class="en1">{COMPANY_NAME_EN}</div>
        <div class="en-phone">{EN_PHONE_1}</div>
        <div class="en-phone">{EN_PHONE_2}</div>
      </div>
    </div>
    <div class="title-bar">{title}</div>
    <div class="content">
      {body_html}
    </div>
    <div class="footer">
      <span>{FOOTER_PHONES}</span>
      <span>{COMPANY_NAME_AR}</span>
      <span>تاريخ الطباعة: {now_str}</span>
    </div>
  </div>
</body>
</html>""".format(
        title=_esc(title, ""),
        page_size=page_size,
        landscape_cls=landscape_cls,
        COMPANY_NAME_AR=cs['name_ar'],
        COMPANY_NAME_AR_LINE1=cs['name_ar_line1'],
        COMPANY_NAME_AR_LINE2=cs['name_ar_line2'],
        COMPANY_NAME_EN=cs['name_en'],
        COMPANY_NAME_EN_SUB=cs['name_en_sub'],
        AR_PHONE_1=("هاتف: " + phone1) if phone1 else "",
        AR_PHONE_2=phone2,
        EN_PHONE_1=("Phone: " + phone1) if phone1 else "",
        EN_PHONE_2=phone2,
        FOOTER_PHONES=(
            "رقم الهاتف: {}  |  {}".format(phone1, phone2)
            if phone1 and phone2 else
            ("رقم الهاتف: " + phone1 if phone1 else "")
        ),
        logo_html=logo_html,
        body_html=body_html,
        now_str=now_str,
    )


def _save_html(filepath, html):
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html)
    return filepath


# ========================================================
#   1. الفاتورة
# ========================================================
def generate_invoice_pdf(invoice_data, client_name, filename=None):
    filepath = _build_filepath("فاتورة", client_name, filename, ".html")
    data = invoice_data or {}
    items = data.get("items") or []
    drivers = data.get("drivers") or []
    total = data.get("amount", 0) or 0
    notes = str(data.get("notes") or "").strip()

    rows_html = []
    if not items:
        rows_html.append(
            "<tr><td colspan='4' class='dark'>لا توجد عناصر</td></tr>"
        )
    for idx, item in enumerate(items, start=1):
        if isinstance(item, dict):
            desc = item.get("desc") or item.get("description") or ""
            amt = item.get("amount", 0) or 0
        elif isinstance(item, (tuple, list)):
            desc = item[0] if len(item) > 0 else ""
            amt = item[1] if len(item) > 1 else 0
        else:
            desc, amt = str(item), ""
        rows_html.append(
            "<tr>"
            "<td style='width:7%'>{}</td>"
            "<td style='text-align:center; width:48%'>{}</td>"
            "<td style='width:29%'></td>"
            "<td class='dark' style='font-weight:bold; width:16%'>{}</td>"
            "</tr>".format(idx, _esc(desc), _fmt_num(amt, ""))
        )

    drivers_html = ""
    if drivers:
        d_rows = []
        for drv in drivers:
            if isinstance(drv, dict):
                d_goods = drv.get("goods") or "—"
                d_name = drv.get("driver") or "—"
                d_plate = drv.get("plate") or "—"
            else:
                d_name = drv[0] if len(drv) > 0 else "—"
                d_plate = drv[1] if len(drv) > 1 else "—"
                d_goods = drv[2] if len(drv) > 2 else "—"
            d_rows.append(
                "<tr>"
                "<td style='width:52%'>{}</td>"
                "<td style='width:30%'>{}</td>"
                "<td style='width:18%'>{}</td>"
                "</tr>".format(
                    _esc(d_goods), _esc(d_name), _esc(d_plate)
                )
            )
        drivers_html = """
        <table class="drivers-table">
          <thead>
            <tr>
              <th>نوع البضاعة</th>
              <th>اسم السائق</th>
              <th>رقم اللوحة</th>
            </tr>
          </thead>
          <tbody>{}</tbody>
        </table>
        """.format("".join(d_rows))

    notes_html = ""
    if notes:
        max_chars = 100
        notes_lines = [notes[i:i + max_chars]
                       for i in range(0, len(notes), max_chars)]
        notes_content = "<br>".join(_esc(line) for line in notes_lines)
        notes_html = """
        <div class="notes-wrapper">
          <div class="notes-label">ملاحظات</div>
          <div class="notes-content">{}</div>
        </div>
        """.format(notes_content)

    body = """
      <div class="info-card">
        <div class="info-top">
          <div>
            <span class="lbl">العميل</span>
            <span class="val-client">{client}</span>
          </div>
          <div style="text-align:left">
            <span class="lbl">رقم الفاتورة</span>
            <span class="val-inv">{inv_no}</span>
          </div>
        </div>
        <div class="info-grid">
          <div><small>التاريخ</small><span>{date}</span></div>
          <div><small>رقم البيان</small><span>{stmt}</span></div>
          <div><small>المركز</small><span>{center}</span></div>
          <div><small>عدد القواطر</small><span>{qawakir}</span></div>
        </div>
      </div>

      <div class="scroll-x">
        <table>
          <thead>
            <tr>
              <th style="width:7%">م</th>
              <th style="width:48%">البيان / الوصف</th>
              <th style="width:29%">التفاصيل</th>
              <th style="width:16%">المبلغ</th>
            </tr>
          </thead>
          <tbody>{rows}</tbody>
        </table>
      </div>

      {drivers}

      <div class="total-box">
        <span class="lbl">الإجمالي الكلي</span>
        <span class="mid">فقط لا غير</span>
        <span class="total-amt">{total}</span>
      </div>

      {notes}
    """.format(
        client=_esc(client_name, "—"),
        inv_no=_esc(data.get("invoice_no"), "—"),
        date=_esc(data.get("date"), "—"),
        stmt=_esc(data.get("statement_no"), "—"),
        center=_esc(data.get("center_name"), "—"),
        qawakir=_esc(data.get("qawakir_count"), "—"),
        rows="".join(rows_html),
        drivers=drivers_html,
        total=_fmt_num(total, "0.00"),
        notes=notes_html,
    )

    html = _render_html_document(
        "فـاتــورة", None, body, landscape_mode=False
    )
    return _save_html(filepath, html)


# ========================================================
#   2. سند القبض
# ========================================================
def generate_receipt_pdf(receipt_data, client_name, filename=None):
    filepath = _build_filepath("سند_قبض", client_name, filename, ".html")
    data = receipt_data or {}
    amount = data.get("amount", 0) or 0
    notes_html = (
        "<p style='margin:4px 0'><strong>البيان:</strong> {}</p>".format(
            _esc(data.get("notes"))
        )
        if data.get("notes") else ""
    )

    body = """
      <div class="info-card" style="padding:14px 16px; font-size:14px; line-height:1.9">
        <p style="margin:4px 0"><strong>التاريخ:</strong> {date}</p>
        <p style="margin:4px 0"><strong>اسم العميل:</strong> <span style="font-size:16px; font-weight:bold">{client}</span></p>
        {notes}
      </div>
      <div class="total-box">
        <span class="lbl">المبلغ المستلم</span>
        <span class="mid">فقط لا غير</span>
        <span class="total-amt">{amount} ريال</span>
      </div>
      <div class="sig-grid">
        <div class="sig-line">توقيع المستلم</div>
        <div class="sig-line">توقيع أمين الصندوق</div>
      </div>
    """.format(
        date=_esc(data.get("date"), "—"),
        client=_esc(client_name, "—"),
        notes=notes_html,
        amount=_fmt_num(amount, "0.00"),
    )

    html = _render_html_document(
        "سـنـد قـبـض", None, body, landscape_mode=False
    )
    return _save_html(filepath, html)


# ========================================================
#   3. كشف حساب عميل
# ========================================================
def generate_statement_pdf(client_name, rows, total_invoices, total_receipts,
                            balance, period_text=None, filename=None,
                            opening=None, opening_year=None):
    filepath = _build_filepath("كشف_حساب", client_name, filename, ".html")
    opening_val = _safe_opening(opening)
    has_opening = abs(opening_val) > 0.001

    reordered_rows = []
    for row in (rows or []):
        if len(row) >= 7:
            date, doc_no, stmt_no, center, desc, amount, rtype = row[:7]
            reordered_rows.append(
                (date, doc_no, rtype, stmt_no, center, desc, amount)
            )
        else:
            reordered_rows.append(row)

    html_rows = []

    if has_opening:
        year_txt = str(opening_year) if opening_year else ""
        html_rows.append(
            "<tr class='opening'>"
            "<td>—</td>"
            "<td>—</td>"
            "<td>افتتاحي</td>"
            "<td>—</td>"
            "<td>—</td>"
            "<td style='text-align:right'>رصيد افتتاحي (سنة {})</td>"
            "<td>{}</td>"
            "</tr>".format(_esc(year_txt), _fmt_num(abs(opening_val)))
        )

    for row in reordered_rows:
        vals = list(row) + ["—"] * max(0, 7 - len(row))
        date, doc_no, rtype, stmt_no, center, desc, amount = vals[:7]
        cls = ("green" if "سند" in str(rtype or "")
               else "red" if "فاتورة" in str(rtype or "")
               else "dark")
        html_rows.append(
            "<tr>"
            "<td>{date}</td>"
            "<td>{doc}</td>"
            "<td class='{cls}' style='font-weight:bold'>{rtype}</td>"
            "<td>{stmt}</td>"
            "<td>{center}</td>"
            "<td style='text-align:right'>{desc}</td>"
            "<td class='dark' style='font-weight:bold'>{amount}</td>"
            "</tr>".format(
                date=_esc(date),
                doc=_esc(doc_no),
                cls=cls,
                rtype=_esc(rtype),
                stmt=_esc(stmt_no),
                center=_esc(center),
                desc=_esc(desc),
                amount=_fmt_num(amount),
            )
        )

    if balance > 0:
        status_txt = "عليكم: {}".format(_fmt_num(balance))
        status_cls = "red"
    elif balance < 0:
        status_txt = "لكم: {}".format(_fmt_num(abs(balance)))
        status_cls = "green"
    else:
        status_txt = "الحساب متوازن"
        status_cls = "dark"

    body = """
      <div class="scroll-x">
        <table>
          <thead>
            <tr>
              <th style="width:13%">التاريخ</th>
              <th style="width:15%">رقم المستند</th>
              <th style="width:11%">النوع</th>
              <th style="width:10%">رقم البيان</th>
              <th style="width:12%">المركز</th>
              <th style="width:27%">التفاصيل</th>
              <th style="width:12%">المبلغ</th>
            </tr>
          </thead>
          <tbody>{rows}</tbody>
        </table>
      </div>
      <div class="summary-grid">
        <div class="summary-card">
          <small>الرصيد النهائي</small>
          <strong class="{status_cls}">{status}</strong>
        </div>
        <div class="summary-card">
          <small>إجمالي السندات</small>
          <strong class="dark">{total_rec} ريال</strong>
        </div>
        <div class="summary-card">
          <small>إجمالي الفواتير</small>
          <strong class="dark">{total_inv} ريال</strong>
        </div>
      </div>
    """.format(
        rows="".join(html_rows) or "<tr><td colspan='7'>لا توجد حركات</td></tr>",
        total_inv=_fmt_num(total_invoices, "0.00"),
        total_rec=_fmt_num(total_receipts, "0.00"),
        status_cls=status_cls,
        status=status_txt,
    )

    html = _render_html_document(
        "كشف حساب عميل", None, body, landscape_mode=False
    )
    return _save_html(filepath, html)


# ========================================================
#   4. تقرير الأرصدة
# ========================================================
def generate_balances_pdf(report_data, filename=None):
    filepath = _build_filepath("تقرير_الأرصدة", None, filename, ".html")
    data = report_data or {}

    clients = data.get("clients_debit") or []
    debtors = data.get("debtors_debit") or []
    suppliers = data.get("suppliers_credit") or []

    def _calc_totals(entries, is_supplier=False):
        t_debit = 0.0
        t_credit = 0.0
        for _, bal in entries:
            if bal is None or bal == 0:
                continue
            try:
                bal = float(bal)
            except (TypeError, ValueError):
                continue
            if not is_supplier:
                if bal > 0:
                    t_debit += bal
                else:
                    t_credit += abs(bal)
            else:
                if bal > 0:
                    t_credit += bal
                else:
                    t_debit += abs(bal)
        return t_debit, t_credit

    def _section_panel(title, subtitle_lbl, entries, is_supplier=False):
        rows = []
        for entry in entries:
            name, bal = entry if len(entry) >= 2 else ("—", 0)
            try:
                bal_f = float(bal) if bal not in (None, "") else 0.0
            except (TypeError, ValueError):
                bal_f = 0.0
            if not is_supplier:
                debit_val = bal_f if bal_f > 0 else 0
                credit_val = abs(bal_f) if bal_f < 0 else 0
            else:
                debit_val = abs(bal_f) if bal_f < 0 else 0
                credit_val = bal_f if bal_f > 0 else 0
            rows.append(
                "<tr>"
                "<td style='text-align:right'>{name}</td>"
                "<td class='green'>{d}</td>"
                "<td class='red'>{c}</td>"
                "</tr>".format(
                    name=_esc(name),
                    d=_fmt_num(debit_val, "—") if debit_val else "—",
                    c=_fmt_num(credit_val, "—") if credit_val else "—",
                )
            )
        t_debit, t_credit = _calc_totals(entries, is_supplier)
        rows.append(
            "<tr class='opening'>"
            "<td>الإجمالي</td>"
            "<td class='green'>{}</td>"
            "<td class='red'>{}</td>"
            "</tr>".format(
                _fmt_num(t_debit, "0.00"),
                _fmt_num(t_credit, "0.00"),
            )
        )
        if not entries:
            rows.insert(0, "<tr><td colspan='3'>لا توجد بيانات</td></tr>")
        return """
        <div class="col-panel">
          <table>
            <thead>
              <tr>
                <th colspan="3" style="background:#0F2C4C;color:#fff">
                  {title}<br>
                  <small style="font-weight:normal; color:#E8D9A8">{sub_lbl}</small>
                </th>
              </tr>
              <tr>
                <th style="background:#EEF2F7;color:#0F2C4C">الاسم</th>
                <th style="background:#E8F5E9;color:#1E8449">مدين</th>
                <th style="background:#FFEBEE;color:#C0392B">دائن</th>
              </tr>
            </thead>
            <tbody>{rows}</tbody>
          </table>
        </div>
        """.format(
            title=_esc(title),
            sub_lbl=_esc(subtitle_lbl),
            rows="".join(rows),
        )

    panels_html = "".join([
        _section_panel("العملاء", "(لك عليهم)", clients, is_supplier=False),
        _section_panel("المدينون لي", "(ديون شخصية)", debtors, is_supplier=False),
        _section_panel("الموردون", "(عليّ لهم)", suppliers, is_supplier=True),
    ])

    total_li = data.get("total_li", 0) or 0
    total_ali = data.get("total_ali", 0) or 0
    net = data.get("net", 0) or 0
    try:
        net = float(net)
    except (TypeError, ValueError):
        net = 0.0

    if net > 0:
        net_label = "الصافي (لك)"
        net_cls = "green"
        net_val = net
    elif net < 0:
        net_label = "الصافي (عليك)"
        net_cls = "red"
        net_val = abs(net)
    else:
        net_label = "الصافي"
        net_cls = "dark"
        net_val = 0

    summary = """
      <div class="summary-grid">
        <div class="summary-card">
          <small>{net_label}</small>
          <strong class="{net_cls}">{net_val}</strong>
        </div>
        <div class="summary-card">
          <small>إجمالي عليّ</small>
          <strong class="red">{total_ali}</strong>
        </div>
        <div class="summary-card">
          <small>إجمالي لي</small>
          <strong class="green">{total_li}</strong>
        </div>
      </div>
    """.format(
        total_li=_fmt_num(total_li, "0.00"),
        total_ali=_fmt_num(total_ali, "0.00"),
        net_label=_esc(net_label),
        net_cls=net_cls,
        net_val=_fmt_num(net_val, "0.00"),
    )

    body = "<div class='cols-3'>{}</div>{}".format(panels_html, summary)

    html = _render_html_document(
        "تقرير الأرصدة", None, body, landscape_mode=True
    )
    return _save_html(filepath, html)


# ========================================================
#   5. كشف حساب مورد
# ========================================================
def generate_supplier_statement_pdf(supplier_name, rows,
                                     total_expenses, total_payments,
                                     balance, period_text=None,
                                     filename=None,
                                     opening=None, opening_year=None):
    filepath = _build_filepath("كشف_مورد", supplier_name, filename, ".html")
    opening_val = _safe_opening(opening)
    has_opening = abs(opening_val) > 0.001

    rows = list(rows or [])
    if has_opening:
        year_txt = str(opening_year) if opening_year else ""
        opening_row = (
            "—", "—", "افتتاحي",
            "رصيد افتتاحي (سنة {})".format(year_txt),
            opening_val if opening_val > 0 else 0,
            abs(opening_val) if opening_val < 0 else 0,
        )
        rows = [opening_row] + rows

    html_rows = []
    for idx, row in enumerate(rows):
        is_opening = has_opening and idx == 0
        vals = list(row) + ["—"] * max(0, 6 - len(row))
        date, doc_no, ttype, desc, debit, credit = vals[:6]

        tr_class = " class='opening'" if is_opening else ""
        cls_type = "gold" if is_opening else "dark"

        html_rows.append(
            "<tr{cls}>"
            "<td>{date}</td>"
            "<td>{doc}</td>"
            "<td class='{tcls}' style='font-weight:bold'>{ttype}</td>"
            "<td style='text-align:right'>{desc}</td>"
            "<td class='red' style='font-weight:bold'>{debit}</td>"
            "<td class='green' style='font-weight:bold'>{credit}</td>"
            "</tr>".format(
                cls=tr_class,
                date=_esc(date),
                doc=_esc(doc_no),
                tcls=cls_type,
                ttype=_esc(ttype),
                desc=_esc(desc),
                debit=_fmt_num(debit) if debit else "—",
                credit=_fmt_num(credit) if credit else "—",
            )
        )

    if balance > 0:
        status_txt = "عليك: {}".format(_fmt_num(balance))
        status_cls = "red"
    elif balance < 0:
        status_txt = "لك: {}".format(_fmt_num(abs(balance)))
        status_cls = "green"
    else:
        status_txt = "الحساب متوازن"
        status_cls = "dark"

    body = """
      <div class="scroll-x">
        <table>
          <thead>
            <tr>
              <th style="width:14%">التاريخ</th>
              <th style="width:16%">رقم المستند</th>
              <th style="width:14%">النوع</th>
              <th style="width:30%">البيان</th>
              <th style="width:13%">مدين (لك)</th>
              <th style="width:13%">دائن (عليك)</th>
            </tr>
          </thead>
          <tbody>{rows}</tbody>
        </table>
      </div>
      <div class="summary-grid">
        <div class="summary-card">
          <small>الرصيد</small>
          <strong class="{status_cls}">{status}</strong>
        </div>
        <div class="summary-card">
          <small>إجمالي المدفوع</small>
          <strong class="green">{total_pay} ريال</strong>
        </div>
        <div class="summary-card">
          <small>إجمالي المشتريات</small>
          <strong class="red">{total_exp} ريال</strong>
        </div>
      </div>
    """.format(
        rows="".join(html_rows) or "<tr><td colspan='6'>لا توجد حركات</td></tr>",
        total_exp=_fmt_num(total_expenses, "0.00"),
        total_pay=_fmt_num(total_payments, "0.00"),
        status_cls=status_cls,
        status=status_txt,
    )

    html = _render_html_document(
        "كشف حساب مورد", None, body, landscape_mode=False
    )
    return _save_html(filepath, html)


# ========================================================
#   6. كشف حساب مدين لي
# ========================================================
def generate_debtor_statement_pdf(debtor_name, rows,
                                    total_debit, total_credit,
                                    balance, period_text=None,
                                    filename=None,
                                    opening=None, opening_year=None):
    filepath = _build_filepath("كشف_مدين", debtor_name, filename, ".html")
    opening_val = _safe_opening(opening)
    has_opening = abs(opening_val) > 0.001

    rows = list(rows or [])
    if has_opening:
        year_txt = str(opening_year) if opening_year else ""
        opening_row = (
            "—", "—", "افتتاحي",
            "رصيد افتتاحي (سنة {})".format(year_txt),
            opening_val if opening_val > 0 else 0,
            abs(opening_val) if opening_val < 0 else 0,
        )
        rows = [opening_row] + rows

    html_rows = []
    for idx, row in enumerate(rows):
        is_opening = has_opening and idx == 0
        vals = list(row) + ["—"] * max(0, 6 - len(row))
        date, doc_no, ttype, desc, debit, credit = vals[:6]

        tr_class = " class='opening'" if is_opening else ""
        cls_type = "gold" if is_opening else "dark"

        html_rows.append(
            "<tr{cls}>"
            "<td>{date}</td>"
            "<td>{doc}</td>"
            "<td class='{tcls}' style='font-weight:bold'>{ttype}</td>"
            "<td style='text-align:right'>{desc}</td>"
            "<td class='red' style='font-weight:bold'>{debit}</td>"
            "<td class='green' style='font-weight:bold'>{credit}</td>"
            "</tr>".format(
                cls=tr_class,
                date=_esc(date),
                doc=_esc(doc_no),
                tcls=cls_type,
                ttype=_esc(ttype),
                desc=_esc(desc),
                debit=_fmt_num(debit) if debit else "—",
                credit=_fmt_num(credit) if credit else "—",
            )
        )

    if balance > 0:
        status_txt = "مدين: {}".format(_fmt_num(balance))
        status_cls = "red"
    elif balance < 0:
        status_txt = "دائن: {}".format(_fmt_num(abs(balance)))
        status_cls = "green"
    else:
        status_txt = "الحساب متوازن"
        status_cls = "dark"

    body = """
      <div class="scroll-x">
        <table>
          <thead>
            <tr>
              <th style="width:14%">التاريخ</th>
              <th style="width:16%">رقم المستند</th>
              <th style="width:14%">النوع</th>
              <th style="width:30%">البيان</th>
              <th style="width:13%">مدين (قرض)</th>
              <th style="width:13%">دائن (سداد)</th>
            </tr>
          </thead>
          <tbody>{rows}</tbody>
        </table>
      </div>
      <div class="summary-grid">
        <div class="summary-card">
          <small>الرصيد</small>
          <strong class="{status_cls}">{status}</strong>
        </div>
        <div class="summary-card">
          <small>إجمالي السداد</small>
          <strong class="green">{total_cred} ريال</strong>
        </div>
        <div class="summary-card">
          <small>إجمالي القروض</small>
          <strong class="red">{total_deb} ريال</strong>
        </div>
      </div>
    """.format(
        rows="".join(html_rows) or "<tr><td colspan='6'>لا توجد حركات</td></tr>",
        total_deb=_fmt_num(total_debit, "0.00"),
        total_cred=_fmt_num(total_credit, "0.00"),
        status_cls=status_cls,
        status=status_txt,
    )

    html = _render_html_document(
        "كشف حساب مدين لي", None, body, landscape_mode=False
    )
    return _save_html(filepath, html)