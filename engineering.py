#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
أداة تعديل محاضر شركة شمال الدلتا لتوزيع الكهرباء
- شاشة باسورد للبرنامج (محلية في الـ Registry)
- شاشة تسجيل دخول للموقع (SITE_USER + SITE_PASS)
- إصلاح مشكلة قلب النص العربي عند السليكت
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import shutil, os, sys, subprocess, zipfile, re, datetime
import urllib.request, urllib.parse, urllib.error
import http.cookiejar
import threading
import json

# ═══════════════════════════════════════════════
SCRIPT_DIR    = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DOCX = os.path.join(SCRIPT_DIR, "عام.docx")
TEMPLATE_DOC  = os.path.join(SCRIPT_DIR, "عام.doc")

LOGIN_URL   = "http://192.168.0.170:8080/thefts/login"
SEARCH_BASE = "http://192.168.0.170:8080/thefts/general-manager-report/"

# هتتعبى من شاشة الدخول
SITE_USER = ""
SITE_PASS = ""

# باسورد البرنامج المحلي
DEFAULT_PASSWORD = "20202021"
REG_PATH = r"SOFTWARE\استعلام_الهندسة"
REG_KEY  = "app_password"

# Session مع Cookies
cookie_jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookie_jar))
opener.addheaders = [("User-Agent", "Mozilla/5.0")]
urllib.request.install_opener(opener)

site_logged_in = [False]



# ═══════════════════════════════════════════════
#  ثيم الواجهة
# ═══════════════════════════════════════════════
BG        = "#0f1923"
PANEL     = "#162030"
CARD      = "#1c2b3a"
BORDER    = "#2a3f55"
ACCENT    = "#00bfff"
ACCENT2   = "#0080aa"
TEXT      = "#dce8f0"
MUTED     = "#6a8a9e"
BTN_UNSEL = "#1c2b3a"
SUCCESS   = "#00c853"
WARNING   = "#ffab00"
ERROR_CLR = "#ff5252"

F_TITLE  = ("Tahoma", 13, "bold")
F_LABEL  = ("Tahoma", 10, "bold")
F_ENTRY  = ("Tahoma", 10)
F_BTN    = ("Tahoma", 10, "bold")
F_SMALL  = ("Tahoma", 9)


# ═══════════════════════════════════════════════
#  تنظيف علامات BIDI الخفية
#  (دي اللي بتخلي النص يتقلب لما تعمل سليكت)
# ═══════════════════════════════════════════════
_BIDI_CHARS = [
    '\u200e', '\u200f',                                  # LRM, RLM
    '\u202a', '\u202b', '\u202c', '\u202d', '\u202e',    # LRE, RLE, PDF, LRO, RLO
    '\u2066', '\u2067', '\u2068', '\u2069',              # LRI, RLI, FSI, PDI
    '\ufeff',                                            # BOM
]


def clean_bidi(text):
    """يشيل علامات BIDI الخفية من النص الجاي من الويب.
    دي السبب اللي بيخلي الكلام يتقلب لما تعمل سليكت."""
    if not text:
        return text
    text = str(text)
    for ch in _BIDI_CHARS:
        text = text.replace(ch, '')
    return text.strip()



# ═══════════════════════════════════════════════
#  Registry Password (باسورد البرنامج المحلي)
# ═══════════════════════════════════════════════
def load_password():
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH)
        val, _ = winreg.QueryValueEx(key, REG_KEY)
        winreg.CloseKey(key)
        return val if val else DEFAULT_PASSWORD
    except:
        return DEFAULT_PASSWORD


def save_password(pw):
    try:
        import winreg
        key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG_PATH)
        winreg.SetValueEx(key, REG_KEY, 0, winreg.REG_SZ, pw)
        winreg.CloseKey(key)
    except Exception as e:
        messagebox.showerror("خطأ", f"تعذر حفظ كلمة المرور:\n{e}")


CURRENT_PASSWORD = [load_password()]


def open_change_password(parent):
    win = tk.Toplevel(parent)
    win.title("تغيير كلمة المرور")
    win.geometry("380x320")
    win.resizable(False, False)
    win.configure(bg=ACCENT)
    win.grab_set()
    win.update_idletasks()
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    win.geometry(f"380x320+{(sw-380)//2}+{(sh-320)//2}")

    inner = tk.Frame(win, bg=BG)
    inner.place(x=4, y=4, width=372, height=312)

    tk.Label(inner, text="🔑  تغيير كلمة المرور", bg=BG, fg=TEXT,
             font=("Tahoma", 13, "bold")).place(x=0, y=14, width=372)


    tk.Label(inner, text="كلمة المرور الحالية", bg=BG, fg=MUTED,
             font=F_SMALL, anchor="e").place(x=10, y=58, width=352)
    old_var = tk.StringVar()
    old_entry = tk.Entry(inner, textvariable=old_var, show="●",
                         font=F_ENTRY, bd=0, relief="flat",
                         fg=TEXT, bg=CARD, insertbackground=ACCENT,
                         highlightthickness=1, highlightbackground=BORDER,
                         highlightcolor=ACCENT, justify="center")
    old_entry.place(x=30, y=78, width=312, height=34)
    old_entry.focus_set()

    tk.Label(inner, text="كلمة المرور الجديدة", bg=BG, fg=MUTED,
             font=F_SMALL, anchor="e").place(x=10, y=123, width=352)
    new_var = tk.StringVar()
    new_entry = tk.Entry(inner, textvariable=new_var, show="●",
                         font=F_ENTRY, bd=0, relief="flat",
                         fg=TEXT, bg=CARD, insertbackground=ACCENT,
                         highlightthickness=1, highlightbackground=BORDER,
                         highlightcolor=ACCENT, justify="center")
    new_entry.place(x=30, y=143, width=312, height=34)

    tk.Label(inner, text="تأكيد كلمة المرور الجديدة", bg=BG, fg=MUTED,
             font=F_SMALL, anchor="e").place(x=10, y=188, width=352)
    confirm_var = tk.StringVar()
    confirm_entry = tk.Entry(inner, textvariable=confirm_var, show="●",
                             font=F_ENTRY, bd=0, relief="flat",
                             fg=TEXT, bg=CARD, insertbackground=ACCENT,
                             highlightthickness=1, highlightbackground=BORDER,
                             highlightcolor=ACCENT, justify="center")
    confirm_entry.place(x=30, y=208, width=312, height=34)

    msg_var = tk.StringVar(value="")
    msg_label = tk.Label(inner, textvariable=msg_var, bg=BG, fg=ERROR_CLR,
                         font=F_SMALL)
    msg_label.place(x=0, y=252, width=372)


    def do_change(event=None):
        old = old_var.get()
        new = new_var.get().strip()
        confirm = confirm_var.get().strip()
        if old != CURRENT_PASSWORD[0]:
            msg_var.set("❌ كلمة المرور الحالية غلط")
            old_var.set("")
            old_entry.focus_set()
            return
        if not new:
            msg_var.set("❌ كلمة المرور الجديدة فاضية")
            new_entry.focus_set()
            return
        if new != confirm:
            msg_var.set("❌ كلمة المرور مش متطابقة")
            confirm_var.set("")
            confirm_entry.focus_set()
            return
        CURRENT_PASSWORD[0] = new
        save_password(new)
        msg_label.configure(fg=SUCCESS)
        msg_var.set("✅ تم تغيير كلمة المرور بنجاح")
        win.after(1200, win.destroy)

    confirm_entry.bind("<Return>", do_change)
    tk.Button(inner, text="حفظ كلمة المرور الجديدة", font=F_BTN,
              bg=ACCENT, fg="#000000", relief="flat", activebackground=ACCENT2,
              cursor="hand2", command=do_change).place(x=30, y=272, width=312, height=34)


# ═══════════════════════════════════════════════
#  شاشة باسورد البرنامج المحلي
# ═══════════════════════════════════════════════
def show_app_password():
    login = tk.Tk()
    login.title("الدخول للبرنامج")
    login.geometry("360x300")
    login.resizable(False, False)
    login.configure(bg=ACCENT)
    login.update_idletasks()
    sw = login.winfo_screenwidth()
    sh = login.winfo_screenheight()
    login.geometry(f"360x300+{(sw-360)//2}+{(sh-300)//2}")

    inner = tk.Frame(login, bg=BG)
    inner.place(x=4, y=4, width=352, height=292)


    tk.Label(inner, text="🔒  استعلام الهندسة", bg=BG, fg=ACCENT,
             font=("Tahoma", 14, "bold")).place(x=0, y=18, width=352)
    tk.Label(inner, text="أدخل كلمة مرور البرنامج للمتابعة", bg=BG, fg=MUTED,
             font=F_SMALL).place(x=0, y=52, width=352)

    pw_var = tk.StringVar()
    pw_entry = tk.Entry(inner, textvariable=pw_var, show="●",
                        font=("Tahoma", 13), bd=0, relief="flat",
                        fg=TEXT, bg=CARD, insertbackground=ACCENT,
                        highlightthickness=1, highlightbackground=BORDER,
                        highlightcolor=ACCENT, justify="center")
    pw_entry.place(x=30, y=82, width=292, height=36)
    pw_entry.focus_set()

    msg_var = tk.StringVar(value="")
    tk.Label(inner, textvariable=msg_var, bg=BG, fg=ERROR_CLR,
             font=F_SMALL).place(x=0, y=126, width=352)

    authenticated = [False]

    def check_password(event=None):
        if pw_var.get() == CURRENT_PASSWORD[0]:
            authenticated[0] = True
            login.destroy()
        else:
            msg_var.set("❌ كلمة المرور غلط، حاول تاني")
            pw_var.set("")
            pw_entry.focus_set()

    pw_entry.bind("<Return>", check_password)

    tk.Button(inner, text="دخول", font=F_BTN,
              bg=ACCENT, fg="#000000", relief="flat", activebackground=ACCENT2,
              cursor="hand2", command=check_password).place(x=30, y=148, width=292, height=36)

    tk.Frame(inner, bg=BORDER).place(x=30, y=200, width=292, height=1)

    tk.Button(inner, text="🔑  تغيير كلمة المرور", font=F_SMALL,
              bg=CARD, fg=MUTED, relief="flat", activebackground=BORDER,
              cursor="hand2",
              command=lambda: open_change_password(login)).place(
        x=30, y=212, width=292, height=34)

    login.protocol("WM_DELETE_WINDOW", login.destroy)
    login.mainloop()
    return authenticated[0]



# ═══════════════════════════════════════════════
#  تسجيل الدخول للموقع
# ═══════════════════════════════════════════════
def site_login(username=None, password=None):
    """يحاول تسجيل دخول للموقع.
    بيرجع True لو نجح، False لو الباسورد غلط."""
    if username is None:
        username = SITE_USER
    if password is None:
        password = SITE_PASS

    try:
        req = urllib.request.Request(
            LOGIN_URL,
            headers={"User-Agent": "Mozilla/5.0", "Referer": LOGIN_URL}
        )
        resp = opener.open(req, timeout=10)
        html = resp.read().decode("utf-8", errors="replace")

        # CSRF
        csrf_token = ""
        csrf_match = re.search(r'name=["\']_token["\']\s+value=["\']([^"\']+)', html)
        if not csrf_match:
            csrf_match = re.search(r'value=["\']([^"\']+)["\']\s+name=["\']_token["\']', html)
        if csrf_match:
            csrf_token = csrf_match.group(1)

        login_data = {"user_name": username, "password": password}
        if csrf_token:
            login_data["_token"] = csrf_token

        data_encoded = urllib.parse.urlencode(login_data).encode("utf-8")
        login_req = urllib.request.Request(
            LOGIN_URL,
            data=data_encoded,
            method="POST",
            headers={
                "User-Agent": "Mozilla/5.0",
                "Content-Type": "application/x-www-form-urlencoded",
                "Referer": LOGIN_URL,
                "Origin": "http://192.168.0.170:8080"
            }
        )
        resp2 = opener.open(login_req, timeout=10)
        final_url = resp2.geturl()
        final_html = resp2.read().decode("utf-8", errors="replace")


        # التحقق من نجاح الدخول
        lower_html = final_html.lower()
        is_login_page = (
            "/login" in final_url
            or 'name="user_name"' in final_html
            or "name='user_name'" in final_html
            or "invalid" in lower_html
            or "incorrect" in lower_html
        )

        if is_login_page:
            site_logged_in[0] = False
            return False

        site_logged_in[0] = True
        return True

    except Exception as e:
        print("LOGIN ERROR:", e)
        site_logged_in[0] = False
        return False


# ═══════════════════════════════════════════════
#  شاشة تسجيل الدخول للموقع
# ═══════════════════════════════════════════════
def show_site_login():
    """يطلب SITE_USER و SITE_PASS، ويرجع True لو الدخول نجح."""
    global SITE_USER, SITE_PASS

    login = tk.Tk()
    login.title("تسجيل الدخول للموقع")
    login.geometry("400x370")
    login.resizable(False, False)
    login.configure(bg=ACCENT)
    login.update_idletasks()
    sw = login.winfo_screenwidth()
    sh = login.winfo_screenheight()
    login.geometry(f"400x370+{(sw-400)//2}+{(sh-370)//2}")

    inner = tk.Frame(login, bg=BG)
    inner.place(x=4, y=4, width=392, height=362)

    tk.Label(inner, text="🔒  تسجيل الدخول للموقع", bg=BG, fg=ACCENT,
             font=("Tahoma", 14, "bold")).place(x=0, y=18, width=392)
    tk.Label(inner, text="أدخل بيانات الدخول لموقع الشركة", bg=BG, fg=MUTED,
             font=F_SMALL).place(x=0, y=52, width=392)


    tk.Label(inner, text="اسم المستخدم", bg=BG, fg=MUTED,
             font=F_SMALL, anchor="e").place(x=20, y=82, width=352)
    user_var = tk.StringVar()
    user_entry = tk.Entry(inner, textvariable=user_var,
                          font=F_ENTRY, bd=0, relief="flat",
                          fg=TEXT, bg=CARD, insertbackground=ACCENT,
                          highlightthickness=1, highlightbackground=BORDER,
                          highlightcolor=ACCENT, justify="center")
    user_entry.place(x=30, y=104, width=332, height=34)
    user_entry.focus_set()

    tk.Label(inner, text="كلمة المرور", bg=BG, fg=MUTED,
             font=F_SMALL, anchor="e").place(x=20, y=146, width=352)
    pass_var = tk.StringVar()
    pass_entry = tk.Entry(inner, textvariable=pass_var, show="●",
                          font=F_ENTRY, bd=0, relief="flat",
                          fg=TEXT, bg=CARD, insertbackground=ACCENT,
                          highlightthickness=1, highlightbackground=BORDER,
                          highlightcolor=ACCENT, justify="center")
    pass_entry.place(x=30, y=168, width=332, height=34)

    msg_var = tk.StringVar(value="")
    msg_label = tk.Label(inner, textvariable=msg_var, bg=BG, fg=ERROR_CLR,
                         font=F_SMALL)
    msg_label.place(x=0, y=212, width=392)

    authenticated = [False]

    def do_login(event=None):
        u = user_var.get().strip()
        p = pass_var.get()
        if not u or not p:
            msg_label.configure(fg=ERROR_CLR)
            msg_var.set("❌ من فضلك ادخل اسم المستخدم وكلمة المرور")
            return

        login_btn.config(state="disabled", text="جاري التحقق...")
        msg_label.configure(fg=WARNING)
        msg_var.set("⏳ جاري تسجيل الدخول...")
        login.update()


        def do_check():
            ok = site_login(u, p)
            login.after(0, lambda: finish_check(ok, u, p))

        def finish_check(ok, u, p):
            global SITE_USER, SITE_PASS
            if ok:
                SITE_USER = u
                SITE_PASS = p
                authenticated[0] = True
                msg_label.configure(fg=SUCCESS)
                msg_var.set("✅ تم تسجيل الدخول بنجاح")
                login.after(500, login.destroy)
            else:
                msg_label.configure(fg=ERROR_CLR)
                msg_var.set("❌ اسم المستخدم أو كلمة المرور غلط")
                pass_var.set("")
                pass_entry.focus_set()
                login_btn.config(state="normal", text="دخول")

        threading.Thread(target=do_check, daemon=True).start()

    user_entry.bind("<Return>", lambda e: pass_entry.focus_set())
    pass_entry.bind("<Return>", do_login)

    login_btn = tk.Button(inner, text="دخول", font=F_BTN,
                          bg=ACCENT, fg="#000000", relief="flat",
                          activebackground=ACCENT2, cursor="hand2",
                          command=do_login)
    login_btn.place(x=30, y=240, width=332, height=38)

    tk.Label(inner, text="السيرفر: 192.168.0.170:8080",
             bg=BG, fg=MUTED, font=("Tahoma", 8)).place(x=0, y=295, width=392)

    login.protocol("WM_DELETE_WINDOW", login.destroy)
    login.mainloop()
    return authenticated[0]



# ═══════════════════════════════════════════════
#  جلب بيانات المحضر من الموقع
# ═══════════════════════════════════════════════
def fetch_report_data(case_num):
    """يجلب بيانات المحضر ويرجع dict نظيف من علامات BIDI."""
    url = SEARCH_BASE + str(case_num)

    if not site_logged_in[0]:
        ok = site_login()
        if not ok:
            return None, "فشل تسجيل الدخول للسيرفر"

    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0", "Referer": LOGIN_URL}
        )
        resp = opener.open(req, timeout=10)
        html = resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        return None, f"فشل تحميل الصفحة: {e}"

    m = re.search(r':report="(\{.*?\})">', html, re.DOTALL)
    if not m:
        m = re.search(r':report="(\{.*?\})"\s', html, re.DOTALL)
    if not m:
        return None, "لم يتم العثور على بيانات المحضر في الصفحة"

    raw = m.group(1)
    raw = raw.replace("&quot;", '"')
    raw = raw.replace("&amp;", "&")
    raw = raw.replace("&#039;", "'")
    raw = raw.replace("&lt;", "<")
    raw = raw.replace("&gt;", ">")

    try:
        report = json.loads(raw)
    except Exception as e:
        return None, f"خطأ في قراءة البيانات: {e}"

    data = {}


    # 1552 = اسم الهندسة
    dept = report.get("department", {})
    if dept and dept.get("department_name"):
        name_1552 = dept["department_name"]
        for word in ["مدينة", "مدينه", "قرية", "قريه", "ناحية", "ناحيه",
                     "مركز", "حي", "منطقة", "منطقه"]:
            name_1552 = name_1552.replace(word, "")
        name_1552 = re.sub(r'[0-9٠-٩]', '', name_1552)
        name_1552 = re.sub(r'\s+', ' ', name_1552).strip()
        data["1552"] = clean_bidi(name_1552)

    # 1553 = اسم المواطن
    if report.get("client_name"):
        data["1553"] = clean_bidi(report["client_name"])

    # 1554 = محل الإقامة
    if report.get("address"):
        data["1554"] = clean_bidi(report["address"])

    # 1556 = وصف المكان
    place = report.get("place_description", {})
    floor = report.get("floor", {})
    parts_1556 = []
    if place and place.get("describtion_name"):
        parts_1556.append(place["describtion_name"])
    if floor and floor.get("name"):
        parts_1556.append(floor["name"])
    if parts_1556:
        data["1556"] = clean_bidi(" ".join(parts_1556))

    # 1555 = نوع المحضر
    rtype = report.get("report_type", {})
    if rtype and rtype.get("report_name"):
        name = rtype["report_name"]
        if "شرطة" in name:
            data["1555"] = "شرطة"
        else:
            data["1555"] = "ضبطية"

    # التاريخ
    reg_date = report.get("created_at", "")
    if reg_date:
        reg_date = reg_date.split(" ")[0].strip()
        parts = reg_date.split("-")
        if len(parts) == 3:
            data["this year"] = parts[0]
            data["month"]     = parts[1].zfill(2)
            data["day"]       = parts[2].zfill(2)
            try:
                data["lost year"] = str(int(parts[0]) - 1)
            except:
                pass

    return data, None



# ═══════════════════════════════════════════════
#  منطق الملف
# ═══════════════════════════════════════════════
def get_template():
    if os.path.exists(TEMPLATE_DOCX): return TEMPLATE_DOCX, False
    if os.path.exists(TEMPLATE_DOC):  return TEMPLATE_DOC,  True
    return None, False


def convert_doc(doc_path):
    out_dir = os.path.dirname(os.path.abspath(doc_path))
    for exe in ["soffice", "libreoffice",
                r"C:\Program Files\LibreOffice\program\soffice.exe",
                r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"]:
        try:
            subprocess.run([exe, "--headless", "--convert-to", "docx",
                            "--outdir", out_dir, doc_path],
                           capture_output=True, timeout=90)
            out = os.path.splitext(doc_path)[0] + ".docx"
            if os.path.exists(out):
                return out
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
    return None


def replace_in_docx(template, output, reps):
    shutil.copy2(template, output)
    with zipfile.ZipFile(output, 'r') as z:
        files = {n: z.read(n) for n in z.namelist()}
    xml = files["word/document.xml"].decode("utf-8")
    for old, new in reps.items():
        if old:
            xml = xml.replace(old, new)
    files["word/document.xml"] = xml.encode("utf-8")
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, d in files.items():
            z.writestr(n, d)


def get_unique_path(folder, name):
    base = os.path.join(folder, f"{name}.docx")
    if not os.path.exists(base):
        return base
    counter = 1
    while True:
        candidate = os.path.join(folder, f"{name}{counter}.docx")
        if not os.path.exists(candidate):
            return candidate
        counter += 1



# ═══════════════════════════════════════════════
#  التطبيق الرئيسي
# ═══════════════════════════════════════════════
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("استعلام الهندسة ⚡")
        self.configure(bg=BG)
        self.resizable(True, True)
        self.template_path = None
        self.save_dir      = tk.StringVar(value=SCRIPT_DIR)
        self.report_type   = tk.StringVar(value="")
        self.entries       = {}
        self._btns         = {}

        # ملحوظة: شيلنا option_add('*Entry.justify', 'right')
        # لأنه كان بيتعارض مع الـ RTL

        self._check_template()
        if self.template_path:
            self._build()
            self.update_idletasks()
            h = min(self.winfo_reqheight() + 10, 760)
            self.geometry(f"640x{h}")

        # حالة الاتصال بالموقع
        if site_logged_in[0]:
            self.after(100, lambda: self.status.set(f"✅ متصل بالموقع كـ {SITE_USER}"))
        else:
            self.after(100, lambda: self.status.set("⚠️ غير متصل بالموقع"))

    def _check_template(self):
        tpl, needs = get_template()
        if not tpl:
            messagebox.showerror("قالب مفقود",
                "لم يُعثر على عام.docx أو عام.doc\n"
                "ضعه في نفس مجلد البرنامج.")
            self.destroy()
            return
        if needs:
            self.title("⏳ جاري التحويل...")
            self.update()
            docx = convert_doc(tpl)
            if docx:
                self.template_path = docx
                self.title("استعلام الهندسة ⚡")
            else:
                messagebox.showerror("خطأ في التحويل",
                    "تعذّر تحويل عام.doc\n"
                    "افتحه في Word واحفظه كـ .docx")
                self.destroy()
        else:
            self.template_path = tpl



    def _build(self):
        tk.Frame(self, bg=ACCENT, height=3).pack(fill="x")

        hdr = tk.Frame(self, bg=PANEL, pady=7)
        hdr.pack(fill="x")
        tk.Label(hdr, text="⚡  استعلام الهندسة",
                 font=F_TITLE, bg=PANEL, fg=ACCENT).pack()
        tk.Label(hdr, text="شركة شمال الدلتا لتوزيع الكهرباء",
                 font=F_SMALL, bg=PANEL, fg=MUTED).pack()
        tk.Label(hdr, text="by ابراهيم الشربيني",
                 font=("Tahoma", 9), bg=PANEL, fg=ACCENT).pack(pady=(4, 0))

        # سطر جلب البيانات
        fetch_row = tk.Frame(self, bg=PANEL, pady=6)
        fetch_row.pack(fill="x", padx=14, pady=(4, 0))

        tk.Label(fetch_row, text="رقم المحضر", font=F_LABEL,
                 bg=PANEL, fg=TEXT).pack(side="right", padx=(4, 0))

        self.case_var = tk.StringVar()
        case_entry = tk.Entry(fetch_row, textvariable=self.case_var,
                              font=F_ENTRY, bg=CARD, fg=TEXT,
                              insertbackground=ACCENT,
                              relief="flat", bd=0,
                              highlightthickness=1,
                              highlightbackground=BORDER,
                              highlightcolor=ACCENT,
                              justify="center", width=14)
        case_entry.pack(side="right", ipady=6, padx=(0, 6))
        case_entry.bind("<Return>", lambda e: self._fetch_data())

        self.fetch_btn = tk.Button(
            fetch_row, text="📥 جلب البيانات",
            font=F_BTN, bg=ACCENT, fg="#000000",
            activebackground=ACCENT2, activeforeground="#fff",
            relief="flat", bd=0, padx=14, pady=5,
            cursor="hand2", command=self._fetch_data
        )
        self.fetch_btn.pack(side="right", padx=(0, 6))

        self.fetch_status = tk.StringVar(value="")
        tk.Label(fetch_row, textvariable=self.fetch_status,
                 font=F_SMALL, bg=PANEL, fg=WARNING).pack(side="left")

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=14, pady=4)

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=14, pady=4)


        fields = [
            ("اسم الهندسة",    "1552"),
            ("اسم المواطن",    "1553"),
            ("محل الإقامة",    "1554"),
            ("وصف المكان",     "1556"),
        ]
        for lbl, key in fields:
            self._text_row(body, lbl, key)

        self._date_row(body)
        self._text_row(body, "السنة السابقة", "lost year")
        self._toggle_row(body)
        self._dir_row(body)
        self._btn_bar()

    # ── جلب البيانات من الموقع ──
    def _fetch_data(self):
        case_num = self.case_var.get().strip()
        if not case_num:
            messagebox.showwarning("تنبيه", "من فضلك أدخل رقم المحضر")
            return

        self.fetch_btn.config(state="disabled", text="⏳ جاري الجلب...")
        self.fetch_status.set("جاري الاتصال بالموقع...")

        def do_fetch():
            data, err = fetch_report_data(case_num)
            self.after(0, lambda: self._on_fetch_done(data, err))

        threading.Thread(target=do_fetch, daemon=True).start()

    def _on_fetch_done(self, data, err):
        self.fetch_btn.config(state="normal", text="📥 جلب البيانات")

        if err:
            self.fetch_status.set(f"❌ {err}")
            messagebox.showerror("خطأ في الجلب", err)
            return

        if not data:
            self.fetch_status.set("⚠️ لم يتم العثور على بيانات")
            return

        # ملء الحقول مع تنظيف علامات BIDI
        filled = 0
        for key, val in data.items():
            if key in self.entries and val:
                clean_val = clean_bidi(str(val))
                self.entries[key].set(clean_val)
                filled += 1
                if key == "1555":
                    self._pick_type(clean_val)

        if filled > 0:
            self.fetch_status.set(f"✅ تم جلب {filled} حقل بنجاح")
        else:
            self.fetch_status.set("⚠️ البيانات موجودة لكن تحتاج مراجعة")



    # ── صف حقل نصي ──
    # ملحوظة: استخدمنا tk.Entry بدل ttk.Entry عشان ttk بيلخبط الـ RTL
    def _text_row(self, parent, label, key):
        outer = tk.Frame(parent, bg=BG)
        outer.pack(fill="x", pady=3)
        outer.columnconfigure(0, weight=1)

        tk.Label(outer, text=label, font=F_LABEL, bg=BG, fg=TEXT,
                 width=12, anchor="e").grid(row=0, column=1, sticky="e", padx=(4, 0))

        var = tk.StringVar(value="")
        ent = tk.Entry(outer, textvariable=var,
                       font=F_ENTRY, bg=CARD, fg=TEXT,
                       insertbackground=ACCENT,
                       relief="flat", bd=0,
                       highlightthickness=1,
                       highlightbackground=BORDER,
                       highlightcolor=ACCENT,
                       justify="right")
        ent.grid(row=0, column=0, sticky="ew", padx=(0, 4), ipady=6)
        self.entries[key] = var

    def _date_row(self, parent):
        outer = tk.Frame(parent, bg=BG)
        outer.pack(fill="x", pady=3)
        outer.columnconfigure(0, weight=1)

        tk.Label(outer, text="التاريخ", font=F_LABEL, bg=BG, fg=TEXT,
                 width=12, anchor="e").grid(row=0, column=1, sticky="e", padx=(4, 0))

        inner = tk.Frame(outer, bg=BG)
        inner.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        inner.columnconfigure(0, weight=3)
        inner.columnconfigure(2, weight=2)
        inner.columnconfigure(4, weight=1)

        date_fields = [
            ("السنة الحالية", "this year", 0),
            ("الشهر",         "month",     2),
            ("اليوم",         "day",       4),
        ]


        for lbl, key, col in date_fields:
            sub = tk.Frame(inner, bg=BG)
            sub.grid(row=0, column=col, sticky="ew",
                     padx=(0, 4) if col < 4 else (0, 0))
            tk.Label(sub, text=lbl, font=("Tahoma", 8), bg=BG, fg=MUTED,
                     anchor="e").pack(fill="x")
            var = tk.StringVar(value="")
            tk.Entry(sub, textvariable=var, font=F_ENTRY,
                     bg=CARD, fg=TEXT, insertbackground=ACCENT,
                     relief="flat", bd=0,
                     highlightthickness=1,
                     highlightbackground=BORDER,
                     highlightcolor=ACCENT,
                     justify="center").pack(fill="x", ipady=6)
            self.entries[key] = var

        for sep_col in [1, 3]:
            tk.Label(inner, text="/", font=F_LABEL, bg=BG, fg=MUTED).grid(
                row=0, column=sep_col, padx=2)

    def _toggle_row(self, parent):
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", pady=(4, 2))
        row.columnconfigure(0, weight=1)

        tk.Label(row, text="نوع المحضر", font=F_LABEL, bg=BG, fg=TEXT,
                 width=12, anchor="e").grid(row=0, column=1, sticky="e", padx=(4, 0))

        bf = tk.Frame(row, bg=BG)
        bf.grid(row=0, column=0, sticky="e", padx=(0, 4))

        for opt in ["ضبطية", "شرطة"]:
            b = tk.Button(
                bf, text=f"  {opt}  ", font=F_BTN,
                bg=BTN_UNSEL, fg=MUTED,
                activebackground=ACCENT2, activeforeground="#fff",
                relief="flat", bd=0, padx=16, pady=6,
                cursor="hand2",
                command=lambda o=opt: self._pick_type(o)
            )
            b.pack(side="right", padx=(6, 0))
            self._btns[opt] = b

        self.entries["1555"] = self.report_type



    def _pick_type(self, opt):
        self.report_type.set(opt)
        for name, btn in self._btns.items():
            if name == opt:
                btn.config(bg=ACCENT, fg="#000000")
            else:
                btn.config(bg=BTN_UNSEL, fg=MUTED)

    def _dir_row(self, parent):
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", pady=(6, 2))
        row.columnconfigure(0, weight=1)

        tk.Label(row, text="مجلد الحفظ", font=F_LABEL, bg=BG, fg=TEXT,
                 width=12, anchor="e").grid(row=0, column=1, sticky="e", padx=(4, 0))

        inner = tk.Frame(row, bg=BG)
        inner.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        inner.columnconfigure(0, weight=1)

        tk.Entry(inner, textvariable=self.save_dir, font=F_SMALL,
                 bg=CARD, fg=MUTED, insertbackground=ACCENT,
                 relief="flat", bd=0,
                 highlightthickness=1,
                 highlightbackground=BORDER,
                 highlightcolor=ACCENT,
                 state="readonly",
                 justify="right"
                 ).grid(row=0, column=0, sticky="ew", ipady=6)

        tk.Button(inner, text="📂", font=("Tahoma", 11),
                  bg=CARD, fg=ACCENT,
                  activebackground=BORDER, activeforeground=ACCENT,
                  relief="flat", bd=0, padx=10, pady=3,
                  cursor="hand2", command=self._pick_dir
                  ).grid(row=0, column=1, padx=(4, 0))



    def _btn_bar(self):
        sep = tk.Frame(self, bg=BORDER, height=1)
        sep.pack(fill="x", padx=14)

        bar = tk.Frame(self, bg=PANEL, pady=8)
        bar.pack(fill="x", padx=14)

        self.status = tk.StringVar(value="جاهز ✔")
        tk.Label(bar, textvariable=self.status,
                 font=F_SMALL, bg=PANEL, fg=MUTED, anchor="w"
                 ).pack(side="left")

        tk.Button(bar, text="💾  حفظ",
                  font=F_BTN, bg=ACCENT, fg="#000000",
                  activebackground=ACCENT2, activeforeground="#fff",
                  relief="flat", bd=0, padx=20, pady=7,
                  cursor="hand2", command=self.save
                  ).pack(side="right", padx=(8, 0))

        tk.Button(bar, text="مسح 🗑",
                  font=F_BTN, bg=CARD, fg=MUTED,
                  activebackground=BORDER, activeforeground=TEXT,
                  relief="flat", bd=0, padx=16, pady=7,
                  cursor="hand2", command=self.clear
                  ).pack(side="right")

        tk.Button(bar, text="🔑 كلمة المرور",
                  font=F_SMALL, bg=CARD, fg=MUTED,
                  activebackground=BORDER, activeforeground=TEXT,
                  relief="flat", bd=0, padx=10, pady=7,
                  cursor="hand2",
                  command=lambda: open_change_password(self)
                  ).pack(side="right", padx=(0, 8))

    def _pick_dir(self):
        d = filedialog.askdirectory(
            initialdir=self.save_dir.get(),
            title="اختر مجلد الحفظ"
        )
        if d:
            self.save_dir.set(d)



    def clear(self):
        for key, var in self.entries.items():
            if key == "1555":
                self.report_type.set("")
                for b in self._btns.values():
                    b.config(bg=BTN_UNSEL, fg=MUTED)
            else:
                var.set("")
        self.case_var.set("")
        self.fetch_status.set("")
        self.status.set("تم المسح.")

    def save(self):
        RLM = "‏"
        # تنظيف BIDI من القيم قبل الحفظ
        vals = {k: clean_bidi(v.get()).strip().lstrip(RLM)
                for k, v in self.entries.items()}

        required = {
            "1552": "اسم الهندسة",
            "1553": "اسم المواطن",
            "1554": "محل الإقامة",
            "1556": "وصف المكان",
            "month": "الشهر",
            "this year": "السنة الحالية",
            "lost year": "السنة السابقة",
            "day": "اليوم",
            "1555": "نوع المحضر",
        }
        missing = [name for key, name in required.items() if not vals.get(key)]
        if missing:
            missing_str = "\n".join(f"• {m}" for m in missing)
            messagebox.showerror(
                "خانات فاضية ❌",
                f"من فضلك اكمل الخانات الآتية قبل الحفظ:\n\n{missing_str}"
            )
            return

        reps = {
            "1552":      vals["1552"],
            "1553":      vals["1553"],
            "1554":      vals["1554"],
            "1555":      vals["1555"],
            "1556":      vals["1556"],
            "month":     vals["month"],
            "this year": vals["this year"],
            "lost year": vals["lost year"],
            "day":       vals["day"],
        }



        safe = re.sub(r'[\\/*?:"<>|]', "_", vals["1553"])
        out  = get_unique_path(self.save_dir.get(), safe)
        out_name = os.path.basename(out)

        try:
            replace_in_docx(self.template_path, out, reps)
            self.status.set(f"✅  {out_name}")
            if messagebox.askyesno("نجح الحفظ",
                                   f"تم إنشاء الملف:\n{out}\n\nفتح الآن؟"):
                self._open(out)
        except Exception as e:
            self.status.set("❌  خطأ في الحفظ")
            messagebox.showerror("خطأ", str(e))

    def _open(self, path):
        try:
            if sys.platform == "win32":
                os.startfile(path)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception:
            messagebox.showinfo("الملف جاهز", f"المسار:\n{path}")


# ═══════════════════════════════════════════════
#  Entry Point
# ═══════════════════════════════════════════════
if __name__ == "__main__":
    # 1) شاشة باسورد البرنامج المحلي
    if not show_app_password():
        sys.exit(0)

    # 2) شاشة تسجيل الدخول للموقع (يتجرب لحد ما الدخول ينجح)
    if not show_site_login():
        sys.exit(0)

    # 3) فتح البرنامج الرئيسي
    App().mainloop()
