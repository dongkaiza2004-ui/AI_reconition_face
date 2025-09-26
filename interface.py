import schedule
import threading
import time
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from PIL import Image, ImageTk
from tkinter import Frame, Label, Canvas
from face_recognition_pi import start_face_recognition, get_frame_and_msv, crop_to_3_2_and_resize
import cv2, os, json, calendar
from datetime import datetime
from calendar import monthrange
from ttkbootstrap import Label as ttkLabel
import pickle
from data_sync import DownloadManager, export_to_google_sheet

class ChamCongGiaoDien:
    def __init__(self, root):
        self.root = root
        self.root.title("Chấm công khuôn mặt")
        self.root.geometry("1280x720")
        self.root.update()
        root.attributes('-fullscreen', True)
        self.running = True
        self.is_chamcong_mode = True

        self.top_bar = Frame(self.root, height=40, bg="#cc0000")
        self.top_bar.pack(fill="x")

        self.btn_chamcong = ttk.Button(self.top_bar, text="Check In", command=self.show_chamcong_1, bootstyle="success")
        self.btn_chamcong.pack(side="left", padx=5, pady=5)

        self.btn_out = ttk.Button(self.top_bar, text="Check Out", command=self.show_ra, bootstyle="info")
        self.btn_out.pack(side="left", padx=5, pady=5)

        self.btn_danhsach = ttk.Button(self.top_bar, text="Bảng công", command=self.show_danhsach_window, bootstyle="warning")
        self.btn_danhsach.pack(side="left", padx=5, pady=5)

        self.btn_export = ttk.Button(self.top_bar, text="Xuất Google Sheet", command=lambda: threading.Thread(target=lambda: export_to_google_sheet(self), daemon=True).start(), bootstyle="warning")
        self.btn_export.pack(side="left", padx=5, pady=5)

        self.btn_export = ttk.Button(self.top_bar, text="Download Data", command=lambda: threading.Thread(target=lambda: DownloadManager(self).Download_Data(), daemon=True).start(), bootstyle="warning")
        self.btn_export.pack(side="left", padx=5, pady=5)

        self.lbl_current_mode = ttk.Label(self.top_bar, bootstyle="light", font=("Arial", 12), foreground="black")
        self.lbl_current_mode.pack(side="right", padx=10, pady=5)

        self.layout_main = Frame(self.root, bg="#cc0000")
        self.layout_main.pack(fill="both", expand=True)

        self.video_label = None
        self.anh_nv = None
        self.lbl_msv = None
        self.lbl_ten = None
        self.lbl_to = None
        self.lbl_ns = None
        self.is_ra_mode = False
        self.current_msv = None
        self.face_not_found_count = 0
        self.has_checked_attendance = False

        self.show_chamcong()

        threading.Thread(target=start_face_recognition, daemon=True).start()
        threading.Thread(target=self.recognition_loop, daemon=True).start()
        self.update_video_frame()
        self.update_header_color()
        self.video_size = (1100, 800)

    
    def update_header_color(self):
        if self.is_chamcong_mode:
            self.top_bar.config(bg="#98d9a1")  # Màu nền cho header khi ở chế độ "chấm công"
            self.lbl_current_mode.config(text="Check In",font=("Helvetica", 12, "bold"))
        else:
            if self.is_ra_mode:
                self.top_bar.config(bg="#17a2b8")  # Màu nền cho header khi ở chế độ "Ra"
                self.lbl_current_mode.config(text="Check Out",font=("Helvetica", 12, "bold")) 
            else:
                self.top_bar.config(bg="#f1c40f")
                self.lbl_current_mode.config(text="Bảng công",font=("Helvetica", 12, "bold")) 
    def show_chamcong_1(self):
        print("Chuyen sang che do in")
        self.is_ra_mode = False
        self.is_chamcong_mode = True
        self.update_header_color()
        for widget in self.layout_main.winfo_children():  
            widget.destroy()
        self.show_chamcong()
    def show_ra(self):
        print("Chuyen sang che do out")
        self.is_ra_mode = True
        self.is_chamcong_mode = False
        self.update_header_color()
        for widget in self.layout_main.winfo_children():  
            widget.destroy()
        self.show_chamcong()

    def show_danhsach_window(self):
        self.is_chamcong_mode = False
        self.is_ra_mode = False
        self.update_header_color()
        for widget in self.layout_main.winfo_children():
            widget.destroy()

        if not hasattr(self, "current_month"):
            now = datetime.now()
            self.current_month = now.month
            self.current_year = now.year

        nav_frame = Frame(self.layout_main, bg="#e6ffe6")
        nav_frame.pack(fill="x", pady=5)

        def prev_month():
            self.current_month -= 1
            if self.current_month == 0:
                self.current_month = 12
                self.current_year -= 1
            self.show_danhsach_window()

        def next_month():
            self.current_month += 1
            if self.current_month == 13:
                self.current_month = 1
                self.current_year += 1
            self.show_danhsach_window()

        btn_prev = ttk.Button(nav_frame, text="← Tháng trước", command=prev_month)
        btn_prev.pack(side="left", padx=10)

        ttk.Label(nav_frame, text=f"Tháng {self.current_month} / {self.current_year}", font=("Helvetica", 12, "bold"), background="#e6ffe6").pack(side="left", expand=True)

        btn_next = ttk.Button(nav_frame, text="Tháng sau →", command=next_month)
        btn_next.pack(side="right", padx=10)
        self.draw_danhsach_table(self.layout_main, self.current_month, self.current_year)

    def draw_danhsach_table(self, parent, month, year):
        days_in_month = monthrange(year, month)[1]

        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True)

        columns = ["Mã SV"] + [str(i) for i in range(1, days_in_month + 1)] + ["Công"]
        tree = ttk.Treeview(frame, columns=columns, show="headings")

        for col in columns:
            width = 120 if col in ["Tên", "Mã SV"] else 40
            tree.heading(col, text=col)
            tree.column(col, width=width, anchor="center")

        tree.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        try:
            with open("data.json", "r", encoding="utf-8") as f:
                data = json.load(f)

            for msv, info in data.items():
                name = info.get("ten", "???")
                danh_sach = info.get("diem_danh", {})
                check_days = ["x"] * days_in_month
                total_cong = 0.0

                for i in range(days_in_month):
                    day_date = datetime(year, month, i + 1)
                    if day_date.weekday() == 6:
                        check_days[i] = "cn"

                for day_str, records in danh_sach.items():
                    try:
                        day_dt = datetime.strptime(day_str, "%Y-%m-%d")
                        if day_dt.year == year and day_dt.month == month:
                            idx = day_dt.day - 1
                            total_seconds = 0

                            for record in records:
                                if "vao" in record and "ra" in record:
                                    t_in = datetime.strptime(f"{day_str} {record['vao']}", "%Y-%m-%d %H:%M")
                                    t_out = datetime.strptime(f"{day_str} {record['ra']}", "%Y-%m-%d %H:%M")
                                    delta = (t_out - t_in).total_seconds()
                                    if delta > 0:
                                        total_seconds += delta

                            hours = total_seconds / 3600
                            cong = 0
                            if hours >= 12:
                                cong = 1.5
                            elif hours >= 8:
                                cong = 1.0
                            elif hours >= 4:
                                cong = 0.5

                            if check_days[idx] != "cn":
                                check_days[idx] = cong
                                total_cong += cong

                    except Exception as e:
                        print("Lỗi xử lý điểm danh:", e)

                row = [msv] + check_days + [round(total_cong, 2)]
                tree.insert("", "end", values=row)

        except Exception as e:
            print("Lỗi đọc dữ liệu:", e)
            tree.insert("", "end", values=["Không có dữ liệu"] + [""] * (len(columns) - 1))


    def show_chamcong(self):
        for widget in self.layout_main.winfo_children():
            widget.destroy()

        self.layout_main.columnconfigure(0, weight=1)
        self.layout_main.columnconfigure(1, weight=2)
        self.layout_main.rowconfigure(0, weight=1)

        self.left_frame = Frame(self.layout_main, relief="solid", borderwidth=1, width=435, bg="#e6ffe6")
        self.left_frame.grid(row=0, column=0, sticky="nsew")

        self.right_frame = Frame(self.layout_main, relief="solid", borderwidth=1, width=435, bg="#e6ffe6")
        self.right_frame.grid(row=0, column=1, sticky="nsew")

        self.init_left_frame()
        self.reset_info()
        self.init_right_frame()
    def init_left_frame(self):
        font_style = ("Helvetica", 12)

        self.top_left = Frame(self.left_frame, bg="#e6ffe6")
        self.top_left.pack(side="top", fill="x")
        self.left_frame.pack_propagate(False)  # 🟢 KHÔNG tự co
        
        self.image_box = Frame(self.top_left, bg="white", relief="solid", borderwidth=2, width=435, height=260)
        self.image_box.pack( padx=0, pady=0)
        self.image_box.pack_propagate(False) 
        self.anh_nv = Label(self.image_box, bg="white", width=160, height=200, borderwidth=1)
        self.anh_nv.pack(side="left", padx=10, pady=5)

        self.logo_img = None
        self.logo = Label(self.image_box, bg="gray", width=230, height=230, borderwidth=1)
        self.logo.pack(side="left", padx=10, pady=5)

        if os.path.exists("logo.png"):
            logo_pil = Image.open("logo.png").resize((230, 230))
            self.logo_img = ImageTk.PhotoImage(logo_pil)
            self.logo.config(image=self.logo_img, text="")

        self.tt_frame = Frame(self.left_frame, bg="white", relief="solid", borderwidth=2, width=435, height=250)
        self.tt_frame.pack(side="top", padx=0, pady=0)
        self.tt_frame.pack_propagate(False)  

        self.lbl_ttv = Label(self.tt_frame, text="Thong tin", font=font_style, bg="white",fg="#FF6600")
        self.lbl_ttv.pack(padx=5,pady=5)
        self.lbl_msv = Label(self.tt_frame, text="Mã SV: -", font=font_style, bg="white")
        self.lbl_msv.pack(pady=5)
        self.lbl_ten = Label(self.tt_frame, text="Họ tên: -", font=font_style, bg="white")
        self.lbl_ten.pack(pady=5)
        self.lbl_to = Label(self.tt_frame, text="Tổ: -", font=font_style, bg="white")
        self.lbl_to.pack(pady=5)
        self.lbl_ns = Label(self.tt_frame, text="Ngày sinh: -", font=font_style, bg="white")
        self.lbl_ns.pack(pady=5)
        self.lbl_tt = Label(self.tt_frame, text="Trạng Thái: -", font=font_style, bg="white")
        self.lbl_tt.pack(pady=5)

        self.calendar_frame = Frame(self.left_frame, bg="white", relief="solid", borderwidth=2, width=435, height=300)
        self.calendar_frame.pack(side="bottom", padx=0, pady=0)
        self.calendar_frame.pack_propagate(False) 

        now = datetime.now()
        today = now.date()
        today_day = now.day
        year = now.year
        month = now.month

        cal = calendar.Calendar(calendar.MONDAY)
        month_days = cal.monthdayscalendar(year, month)

        self.calendar_grid = Frame(self.calendar_frame, bg="white")
        self.calendar_grid.pack(expand=True, fill="both")

        for i in range(7):
            self.calendar_grid.grid_columnconfigure(i, weight=1)
        for i in range(len(month_days) + 1):
            self.calendar_grid.grid_rowconfigure(i, weight=1)

        days = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
        for idx, day in enumerate(days):
            lbl = Label(self.calendar_grid, text=day, font=font_style, bg="white", borderwidth=1, relief="solid")
            lbl.grid(row=0, column=idx, sticky="nsew", padx=1, pady=1)

        for row_idx, week in enumerate(month_days, start=1):
            for col_idx, day in enumerate(week):
                if day == 0:
                    lbl = Label(self.calendar_grid, text="", font=font_style, bg="white", borderwidth=1, relief="solid")
                else:
                    current_date = datetime(year, month, day).date()
                    if current_date == today:
                        lbl = ttkLabel(
                            self.calendar_grid,
                            text=str(day),
                            font=("Helvetica", 12, "bold"),
                            bootstyle="danger-inverse",
                            anchor="center",
                            relief="solid"
                        )
                    else:
                        lbl = Label(self.calendar_grid, text=str(day), font=font_style, bg="white", borderwidth=1, relief="solid")
                lbl.grid(row=row_idx, column=col_idx, sticky="nsew", padx=1, pady=1)

    def init_right_frame(self):
        self.video_label = Label(self.right_frame, bg="#e6ffe6")
        self.video_label.pack(fill="both", expand=True, padx=10, pady=10)
    def update_video_frame(self):
        if not self.running:
            return
        frame, _ = get_frame_and_msv(detect=True)

        if frame is not None and self.video_label and self.video_label.winfo_exists():
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            label_width = self.video_label.winfo_width()
            label_height = self.video_label.winfo_height()

            def closest_size(w, h):
                sizes = [(1100, 800), (800, 600), (400, 250)]
                return min(sizes, key=lambda s: abs(s[0] - w) + abs(s[1] - h))

            target_width, target_height = closest_size(label_width, label_height)

            resized = cv2.resize(rgb_frame, (target_width, target_height))
            img = Image.fromarray(resized)
            imgtk = ImageTk.PhotoImage(image=img)

            self.video_label.imgtk = imgtk
            self.video_label.configure(image=imgtk)

        self.root.after(30, self.update_video_frame)

    def recognition_loop(self):
        while self.running:
            frame, msv = get_frame_and_msv(detect=True)

            if msv:
                if msv != self.current_msv:
                    self.current_msv = msv
                    self.has_checked_attendance = False

                self.face_not_found_count = 0

                if not self.has_checked_attendance:
                    self.save_attendance(msv)
                    self.has_checked_attendance = True

                self.display_info(msv)

            else:
                if self.current_msv is not None:
                    self.face_not_found_count += 1
                    if self.face_not_found_count >= 2:
                        self.reset_info()
                        self.current_msv = 0
                        self.has_checked_attendance = False

            time.sleep(0.5)  
    def save_attendance(self, msv):
        today = datetime.now().strftime("%Y-%m-%d")
        now_time = datetime.now().strftime("%H:%M")

        try:
            with open("data.json", "r", encoding="utf-8") as f:
                data = json.load(f)

            if msv not in data:
                print(f"[LỖI] Không tìm thấy thông tin cho mã: {msv}")
                return

            if "diem_danh" not in data[msv]:
                data[msv]["diem_danh"] = {}
            if today not in data[msv]["diem_danh"]:
                data[msv]["diem_danh"][today] = []

            log_list = data[msv]["diem_danh"][today]

            if self.is_ra_mode:
                if log_list:
                    last_entry = log_list[-1]
                    if "vao" in last_entry:
                        if "ra" in last_entry:
                            last_entry["ra"] = now_time
                            print(f"[INFO] Ghi đè giờ ra: {now_time} cho {msv}")
                        else:
                            last_entry["ra"] = now_time
                            print(f"[INFO] Ghi giờ ra: {now_time} cho {msv}")
                    else:
                        print(f"[WARN] Không tìm thấy giờ vào hợp lệ, bỏ qua ghi ra")
                else:
                    print(f"[WARN] Không có giờ vào nào để ghi giờ ra")
                # Giữ chế độ "ra" mà không reset
                # self.is_ra_mode = False  # Không reset tự động về chế độ "chấm công"

            else:
                # CHẾ ĐỘ VÀO
                if log_list and "vao" in log_list[-1] and "ra" not in log_list[-1]:
                    print(f"[INFO] Đã có giờ vào chưa ra hôm nay, bỏ qua.")
                else:
                    log_list.append({"vao": now_time})
                    print(f"[INFO] Ghi giờ vào: {now_time} cho {msv}")

            # Ghi lại dữ liệu
            with open("data.json", "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

        except Exception as e:
            print("Lỗi ghi điểm danh:", e)

    def display_info(self, msv):
        try:
            with open("data.json", "r", encoding="utf-8") as f:
                data = json.load(f)
                if msv in data:
                    info = data[msv]
                    image_path = info.get("anh")

                    if image_path and os.path.exists(image_path):
                        img = crop_to_3_2_and_resize(image_path, size=(160, 200))
                        img_tk = ImageTk.PhotoImage(img)
                        if self.anh_nv and self.anh_nv.winfo_exists():
                            self.anh_nv.configure(image=img_tk, text="")
                            self.anh_nv.image = img_tk

                    if self.lbl_ttv and self.lbl_ttv.winfo_exists():
                        self.lbl_ttv.config(text=f"THÔNG TIN", fg="#FF6600", font=("Helvetica", 12, "bold"))
                    if self.lbl_msv and self.lbl_msv.winfo_exists():
                        self.lbl_msv.config(text=f"Mã SV: {msv}")
                    if self.lbl_ten and self.lbl_ten.winfo_exists():
                        self.lbl_ten.config(text=f"Họ tên: {info.get('ten', '-')}")
                    if self.lbl_to and self.lbl_to.winfo_exists():
                        self.lbl_to.config(text=f"Tổ: {info.get('to', '-')}")
                    if self.lbl_ns and self.lbl_ns.winfo_exists():
                        self.lbl_ns.config(text=f"Ngày sinh: {info.get('ngay_sinh', '-')}")
                    if self.lbl_tt and self.lbl_tt.winfo_exists():
                        self.lbl_tt.config(text=f"Trạng Thái: Đã Nhận Diện Thành Công")
        except Exception as e:
            print("Lỗi đọc dữ liệu:", e)

    def reset_info(self):
        if self.lbl_ttv and self.lbl_ttv.winfo_exists():
            self.lbl_ttv.config(text=f"THÔNG TIN", fg="#FF6600", font=("Helvetica", 12, "bold"))
        if self.lbl_msv and self.lbl_msv.winfo_exists():
            self.lbl_msv.config(text="Mã SV: -")
        if self.lbl_ten and self.lbl_ten.winfo_exists():
            self.lbl_ten.config(text="Họ tên: -")
        if self.lbl_to and self.lbl_to.winfo_exists():
            self.lbl_to.config(text="Tổ: -")
        if self.lbl_ns and self.lbl_ns.winfo_exists():
            self.lbl_ns.config(text="Ngày sinh: -")
        if self.lbl_tt and self.lbl_tt.winfo_exists():
            self.lbl_tt.config(text="Trạng Thái: -")

        white_img = Image.new("RGB", (160, 200), color="white")
        white_img_tk = ImageTk.PhotoImage(white_img)
        if self.anh_nv and self.anh_nv.winfo_exists():
            self.anh_nv.configure(image=white_img_tk, text="")
            self.anh_nv.image = white_img_tk

def auto_export_task(app):
        schedule.every().day.at("00:00").do(lambda: export_to_google_sheet(app))


def run_schedule():
        while True:
            schedule.run_pending()
            time.sleep(60)

        thread = threading.Thread(target=run_schedule, daemon=True)
        thread.start()

if __name__ == "__main__":
    root = ttk.Window(themename="litera")  # hoặc tk.Tk()
    app = ChamCongGiaoDien(root)
    auto_export_task(app)
    root.mainloop()

