import cv2
import face_recognition
import pickle
import numpy as np
import os
import threading
import time
from sklearn.neighbors import KDTree
from PIL import Image
from numpy.linalg import norm
from copy import deepcopy

# ====== LOAD ENCODINGS ====== #
os.chdir(os.path.dirname(os.path.abspath(__file__)))
with open("encodings_aligned.pkl", "rb") as f:
    data = pickle.load(f)
    known_encodings = np.array(data["encodings"])
    known_names = data["names"]
tree = KDTree(known_encodings)  # đã thêm .........................
if not len(known_encodings):
    raise ValueError("Không có embedding nào trong file.")

# ====== CAMERA INIT ====== #
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 360)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

# ====== GLOBAL STATE ====== #
frame_lock = threading.Lock()
latest_frame = None
recognized_faces = []
frame_count = 0
PROCESS_EVERY_N_FRAMES = 3
running = False
current_msv = None
current_msv_not_found_counter = 0
NOT_FOUND_THRESHOLD = 5
last_attendance_time = 0
last_attendance_message = ""
DISTANCE_THRESHOLD = 0.37
prev_gray = None

# ====== UTILS ====== #
def crop_to_3_2_and_resize(path, size=(120, 160)):
    img = Image.open(path)
    width, height = img.size
    target_ratio = 2 / 3
    current_ratio = width / height

    if current_ratio > target_ratio:
        new_width = int(height * target_ratio)
        left = (width - new_width) // 2
        img = img.crop((left, 0, left + new_width, height))
    else:
        new_height = int(width / target_ratio)
        top = (height - new_height) // 2
        img = img.crop((0, top, width, top + new_height))

    return img.resize(size)

# ====== FACE RECOGNITION LOOP ====== #
def recognize_faces():
    global latest_frame, recognized_faces, frame_count
    global running, current_msv, last_attendance_message, last_attendance_time
    global current_msv_not_found_counter, prev_gray

    sent_names = set()
    while running:
        with frame_lock:
            frame = latest_frame.copy() if latest_frame is not None else None
        if frame is None:
            time.sleep(0.01)
            continue

        # === Phát hiện chuyển động sơ bộ bằng ảnh xám ===
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if prev_gray is not None:
            diff = cv2.absdiff(gray, prev_gray)
            if np.mean(diff) < 5:
                time.sleep(0.01)
                continue
        prev_gray = gray.copy()

        frame_count += 1
        if frame_count % PROCESS_EVERY_N_FRAMES != 0:
            time.sleep(0.01)
            continue

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        small_frame = cv2.resize(rgb_frame, (0, 0), fx=0.5, fy=0.5)
        boxes = face_recognition.face_locations(small_frame, model="hog")
        encodings = face_recognition.face_encodings(small_frame, boxes)

        temp_faces = []
        names_in_frame = []

        for (top, right, bottom, left), encoding in zip(boxes, encodings):
            #dists = norm(known_encodings - encoding, axis=1)
            #if len(dists) == 0:
            #    continue
            #min_dist = np.min(dists)
            #best_index = np.argmin(dists)
            dist, ind = tree.query([encoding], k=1)
            min_dist = dist[0][0]
            best_index = ind[0][0]
            print(min_dist)
            if min_dist < DISTANCE_THRESHOLD:
                name = known_names[best_index]
                color = (0, 255, 0)
                names_in_frame.append(name)
                sent_names.add(name)
            else:
                name = "Unknown"
                color = (0, 0, 255)

            # Scale lại toạ độ
            top *= 2
            right *= 2
            bottom *= 2
            left *= 2

            temp_faces.append((top, right, bottom, left, name, color))

        # Cập nhật trạng thái nhận diện
        if current_msv in names_in_frame:
            current_msv_not_found_counter = 0
        else:
            current_msv_not_found_counter += 1
            if current_msv_not_found_counter >= NOT_FOUND_THRESHOLD:
                current_msv = None
                current_msv_not_found_counter = 0

        if current_msv is None and names_in_frame:
            current_msv = names_in_frame[0]

        if not names_in_frame:
            current_msv = None

        with frame_lock:
            recognized_faces = deepcopy(temp_faces)

        time.sleep(0.01)

# ====== PUBLIC INTERFACES ====== #
def start_face_recognition():
    global running
    running = True
    threading.Thread(target=recognize_faces, daemon=True).start()

def stop_face_recognition():
    global running
    running = False
    cap.release()
    cv2.destroyAllWindows()

def get_frame_and_msv(detect=True):
    global latest_frame, current_msv
    global recognized_faces, last_attendance_message, last_attendance_time

    ret, frame = cap.read()
    if not ret:
        return None, 0

    with frame_lock:
        latest_frame = frame.copy()
        faces_to_draw = deepcopy(recognized_faces)

    display_frame = latest_frame.copy()

    if not detect:
        return display_frame, None

    for top, right, bottom, left, name, color in faces_to_draw:
        cv2.rectangle(display_frame, (left, top), (right, bottom), color, 2)
        cv2.putText(display_frame, name, (left, top - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

    if time.time() - last_attendance_time < 3 and last_attendance_message:
        cv2.putText(display_frame, last_attendance_message, (30, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

    result = current_msv if current_msv is not None else 0
    return display_frame, result
# ====== Cho phép cập nhật dữ liệu khi tải mới ====== #
def update_known_data(encodings, names):
    global known_encodings, known_names, tree
    with frame_lock:   # khóa frame + tree khi update
        known_encodings = np.array(encodings)
        known_names = names

        if len(known_encodings) == 0:
            raise ValueError("Danh sách embedding rỗng sau khi cập nhật!")

        tree = KDTree(known_encodings)

    print("🔁 Đã cập nhật lại danh sách embeddings.")

