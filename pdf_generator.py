# -*- coding: utf-8 -*-
"""
مولّد تقارير وفواتير - النبيل لخدمات الشحن والتخليص الجمركي
يُخرج ملفات HTML مطابقة لهوية التصميم (كحلي + ذهبي) قابلة للحفظ والطباعة كـ PDF على أندرويد
مع دعم تلقائي لـ reportlab إن وُجد (اختياري).

نفس واجهة الدوال الأصلية:
    generate_invoice_pdf
    generate_receipt_pdf
    generate_statement_pdf
    generate_balances_pdf
    generate_supplier_statement_pdf
    generate_debtor_statement_pdf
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


# ============ بيانات الشركة ============
COMPANY_NAME_AR = "النبيل لخدمات الشحن والتخليص الجمركي"
COMPANY_NAME_AR_SHORT = "النبيل للشحن والتخليص"
COMPANY_NAME_AR_LINE1 = "النبيل لخدمات الشحن"
COMPANY_NAME_AR_LINE2 = "والتخليص الجمركي"
COMPANY_NAME_EN = "AL-NABEEL"
COMPANY_NAME_EN_SUB = "Shipping & Customs Clearance"
COMPANY_PHONE = "هاتف: 777400606  |  730200033"
COMPANY_PHONE_SHORT = "777400606 | 730200033"


# ============ مجلد حفظ الملفات ============
# ============ مجلد حفظ الملفات (موحد) ============
INVOICES_FOLDER = "/storage/emulated/0/الفواتير"


def _get_pdf_folder():
    """مسار موحد يظهر في مدير الملفات."""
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


# احسب مساراً افتراضياً للتوافق
PDF_FOLDER = _get_pdf_folder()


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
    folder = _get_pdf_folder()   # ← مهم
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
    max_w = "1120px" if landscape_mode else "820px"

    return """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
  @page {{ size: {page_size}; margin: 10mm; }}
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
    padding: 10px;
    background: #EEF2F7;
    border-bottom: 2px solid #C9A227;
  }}
  .btn {{
    background: #0F2C4C; color: #FFFFFF;
    border: 1px solid #C9A227;
    padding: 8px 18px; border-radius: 6px;
    font-size: 14px; cursor: pointer;
    font-family: inherit;
  }}
  .btn:hover {{ background: #1a3f66; }}
  .sheet {{
    max-width: {max_w};
    margin: 14px auto;
    background: #FFFFFF;
    border: 1px solid #B8C4D4;
    box-shadow: 0 4px 16px rgba(15, 44, 76, 0.08);
  }}
  .header {{
    background: #0F2C4C;
    color: #FFFFFF;
    padding: 14px 18px;
    border-bottom: 4px solid #C9A227;
    display: flex; align-items: center; justify-content: space-between;
    gap: 12px;
  }}
  .brand-ar {{ font-size: 17px; font-weight: bold; line-height: 1.3; }}
  .brand-sub {{ font-size: 12px; color: #E8D9A8; margin-top: 2px; }}
  .logo {{
    width: 46px; height: 46px; border-radius: 50%;
    background: #C9A227; color: #FFFFFF;
    border: 2px solid #E8D9A8;
    display: flex; align-items: center; justify-content: center;
    font-size: 22px; font-weight: bold; flex-shrink: 0;
  }}
  .brand-en {{
    text-align: left; color: #C9A227;
    font-weight: bold; font-size: 15px;
  }}
  .brand-en span {{ display: block; color: #E8D9A8; font-size: 11px; font-weight: normal; }}
  .title-bar {{
    background: #EEF2F7; color: #0F2C4C;
    text-align: center; padding: 8px 14px;
    font-size: 18px; font-weight: bold;
    border-bottom: 2px solid #C9A227;
  }}
  .subtitle-bar {{
    background: #FFFFFF; color: #5A6B7D;
    text-align: center; padding: 4px 14px;
    font-size: 13px; border-bottom: 1px solid #D6DEE8;
  }}
  .content {{ padding: 14px 18px 22px; }}
  .info-card {{
    background: #EEF2F7;
    border: 1.5px solid #C9A227;
    border-right: 5px solid #C9A227;
    padding: 10px 14px;
    margin-bottom: 14px;
    border-radius: 2px;
  }}
  .info-top {{
    display: flex; justify-content: space-between;
    border-bottom: 1px solid #B8C4D4;
    padding-bottom: 8px; margin-bottom: 8px;
    font-size: 15px; gap: 10px;
  }}
  .info-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px; text-align: center; font-size: 13px;
  }}
  .info-grid small {{ display: block; color: #5A6B7D; margin-bottom: 2px; font-size: 11px; }}
  table {{
    width: 100%; border-collapse: collapse;
    margin-top: 8px; font-size: 13px;
  }}
  th {{
    background: #0F2C4C; color: #FFFFFF;
    padding: 8px 6px;
    border: 1px solid #C9A227;
    font-weight: bold;
  }}
  td {{
    padding: 7px 6px;
    border: 1px solid #D6DEE8;
    text-align: center;
    vertical-align: middle;
  }}
  tbody tr:nth-child(even) td {{ background: #EEF2F7; }}
  tbody tr:nth-child(odd) td {{ background: #F8FAFC; }}
  tr.sec-hdr td, tr.sec-hdr th {{
    background: #C9A227; color: #0F2C4C; font-weight: bold;
  }}
  tr.opening td {{
    background: #E8D9A8 !important;
    color: #0F2C4C;
    font-weight: bold;
  }}
  tr.opening td:last-child {{ color: #C9A227; }}
  .total-box {{
    margin-top: 12px;
    background: #0F2C4C; color: #FFFFFF;
    border: 2px solid #C9A227;
    padding: 12px 18px;
    display: flex; justify-content: space-between; align-items: center;
    font-size: 16px; gap: 10px;
  }}
  .total-amt {{ color: #E8D9A8; font-size: 24px; font-weight: bold; }}
  .notes-box {{
    margin-top: 10px;
    background: #FFF9E6;
    border: 1px solid #C9A227;
    padding: 10px 14px;
    font-size: 13px;
    border-right: 4px solid #C9A227;
  }}
  .summary-grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px; margin-top: 14px; text-align: center;
  }}
  .summary-card {{
    background: #EEF2F7;
    border: 1.5px solid #C9A227;
    border-top: 3px solid #C9A227;
    padding: 10px; border-radius: 2px;
  }}
  .summary-card small {{ display: block; color: #5A6B7D; margin-bottom: 4px; }}
  .summary-card strong {{ font-size: 16px; }}
  .red {{ color: #C0392B !important; }}
  .green {{ color: #1E8449 !important; }}
  .gold {{ color: #C9A227 !important; }}
  .dark {{ color: #0F2C4C !important; }}
  .sig-grid {{
    display: flex; justify-content: space-around;
    margin-top: 40px; text-align: center; gap: 20px;
  }}
  .sig-line {{
    width: 200px;
    border-top: 1px solid #B8C4D4;
    padding-top: 8px;
    color: #0F2C4C;
    font-size: 13px;
  }}
  .footer {{
    border-top: 2px solid #C9A227;
    padding: 10px 18px;
    display: flex; justify-content: space-between;
    font-size: 11px; color: #5A6B7D;
    background: #F8FAFC;
    gap: 10px;
  }}
  .cols-3 {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
  }}
  .col-panel {{ font-size: 11px; }}
  .col-panel table {{ font-size: 11px; margin-top: 4px; }}
  .col-panel th, .col-panel td {{ padding: 5px 4px; }}
  .scroll-x {{ overflow-x: auto; }}
  @media print {{
    .toolbar {{ display: none; }}
    .sheet {{ margin: 0; box-shadow: none; border: none; max-width: none; }}
    body {{ background: #FFFFFF; }}
    .scroll-x {{ overflow: visible; }}
  }}
</style>
</head>
<body>
  <div class="toolbar">
    <button class="btn" onclick="window.print()">🖨 طباعة / حفظ PDF</button>
  </div>
  <div class="sheet">
    <div class="header">
      <div>
        <div class="brand-ar">{COMPANY_NAME_AR}</div>
        <div class="brand-sub">{subtitle}</div>
      </div>
      <div class="logo">ن</div>
      <div class="brand-en">{COMPANY_NAME_EN}<span>{COMPANY_NAME_EN_SUB}</span></div>
    </div>
    <div class="title-bar">{title}</div>
    {subtitle_bar}
    <div class="content">
      {body_html}
    </div>
    <div class="footer">
      <span>{COMPANY_NAME_AR}</span>
      <span>{COMPANY_PHONE}</span>
      <span>تاريخ الطباعة: {now_str}</span>
    </div>
  </div>
</body>
</html>""".format(
        title=_esc(title, ""),
        subtitle=_esc(subtitle, ""),
        page_size=page_size,
        max_w=max_w,
        COMPANY_NAME_AR=COMPANY_NAME_AR,
        COMPANY_NAME_EN=COMPANY_NAME_EN,
        COMPANY_NAME_EN_SUB=COMPANY_NAME_EN_SUB,
        COMPANY_PHONE=COMPANY_PHONE,
        subtitle_bar="",  # العنوان الفرعي موجود بالفعل في الرأس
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

    # ─── صفوف العناصر ───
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
            "<td>{}</td>"
            "<td style='text-align:right'>{}</td>"
            "<td></td>"
            "<td class='dark' style='font-weight:bold'>{}</td>"
            "</tr>".format(idx, _esc(desc), _fmt_num(amt, ""))
        )

    # ─── جدول السائقين ───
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
                "<tr><td>{}</td><td>{}</td><td>{}</td></tr>".format(
                    _esc(d_goods), _esc(d_name), _esc(d_plate)
                )
            )
        drivers_html = (
            "<table style='margin-top:14px'>"
            "<thead><tr class='sec-hdr'>"
            "<th>نوع البضاعة</th><th>اسم السائق</th><th>رقم اللوحة</th>"
            "</tr></thead>"
            "<tbody>{}</tbody>"
            "</table>".format("".join(d_rows))
        )

    # ─── الملاحظات ───
    notes_html = (
        "<div class='notes-box'><strong>ملاحظات:</strong> {}</div>".format(
            _esc(notes)
        )
        if notes else ""
    )

    body = """
      <div class="info-card">
        <div class="info-top">
          <div><strong>العميل:</strong> {client}</div>
          <div><strong>رقم الفاتورة:</strong> {inv_no}</div>
        </div>
        <div class="info-grid">
          <div><small>التاريخ</small>{date}</div>
          <div><small>رقم البيان</small>{stmt}</div>
          <div><small>المركز</small>{center}</div>
          <div><small>عدد القواطر</small>{qawakir}</div>
        </div>
      </div>
      <div class="scroll-x">
        <table>
          <thead><tr>
            <th style="width:8%">م</th>
            <th style="width:48%">البيان / الوصف</th>
            <th style="width:28%">التفاصيل</th>
            <th style="width:16%">المبلغ</th>
          </tr></thead>
          <tbody>{rows}</tbody>
        </table>
      </div>
      {drivers}
      <div class="total-box">
        <span>الإجمالي الكلي</span>
        <span>فقط لا غير</span>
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
        "فـاتــورة", client_name or "—", body, landscape_mode=False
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
        "<p style='margin-top:8px'><strong>البيان:</strong> {}</p>".format(
            _esc(data.get("notes"))
        )
        if data.get("notes") else ""
    )

    body = """
      <div class="info-card" style="padding:16px 18px; font-size:15px">
        <p style="margin:6px 0"><strong>التاريخ:</strong> {date}</p>
        <p style="margin:6px 0"><strong>اسم العميل:</strong> {client}</p>
        {notes}
      </div>
      <div class="total-box">
        <span>المبلغ المستلم</span>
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
        "سـنـد قـبـض", client_name or "—", body, landscape_mode=False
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

    # إعادة ترتيب الأعمدة: (date, doc_no, type, stmt_no, center, desc, amount)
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
            "<td>—</td><td>—</td><td>افتتاحي</td><td>—</td><td>—</td>"
            "<td style='text-align:right'>رصيد افتتاحي (سنة {})</td>"
            "<td>{}</td>"
            "</tr>".format(
                _esc(year_txt), _fmt_num(abs(opening_val))
            )
        )

    for row in reordered_rows:
        vals = list(row) + ["—"] * max(0, 7 - len(row))
        date, doc_no, rtype, stmt_no, center, desc, amount = vals[:7]
        if "سند" in str(rtype or ""):
            cls = "green"
        elif "فاتورة" in str(rtype or ""):
            cls = "red"
        else:
            cls = "dark"
        amount_txt = _fmt_num(amount)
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
                amount=amount_txt,
            )
        )

    # ─── ملخص ───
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
              <th style="width:11%">التاريخ</th>
              <th style="width:13%">رقم المستند</th>
              <th style="width:9%">النوع</th>
              <th style="width:9%">رقم البيان</th>
              <th style="width:11%">المركز</th>
              <th style="width:33%">التفاصيل</th>
              <th style="width:14%">المبلغ</th>
            </tr>
          </thead>
          <tbody>{rows}</tbody>
        </table>
      </div>
      <div class="summary-grid">
        <div class="summary-card">
          <small>إجمالي الفواتير</small>
          <strong class="red">{total_inv} ريال</strong>
        </div>
        <div class="summary-card">
          <small>إجمالي السندات</small>
          <strong class="green">{total_rec} ريال</strong>
        </div>
        <div class="summary-card">
          <small>الرصيد النهائي</small>
          <strong class="{status_cls}">{status}</strong>
        </div>
      </div>
    """.format(
        rows="".join(html_rows) or "<tr><td colspan='7'>لا توجد حركات</td></tr>",
        total_inv=_fmt_num(total_invoices, "0.00"),
        total_rec=_fmt_num(total_receipts, "0.00"),
        status_cls=status_cls,
        status=status_txt,
    )

    subtitle = client_name or "—"
    if period_text:
        subtitle += "  |  " + str(period_text)

    html = _render_html_document(
        "كشف حساب عميل", subtitle, body, landscape_mode=False
    )
    return _save_html(filepath, html)


# ========================================================
#   4. تقرير الأرصدة
# ========================================================
def generate_balances_pdf(report_data, filename=None):
    filepath = _build_filepath("تقرير_الأرصدة", None, filename, ".html")
    data = report_data or {}

    # ─── العملاء (لك عليهم) ───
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

        # صف الإجمالي
        rows.append(
            "<tr class='sec-hdr'>"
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
              <tr class="sec-hdr">
                <th colspan="3">
                  {title}<br>
                  <small style="font-weight:normal; color:#0F2C4C">{sub_lbl}</small>
                </th>
              </tr>
              <tr>
                <th>الاسم</th>
                <th class="green" style="color:#1E8449; background:#E8F5E9">مدين</th>
                <th class="red" style="color:#C0392B; background:#FFEBEE">دائن</th>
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

    # ─── الملخص السفلي ───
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
          <small>إجمالي لي</small>
          <strong class="green">{total_li}</strong>
        </div>
        <div class="summary-card">
          <small>إجمالي عليّ</small>
          <strong class="red">{total_ali}</strong>
        </div>
        <div class="summary-card">
          <small>{net_label}</small>
          <strong class="{net_cls}">{net_val}</strong>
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
        "تقرير الأرصدة",
        datetime.now().strftime("%Y-%m-%d"),
        body,
        landscape_mode=True,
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

    # ترتيب الصفوف: (date, doc_no, ttype, desc, debit, credit)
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

        # الألوان
        if is_opening:
            debit_txt = _fmt_num(debit) if debit else "—"
            credit_txt = _fmt_num(credit) if credit else "—"
            cls_type = "gold"
        else:
            debit_txt = _fmt_num(debit) if debit else "—"
            credit_txt = _fmt_num(credit) if credit else "—"
            cls_type = "dark"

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
                debit=debit_txt,
                credit=credit_txt,
            )
        )

    # ─── ملخص ───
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
              <th style="width:13%">التاريخ</th>
              <th style="width:14%">رقم المستند</th>
              <th style="width:12%">النوع</th>
              <th style="width:31%">البيان</th>
              <th style="width:15%">مدين (لك)</th>
              <th style="width:15%">دائن (عليك)</th>
            </tr>
          </thead>
          <tbody>{rows}</tbody>
        </table>
      </div>
      <div class="summary-grid">
        <div class="summary-card">
          <small>إجمالي المشتريات</small>
          <strong class="red">{total_exp} ريال</strong>
        </div>
        <div class="summary-card">
          <small>إجمالي المدفوع</small>
          <strong class="green">{total_pay} ريال</strong>
        </div>
        <div class="summary-card">
          <small>الرصيد</small>
          <strong class="{status_cls}">{status}</strong>
        </div>
      </div>
    """.format(
        rows="".join(html_rows) or "<tr><td colspan='6'>لا توجد حركات</td></tr>",
        total_exp=_fmt_num(total_expenses, "0.00"),
        total_pay=_fmt_num(total_payments, "0.00"),
        status_cls=status_cls,
        status=status_txt,
    )

    subtitle = supplier_name or "—"
    if period_text:
        subtitle += "  |  " + str(period_text)

    html = _render_html_document(
        "كشف حساب مورد", subtitle, body, landscape_mode=False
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

    # ─── ملخص ───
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
              <th style="width:13%">التاريخ</th>
              <th style="width:14%">رقم المستند</th>
              <th style="width:12%">النوع</th>
              <th style="width:31%">البيان</th>
              <th style="width:15%">مدين (قرض)</th>
              <th style="width:15%">دائن (سداد)</th>
            </tr>
          </thead>
          <tbody>{rows}</tbody>
        </table>
      </div>
      <div class="summary-grid">
        <div class="summary-card">
          <small>إجمالي القروض</small>
          <strong class="red">{total_deb} ريال</strong>
        </div>
        <div class="summary-card">
          <small>إجمالي السداد</small>
          <strong class="green">{total_cred} ريال</strong>
        </div>
        <div class="summary-card">
          <small>الرصيد</small>
          <strong class="{status_cls}">{status}</strong>
        </div>
      </div>
    """.format(
        rows="".join(html_rows) or "<tr><td colspan='6'>لا توجد حركات</td></tr>",
        total_deb=_fmt_num(total_debit, "0.00"),
        total_cred=_fmt_num(total_credit, "0.00"),
        status_cls=status_cls,
        status=status_txt,
    )

    subtitle = debtor_name or "—"
    if period_text:
        subtitle += "  |  " + str(period_text)

    html = _render_html_document(
        "كشف حساب مدين لي", subtitle, body, landscape_mode=False
    )
    return _save_html(filepath, html)
