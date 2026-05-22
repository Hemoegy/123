import tkinter as tk
from tkinter import messagebox
import urllib.request
import urllib.parse
import urllib.error
import http.cookiejar
import os
import tempfile
import threading
import webbrowser
from PIL import Image, ImageTk
from html.parser import HTMLParser
import io
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

# ===== Session مع Cookies =====
cookie_jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookie_jar))
opener.addheaders = [("User-Agent", "Mozilla/5.0")]
urllib.request.install_opener(opener)

AUTO_PREFIX  = "http://192.168.0.170:8080/thefts/public/images"
SEARCH_BASE  = "http://192.168.0.170:8080/thefts/general-manager-report/"
PRICING_BASE = "http://192.168.0.170:8080/thefts/report-printing-pricing/"
LOGIN_URL    = "http://192.168.0.170:8080/thefts/login"

# هتتعبى من شاشة الدخول
SITE_USER = ""
SITE_PASS = ""

IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp")
PAGE_TIMEOUT = 7
IMAGE_TIMEOUT = 5
THUMB_WORKERS = 8

last_clipboard = ""
site_logged_in = [False]

DEFAULT_PASSWORD = "20202021"


# ===== Registry Password (باسورد البرنامج المحلي) =====
REG_PATH = r"SOFTWARE\ضبطية_قضائية"
REG_KEY  = "app_password"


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
    win.configure(bg="#ea580c")
    win.grab_set()
    win.update_idletasks()
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    win.geometry(f"380x320+{(sw-380)//2}+{(sh-320)//2}")

    inner = tk.Frame(win, bg="#ffffff")
    inner.place(x=4, y=4, width=372, height=312)

    tk.Label(inner, text="🔑  تغيير كلمة المرور", bg="#ffffff", fg="#1a1a1a",
             font=("Segoe UI", 13, "bold"), anchor="center").place(x=0, y=14, width=372)

    tk.Label(inner, text="كلمة المرور الحالية", bg="#ffffff", fg="#555",
             font=("Segoe UI", 9), anchor="e").place(x=10, y=58, width=352)
    old_var = tk.StringVar()
    old_entry = tk.Entry(inner, textvariable=old_var, show="●",
                         font=("Segoe UI", 12), bd=1, relief="solid",
                         fg="#1a1a1a", bg="#f9f9f9", justify="center")
    old_entry.place(x=30, y=78, width=312, height=34)
    old_entry.focus_set()

    tk.Label(inner, text="كلمة المرور الجديدة", bg="#ffffff", fg="#555",
             font=("Segoe UI", 9), anchor="e").place(x=10, y=123, width=352)
    new_var = tk.StringVar()
    new_entry = tk.Entry(inner, textvariable=new_var, show="●",
                         font=("Segoe UI", 12), bd=1, relief="solid",
                         fg="#1a1a1a", bg="#f9f9f9", justify="center")
    new_entry.place(x=30, y=143, width=312, height=34)

    tk.Label(inner, text="تأكيد كلمة المرور الجديدة", bg="#ffffff", fg="#555",
             font=("Segoe UI", 9), anchor="e").place(x=10, y=188, width=352)
    confirm_var = tk.StringVar()
    confirm_entry = tk.Entry(inner, textvariable=confirm_var, show="●",
                             font=("Segoe UI", 12), bd=1, relief="solid",
                             fg="#1a1a1a", bg="#f9f9f9", justify="center")
    confirm_entry.place(x=30, y=208, width=312, height=34)

    msg_var = tk.StringVar(value="")
    msg_label = tk.Label(inner, textvariable=msg_var, bg="#ffffff", fg="#c00",
                         font=("Segoe UI", 9), anchor="center")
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
        msg_label.configure(fg="#2a7a2a")
        msg_var.set("✅ تم تغيير كلمة المرور بنجاح")
        win.after(1200, win.destroy)

    confirm_entry.bind("<Return>", do_change)
    tk.Button(inner, text="حفظ كلمة المرور الجديدة", font=("Segoe UI", 11, "bold"),
              bg="#ea580c", fg="white", relief="flat", activebackground="#c2410c",
              cursor="hand2", command=do_change).place(x=30, y=272, width=312, height=34)


# ===== شاشة باسورد البرنامج المحلي =====
def show_app_password():
    """شاشة باسورد البرنامج المحلي.
    بترجع True لو دخل الباسورد الصح، False لو قفل من غير ما يدخل."""
    login = tk.Tk()
    login.title("الدخول للبرنامج")
    login.geometry("360x300")
    login.resizable(False, False)
    login.configure(bg="#ea580c")
    login.update_idletasks()
    sw = login.winfo_screenwidth()
    sh = login.winfo_screenheight()
    login.geometry(f"360x300+{(sw-360)//2}+{(sh-300)//2}")

    inner = tk.Frame(login, bg="#ffffff")
    inner.place(x=4, y=4, width=352, height=292)

    tk.Label(inner, text="🔒  الضبطية القضائية", bg="#ffffff", fg="#1a1a1a",
             font=("Segoe UI", 14, "bold"), anchor="center").place(x=0, y=18, width=352)
    tk.Label(inner, text="أدخل كلمة مرور البرنامج للمتابعة", bg="#ffffff", fg="#777",
             font=("Segoe UI", 9), anchor="center").place(x=0, y=52, width=352)

    pw_var = tk.StringVar()
    pw_entry = tk.Entry(inner, textvariable=pw_var, show="●",
                        font=("Segoe UI", 13), bd=1, relief="solid",
                        fg="#1a1a1a", bg="#f9f9f9", justify="center")
    pw_entry.place(x=30, y=82, width=292, height=36)
    pw_entry.focus_set()

    msg_var = tk.StringVar(value="")
    tk.Label(inner, textvariable=msg_var, bg="#ffffff", fg="#c00",
             font=("Segoe UI", 9), anchor="center").place(x=0, y=126, width=352)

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

    tk.Button(inner, text="دخول", font=("Segoe UI", 11, "bold"),
              bg="#ea580c", fg="white", relief="flat", activebackground="#c2410c",
              cursor="hand2", command=check_password).place(x=30, y=148, width=292, height=36)

    tk.Frame(inner, bg="#e0e0e0").place(x=30, y=200, width=292, height=1)

    tk.Button(inner, text="🔑  تغيير كلمة المرور", font=("Segoe UI", 10),
              bg="#f5f5f5", fg="#555", relief="flat", activebackground="#e8e8e8",
              cursor="hand2",
              command=lambda: open_change_password(login)).place(
        x=30, y=212, width=292, height=34)

    login.protocol("WM_DELETE_WINDOW", login.destroy)
    login.mainloop()
    return authenticated[0]


# ===== تسجيل الدخول للسيرفر =====
def site_login(username, password):
    """يحاول يعمل تسجيل دخول للموقع.
    بيرجع True لو نجح، False لو الباسورد/اليوزر غلط أو حصل أي خطأ."""
    try:
        # 1) فتح صفحة اللوجين عشان نجيب الـ csrf
        req = urllib.request.Request(
            LOGIN_URL,
            headers={
                "User-Agent": "Mozilla/5.0",
                "Referer": LOGIN_URL,
            },
        )
        resp = opener.open(req, timeout=10)
        html = resp.read().decode("utf-8", errors="replace")

        # 2) استخراج csrf
        csrf_token = ""
        csrf_match = re.search(
            r'name=["\']_token["\']\s+value=["\']([^"\']+)', html
        )
        if not csrf_match:
            csrf_match = re.search(
                r'value=["\']([^"\']+)["\']\s+name=["\']_token["\']', html
            )
        if csrf_match:
            csrf_token = csrf_match.group(1)

        # 3) إرسال بيانات الدخول
        login_data = {
            "user_name": username,
            "password": password,
        }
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
                "Origin": "http://192.168.0.170:8080",
            },
        )
        resp2 = opener.open(login_req, timeout=10)
        final_url = resp2.geturl()
        final_html = resp2.read().decode("utf-8", errors="replace")

        # 4) التحقق من نجاح تسجيل الدخول:
        #    - لو الـ URL النهائي لسه فيه /login   = فشل
        #    - لو الصفحة لسه فيها فورم الدخول    = فشل
        #    - لو فيها رسالة خطأ شائعة            = فشل
        lower_html = final_html.lower()
        is_login_page = (
            "/login" in final_url
            or 'name="user_name"' in final_html
            or "name='user_name'" in final_html
            or "invalid" in lower_html
            or "incorrect" in lower_html
            or "بيانات" in final_html and "خاطئ" in final_html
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


# ===== شاشة تسجيل الدخول =====
def show_site_login():
    """يفتح نافذة تطلب SITE_USER و SITE_PASS.
    لو الدخول صح يحفظهم في المتغيرات العامة ويرجع True.
    لو غلط ميفتحش البرنامج."""
    global SITE_USER, SITE_PASS

    login = tk.Tk()
    login.title("تسجيل الدخول")
    login.geometry("400x370")
    login.resizable(False, False)
    login.configure(bg="#ea580c")
    login.update_idletasks()
    sw = login.winfo_screenwidth()
    sh = login.winfo_screenheight()
    login.geometry(f"400x370+{(sw-400)//2}+{(sh-370)//2}")

    inner = tk.Frame(login, bg="#ffffff")
    inner.place(x=4, y=4, width=392, height=362)

    tk.Label(
        inner, text="🔒  الضبطية القضائية",
        bg="#ffffff", fg="#1a1a1a",
        font=("Segoe UI", 14, "bold"), anchor="center",
    ).place(x=0, y=18, width=392)

    tk.Label(
        inner, text="أدخل بيانات الدخول للموقع",
        bg="#ffffff", fg="#777",
        font=("Segoe UI", 9), anchor="center",
    ).place(x=0, y=52, width=392)

    # اسم المستخدم
    tk.Label(
        inner, text="اسم المستخدم",
        bg="#ffffff", fg="#555",
        font=("Segoe UI", 9), anchor="e",
    ).place(x=20, y=82, width=352)

    user_var = tk.StringVar()
    user_entry = tk.Entry(
        inner, textvariable=user_var,
        font=("Segoe UI", 12), bd=1, relief="solid",
        fg="#1a1a1a", bg="#f9f9f9", justify="center",
    )
    user_entry.place(x=30, y=104, width=332, height=34)
    user_entry.focus_set()

    # كلمة المرور
    tk.Label(
        inner, text="كلمة المرور",
        bg="#ffffff", fg="#555",
        font=("Segoe UI", 9), anchor="e",
    ).place(x=20, y=146, width=352)

    pass_var = tk.StringVar()
    pass_entry = tk.Entry(
        inner, textvariable=pass_var, show="●",
        font=("Segoe UI", 12), bd=1, relief="solid",
        fg="#1a1a1a", bg="#f9f9f9", justify="center",
    )
    pass_entry.place(x=30, y=168, width=332, height=34)

    # رسالة الحالة
    msg_var = tk.StringVar(value="")
    msg_label = tk.Label(
        inner, textvariable=msg_var,
        bg="#ffffff", fg="#c00",
        font=("Segoe UI", 9), anchor="center",
    )
    msg_label.place(x=0, y=212, width=392)

    authenticated = [False]

    def do_login(event=None):
        u = user_var.get().strip()
        p = pass_var.get()
        if not u or not p:
            msg_label.configure(fg="#c00")
            msg_var.set("❌ من فضلك ادخل اسم المستخدم وكلمة المرور")
            return

        login_btn.config(state="disabled", text="جاري التحقق...")
        msg_label.configure(fg="#facc15")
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
                msg_label.configure(fg="#2a7a2a")
                msg_var.set("✅ تم تسجيل الدخول بنجاح")
                login.after(500, login.destroy)
            else:
                msg_label.configure(fg="#c00")
                msg_var.set("❌ اسم المستخدم أو كلمة المرور غلط")
                pass_var.set("")
                pass_entry.focus_set()
                login_btn.config(state="normal", text="دخول")

        threading.Thread(target=do_check, daemon=True).start()

    user_entry.bind("<Return>", lambda e: pass_entry.focus_set())
    pass_entry.bind("<Return>", do_login)

    login_btn = tk.Button(
        inner, text="دخول",
        font=("Segoe UI", 11, "bold"),
        bg="#ea580c", fg="white", relief="flat",
        activebackground="#c2410c", cursor="hand2",
        command=do_login,
    )
    login_btn.place(x=30, y=240, width=332, height=38)

    tk.Label(
        inner, text="السيرفر: 192.168.0.170:8080",
        bg="#ffffff", fg="#999",
        font=("Segoe UI", 8), anchor="center",
    ).place(x=0, y=295, width=392)

    login.protocol("WM_DELETE_WINDOW", login.destroy)
    login.mainloop()
    return authenticated[0]


# 1) أول حاجة: شاشة باسورد البرنامج المحلي
if not show_app_password():
    import sys
    sys.exit(0)

# 2) بعدها: شاشة تسجيل الدخول للموقع (SITE_USER + SITE_PASS)
if not show_site_login():
    import sys
    sys.exit(0)


def show_change_password():
    open_change_password(root)


# ===== استخراج الصور =====
def make_absolute(src, base_url):
    if src.startswith("http://") or src.startswith("https://"):
        return src
    return urllib.parse.urljoin(base_url, src)


def collect_image_urls(html, base_url):
    seen = set()
    result = []

    patterns = [
        r'<img[^>]+src=["\']([^"\']+)["\']',
        r'data-src=["\']([^"\']+)["\']',
        r'data-lazy=["\']([^"\']+)["\']',
        r'data-original=["\']([^"\']+)["\']',
        r'data-srcset=["\']([^"\']+)["\']',
        r'srcset=["\']([^"\']+)["\']',
        r'https?://[^\s"\']+\.(?:jpg|jpeg|png|gif|webp|bmp)',
        r'["\']([^"\']+\.(?:jpg|jpeg|png|gif|webp|bmp))["\']',
    ]

    for pattern in patterns:
        matches = re.findall(pattern, html, re.IGNORECASE)
        for src in matches:
            src = src.strip()
            if not src:
                continue
            if "," in src:
                parts = src.split(",")
                for p in parts:
                    img = p.strip().split(" ")[0]
                    if img:
                        abs_url = make_absolute(img, base_url)
                        if abs_url not in seen:
                            seen.add(abs_url)
                            result.append(abs_url)
                continue
            if src.startswith("data:"):
                continue
            abs_url = make_absolute(src, base_url)
            if abs_url not in seen:
                seen.add(abs_url)
                result.append(abs_url)

    return result


# ===== نافذة اختيار الصور (مدمجة في النافذة الرئيسية) =====
# نمسك مرجع للـ picker النشط عشان لو فُتح واحد جديد نقفل القديم
active_picker = [None]


def open_image_picker(case_num):
    url = SEARCH_BASE + case_num

    # لو فيه picker مفتوح، نقفله الأول
    if active_picker[0] is not None:
        try:
            active_picker[0].destroy()
        except:
            pass
        active_picker[0] = None

    # إنشاء فريم الصور فوق محتوى البرنامج (داخل نفس النافذة الرئيسية)
    picker_frame = tk.Frame(main, bg="#1a1a2e")
    picker_frame.place(x=0, y=0, width=500, height=662)
    active_picker[0] = picker_frame

    closed = [False]

    # ===== الهيدر مع زرار الرجوع =====
    hdr = tk.Frame(picker_frame, bg="#ea580c", height=50)
    hdr.pack(fill="x")
    hdr.pack_propagate(False)

    def close_picker():
        closed[0] = True
        try:
            canvas.unbind_all("<MouseWheel>")
        except:
            pass
        try:
            picker_frame.destroy()
        except:
            pass
        if active_picker[0] is picker_frame:
            active_picker[0] = None

    tk.Button(
        hdr, text="↩  رجوع",
        font=("Segoe UI", 10, "bold"),
        bg="#ffffff", fg="#ea580c",
        relief="flat", activebackground="#f5f5f5",
        cursor="hand2", command=close_picker,
    ).pack(side="left", padx=10, pady=10, ipadx=10, ipady=2)

    tk.Label(
        hdr, text=f"🖼️  محضر: {case_num}",
        bg="#ea580c", fg="white",
        font=("Segoe UI", 11, "bold"),
    ).pack(side="right", padx=16, pady=12)

    status_lbl = tk.Label(
        picker_frame, text="⏳ جاري تحميل الصفحة...",
        bg="#1a1a2e", fg="#facc15", font=("Segoe UI", 10),
    )
    status_lbl.pack(pady=6)

    outer = tk.Frame(picker_frame, bg="#1a1a2e")
    outer.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    canvas = tk.Canvas(outer, bg="#1a1a2e", highlightthickness=0)
    scrollbar = tk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)

    grid_frame = tk.Frame(canvas, bg="#1a1a2e")
    canvas_window = canvas.create_window((0, 0), window=grid_frame, anchor="nw")

    def on_frame_configure(e):
        try:
            canvas.configure(scrollregion=canvas.bbox("all"))
        except:
            pass
    grid_frame.bind("<Configure>", on_frame_configure)

    def on_canvas_configure(e):
        try:
            canvas.itemconfig(canvas_window, width=e.width)
        except:
            pass
    canvas.bind("<Configure>", on_canvas_configure)

    def _on_mousewheel(e):
        try:
            canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        except:
            pass
    canvas.bind_all("<MouseWheel>", _on_mousewheel)

    # دالة آمنة لتحديث رسالة الحالة (تتأكد إن الـ picker لسه مفتوح)
    def safe_status(text, fg):
        if closed[0]:
            return
        try:
            status_lbl.config(text=text, fg=fg)
        except:
            pass

    # ===== طباعة الصورة المختارة =====
    def print_selected(img_url):
        safe_status("⏳ جاري تحميل الصورة للطباعة...", "#facc15")

        def do_print():
            try:
                ext = ".jpg"
                path_part = img_url.lower().split("?")[0]
                for e in IMAGE_EXTENSIONS:
                    if path_part.endswith(e):
                        ext = e
                        break
                tmp = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
                tmp.close()
                resp = opener.open(img_url, timeout=IMAGE_TIMEOUT)
                with open(tmp.name, "wb") as f:
                    f.write(resp.read())
                root.after(0, lambda p=tmp.name: finish_print(p))
            except Exception as ex:
                root.after(0, lambda err=ex: safe_status(
                    f"❌ فشل التحميل: {err}", "#f87171"))

        def finish_print(filepath):
            try:
                os.startfile(filepath, "print")
                safe_status("✅ تم فتح نافذة الطباعة!", "#4ade80")
            except Exception as ex:
                safe_status(f"❌ خطأ في الطباعة: {ex}", "#f87171")

        threading.Thread(target=do_print, daemon=True).start()

    # ===== رسم الصور في الـ grid =====
    def render_images(img_urls):

        def fetch_thumb(idx, img_url):
            try:
                req = urllib.request.Request(
                    img_url,
                    headers={
                        "User-Agent": "Mozilla/5.0",
                        "Referer": url,
                        "Accept": "image/webp,image/apng,image/*,*/*;q=0.8",
                    },
                )
                resp2 = opener.open(req, timeout=IMAGE_TIMEOUT)
                content_type = resp2.headers.get("Content-Type", "")
                img_data = resp2.read()

                if "text/html" in content_type.lower():
                    raise Exception("السيرفر رجع HTML بدل صورة")

                pil = Image.open(io.BytesIO(img_data))
                pil.thumbnail((200, 160), Image.LANCZOS)
                return idx, img_url, pil, None

            except Exception as ex:
                print("IMAGE LOAD ERROR:", img_url, ex)
                return idx, img_url, None, ex

        def do_render():
            results = []
            max_workers = min(THUMB_WORKERS, max(1, len(img_urls)))
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = [
                    executor.submit(fetch_thumb, idx, img_url)
                    for idx, img_url in enumerate(img_urls)
                ]
                for fut in as_completed(futures):
                    results.append(fut.result())

            results.sort(key=lambda x: x[0])
            root.after(0, lambda: draw_results(results))

        def draw_results(results):
            if closed[0]:
                return
            tk_images = []
            COLS = 2  # عمودين عشان النافذة الرئيسية أصغر من النافذة المنفصلة
            valid_count = 0

            for idx, img_url, pil, err in results:
                if err or pil is None:
                    continue

                try:
                    tk_img = ImageTk.PhotoImage(pil)
                except:
                    continue
                tk_images.append(tk_img)

                row = valid_count // COLS
                col = valid_count % COLS
                valid_count += 1

                cell = tk.Frame(
                    grid_frame, bg="#2d2d44",
                    highlightthickness=2, highlightbackground="#3d3d5c",
                )
                cell.grid(row=row, column=col, padx=6, pady=6, sticky="nsew")

                lbl = tk.Label(cell, image=tk_img, bg="#2d2d44", cursor="hand2")
                lbl.image = tk_img
                lbl.pack(padx=6, pady=6)

                img_name = img_url.split("/")[-1].split("?")[0]
                tk.Label(
                    cell, text=img_name, bg="#2d2d44", fg="#94a3b8",
                    font=("Segoe UI", 8), wraplength=190,
                ).pack()

                captured_url = img_url
                tk.Button(
                    cell, text="🖨️ طباعة",
                    font=("Segoe UI", 9, "bold"),
                    bg="#ea580c", fg="white", relief="flat",
                    activebackground="#c2410c", cursor="hand2",
                    command=lambda u=captured_url: print_selected(u),
                ).pack(pady=(0, 6), ipadx=8, ipady=3)

                lbl.bind(
                    "<Double-Button-1>",
                    lambda e, u=captured_url: print_selected(u),
                )

            grid_frame._tk_images = tk_images
            try:
                grid_frame.update_idletasks()
            except:
                pass

            if valid_count > 0:
                safe_status(
                    f"✅ تم تحميل {valid_count} صورة — اضغط طباعة على الصورة",
                    "#4ade80",
                )
            else:
                safe_status("⚠️ مفيش صور اتحملت", "#f87171")

        threading.Thread(target=do_render, daemon=True).start()

    # ===== تحميل الصور من الصفحة =====
    def load_images():
        # لو السيشن انتهت لأي سبب، نعمل login تاني بنفس البيانات المحفوظة
        if not site_logged_in[0]:
            root.after(0, lambda: safe_status(
                "⏳ جاري إعادة تسجيل الدخول...", "#facc15"))
            ok = site_login(SITE_USER, SITE_PASS)
            if not ok:
                root.after(0, lambda: safe_status(
                    "❌ فشل تسجيل الدخول للسيرفر", "#f87171"))
                return

        root.after(0, lambda: safe_status(
            "⏳ جاري تحميل الصفحة...", "#facc15"))

        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0", "Referer": LOGIN_URL},
            )
            resp = opener.open(req, timeout=PAGE_TIMEOUT)
            html = resp.read().decode("utf-8", errors="replace")
        except Exception as ex:
            root.after(0, lambda err=ex: safe_status(
                f"❌ فشل تحميل الصفحة: {err}", "#f87171"))
            return

        # ===== استخراج الصور الحقيقية =====
        img_urls = []

        matches = re.findall(
            r'attachment_path&quot;:&quot;([^"&]+?\.(?:jpg|jpeg|png|webp))',
            html, re.IGNORECASE,
        )
        years = re.findall(r'&quot;year&quot;:&quot;(\d{4})&quot;', html)

        for i, filename in enumerate(matches):
            filename = filename.strip()
            year = "2025"
            if i < len(years) and years[i].isdigit():
                year = years[i]
            full = f"http://192.168.0.170:8080/thefts/public/images/{year}/{filename}"
            if full not in img_urls:
                img_urls.append(full)

        if not img_urls:
            root.after(0, lambda: safe_status(
                "⚠️ مفيش صور في الصفحة دي", "#f87171"))
            return

        root.after(0, lambda n=len(img_urls): safe_status(
            f"⏳ جاري تحميل {n} صورة...", "#facc15"))
        root.after(0, lambda: render_images(img_urls))

    threading.Thread(target=load_images, daemon=True).start()


# ===== دوال عامة =====
def paste_url():
    try:
        text = root.clipboard_get()
        entry.delete(0, tk.END)
        entry.insert(0, text)
    except:
        messagebox.showwarning("تنبيه", "الكليبورد فاضي")


def clear_url():
    entry.delete(0, tk.END)
    status_var.set("")


def paste_case():
    try:
        text = root.clipboard_get()
        case_entry.delete(0, tk.END)
        case_entry.insert(0, text)
    except:
        messagebox.showwarning("تنبيه", "الكليبورد فاضي")


def paste_pricing():
    try:
        text = root.clipboard_get()
        pricing_entry.delete(0, tk.END)
        pricing_entry.insert(0, text)
    except:
        messagebox.showwarning("تنبيه", "الكليبورد فاضي")


def print_image(url=None):
    if url is None:
        url = entry.get().strip()
    if not url:
        messagebox.showwarning("تنبيه", "من فضلك أدخل رابط الصورة")
        return
    entry.delete(0, tk.END)
    entry.insert(0, url)
    btn.config(state="disabled", text="جاري التحميل...")
    status_var.set("جاري تحميل الصورة...")

    def do_download():
        try:
            ext = ".jpg"
            path_part = url.lower().split("?")[0]
            for e in IMAGE_EXTENSIONS:
                if path_part.endswith(e):
                    ext = e
                    break
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
            tmp.close()
            resp = opener.open(url, timeout=15)
            with open(tmp.name, "wb") as f:
                f.write(resp.read())
            root.after(0, lambda: open_print_dialog(tmp.name))
        except Exception as e:
            root.after(0, lambda err=e: show_error(str(err)))

    threading.Thread(target=do_download, daemon=True).start()


def open_print_dialog(filepath):
    try:
        os.startfile(filepath, "print")
        status_var.set("✅ تم فتح نافذة الطباعة")
        btn.config(state="normal", text="طباعة")
    except Exception as e:
        show_error(str(e))


def show_error(msg):
    status_var.set("❌ " + msg)
    messagebox.showerror("خطأ", "تعذّر تحميل الصورة\n\n" + msg)
    btn.config(state="normal", text="طباعة")


def search_case():
    num = case_entry.get().strip()
    if not num:
        messagebox.showwarning("تنبيه", "من فضلك أدخل رقم المحضر")
        return
    open_image_picker(num)


def search_pricing():
    num = pricing_entry.get().strip()
    if not num:
        messagebox.showwarning("تنبيه", "من فضلك أدخل الرقم")
        return
    webbrowser.open(PRICING_BASE + num)


def search_both():
    num = both_entry.get().strip()
    if not num:
        messagebox.showwarning("تنبيه", "من فضلك أدخل الرقم")
        return
    open_image_picker(num)
    webbrowser.open(PRICING_BASE + num)


def paste_both():
    try:
        text = root.clipboard_get()
        both_entry.delete(0, tk.END)
        both_entry.insert(0, text)
    except:
        messagebox.showwarning("تنبيه", "الكليبورد فاضي")


def check_clipboard():
    global last_clipboard
    try:
        text = root.clipboard_get().strip()
        if text != last_clipboard:
            last_clipboard = text
            if text.startswith(AUTO_PREFIX) and btn["state"] == "normal":
                entry.delete(0, tk.END)
                entry.insert(0, text)
                status_var.set("🔍 تم اكتشاف رابط جديد تلقائيًا...")
                root.after(200, lambda: print_image(text))
    except:
        pass
    root.after(800, check_clipboard)


# ===== الواجهة الرئيسية =====
root = tk.Tk()
root.title("الضبطية القضائية")
root.geometry("508x670")
root.resizable(False, False)
root.configure(bg="#ea580c")
root.eval('tk::PlaceWindow . center')

main = tk.Frame(root, bg="#f0f2f5")
main.place(x=4, y=4, width=500, height=662)

logo_frame = tk.Frame(main, bg="#ffffff", highlightthickness=1, highlightbackground="#e0e0e0")
logo_frame.place(x=0, y=0, width=500, height=85)
try:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    logo_path = os.path.join(script_dir, "logo.png")
    pil_img = Image.open(logo_path).resize((70, 62), Image.LANCZOS)
    logo_img = ImageTk.PhotoImage(pil_img)
    logo_label = tk.Label(logo_frame, image=logo_img, bg="#ffffff")
    logo_label.image = logo_img
    logo_label.place(x=15, y=10)
except:
    pass

tk.Label(logo_frame, text="الضبطية القضائية", bg="#ffffff", fg="#1a1a1a",
         font=("Segoe UI", 17, "bold"), anchor="e").place(x=90, y=12, width=395)
tk.Label(logo_frame, text="by إبراهيم الشربيني", bg="#ffffff", fg="#ea580c",
         font=("Segoe UI", 9), anchor="e").place(x=90, y=52, width=395)

# عرض اسم المستخدم اللي مسجل دخول
tk.Label(
    logo_frame, text=f"👤 {SITE_USER}",
    bg="#ffffff", fg="#10b981",
    font=("Segoe UI", 8, "bold"), anchor="w",
).place(x=15, y=68, width=200)

print_frame = tk.Frame(main, bg="#ffffff", highlightthickness=1, highlightbackground="#e0e0e0")
print_frame.place(x=20, y=100, width=460, height=200)
tk.Label(print_frame, text="🖨️  طباعة صورة", bg="#ffffff", fg="#333",
         font=("Segoe UI", 10, "bold"), anchor="e").place(x=10, y=10, width=440)
tk.Label(print_frame, text="رابط الصورة", bg="#ffffff", fg="#777",
         font=("Segoe UI", 9), anchor="e").place(x=10, y=35, width=440)
entry = tk.Entry(print_frame, font=("Courier New", 10), bd=1, relief="solid",
                 fg="#1a1a1a", bg="#ffffff", justify="left")
entry.place(x=10, y=55, width=440, height=32)
entry.bind("<Return>", lambda e: print_image())
tk.Button(print_frame, text="📋 لصق", font=("Segoe UI", 10),
          bg="#e8e8e8", fg="#333", relief="flat", activebackground="#d0d0d0",
          cursor="hand2", command=paste_url).place(x=10, y=98, width=100, height=32)
tk.Button(print_frame, text="🗑 مسح", font=("Segoe UI", 10),
          bg="#ffe8e8", fg="#c00", relief="flat", activebackground="#ffd0d0",
          cursor="hand2", command=clear_url).place(x=118, y=98, width=100, height=32)
btn = tk.Button(print_frame, text="طباعة", font=("Segoe UI", 11, "bold"),
                bg="#ea580c", fg="white", relief="flat",
                activebackground="#c2410c", cursor="hand2", command=print_image)
btn.place(x=226, y=98, width=224, height=32)
auto_frame = tk.Frame(print_frame, bg="#f0fff0", highlightthickness=1, highlightbackground="#b2f0b2")
auto_frame.place(x=10, y=142, width=440, height=30)
tk.Label(auto_frame, text="🟢 مراقبة تلقائية — بمجرد نسخ أي رابط من الموقع سيطبع فورًا",
         bg="#f0fff0", fg="#2a7a2a", font=("Segoe UI", 9)).place(x=8, y=6)
status_var = tk.StringVar(value="")
tk.Label(print_frame, textvariable=status_var, bg="#ffffff",
         fg="#888", font=("Segoe UI", 9), anchor="e").place(x=10, y=178, width=440)

search_frame = tk.Frame(main, bg="#ffffff", highlightthickness=1, highlightbackground="#e0e0e0")
search_frame.place(x=20, y=315, width=460, height=85)
tk.Label(search_frame, text="📄  رقم المحضر", bg="#ffffff", fg="#333",
         font=("Segoe UI", 10, "bold"), anchor="e").place(x=10, y=8, width=440)
case_entry = tk.Entry(search_frame, font=("Courier New", 11), bd=1, relief="solid",
                      fg="#1a1a1a", bg="#ffffff", justify="left")
case_entry.place(x=10, y=35, width=220, height=32)
case_entry.bind("<Return>", lambda e: search_case())
tk.Button(search_frame, text="📋 لصق", font=("Segoe UI", 10),
          bg="#e8e8e8", fg="#333", relief="flat", activebackground="#d0d0d0",
          cursor="hand2", command=paste_case).place(x=238, y=35, width=90, height=32)
tk.Button(search_frame, text="🖼️ عرض الصور", font=("Segoe UI", 10, "bold"),
          bg="#0ea5e9", fg="white", relief="flat",
          activebackground="#0284c7", cursor="hand2",
          command=search_case).place(x=336, y=35, width=114, height=32)

pricing_frame = tk.Frame(main, bg="#ffffff", highlightthickness=1, highlightbackground="#e0e0e0")
pricing_frame.place(x=20, y=415, width=460, height=85)
tk.Label(pricing_frame, text="💰  تسعير", bg="#ffffff", fg="#333",
         font=("Segoe UI", 10, "bold"), anchor="e").place(x=10, y=8, width=440)
pricing_entry = tk.Entry(pricing_frame, font=("Courier New", 11), bd=1, relief="solid",
                         fg="#1a1a1a", bg="#ffffff", justify="left")
pricing_entry.place(x=10, y=35, width=220, height=32)
pricing_entry.bind("<Return>", lambda e: search_pricing())
tk.Button(pricing_frame, text="📋 لصق", font=("Segoe UI", 10),
          bg="#e8e8e8", fg="#333", relief="flat", activebackground="#d0d0d0",
          cursor="hand2", command=paste_pricing).place(x=238, y=35, width=90, height=32)
tk.Button(pricing_frame, text="🔍 بحث", font=("Segoe UI", 10, "bold"),
          bg="#10b981", fg="white", relief="flat",
          activebackground="#059669", cursor="hand2",
          command=search_pricing).place(x=336, y=35, width=114, height=32)

both_frame = tk.Frame(main, bg="#ffffff", highlightthickness=1, highlightbackground="#e0e0e0")
both_frame.place(x=20, y=515, width=460, height=95)
tk.Label(both_frame, text="🔗  فتح المحضر والتسعير معًا", bg="#ffffff", fg="#333",
         font=("Segoe UI", 10, "bold"), anchor="e").place(x=10, y=8, width=440)
both_entry = tk.Entry(both_frame, font=("Courier New", 11), bd=1, relief="solid",
                      fg="#1a1a1a", bg="#ffffff", justify="left")
both_entry.place(x=10, y=35, width=220, height=32)
both_entry.bind("<Return>", lambda e: search_both())
tk.Button(both_frame, text="📋 لصق", font=("Segoe UI", 10),
          bg="#e8e8e8", fg="#333", relief="flat", activebackground="#d0d0d0",
          cursor="hand2", command=paste_both).place(x=238, y=35, width=90, height=32)
tk.Button(both_frame, text="⚡ المحضر والتسعير", font=("Segoe UI", 10, "bold"),
          bg="#7c3aed", fg="white", relief="flat",
          activebackground="#5b21b6", cursor="hand2",
          command=search_both).place(x=336, y=35, width=114, height=32)
tk.Label(both_frame, text="يفتح صور المحضر وصفحة التسعير في نفس الوقت",
         bg="#ffffff", fg="#999", font=("Segoe UI", 8), anchor="e").place(x=10, y=72, width=440)

# زرار تغيير كلمة مرور البرنامج المحلية
pw_change_frame = tk.Frame(main, bg="#ffffff", highlightthickness=1, highlightbackground="#e0e0e0")
pw_change_frame.place(x=20, y=625, width=460, height=38)
tk.Button(pw_change_frame, text="🔑  تغيير كلمة المرور", font=("Segoe UI", 10),
          bg="#f5f5f5", fg="#555", relief="flat",
          activebackground="#e8e8e8", cursor="hand2",
          command=show_change_password).place(x=0, y=0, width=460, height=38)

root.after(1000, check_clipboard)
root.mainloop()
