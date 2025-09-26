import cv2
import face_recognition
import pickle
import numpy as np
import os
import threading
from sklearn.neighbors import KDTree
from PIL import Image
import time
# ========== KHỞI TẠO ========== #
os.chdir(os.path.dirname(os.path.abspath(__file__)))
with open("encodings.pickle", "rb") as f:
    data = pickle.load(f)
if not data["encodings"]:
    raise ValueError("Không có encoding nào trong file.")

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 360)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

tree = KDTree(data["encodings"])
frame_lock = threading.Lock()
latest_frame = None
recognized_faces = []
frame_count = 0
PROCESS_EVERY_N_FRAMES = 5
running = False
current_msv = None
prev_time = time.time()
last_attendance_time = 0
last_attendance_message = ""

# ========== NHẬN DIỆN ========== #
def crop_to_3_2_and_resize(path, size=(120, 160)):
    img = Image.open(path)
    width, height = img.size
    target_ratio = 2 / 3  # width / height cho tỷ lệ 3:2 (chiều cao:ngang)

    current_ratio = width / height

    if current_ratio > target_ratio:
        # Ảnh quá rộng -> cắt ngang
        new_width = int(height * target_ratio)
        left = (width - new_width) // 2
        img = img.crop((left, 0, left + new_width, height))
    else:
        # Ảnh quá cao -> cắt dọc
        new_height = int(width / target_ratio)
        top = (height - new_height) // 2
        img = img.crop((0, top, width, top + new_height))

    return img.resize(size)
def recognize_faces():
    global latest_frame, recognized_faces, frame_count, running, current_msv
    sent_names = set()
    last_check_time = 0
    ok=0
    while running:
        with frame_lock:
            frame = latest_frame.copy() if latest_frame is not None else None
        if frame is None:
            continue

        frame_count += 1
        if frame_count % PROCESS_EVERY_N_FRAMES != 0:
            continue
        if ok : 
            if time.time() - last_check_time < 2:
                continue
            last_check_time = time.time()
        small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
        rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

        face_locations = face_recognition.face_locations(rgb_small_frame, model='hog')
        face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

        for face_encoding in face_encodings:
            temp_faces = []
            for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
                dist, ind = tree.query([face_encoding], k=1)
                min_distance = dist[0][0]
                best_match_index = ind[0][0]
                threshold = 0.35

                if min_distance < threshold:
                    name = data["names"][best_match_index]
                    color = (0, 255, 0)
                    ok=1;
                    if name not in sent_names:
                        sent_names.add(name)
                        current_msv = name
                        if current_msv:
                            last_attendance_message = f"Đã nhận diện: {current_msv}"
                            last_attendance_time = time.time()

                else:
                    ok=0;
                    name = "Unknown"
                    color = (0, 0, 255)

                # Nhân 2 vì ảnh bị resize
                temp_faces.append((top*2, right*2, bottom*2, left*2, name, color))

            with frame_lock:
                recognized_faces = temp_faces


# ========== HÀM BÊN NGOÀI GỌI ========== #
def start_face_recognition():
    global running
    running = True
    threading.Thread(target=recognize_faces, daemon=True).start()

def stop_face_recognition():
    global running
    running = False
    cap.release()

def get_frame_and_msv():
    global latest_frame, current_msv
    global recognized_faces, last_attendance_message, last_attendance_time
    global prev_time

    ret, frame = cap.read()
    if not ret:
        return None, None

    with frame_lock:
        latest_frame = frame.copy()
        faces_to_draw = recognized_faces.copy()

    display_frame = latest_frame.copy()

    # Vẽ khung mặt + tên
    for top, right, bottom, left, name, color in faces_to_draw:
        cv2.rectangle(display_frame, (left, top), (right, bottom), color, 2)
        cv2.putText(display_frame, name, (left, top - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

    # Hiển thị thông báo điểm danh
    if time.time() - last_attendance_time < 3 and last_attendance_message:
        cv2.putText(display_frame, last_attendance_message, (30, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

    # Tính và hiển thị FPS
    curr_time = time.time()
    fps = 1 / (curr_time - prev_time) if curr_time != prev_time else 0
    prev_time = curr_time
    cv2.putText(display_frame, f"FPS: {int(fps)}", (30, 90),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (100, 200, 200), 1)

    # Trả về frame đã xử lý và mã sinh viên vừa nhận diện
    result = current_msv
    current_msv = None
    return display_frame, result

