import os
import json
import shutil
import zipfile
import pickle
import time
from datetime import datetime
from calendar import monthrange

import gspread
from oauth2client.service_account import ServiceAccountCredentials
from gspread_formatting import CellFormat, Color, format_cell_range, TextFormat
from gspread.exceptions import SpreadsheetNotFound
from pydrive.auth import GoogleAuth
from pydrive.drive import GoogleDrive

# ✅ Import để cập nhật known_encodings toàn cục
from face_recognition_pi import update_known_data

FOLDER_NAME = "Data"
TARGET_FILE_NAME = "encodings_aligned.pkl"
LOCAL_PATH = "encodings_aligned.pkl"
DATASET_ZIP_NAME = "dataset.zip"
DATA_JSON_NAME = "data.json"


class DownloadManager:
    def __init__(self, gui):
        self.gui = gui

    def authenticate(self):
        gauth = GoogleAuth()
        try:
            gauth.LoadCredentialsFile("creds.json")
        except:
            print("⚠️ Không thể load creds.json, cần xác thực lại.")

        if gauth.credentials is None or gauth.access_token_expired:
            gauth.LocalWebserverAuth()
            gauth.SaveCredentialsFile("creds.json")
        else:
            print("🔑 Đã load credentials từ creds.json")

        return GoogleDrive(gauth)

    def find_folder_by_name(self, drive, name):
        query = f"title='{name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
        folders = drive.ListFile({'q': query}).GetList()
        return folders[0]['id'] if folders else None

    def find_file_in_folder(self, drive, folder_id, filename):
        query = f"'{folder_id}' in parents and trashed=false and title='{filename}'"
        files = drive.ListFile({'q': query}).GetList()
        return files[0] if files else None

    def download_file(self, file_drive, local_path):
        if os.path.exists(local_path):
            os.remove(local_path)
            print(f"🗑️ Đã xóa file cũ: {local_path}")
        file_drive.GetContentFile(local_path)
        print(f"✅ Đã tải về file: {local_path}")

    def Download_Data(self):
        self.gui.top_bar.config(bg="#ffffff")
        self.gui.lbl_current_mode.config(text="Đang tải dữ liệu...", font=("Helvetica", 12, "bold"))
        drive = self.authenticate()
        folder_id = self.find_folder_by_name(drive, FOLDER_NAME)
        if not folder_id:
            print(f"❌ Không tìm thấy thư mục '{FOLDER_NAME}' trên Drive.")
            return

        # 1. encodings
        enc_file = self.find_file_in_folder(drive, folder_id, TARGET_FILE_NAME)
        if enc_file:
            self.download_file(enc_file, LOCAL_PATH)
            print("✅ Đã tải và cập nhật embeddings.")
        else:
            print(f"⚠️ Không tìm thấy {TARGET_FILE_NAME} trong Drive.")

        # 2. dataset.zip
        zip_file = self.find_file_in_folder(drive, folder_id, DATASET_ZIP_NAME)
        if zip_file:
            self.download_file(zip_file, DATASET_ZIP_NAME)
            if os.path.exists("dataset"):
                shutil.rmtree("dataset")
                print("🗑️ Đã xoá thư mục dataset/ cũ.")
            try:
                with zipfile.ZipFile(DATASET_ZIP_NAME, 'r') as zip_ref:
                    zip_ref.extractall(".")
                print("📂 Đã giải nén dataset.zip.")
                os.remove(DATASET_ZIP_NAME)
            except Exception as e:
                print(f"❌ Lỗi giải nén: {e}")
        else:
            print(f"⚠️ Không tìm thấy {DATASET_ZIP_NAME} trong Drive.")

        # 3. data.json
        json_file = self.find_file_in_folder(drive, folder_id, DATA_JSON_NAME)
        if json_file:
            self.download_file(json_file, DATA_JSON_NAME)
            print("✅ Đã tải về file data.json.")
        else:
            print(f"⚠️ Không tìm thấy {DATA_JSON_NAME} trong Drive.")

        # 4. Reload encodings
        self.gui.known_encodings, self.gui.known_names = reload_encodings()
        update_known_data(self.gui.known_encodings, self.gui.known_names)

        self.gui.lbl_current_mode.config(text="Đã tải dữ liệu thành công", font=("Helvetica", 12, "bold"))
        time.sleep(0.5)
        self.gui.lbl_current_mode.config(text="")
        self.gui.update_header_color()


def export_to_google_sheet(gui):
    gui.top_bar.config(bg="#ffffff")
    gui.lbl_current_mode.config(text="Đang xuất Excel...", font=("Helvetica", 12, "bold"))
    try:
        scope = [
            "https://spreadsheets.google.com/feeds",
            "https://www.googleapis.com/auth/drive",
            "https://www.googleapis.com/auth/spreadsheets"
        ]
        creds = ServiceAccountCredentials.from_json_keyfile_name("credentials.json", scope)
        client = gspread.authorize(creds)

        spreadsheet_name = "ChamCong"
        try:
            spreadsheet = client.open(spreadsheet_name)
        except SpreadsheetNotFound:
            print("[❌] Không tìm thấy Google Sheet tên 'ChamCong'. Vui lòng tạo thủ công trước.")
            return

        now = datetime.now()
        month, year = now.month, now.year
        days_in_month = monthrange(year, month)[1]
        sheet_title = f"{month:02d}/{year}"

        try:
            old_ws = spreadsheet.worksheet(sheet_title)
            spreadsheet.del_worksheet(old_ws)
        except:
            pass

        worksheet = spreadsheet.add_worksheet(title=sheet_title, rows="100", cols="40")

        with open("data.json", "r", encoding="utf-8") as f:
            data = json.load(f)

        header = ["Mã SV"] + [str(i) for i in range(1, days_in_month + 1)] + ["Công"]
        worksheet.append_row(header)

        for msv, info in data.items():
            danh_sach = info.get("diem_danh", {})
            check_days = ["x"] * days_in_month
            total_cong = 0.0

            for i in range(days_in_month):
                d = datetime(year, month, i + 1)
                if d.weekday() == 6:
                    check_days[i] = "cn"

            for day_str, records in danh_sach.items():
                try:
                    day_dt = datetime.strptime(day_str, "%Y-%m-%d")
                    if day_dt.year == year and day_dt.month == month:
                        idx = day_dt.day - 1
                        total_seconds = 0
                        for r in records:
                            if "vao" in r and "ra" in r:
                                t_in = datetime.strptime(f"{day_str} {r['vao']}", "%Y-%m-%d %H:%M")
                                t_out = datetime.strptime(f"{day_str} {r['ra']}", "%Y-%m-%d %H:%M")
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
                except:
                    continue

            row = [msv] + check_days + [round(total_cong, 2)]
            worksheet.append_row(row)

        header_format = CellFormat(
            backgroundColor=Color(0.0, 0.5, 1.0),
            textFormat=TextFormat(bold=True, foregroundColor=Color(1, 1, 1))
        )
        format_cell_range(worksheet, f"A1:{chr(65 + len(header) - 1)}1", header_format)

        print("[✅] Xuất dữ liệu Google Sheets thành công.")

    except Exception as e:
        print("[❌] Lỗi khi xuất Google Sheets:", e)

    gui.lbl_current_mode.config(text="Đã xuất dữ liệu thành công", font=("Helvetica", 12, "bold"))
    time.sleep(0.5)
    gui.lbl_current_mode.config(text="")
    gui.update_header_color()


# ✅ Hàm dùng để load lại encodings từ file
def reload_encodings():
    try:
        with open("encodings_aligned.pkl", "rb") as f:
            data = pickle.load(f)
        return data["encodings"], data["names"]
    except Exception as e:
        print(f"❌ Không thể load encodings_aligned.pkl: {e}")
        return [], []
