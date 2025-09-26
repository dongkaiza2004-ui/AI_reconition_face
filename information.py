import json
import os
from datetime import datetime, timedelta

data_file = "data.json"

# Khởi tạo file nếu chưa có
def khoi_tao_data_mau():
    if not os.path.exists(data_file):
        with open(data_file, "w", encoding="utf-8") as f:
            json.dump({}, f, indent=4, ensure_ascii=False)

# Tải dữ liệu từ file
def load_data():
    if not os.path.exists(data_file):
        return {}
    with open(data_file, "r", encoding="utf-8") as f:
        return json.load(f)

# Lưu dữ liệu ra file
def save_data(data):
    with open(data_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

# Xử lý điểm danh
def xu_ly_diem_danh(ma_sv):
    data = load_data()
    if ma_sv not in data:
        return None

    now = datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H:%M")

    diem_danh_dict = data[ma_sv].setdefault("diem_danh", {})

    if today_str in diem_danh_dict:
        if "vao" in diem_danh_dict[today_str] and "ra" not in diem_danh_dict[today_str]:
            diem_danh_dict[today_str]["ra"] = time_str
        else:
            return _tra_thong_tin(data[ma_sv], f"{today_str} {diem_danh_dict[today_str].get('vao')}")
    else:
        diem_danh_dict[today_str] = {"vao": time_str}

    new_diem_danh = {}
    for dstr, times in diem_danh_dict.items():
        try:
            dt = datetime.strptime(dstr, "%Y-%m-%d")
            if dt >= now - timedelta(days=30):
                new_diem_danh[dstr] = times
        except:
            continue

    data[ma_sv]["diem_danh"] = new_diem_danh
    save_data(data)

    return _tra_thong_tin(data[ma_sv], f"{today_str} {time_str}")

# Tạo thông tin trả về
def _tra_thong_tin(data_sv, lan_diem_danh):
    return {
        "ten": data_sv.get("ten", ""),
        "to": data_sv.get("to", ""),
        "ngay_sinh": data_sv.get("ngay_sinh", ""),
        "chuc_vu": data_sv.get("chuc_vu", ""),
        "gioi_tinh": data_sv.get("gioi_tinh", ""),
        "so_dien_thoai": data_sv.get("so_dien_thoai", ""),
        "email": data_sv.get("email", ""),
        "dia_chi": data_sv.get("dia_chi", ""),
        "lan_diem_danh": lan_diem_danh,
        "anh": data_sv.get("anh", ""),
        "diem_danh": data_sv.get("diem_danh", {})
    }

# Thêm sinh viên mới
def them_nguoi_moi(ma_sv, ten, to, ngay_sinh, chuc_vu="", gioi_tinh="", so_dien_thoai="", email="", dia_chi=""):
    data = load_data()
    if ma_sv in data:
        return False

    data[ma_sv] = {
        "ten": ten,
        "to": to,
        "ngay_sinh": ngay_sinh,
        "chuc_vu": chuc_vu,
        "gioi_tinh": gioi_tinh,
        "so_dien_thoai": so_dien_thoai,
        "email": email,
        "dia_chi": dia_chi,
        "diem_danh": {},
        "anh": f"dataset/{ma_sv}/image_0.jpg"
    }
    save_data(data)
    return True

def xoa_nguoi(ma_nv, data_file="data.json"):
    if not os.path.exists(data_file):
        print("⚠️ Không tìm thấy file dữ liệu.")
        return False

    with open(data_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    if ma_nv not in data:
        print("⚠️ Không tìm thấy mã nhân viên trong dữ liệu.")
        return False

    del data[ma_nv]

    with open(data_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

    print(f"✅ Đã xóa người có mã {ma_nv}.")
    return True

def sua_thong_tin(ma_nv, data_file="data.json"):
    try:
        with open(data_file, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print("⚠️ Không tìm thấy file dữ liệu.")
        return False

    if ma_nv not in data:
        print("⚠️ Không tìm thấy mã nhân viên trong dữ liệu.")
        return False

    info = data[ma_nv]
    print(f"\n🔍 Thông tin hiện tại của {ma_nv}:")
    for key, val in info.items():
        if key != "diem_danh":
            print(f" - {key}: {val}")

    print("\n✏️ Nhập thông tin mới (ấn Enter để giữ nguyên):")
    fields = ["ten", "to", "ngay_sinh", "chuc_vu", "gioi_tinh", "so_dien_thoai", "email", "dia_chi"]
    for field in fields:
        current = info.get(field, "")
        new_val = input(f"{field} ({current}): ").strip()
        if new_val:
            info[field] = new_val

    data[ma_nv] = info

    with open(data_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

    print("✅ Thông tin đã được cập nhật.")
    return True

# Đảm bảo có file
khoi_tao_data_mau()