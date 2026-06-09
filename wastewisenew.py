import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import json, os, time, datetime, threading, csv

# Optional Pillow for images
try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def load_students_csv(path):
    students = {}
    if not os.path.exists(path):
        return students
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                students[row['LRN']] = {
                    'Name': row['Name'],
                    'CreditPoints': float(row['CreditPoints'].strip() or 0)
                }
            except KeyError as e:
                print(f"⚠ Missing column in CSV: {e}")
            except ValueError:
                print(f"⚠ Invalid CreditPoints value for LRN {row.get('LRN')}, defaulting to 0.")
                students[row['LRN']]['CreditPoints'] = 0.0
    return students


def save_students_csv(path, students):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        fieldnames = ['LRN', 'Name', 'CreditPoints']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for lrn, data in students.items():
            writer.writerow({
                'LRN': lrn,
                'Name': data['Name'],
                'CreditPoints': data['CreditPoints']
            })

def load_wastes_csv(path):
    wastes = {}
    if not os.path.exists(path):
        return wastes
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            wastes[row['Barcode']] = {
                'Name': row['Name'],
                'Category': row['Category']
            }
    return wastes

def save_wastes_csv(path, wastes):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        fieldnames = ['Barcode', 'Name', 'Category']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for barcode, data in wastes.items():
            writer.writerow({
                'Barcode': barcode,
                'Name': data['Name'],
                'Category': data['Category']
            })

def load_logs_csv(path):
    logs = []
    if not os.path.exists(path):
        return logs
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            logs.append(row)
    return logs

def save_logs_csv(path, logs):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        fieldnames = ['LRN', 'Barcode', 'WasteType', 'Timestamp']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for log in logs:
            writer.writerow(log)


STUDENTS_FILE = os.path.join(BASE_DIR, "student_data.csv")
WASTES_FILE = os.path.join(BASE_DIR, "wastes.csv")
LOGS_FILE = os.path.join(BASE_DIR, "logs.csv")

# Default redeemable items
REDEEMABLE_ITEMS = [
    {"name": "Notebook", "pointsRequired": 10},
    {"name": "Pen", "pointsRequired": 5},
    {"name": "Eraser", "pointsRequired": 2},
]

# points per recyclable item
POINTS_PER_RECYCLABLE = 0.1

# Utility: load/save JSON
def load_json(path, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# Initialize data stores
students = load_students_csv(STUDENTS_FILE)
wastes = load_wastes_csv(WASTES_FILE)
logs = load_logs_csv(LOGS_FILE)



# App state
app_state = {
    "logged_in": False,
    "lrn": None,
    "student_name": "",
    "credit_points": 0.0,
    "scanned_waste_type": "",
    "can_log_waste": True
}

# Helper to ensure numeric rounding display
def fmt_points(v):
    try:
        return f"{float(v):.1f}"
    except:
        return "0.0"

# Main Application
class WastewiseApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("WasteWise Pedro")
        self.geometry("1100x720")
        self.configure(bg="#f4f6f4")
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # Inactivity logout
        self.inactivity_seconds = 10
        self._last_activity = time.time()
        self._inactivity_job = None
        self.bind_all("<Any-KeyPress>", self.reset_inactivity_timer)
        self.bind_all("<Any-Button>", self.reset_inactivity_timer)
        self.bind_all("<Motion>", self.reset_inactivity_timer)

        # Build UI frames
        self.build_header()
        self.build_body()      # includes login/qr screen and main content
        self.build_footer()

        # Info modal reference
        self.info_modal = None

        # Start inactivity monitoring
        self.reset_inactivity_timer()

        # Auto-scan prompt on startup similar to web autoScanQR
        self.after(200, self.auto_scan_prompt)

    # --------------- UI BUILDERS ---------------
    def build_header(self):
        header = tk.Frame(self, bg="#4CAF50", height=90)
        header.pack(side=tk.TOP, fill=tk.X)
        header.pack_propagate(False)

        # logo image (if exists)
        logo_frame = tk.Frame(header, bg="#4CAF50")
        logo_frame.pack(side=tk.LEFT, padx=14, pady=8)

        logo_img = self.load_image("static/images/logo.png", (80,80))
        if logo_img:
            lbl = tk.Label(logo_frame, image=logo_img, bg="#4CAF50")
            lbl.image = logo_img
            lbl.pack(side=tk.LEFT)
        else:
            lbl = tk.Label(logo_frame, text="🗑️", bg="#4CAF50", fg="white", font=("Arial", 28))
            lbl.pack(side=tk.LEFT)

        title = tk.Label(header, text="WasteWise Pedro (Precise Environmental Disposal and Resource Organization)",
                         bg="#4CAF50", fg="white", font=("Segoe UI", 20, "bold"))
        title.pack(side=tk.LEFT, padx=12)

        # Logout button top-right
        self.logout_btn = tk.Button(header, text="Log Out", bg="#56c45b", fg="white",
                                    font=("Segoe UI", 11, "bold"), command=self.logout)
        self.logout_btn.pack(side=tk.RIGHT, padx=10)
        self.logout_btn.config(width=10)
        self.logout_btn.pack_forget()  # hide initially

    def build_body(self):
        container = tk.Frame(self, bg="#f4f6f4")
        container.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=10, pady=(10,0))

        # Left / center / right panels for login/registration layout
        self.login_frame = tk.Frame(container, bg="#f4f6f4")
        self.login_frame.pack(fill=tk.BOTH, expand=True)

        # Make three columns - equal size
        self.left_col = tk.Frame(self.login_frame, bg="#f4f6f4", width=300, height=300)
        self.center_col = tk.Frame(self.login_frame, bg="#f4f6f4", width=300, height=300)
        self.right_col = tk.Frame(self.login_frame, bg="#f4f6f4", width=300, height=300)

        for col in (self.left_col, self.center_col, self.right_col):
            col.pack_propagate(False)  # prevent shrinking to content
            col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6)


        self.left_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6)
        self.center_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6)
        self.right_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6)

        self.build_how_to_use(self.left_col)
        self.build_qr_form(self.center_col)
        self.build_leaderboard(self.right_col)

        # FAQ below
        faq_frame = tk.Frame(self, bg="#f4f6f4")
        faq_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=8)
        self.build_faq(faq_frame)

        # MAIN CONTENT: hidden initially — shows after login
        self.main_content = tk.Frame(self, bg="#f4f6f4")
        # components inside main_content
        self.build_main_interface(self.main_content)

    def build_footer(self):
        footer = tk.Frame(self, bg="#4CAF50", height=60)
        footer.pack(side=tk.BOTTOM, fill=tk.X)
        footer.pack_propagate(False)
        footer_inner = tk.Frame(footer, bg="#4CAF50")
        footer_inner.pack(expand=True)
        logo_img = self.load_image("static/images/logo.png", (48,48))
        if logo_img:
            lbl = tk.Label(footer_inner, image=logo_img, bg="#4CAF50")
            lbl.image = logo_img
            lbl.pack(side=tk.LEFT, padx=8)
        tk.Label(footer_inner, text="WasteWise Pedro  •  © PVPMNHS 11-STEM (S.Y. 2024-2025). All rights reserved.",
                 bg="#4CAF50", fg="white", font=("Segoe UI", 11)).pack(side=tk.LEFT, padx=6)

    def build_how_to_use(self, parent):
        card = tk.Frame(parent, bg="white", bd=0, relief=tk.RIDGE)
        card.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        tk.Label(card, text="How to Use", bg="white", fg="#333", font=("Segoe UI", 16, "bold")).pack(anchor="nw", padx=12, pady=(12,6))
        text_frame = tk.Frame(card, bg="white")
        text_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=6)
        instructions = [
            "1. Scan your RFID or enter your LRN.",
            "2. Register if you are new, or log in if registered.",
            "3. After logging in, click Scan Waste and show the barcode/QR code.",
            "4. Enter amount of the waste (app uses quantity = 1).",
            "5. Click Log Waste — it will classify and add points.",
            "6. Redeem school supplies with sufficient credit points.",
            "7. Click Log Out (auto-logout after 10s inactivity)."
        ]
        txt = tk.Text(text_frame, bg="white", bd=0, height=12, wrap="word")
        txt.pack(fill=tk.BOTH, expand=True)
        txt.insert("1.0", "\n".join(instructions))
        txt.configure(state="disabled")

    def build_qr_form(self, parent):
        card = tk.Frame(parent, bg="white")
        card.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        # school logo image
        img = self.load_image("images/school_logo.png", (200,160))
        if img:
            lbl = tk.Label(card, image=img, bg="white")
            lbl.image = img
            lbl.pack(pady=6)
        tk.Label(card, text="Scan your RFID", bg="white", font=("Segoe UI", 16, "bold")).pack(pady=(4,6))

        # QR Scan button
        scan_btn = tk.Button(card, text="Scan QR Code", bg="#4CAF50", fg="white", command=self.on_scan_qr)
        scan_btn.pack(pady=6, ipadx=8, ipady=6)

        tk.Label(card, text="OR", bg="white").pack(pady=4)

        # Registration area
        reg_frame = tk.Frame(card, bg="white")
        reg_frame.pack(pady=6, fill=tk.X, padx=12)
        tk.Label(reg_frame, text="Register", bg="white", font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(reg_frame, text="Enter LRN:", bg="white").pack(anchor="w", pady=(6,0))
        self.reg_lrn_entry = tk.Entry(reg_frame)
        self.reg_lrn_entry.pack(fill=tk.X, pady=(0,6))
        tk.Label(reg_frame, text="Enter Name:", bg="white").pack(anchor="w")
        self.reg_name_entry = tk.Entry(reg_frame)
        self.reg_name_entry.pack(fill=tk.X, pady=(0,6))

        register_btn = tk.Button(reg_frame, text="Register", bg="#4CAF50", fg="white", command=self.register_student)
        register_btn.pack(pady=6)

    def build_leaderboard(self, parent):
        card = tk.Frame(parent, bg="white")
        card.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        tk.Label(card, text="Leaderboard", bg="white", font=("Segoe UI", 16, "bold")).pack(anchor="nw", padx=12, pady=(8,6))

        lb_frame = tk.Frame(card, bg="white")
        lb_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)

        columns = ("rank","name","points")
        self.lb_tree = ttk.Treeview(lb_frame, columns=columns, show="headings", height=10)
        self.lb_tree.heading("rank", text="Rank")
        self.lb_tree.heading("name", text="Name")
        self.lb_tree.heading("points", text="Credit Points")
        self.lb_tree.column("rank", width=50, anchor="center")
        self.lb_tree.column("name", width=150, anchor="w")
        self.lb_tree.column("points", width=100, anchor="center")
        self.lb_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb = ttk.Scrollbar(lb_frame, orient="vertical", command=self.lb_tree.yview)
        self.lb_tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        # populate
        self.update_leaderboard()

    def build_faq(self, parent):
        card = tk.Frame(parent, bg="#f4f4f4")
        card.pack(fill=tk.X, expand=True)
        tk.Label(card, text="Frequently Asked Questions", bg="#f4f4f4", font=("Segoe UI", 16, "bold")).pack(pady=(8,4))
        faqs = [
            ("What is the purpose of WasteWise Pedro?", "WasteWise Pedro helps manage waste efficiently and rewards students for recycling efforts."),
            ("What if I don't have an RFID?", "Generate a QR code online with your LRN and use that for scanning."),
            ("How do I scan my waste?", "Click on 'Scan Waste' and follow the prompts to log your waste."),
            ("How are credit points calculated?", "Recyclable items give 0.1 points per item. Biodegradable give 0.")
        ]
        for q,a in faqs:
            f = tk.Frame(card, bg="#f4f4f4")
            f.pack(fill=tk.X, padx=12, pady=4)
            tk.Label(f, text=q, bg="#f4f4f4", fg="#2f7a2f", font=("Segoe UI", 12, "bold")).pack(anchor="w")
            tk.Label(f, text=a, bg="#f4f4f4", fg="#444").pack(anchor="w")

    def build_main_interface(self, parent):
        # This frame shown after login
        parent.configure(bg="#f4f6f4")
        self.main_top = tk.Frame(parent, bg="#f4f6f4")
        self.main_top.pack(fill=tk.X, pady=(12,6))
        img = self.load_image("images/school_logo.png", (120, 90))
        if img:
            lbl = tk.Label(self.main_top, image=img, bg="#f4f6f4")
            lbl.image = img
            lbl.pack()
        tk.Label(self.main_top, text="Welcome to WasteWise Pedro", bg="#f4f6f4", fg="#2f7a2f",
                 font=("Segoe UI", 24, "bold")).pack(pady=4)
        self.mainStudentName_lbl = tk.Label(parent, text="Name: ", bg="#f4f6f4", font=("Segoe UI", 14))
        self.mainStudentName_lbl.pack()
        self.mainCreditPoints_lbl = tk.Label(parent, text="Credit Points: 0.0", bg="#f4f6f4", font=("Segoe UI", 14))
        self.mainCreditPoints_lbl.pack()

        # Main interface (log waste + redeem)
        inter = tk.Frame(parent, bg="#f4f6f4")
        inter.pack(fill=tk.BOTH, expand=True, padx=14, pady=10)
        left = tk.Frame(inter, bg="#f9f9f9", bd=1, relief=tk.FLAT)
        right = tk.Frame(inter, bg="#f9f9f9", bd=1, relief=tk.FLAT)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6, pady=6)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6, pady=6)

        # Left: Log your waste
        tk.Label(left, text="Log Your Waste", bg="#f9f9f9", font=("Segoe UI", 16, "bold")).pack(anchor="nw", padx=10, pady=8)
        self.scannedWasteType_var = tk.StringVar(value="Waiting for scan...")
        tk.Entry(left, textvariable=self.scannedWasteType_var, state="readonly", font=("Segoe UI", 12)).pack(fill=tk.X, padx=12, pady=(0,8))
        scan_waste_btn = tk.Button(left, text="Scan Waste", bg="#4CAF50", fg="white", command=self.scan_waste)
        scan_waste_btn.pack(fill=tk.X, padx=12, pady=(0,6))
        log_waste_btn = tk.Button(left, text="Log Waste", bg="#4CAF50", fg="white", command=self.log_waste)
        log_waste_btn.pack(fill=tk.X, padx=12, pady=(0,6))

        # Right: Redeem
        tk.Label(right, text="Redeem Items", bg="#f9f9f9", font=("Segoe UI", 16, "bold")).pack(anchor="nw", padx=10, pady=8)
        self.redeem_container = tk.Frame(right, bg="#f9f9f9")
        self.redeem_container.pack(fill=tk.BOTH, expand=True, padx=12)
        for item in REDEEMABLE_ITEMS:
            tk.Label(self.redeem_container, text=f"{item['name']} - Requires {item['pointsRequired']} points", bg="#f9f9f9").pack(anchor="w")
        self.redeem_select = ttk.Combobox(right, values=[i["name"] for i in REDEEMABLE_ITEMS])
        self.redeem_select.set("Select an item")
        self.redeem_select.pack(fill=tk.X, padx=12, pady=(8,6))
        redeem_btn = tk.Button(right, text="Redeem", bg="#4CAF50", fg="white", command=self.redeem_item)
        redeem_btn.pack(fill=tk.X, padx=12)
        self.redeem_message_lbl = tk.Label(right, text="", bg="#f9f9f9", fg="#333")
        self.redeem_message_lbl.pack(padx=12, pady=6)

        # Rates table below main
        rates_card = tk.Frame(parent, bg="white", bd=1)
        rates_card.pack(fill=tk.X, padx=14, pady=(0,12))
        tk.Label(rates_card, text="Waste Rates", bg="white", font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=8, pady=6)
        cols = ("type","points")
        rt = ttk.Treeview(rates_card, columns=cols, show="headings", height=2)
        rt.heading("type", text="Waste Type")
        rt.heading("points", text="Points per Item")
        rt.column("type", width=200)
        rt.column("points", width=150, anchor="center")
        rt.insert("", "end", values=("Recyclable", str(POINTS_PER_RECYCLABLE)))
        rt.insert("", "end", values=("Biodegradable", "0"))
        rt.pack(padx=8, pady=(0,8))

        # Info button (floating)
        info_btn = tk.Button(self, text="i", bg="#4CAF50", fg="white", font=("Segoe UI", 14, "bold"),
                             command=self.open_info_modal)
        info_btn.place(relx=0.95, rely=0.86, anchor="center")

    # ----------------- Image helper -----------------
    def load_image(self, relpath, size=None):
        path = os.path.join(BASE_DIR, relpath)
        if not os.path.exists(path):
            return None
        try:
            if PIL_AVAILABLE:
                img = Image.open(path)
                if size:
                    img = img.resize(size, Image.LANCZOS)
                tkimg = ImageTk.PhotoImage(img)
                return tkimg
            else:
                # Tkinter PhotoImage supports PNG/GIF; JPG may fail
                tkimg = tk.PhotoImage(file=path)
                return tkimg
        except Exception:
            return None

    # ----------------- App Actions -----------------
    def auto_scan_prompt(self):
        # mimic autoScanQR: prompt for LRN on startup
        ans = simpledialog.askstring("Scan", "Scan your RFID or enter LRN manually:", parent=self)
        if ans:
            lrn = ans.strip()
            self.fetch_student_and_login(lrn)

    def on_scan_qr(self):
        # just reload / re-prompt
        self.auto_scan_prompt()

    def register_student(self):
        lrn = (self.reg_lrn_entry.get() or "").strip()
        name = (self.reg_name_entry.get() or "").strip()
        if not lrn or not name:
            messagebox.showwarning("Validation", "Please enter both LRN and Name.")
            return
        if lrn in students:
            messagebox.showinfo("Info", f"LRN {lrn} already registered.")
            return
        students[lrn] = {"Name": name, "Credit Points": 0.0}
        save_json(STUDENTS_FILE, students)
        messagebox.showinfo("Registered", "Registration successful")
        self.reg_lrn_entry.delete(0, tk.END)
        self.reg_name_entry.delete(0, tk.END)
        self.update_leaderboard()

    def fetch_student_and_login(self, lrn):
        # simulate GET /get_student?LRN=...
        if not lrn:
            return
        if lrn not in students:
            messagebox.showerror("Not found", "Student not found")
            return
        student = students[lrn]
        app_state["logged_in"] = True
        app_state["lrn"] = lrn
        app_state["student_name"] = student["Name"]
        app_state["credit_points"] = float(student.get("Credit Points", 0.0))
        self.show_main_interface()
        self.update_student_display()
        self.logout_btn.pack(side=tk.RIGHT, padx=10)

    def update_student_display(self):
        self.mainStudentName_lbl.config(text=f"Welcome, {app_state['student_name']}")
        self.mainCreditPoints_lbl.config(text=f"Credit Points: {fmt_points(app_state['credit_points'])}")

    def show_main_interface(self):
        # Remove the three main blocks from the welcome screen
        for widget in self.main_content.winfo_children():
            widget.destroy()

        # Main logged-in UI container
        logged_frame = tk.Frame(self.main_content, bg="white")
        logged_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # --- Student Info ---
        self.student_name_lbl = tk.Label(logged_frame, text=f"Welcome, {app_state['name']}",
                                        font=("Segoe UI", 14, "bold"), bg="white")
        self.student_name_lbl.pack(anchor="w", pady=(0, 5))

        self.student_points_lbl = tk.Label(logged_frame, text=f"Credit Points: {app_state['credit_points']}",
                                        font=("Segoe UI", 12), bg="white")
        self.student_points_lbl.pack(anchor="w", pady=(0, 10))

        # --- Scan & Log Waste Section ---
        scan_btn = tk.Button(logged_frame, text="Scan Waste", command=self.scan_waste,
                            font=("Segoe UI", 12), bg="#4CAF50", fg="white")
        scan_btn.pack(fill=tk.X, pady=5)

        log_btn = tk.Button(logged_frame, text="Log Waste", command=self.log_waste,
                            font=("Segoe UI", 12), bg="#2196F3", fg="white")
        log_btn.pack(fill=tk.X, pady=5)

        # --- Redeem Section ---
        redeem_frame = tk.Frame(logged_frame, bg="white")
        redeem_frame.pack(fill=tk.X, pady=(10, 5))

        self.redeem_select = ttk.Combobox(redeem_frame, values=[it["name"] for it in REDEEMABLE_ITEMS],
                                        state="readonly", font=("Segoe UI", 11))
        self.redeem_select.set("Select an item")
        self.redeem_select.pack(side=tk.LEFT, fill=tk.X, expand=True)

        redeem_btn = tk.Button(redeem_frame, text="Redeem", command=self.redeem_item,
                            font=("Segoe UI", 11), bg="#FF9800", fg="white")
        redeem_btn.pack(side=tk.LEFT, padx=5)

        self.redeem_message_lbl = tk.Label(logged_frame, text="", bg="white", fg="red", font=("Segoe UI", 10))
        self.redeem_message_lbl.pack(anchor="w", pady=5)

        # --- Leaderboard Section ---
        lb_frame = tk.Frame(logged_frame, bg="white")
        lb_frame.pack(fill=tk.BOTH, expand=True, pady=(15, 0))

        self.build_leaderboard(lb_frame)

        # Refresh leaderboard with cur

    def logout(self):
        app_state.update({"logged_in": False, "lrn": None, "student_name": "", "credit_points": 0.0, "scanned_waste_type": ""})
        self.main_content.pack_forget()
        self.login_frame.pack(fill=tk.BOTH, expand=True)
        self.logout_btn.pack_forget()
        self.update_student_display()

    def update_leaderboard(self):
        """Refresh the leaderboard sorted by credit points."""
        self.lb_tree.delete(*self.lb_tree.get_children())

        # Ensure we're using the correct key name from CSV
        items = [
            (s, students[s].get("Name", ""), float(students[s].get("CreditPoints", 0)))
            for s in students
        ]

        # Sort by points descending, then by name alphabetically
        items.sort(key=lambda x: (-x[2], x[1]))

        if not items:
            self.lb_tree.insert("", "end", values=("", "No data available", ""))
            return

        for i, (_, name, pts) in enumerate(items, start=1):
            self.lb_tree.insert("", "end", values=(i, name, f"{pts:.1f}"))

        # Optional: force UI to update immediately
        self.lb_tree.update_idletasks()


    def scan_waste(self):
        # prompt for barcode, simulate fetch /scan_waste?barcode=...
        barcode = simpledialog.askstring("Scan Waste", "Scan or enter waste barcode:", parent=self)
        if not barcode:
            return
        barcode = barcode.strip()
        data = wastes.get(barcode)
        if not data:
            # ask to register
            if messagebox.askyesno("Not found", "Waste not found. Do you want to register this waste?"):
                waste_name = simpledialog.askstring("Waste Name", "Enter the name of the waste:", parent=self)
                if not waste_name:
                    return
                waste_cat = simpledialog.askstring("Waste Category", "Enter the waste category (Biodegradable or Recyclable):", parent=self)
                if not waste_cat:
                    return
                wastes[barcode] = {"Name": waste_name, "Category": waste_cat}
                save_json(WASTES_FILE, wastes)
                messagebox.showinfo("Success", "Waste registered successfully.")
                self.scannedWasteType_var.set(waste_cat)
                app_state["scanned_waste_type"] = waste_cat
                return
            else:
                return
        # found
        self.scannedWasteType_var.set(data.get("Category",""))
        app_state["scanned_waste_type"] = data.get("Category","")

    def log_waste(self):
        if not app_state["logged_in"]:
            messagebox.showwarning("Not logged in", "Please log in first.")
            return
        if not app_state["can_log_waste"]:
            messagebox.showwarning("Wait", "Please wait before logging waste again.")
            return
        waste_type = app_state.get("scanned_waste_type") or self.scannedWasteType_var.get()
        if not waste_type or waste_type == "Waiting for scan...":
            messagebox.showwarning("No waste", "Please provide a valid waste type.")
            return
        # quantity fixed=1
        quantity = 1
        # classification: Recyclable => give 0.1 per item, Biodegradable => 0
        gained = 0.0
        if waste_type.lower().startswith("recycl"):
            gained = POINTS_PER_RECYCLABLE * quantity
        elif waste_type.lower().startswith("biodegrad"):
            gained = 0.0
        else:
            # fallback
            if waste_type.lower() == "recyclable":
                gained = POINTS_PER_RECYCLABLE * quantity
            elif waste_type.lower() == "biodegradable":
                gained = 0.0

        # Simulate POST /log_waste
        lrn = app_state["lrn"]
        if not lrn:
            messagebox.showerror("No LRN", "LRN missing.")
            return
        # update data
        students[lrn]["Credit Points"] = float(students[lrn].get("Credit Points",0.0)) + gained
        app_state["credit_points"] = students[lrn]["Credit Points"]
        save_json(STUDENTS_FILE, students)
        # log
        logs.append({"LRN": lrn, "waste_type": waste_type, "quantity": quantity, "timestamp": datetime.datetime.now().isoformat()})
        save_json(LOGS_FILE, logs)
        # clear scanned field
        app_state["scanned_waste_type"] = ""
        self.scannedWasteType_var.set("Waiting for scan...")
        # update UI
        self.update_student_display()
        self.update_leaderboard()
        messagebox.showinfo("Logged", f"Logged waste ({waste_type}). You gained {gained:.1f} points.")
        # cooldown
        app_state["can_log_waste"] = False
        self.after(3000, lambda: app_state.update({"can_log_waste": True}))

    def redeem_item(self):
        if not app_state["logged_in"]:
            messagebox.showwarning("Not logged in", "Please log in first to redeem.")
            return
        choice = self.redeem_select.get()
        if not choice or choice == "Select an item":
            messagebox.showwarning("Choose item", "Please select an item to redeem.")
            return
        # find item
        it = next((x for x in REDEEMABLE_ITEMS if x["name"] == choice), None)
        if not it:
            messagebox.showerror("Invalid", "Selected item invalid.")
            return
        confirm = messagebox.askyesno("Confirm", f"Are you sure you want to redeem {choice}?")
        if not confirm:
            return
        lrn = app_state["lrn"]
        current = float(students[lrn].get("Credit Points", 0.0))
        if current < it["pointsRequired"]:
            self.redeem_message_lbl.config(text="Not enough points.")
            return
        # deduct
        students[lrn]["Credit Points"] = round(current - it["pointsRequired"], 1)
        app_state["credit_points"] = students[lrn]["Credit Points"]
        save_json(STUDENTS_FILE, students)
        self.update_student_display()
        self.update_leaderboard()
        self.redeem_message_lbl.config(text=f"You have redeemed: {choice}. Remaining points: {fmt_points(app_state['credit_points'])}")

    def open_info_modal(self):
        if self.info_modal:
            return
        modal = tk.Toplevel(self)
        modal.title("Some Examples of Waste Types")
        modal.geometry("900x600")
        modal.transient(self)
        modal.grab_set()
        self.info_modal = modal
        modal.protocol("WM_DELETE_WINDOW", lambda: self.close_info_modal(modal))

        content = tk.Frame(modal, bg="white")
        content.pack(fill=tk.BOTH, expand=True)
        tk.Label(content, text="Some Examples of Waste Types", bg="white", font=("Segoe UI", 16, "bold")).pack(pady=8)
        cols = tk.Frame(content, bg="white")
        cols.pack(fill=tk.BOTH, expand=True, padx=12, pady=6)
        left = tk.Frame(cols, bg="white")
        right = tk.Frame(cols, bg="white")
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8)

        # left: recyclable
        tk.Label(left, text="Recyclable", bg="white", font=("Segoe UI", 14, "bold")).pack(anchor="w")
        pb = self.load_image("images/Waste Types/plastic_bottle.png", (140,120))
        if pb:
            l = tk.Label(left, image=pb, bg="white")
            l.image = pb
            l.pack(pady=6)
            tk.Label(left, text="Plastic Bottles", bg="white").pack()
        tc = self.load_image("images/Waste Types/tin_cans.png", (140,120))
        if tc:
            l2 = tk.Label(left, image=tc, bg="white")
            l2.image = tc
            l2.pack(pady=6)
            tk.Label(left, text="Tin Cans", bg="white").pack()

        # right: biodegradable
        tk.Label(right, text="Biodegradable", bg="white", font=("Segoe UI", 14, "bold")).pack(anchor="w")
        nb = self.load_image("images/Waste Types/notebook.jpg", (160,120))
        if nb:
            l3 = tk.Label(right, image=nb, bg="white")
            l3.image = nb
            l3.pack(pady=6)
            tk.Label(right, text="Notebooks", bg="white").pack()
        ct = self.load_image("images/Waste Types/carton.jpg", (160,120))
        if ct:
            l4 = tk.Label(right, image=ct, bg="white")
            l4.image = ct
            l4.pack(pady=6)
            tk.Label(right, text="Cartons", bg="white").pack()

        tk.Button(content, text="Close", command=lambda: self.close_info_modal(modal)).pack(pady=8)

    def close_info_modal(self, modal):
        modal.grab_release()
        modal.destroy()
        self.info_modal = None

    # --------------- Inactivity ----------------
    def reset_inactivity_timer(self, *args):
        self._last_activity = time.time()
        if self._inactivity_job:
            self.after_cancel(self._inactivity_job)
        self._inactivity_job = self.after(self.inactivity_seconds * 1000, self.handle_inactivity)

    def handle_inactivity(self):
        # auto-logout if logged in
        if app_state.get("logged_in"):
            messagebox.showinfo("Auto logout", "You were inactive. Logging out...")
            self.logout()

    def on_close(self):
        save_students_csv(STUDENTS_FILE, students)
        save_wastes_csv(WASTES_FILE, wastes)
        save_logs_csv(LOGS_FILE, logs)
        self.destroy()


# ----------------- Run App -----------------
if __name__ == "__main__":
    app = WastewiseApp()
    app.mainloop()