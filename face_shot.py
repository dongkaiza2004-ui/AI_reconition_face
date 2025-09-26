import cv2
import os
import pickle
import face_recognition
import shutil
from imutils import paths
from information import them_nguoi_moi, xoa_nguoi, sua_thong_tin
import sys

os.chdir(os.path.dirname(os.path.abspath(__file__)))
DATASET_DIR = "dataset"
ENCODINGS_FILE = "encodings.pickle"
MODEL_TYPE = "hog"  # "cnn" nếu máy có GPU mạnh

def manage_data():
    print("1. Giữ dữ liệu cũ và thêm người")
    print("2. Xóa toàn bộ dữ liệu")
    print("3. Xóa một hoặc nhiều người cụ thể")
    print("4. Thêm thông tin một người cụ thể")
    print("5. Sửa thông tin một người cụ thể")
    print("6. Xóa thông tin một người cụ thể")
    print("7. Kết thúc")
    choice = input("Chọn (1/2/3/4/5/6/7): ").strip()

    if choice == "2":
        if os.path.exists(DATASET_DIR):
            shutil.rmtree(DATASET_DIR)
        if os.path.exists(ENCODINGS_FILE):
            os.remove(ENCODINGS_FILE)
        print("[INFO] Đã xóa toàn bộ dữ liệu.")
        return 0;
    elif choice == "3":
        names = input("Nhập tên người muốn xóa (phân tách bằng dấu phẩy): ").strip()
        name_list = [n.strip() for n in names.split(",") if n.strip()]
        if not name_list:
            print("[WARNING] Không có tên hợp lệ.")    
        
        for name in name_list:
            person_dir = os.path.join(DATASET_DIR, name)
            if os.path.exists(person_dir):
                shutil.rmtree(person_dir)
                print(f"[INFO] Đã xóa dữ liệu của {name}.")
            else:
                print(f"[WARNING] Không tìm thấy dữ liệu cho {name}.")
        return 0;
    elif choice == "4":
        num_people = int(input("Nhập số người muốn thêm: "))
        for i in range(num_people):
            ma_nv = input("Nhập mã nhân viên người muốn thêm: ").strip()
            ten = input("Nhập tên người muốn thêm: ").strip()
            to = input("Nhập tổ (phòng ban) người muốn thêm: ").strip()
            ngay_sinh = input("Nhập ngày sinh (DD-MM-YYYY): ").strip()
            chuc_vu = input("Nhập chức vụ: ").strip()
            gioi_tinh = input("Nhập giới tính (Nam/Nữ): ").strip()
            so_dien_thoai = input("Nhập số điện thoại: ").strip()
            email = input("Nhập email: ").strip()
            dia_chi = input("Nhập địa chỉ: ").strip()

            success = them_nguoi_moi(
                ma_nv, ten, to, ngay_sinh,
                chuc_vu=chuc_vu,
                gioi_tinh=gioi_tinh,
                so_dien_thoai=so_dien_thoai,
                email=email,
                dia_chi=dia_chi
            )
            if success:
                print("✅ Thêm người mới thành công!")
            else:
                print("⚠️ Mã nhân viên đã tồn tại!")
        return 0;
    elif choice == "5":
        ma_nv = input("Nhập mã nhân viên cần sửa: ").strip()
        sua_thong_tin(ma_nv)
        return 0
    elif choice == "6":
        ma_nv = input("Nhập mã nhân viên muốn xóa: ").strip()
        xoa_nguoi(ma_nv)
        return 0
    elif choice == "7":
        sys.exit()

    else:
        print("[INFO] Giữ lại dữ liệu cũ.")
        return 1;

def capture_images_for_person(name, num_images=10):
    save_dir = os.path.join(DATASET_DIR, name)
    os.makedirs(save_dir, exist_ok=True)
    cam = cv2.VideoCapture(0)
    cam.set(cv2.CAP_PROP_FRAME_WIDTH, 900)
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 450)
    cam.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    cv2.namedWindow("Capture", cv2.WINDOW_NORMAL)
    img_counter = 0
    print(f"[INFO] Bắt đầu chụp ảnh cho {name}...")
    print("[HƯỚNG DẪN] Nhấn SPACE để chụp, ESC để thoát.")

    while img_counter < num_images:
        ret, frame = cam.read()
        if not ret:
            print("[ERROR] Không lấy được frame từ camera.")
            break

        cv2.imshow("Capture", frame)
        key = cv2.waitKey(1) & 0xFF

        if key == 32:  # SPACE
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            boxes = face_recognition.face_locations(rgb, model=MODEL_TYPE)

            if len(boxes) == 1:
                img_name = os.path.join(save_dir, f"image_{img_counter}.jpg")
                cv2.imwrite(img_name, frame)
                print(f"[INFO] Đã lưu: {img_name}")
                img_counter += 1
            else:
                print("[WARNING] Vui lòng đảm bảo chỉ có 1 khuôn mặt trong khung hình.")
        elif key == 27:  # ESC
            print("[INFO] Huỷ chụp")
            break

    cam.release()
    cv2.destroyAllWindows()

def train_model():
    print("[INFO] Bắt đầu huấn luyện mô hình...")
    imagePaths = list(paths.list_images(DATASET_DIR))
    knownEncodings = []
    knownNames = []

    for (i, imagePath) in enumerate(imagePaths):
        print(f"[INFO] Xử lý ảnh {i + 1}/{len(imagePaths)}")
        try:
            name = os.path.basename(os.path.dirname(imagePath))
            image = cv2.imread(imagePath)
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

            boxes = face_recognition.face_locations(rgb, model=MODEL_TYPE)
            if len(boxes) != 1:
                print(f"[WARNING] Bỏ qua {imagePath}: không đúng 1 khuôn mặt")
                continue

            encodings = face_recognition.face_encodings(rgb, boxes)
            for encoding in encodings:
                knownEncodings.append(encoding)
                knownNames.append(name)

        except Exception as e:
            print(f"[ERROR] Lỗi xử lý {imagePath}: {e}")

    print("[INFO] Lưu encodings vào file...")
    data = {"encodings": knownEncodings, "names": knownNames}
    with open(ENCODINGS_FILE, "wb") as f:
        pickle.dump(data, f)

    print("[INFO] Huấn luyện hoàn tất.")

if __name__ == "__main__":
    while not manage_data():
        pass  # hoặc gọi gì đó

    try:
        num_people = int(input("Nhập số người muốn thêm: "))
        for i in range(num_people):
            name = input(f"Nhập tên người thứ {i+1}: ").strip()
            if name:
                capture_images_for_person(name, num_images=5)
            else:
                print("Tên không hợp lệ, bỏ qua.")

        train_model()

    except Exception as e:
        print(f"[LỖI] {e}")