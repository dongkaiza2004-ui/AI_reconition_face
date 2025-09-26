import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from PIL import Image, ImageTk
from tkinter import Frame, Label, Canvas, Toplevel, Text, Button , Scrollbar
from information import xu_ly_diem_danh
from face_recognition_pi import start_face_recognition, stop_face_recognition, get_frame_and_msv, crop_to_3_2_and_resize
from calendar import monthrange
import tkinter.ttk as tkttk
import calendar
from datetime import datetime
import json
import cv2
import os

CAM_WIDTH = 1280
CAM_HEIGHT = 720

class DiemDanhApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Ứng dụng điểm danh")
        self.current_month = datetime.today().month
        self.current_year = datetime.today().year
        width = 800
        height = 500
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        self.root.geometry(f"{width}x{height}+{x}+{y}")

        self.style = ttk.Style("flatly")

        frame = ttk.Frame(self.root)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        self.diem_danh_btn = ttk.Button(frame, text="📷 Điểm danh", width=20,
                                        command=self.open_diem_danh_window, bootstyle=SUCCESS)
        self.diem_danh_btn.grid(row=0, column=0, padx=20, pady=20)

        self.cham_cong_btn = ttk.Button(frame, text="✅ Chấm Công", width=20,
                                        command=self.open_cham_cong, bootstyle=SUCCESS)
        self.cham_cong_btn.grid(row=0, column=2, padx=20, pady=20)

        self.danh_sach_btn = ttk.Button(frame, text="📋 Danh sách", width=20,
                                        command=self.show_danh_sach, bootstyle=INFO)
        self.danh_sach_btn.grid(row=0, column=1, padx=20, pady=20)

        self.root.bind("<Escape>", lambda e: self.root.destroy())
    def open_cham_cong(self):
        self.cham_cong_window = Toplevel(self.root)
        self.cham_cong_window.title("Chấm Công (Giờ ra)")
        self.cham_cong_window.geometry(f"{CAM_WIDTH}x{CAM_HEIGHT}")
        self.cham_cong_window.configure(bg="black")

        self.video_label_cham_cong = Label(self.cham_cong_window)
        self.video_label_cham_cong.pack(side="left", anchor="s", padx=10, pady=10)

        self.face_img_frame_cham_cong = Frame(self.cham_cong_window, width=int(CAM_WIDTH/9.3), height=int(CAM_HEIGHT/3.5), bg="black", highlightthickness=2, highlightbackground="green")
        self.face_img_frame_cham_cong.place(x=10, y=10)

        self.face_img_label_cham_cong = Label(self.face_img_frame_cham_cong, bg="black")
        self.face_img_label_cham_cong.pack(padx=2, pady=2)

        INFO_COLORS = {
            "Mã SV": "#FF4C4C",
            "Họ tên": "#FF9900",
            "Tổ": "#FFD700",
            "Ngày sinh": "#4CFF4C",
            "Chấm công lúc": "#00CFFF"
        }
        INFO_COLORS_EXTRA = {
            "Chức vụ": "#8A2BE2",
            "Giới tính": "#FF69B4",
            "Số Điện Thoại": "#20B2AA",
            "Email": "#A52A2A",
            "Địa chỉ": "#708090"
        }

        self.info_frame_left_cham_cong = ttk.Frame(self.cham_cong_window)
        self.info_frame_left_cham_cong.place(x=int(CAM_WIDTH/2.4), y=5, width=int(CAM_WIDTH/3.4), height=int(CAM_HEIGHT/2.3)-5)
        self.info_frame_right_cham_cong = ttk.Frame(self.cham_cong_window)
        self.info_frame_right_cham_cong.place(x=int(CAM_WIDTH/1.41), y=5, width=int(CAM_WIDTH/3.4), height=int(CAM_HEIGHT/2.3)-5)
        self.note = ttk.Frame(self.cham_cong_window,relief="groove")
        self.note.place(x=int(CAM_WIDTH/7.8), y=int(CAM_HEIGHT/9.5), width=int(CAM_WIDTH/3.5)-5, height=int(CAM_HEIGHT/5)+5)

        self.note_2 = ttk.Frame(self.cham_cong_window,relief="groove")
        self.note_2.place(x=int(CAM_WIDTH/7.8), y=10, width=int(CAM_WIDTH/3.5)-5, height=int(CAM_HEIGHT/10))
        self.status_label = ttk.Label(self.note_2, text="", font=("Helvetica", 12, "bold"), foreground="green")
        self.status_label.pack(padx=5, pady=5)
        self.status_label.config(foreground="green")
        canvas = Canvas(self.note, bg="white", highlightthickness=0)
        canvas.pack(fill="both", expand=True, padx=5, pady=5)

        # Danh sách màu và ghi chú
        legend = [
            ("red", "🔴 Chưa chấm công"),
            ("#00BFFF", "🔵 Tăng ca > 12h"),
            ("#32CD32", "🟢 Đã chấm công > 8h"),
            ("#FFD700", "🟡 Đã chấm công > 4h")
        ]

        # Vẽ từng ô vuông màu và văn bản bên cạnh
        start_y = 10
        box_size = 20
        spacing = 35

        for i, (color, text) in enumerate(legend):
            y = start_y + i * spacing
            # Hình vuông
            canvas.create_rectangle(10, y, 10 + box_size, y + box_size, fill=color, outline="black")
            # Ghi chú
            canvas.create_text(40 + box_size, y + box_size / 2, text=text, anchor="w", font=("Helvetica", 10, "bold"))

        self.info_frame_canvas = Frame(self.cham_cong_window, bg="black")
        self.info_frame_canvas.place(x=int(CAM_WIDTH/2.4), y=int(CAM_HEIGHT/2.3)+5, width=int(CAM_WIDTH/1.7), height=int(CAM_HEIGHT/1.8))

        self.info_labels_left_cham_cong = {}
        for label, color in INFO_COLORS.items():
            frame = ttk.Frame(self.info_frame_left_cham_cong, padding=10)
            frame.pack(fill="x", pady=5)
            lbl = ttk.Label(frame, text=f"{label}: ...", font=("Helvetica", 12, "bold"), foreground="black", background=color, anchor="w")
            lbl.pack(fill="x", expand=True)
            self.info_labels_left_cham_cong[label] = lbl

        self.info_labels_right_cham_cong = {}
        for label, color in INFO_COLORS_EXTRA.items():
            frame = ttk.Frame(self.info_frame_right_cham_cong, padding=10)
            frame.pack(fill="x", pady=5)
            lbl = ttk.Label(frame, text=f"{label}: ...", font=("Helvetica", 12, "bold"), foreground="black", background=color, anchor="w")
            lbl.pack(fill="x", expand=True)
            self.info_labels_right_cham_cong[label] = lbl

        self.running_cham_cong = True
        start_face_recognition()
        self.update_video_cham_cong()
    def update_video_cham_cong(self):
        if not self.running_cham_cong:
            return

        frame, msv = get_frame_and_msv()
        if frame is not None:
            cv2image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(cv2image)
            imgtk = ImageTk.PhotoImage(image=img.resize((int(CAM_WIDTH / 2.5), int(CAM_HEIGHT / 1.5))))
            self.video_label_cham_cong.imgtk = imgtk
            self.video_label_cham_cong.configure(image=imgtk)

        if msv:
            # === Cập nhật thời gian RA ===
            now = datetime.now()
            now_str = now.strftime("%H:%M")

            today_str = now.strftime("%Y-%m-%d")
            self.status_label.config(text=f"✅ Chấm công thành công \n lúc {today_str} {now_str}")
            # Load data và cập nhật giờ ra
            with open("data.json", "r+", encoding="utf-8") as f:
                data = json.load(f)
                if msv in data:
                    diem_danh_dict = data[msv].setdefault("diem_danh", {})
                    if today_str in diem_danh_dict:
                        diem_danh_dict[today_str]["ra"] = now_str
                    else:
                        diem_danh_dict[today_str] = {"ra": now_str}
                    f.seek(0)
                    json.dump(data, f, indent=4, ensure_ascii=False)
                    f.truncate()

                    info = data[msv]
                    image_path = info.get("anh")
                    if image_path and os.path.exists(image_path):
                        pil_img = crop_to_3_2_and_resize(image_path, size=(140, 200))
                        tk_img = ImageTk.PhotoImage(pil_img)
                        self.face_img_label_cham_cong.config(image=tk_img)
                        self.face_img_label_cham_cong.image = tk_img

                    self.info_labels_left_cham_cong["Mã SV"].config(text=f"Mã SV: {msv}")
                    self.info_labels_left_cham_cong["Họ tên"].config(text=f"Họ tên: {info.get('ten', '')}")
                    self.info_labels_left_cham_cong["Tổ"].config(text=f"Tổ: {info.get('to', '')}")
                    self.info_labels_left_cham_cong["Ngày sinh"].config(text=f"Ngày sinh: {info.get('ngay_sinh', '')}")
                    self.info_labels_left_cham_cong["Chấm công lúc"].config(text=f"Chấm công lúc: {today_str} {now_str}")

                    self.info_labels_right_cham_cong["Chức vụ"].config(text=f"Chức vụ: {info.get('chuc_vu', '...')}")
                    self.info_labels_right_cham_cong["Giới tính"].config(text=f"Giới tính: {info.get('gioi_tinh', '...')}")
                    self.info_labels_right_cham_cong["Số Điện Thoại"].config(text=f"Số ĐT: {info.get('so_dien_thoai', '...')}")
                    self.info_labels_right_cham_cong["Email"].config(text=f"Email: {info.get('email', '...')}")
                    self.info_labels_right_cham_cong["Địa chỉ"].config(text=f"Địa chỉ: {info.get('dia_chi', '...')}")
                    # Cập nhật các ngày đã điểm danh (dạng dict mới)
                    self.last_attended_timestamps = []

                    for day_str, ts in info.get("diem_danh", {}).items():
                        try:
                            if isinstance(ts, dict) and "vao" in ts:
                                self.last_attended_timestamps.append({
                                    "day": day_str,        # giữ lại ngày
                                    "vao": ts["vao"],
                                    "ra": ts.get("ra", None)
                                })
                            elif isinstance(ts, str):  # fallback kiểu cũ
                                dt = datetime.strptime(day_str, "%Y-%m-%d")
                                self.last_attended_timestamps.append(dt)
                        except Exception as e:
                            print("Lỗi parse điểm danh:", ts, e)

                    self.draw_attendance_calendar_real(self.last_attended_timestamps)

        self.cham_cong_window.after(10, self.update_video_cham_cong)

    def draw_attendance_calendar_real(self, attended_timestamps, month=None, year=None):
        for widget in self.info_frame_canvas.winfo_children():
            widget.destroy()

        today = datetime.today()
        self.current_month = month or today.month
        self.current_year = year or today.year

        canvas = Canvas(self.info_frame_canvas, bg="white", highlightthickness=0)
        canvas.pack(fill="both", expand=True)

        canvas.create_text(400, 20, text=f"{calendar.month_name[self.current_month]} {self.current_year}", font=("Helvetica", 16, "bold"))

        Button(self.info_frame_canvas, text="◀", command=lambda: self.change_calendar_month(-1), bg="white").place(relx=0.05, rely=0.01)
        Button(self.info_frame_canvas, text="▶", command=lambda: self.change_calendar_month(1), bg="white").place(relx=0.90, rely=0.01)

        weekdays = ["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"]
        cell_w = 100
        cell_h = 50
        offset_x = 50
        offset_y = 50

        for i, day in enumerate(weekdays):
            x = offset_x + i * cell_w
            canvas.create_rectangle(x, offset_y, x + cell_w, offset_y + cell_h, fill="lightgray", outline="gray")
            canvas.create_text(x + cell_w / 2, offset_y + cell_h / 2, text=day, font=("Helvetica", 10, "bold"))

        cal = calendar.Calendar(firstweekday=6)
        days = list(cal.itermonthdays(self.current_year, self.current_month))

        # attended_timestamps dạng: List[datetime] hoặc List[Tuple[datetime, datetime]]
        day_to_duration = {}

        for ts in attended_timestamps:
            if isinstance(ts, dict) and "vao" in ts and "ra" in ts and "day" in ts:
                try:
                    dt_in = datetime.strptime(f"{ts['day']} {ts['vao']}", "%Y-%m-%d %H:%M")
                    dt_out = datetime.strptime(f"{ts['day']} {ts['ra']}", "%Y-%m-%d %H:%M")

                    if dt_in.year == self.current_year and dt_in.month == self.current_month:
                        duration = (dt_out - dt_in).total_seconds() / 3600
                        day_to_duration[dt_in.day] = duration
                except Exception as e:
                    print("Lỗi ghép thời gian:", ts, e)


        row = 0
        col = 0
        for day in days:
            if day == 0:
                col += 1
                if col > 6:
                    col = 0
                    row += 1
                continue

            x = offset_x + col * cell_w
            y = offset_y + (row + 1) * cell_h

            # Mặc định: đỏ
            bg = "red"
            duration = day_to_duration.get(day)

            if duration is not None:
                if duration >= 12:
                    bg = "#00BFFF"   # xanh biển (DeepSkyBlue)
                elif duration >= 8:
                    bg = "#32CD32"   # xanh lá (LimeGreen)
                elif duration >= 4:
                    bg = "#FFD700"  # vàng

            canvas.create_rectangle(x, y, x + cell_w, y + cell_h, fill=bg, outline="black")
            canvas.create_text(x + cell_w / 2, y + cell_h / 2, text=str(day), fill="white", font=("Helvetica", 10, "bold"))

            col += 1
            if col > 6:
                col = 0
                row += 1


    def open_diem_danh_window(self):
        self.cam_window = Toplevel(self.root)
        self.cam_window.title("Điểm danh")
        self.cam_window.geometry(f"{CAM_WIDTH}x{CAM_HEIGHT}")
        self.cam_window.configure(bg="black")

        self.video_label = Label(self.cam_window)
        self.video_label.pack(side="left", anchor="s", padx=10, pady=10)

        self.face_img_frame = Frame(self.cam_window, width=int(CAM_WIDTH/9.3), height=int(CAM_HEIGHT/3.5), bg="black", highlightthickness=2, highlightbackground="blue")
        self.face_img_frame.place(x=10, y=10)

        self.face_img_label = Label(self.face_img_frame, bg="black")
        self.face_img_label.pack(padx=2, pady=2)

        INFO_COLORS = {
            "Mã SV": "#FF4C4C",
            "Họ tên": "#FF9900",
            "Tổ": "#FFD700",
            "Ngày sinh": "#4CFF4C",
            "Điểm danh lúc": "#00CFFF"
        }
        INFO_COLORS_EXTRA = {
            "Chức vụ": "#8A2BE2",
            "Giới tính": "#FF69B4",
            "Số Điện Thoại": "#20B2AA",
            "Email": "#A52A2A",
            "Địa chỉ": "#708090"
        }

        self.info_frame_left = ttk.Frame(self.cam_window)
        self.info_frame_left.place(x=int(CAM_WIDTH/2.4), y=5, width=int(CAM_WIDTH/3.4), height=int(CAM_HEIGHT/2.3)-5)
        self.info_frame_right = ttk.Frame(self.cam_window)
        self.info_frame_right.place(x=int(CAM_WIDTH/1.41), y=5, width=int(CAM_WIDTH/3.4), height=int(CAM_HEIGHT/2.3)-5)

        self.note = ttk.Frame(self.cam_window,relief="groove")
        self.note.place(x=int(CAM_WIDTH/7.8), y=int(CAM_HEIGHT/9.5), width=int(CAM_WIDTH/3.5)-5, height=int(CAM_HEIGHT/5)+5)

        self.note_2 = ttk.Frame(self.cam_window,relief="groove")
        self.note_2.place(x=int(CAM_WIDTH/7.8), y=10, width=int(CAM_WIDTH/3.5)-5, height=int(CAM_HEIGHT/10))
        self.status_label = ttk.Label(self.note_2, text="", font=("Helvetica", 12, "bold"), foreground="green")
        self.status_label.pack(padx=5, pady=5)
        self.status_label.config(foreground="green")
        canvas = Canvas(self.note, bg="white", highlightthickness=0)
        canvas.pack(fill="both", expand=True, padx=5, pady=5)

        # Danh sách màu và ghi chú
        legend = [
            ("red", "🔴 Chưa chấm công"),
            ("#00BFFF", "🔵 Tăng ca > 12h"),
            ("#32CD32", "🟢 Đã chấm công > 8h"),
            ("#FFD700", "🟡 Đã chấm công > 4h")
        ]

        # Vẽ từng ô vuông màu và văn bản bên cạnh
        start_y = 10
        box_size = 20
        spacing = 35

        for i, (color, text) in enumerate(legend):
            y = start_y + i * spacing
            # Hình vuông
            canvas.create_rectangle(10, y, 10 + box_size, y + box_size, fill=color, outline="black")
            # Ghi chú
            canvas.create_text(40 + box_size, y + box_size / 2, text=text, anchor="w", font=("Helvetica", 10, "bold"))

        self.info_frame_canvas = Frame(self.cam_window, bg="black")
        self.info_frame_canvas.place(x=int(CAM_WIDTH/2.4), y=int(CAM_HEIGHT/2.3)+5, width=int(CAM_WIDTH/1.7), height=int(CAM_HEIGHT/1.8))

        self.info_labels_right = {}
        for label, color in INFO_COLORS_EXTRA.items():
            frame = ttk.Frame(self.info_frame_right, padding=10)
            frame.pack(fill="x", pady=5)
            lbl = ttk.Label(frame, text=f"{label}: ...", font=("Helvetica", 12, "bold"),
                            foreground="black", background=color, anchor="w")
            lbl.pack(fill="x", expand=True)
            self.info_labels_right[label] = lbl

        self.info_labels_left = {}
        for label, color in INFO_COLORS.items():
            frame = ttk.Frame(self.info_frame_left, padding=10)
            frame.pack(fill="x", pady=5)
            lbl = ttk.Label(frame, text=f"{label}: ...", font=("Helvetica", 12, "bold"),
                            foreground="black", background=color, anchor="w")
            lbl.pack(fill="x", expand=True)
            self.info_labels_left[label] = lbl

        self.running = True
        start_face_recognition()
        self.update_video()

    def change_calendar_month(self, delta):
        self.current_month += delta
        if self.current_month > 12:
            self.current_month = 1
            self.current_year += 1
        elif self.current_month < 1:
            self.current_month = 12
            self.current_year -= 1
        self.draw_attendance_calendar_real(self.last_attended_timestamps, self.current_month, self.current_year)

    def update_video(self):
        if not self.running:
            return

        frame, msv = get_frame_and_msv()
        if frame is not None:
            cv2image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(cv2image)
            imgtk = ImageTk.PhotoImage(image=img.resize((int(CAM_WIDTH / 2.5), int(CAM_HEIGHT / 1.5))))
            self.video_label.imgtk = imgtk
            self.video_label.configure(image=imgtk)

        if msv:
            info = xu_ly_diem_danh(msv)
            if info:
                lan_diem_danh = info.get("lan_diem_danh", "")
                if lan_diem_danh:
                    self.status_label.config(text="✅ Điểm danh thành công \n lúc " + lan_diem_danh)
                else:
                    self.status_label.config(text="📌 Đã điểm danh rồi")
                image_path = info.get("anh")
                if image_path and os.path.exists(image_path):
                    pil_img = crop_to_3_2_and_resize(image_path, size=(140, 200))
                    tk_img = ImageTk.PhotoImage(pil_img)
                    self.face_img_label.config(image=tk_img)
                    self.face_img_label.image = tk_img

                # Cập nhật thông tin
                self.info_labels_left["Mã SV"].config(text=f"Mã SV: {msv}")
                self.info_labels_left["Họ tên"].config(text=f"Họ tên: {info.get('ten', '')}")
                self.info_labels_left["Tổ"].config(text=f"Tổ: {info.get('to', '')}")
                self.info_labels_left["Ngày sinh"].config(text=f"Ngày sinh: {info.get('ngay_sinh', '')}")
                self.info_labels_left["Điểm danh lúc"].config(text=f"Điểm danh lúc: {info.get('lan_diem_danh', '')}")

                self.info_labels_right["Chức vụ"].config(text=f"Chức vụ: {info.get('chuc_vu', '...')}")
                self.info_labels_right["Giới tính"].config(text=f"Giới tính: {info.get('gioi_tinh', '...')}")
                self.info_labels_right["Số Điện Thoại"].config(text=f"Số ĐT: {info.get('so_dien_thoai', '...')}")
                self.info_labels_right["Email"].config(text=f"Email: {info.get('email', '...')}")
                self.info_labels_right["Địa chỉ"].config(text=f"Địa chỉ: {info.get('dia_chi', '...')}")

                # Cập nhật các ngày đã điểm danh (dạng dict mới)
                self.last_attended_timestamps = []

                for day_str, ts in info.get("diem_danh", {}).items():
                    try:
                        if isinstance(ts, dict) and "vao" in ts:
                            self.last_attended_timestamps.append({
                                "day": day_str,        # giữ lại ngày
                                "vao": ts["vao"],
                                "ra": ts.get("ra", None)
                            })
                        elif isinstance(ts, str):  # fallback kiểu cũ
                            dt = datetime.strptime(day_str, "%Y-%m-%d")
                            self.last_attended_timestamps.append(dt)
                    except Exception as e:
                        print("Lỗi parse điểm danh:", ts, e)

                self.draw_attendance_calendar_real(self.last_attended_timestamps)


        self.cam_window.after(10, self.update_video)


    def show_danh_sach(self):

        month = self.current_month
        year = self.current_year
        days_in_month = monthrange(year, month)[1]

        window = ttk.Toplevel(self.root)
        window.title(f"Danh sách điểm danh tháng {self.current_month}/{self.current_year}")
        window.state('zoomed')

        nav_frame = ttk.Frame(window)
        nav_frame.pack(fill="x")

        ttk.Label(nav_frame, text=f"Tháng {self.current_month} / {self.current_year}", font=("Helvetica", 12, "bold")).pack(side="top", pady=5)

        prev_btn = ttk.Button(nav_frame, text="◀ Tháng trước", command=lambda: self.change_month(-1, window))
        prev_btn.pack(side="left", padx=10, pady=5)

        next_btn = ttk.Button(nav_frame, text="Tháng sau ▶", command=lambda: self.change_month(1, window))
        next_btn.pack(side="right", padx=10, pady=5)

        self.draw_danh_sach_table(window)

    def change_month(self, delta, parent_window):
        self.current_month += delta
        if self.current_month < 1:
            self.current_month = 12
            self.current_year -= 1
        elif self.current_month > 12:
            self.current_month = 1
            self.current_year += 1
        parent_window.destroy()
        self.show_danh_sach()

    def draw_danh_sach_table(self, window):
        days_in_month = monthrange(self.current_year, self.current_month)[1]

        frame = ttk.Frame(window)
        frame.pack(fill="both", expand=True)

        columns = ["Tên", "Mã SV"] + [str(i) for i in range(1, days_in_month + 1)] + ["Công"]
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
                danh_sach = info.get("diem_danh", [])
                check_days = ["x"] * days_in_month
                total_cong = 0.0

                for i in range(days_in_month):
                    day_date = datetime(self.current_year, self.current_month, i + 1)
                    if day_date.weekday() == 6:  # Sunday
                        check_days[i] = "cn"

                for day_str, ts in danh_sach.items():
                    try:
                        dt_in = datetime.strptime(f"{day_str} {ts['vao']}", "%Y-%m-%d %H:%M")
                        if dt_in.year == self.current_year and dt_in.month == self.current_month:
                            idx = dt_in.day - 1
                            cong = 0
                            if "ra" in ts:
                                dt_out = datetime.strptime(f"{day_str} {ts['ra']}", "%Y-%m-%d %H:%M")
                                hours = (dt_out - dt_in).total_seconds() / 3600
                                if hours >= 12:
                                    cong = 1.5
                                elif hours >= 8:
                                    cong = 1.0
                                elif hours >= 4:
                                    cong = 0.5
                                else:
                                    cong = 0
                            check_days[idx] = cong if check_days[idx] == "x" else check_days[idx]
                            if isinstance(check_days[idx], (int, float)):
                                total_cong += check_days[idx]
                    except Exception as e:
                        print("⛔ Lỗi xử lý điểm danh:", e)



                row = [name, msv] + check_days + [total_cong]
                tree.insert("", "end", values=row)

        except Exception as e:
            print("Lỗi đọc dữ liệu:", e)
            tree.insert("", "end", values=["Không có dữ liệu"] + [""] * (len(columns) - 1))


if __name__ == "__main__":
    root = ttk.Window(themename="flatly")  # dùng theme sáng
    app = DiemDanhApp(root)
    root.mainloop()