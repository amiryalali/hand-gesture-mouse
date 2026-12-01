import os
import math
import time
import urllib.request
from collections import deque
import cv2
import numpy as np
import pyautogui
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# --- Core Configuration ---
HOLD_TIME = 1.0           # Hold duration for thumb + index pinch to trigger Drag & Drop (seconds)
BASE_SMOOTHING = 6.0      # Base cursor smoothing factor (adjustable live with +/- keys)
PINCH_SMOOTHING = 14.0    # Higher stabilization while pinching before drag lock
DEADZONE_PX = 3.5         # Filter out minor hand micro-jitter (pixels)
FRAME_MARGIN = 100        # Inner camera border padding for comfortable screen edge reach
PINCH_START_RATIO = 0.28  # Normalized distance threshold to start a pinch
PINCH_END_RATIO = 0.38    # Normalized distance threshold to release a pinch
MAX_CAM_SCAN = 4          # Scan camera indices 0 through 3

WINDOW_NAME = "AIR OS - Hand Controller"
MODES = ["MOUSE", "MEDIA", "ZOOM", "DRAW"]
MODE_COLORS = {
    "MOUSE": (255, 240, 0),    # Neon cyan (BGR)
    "MEDIA": (255, 110, 230),  # Neon magenta/pink (BGR)
    "ZOOM":  (0, 215, 255),    # Gold (BGR)
    "DRAW":  (100, 255, 130),  # Neon green (BGR)
}

DRAW_PALETTE = [
    ("CYAN",   (255, 240, 0)),
    ("PURPLE", (255, 70, 210)),
    ("GREEN",  (90, 255, 130)),
    ("GOLD",   (0, 215, 255)),
    ("RED",    (80, 80, 255)),
    ("WHITE",  (255, 255, 255)),
]

# 21 hand landmark connections (independent of MediaPipe version constants)
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (0, 9), (9, 10), (10, 11), (11, 12),
    (0, 13), (13, 14), (14, 15), (15, 16),
    (0, 17), (17, 18), (18, 19), (19, 20),
    (5, 9), (9, 13), (13, 17),
]

MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hand_landmarker.task")
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)


def open_camera(index):
    """Open a video capture device using DirectShow on Windows when available."""
    backend = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY
    cap = cv2.VideoCapture(index, backend)
    if not cap.isOpened():
        cap.release()
        cap = cv2.VideoCapture(index)
    if cap.isOpened():
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        return cap
    cap.release()
    return None


def find_available_cameras(max_index=MAX_CAM_SCAN):
    """Return a list of camera indices that successfully return a valid frame."""
    found = []
    print("Scanning available cameras...")
    for idx in range(max_index):
        cap = open_camera(idx)
        if cap is not None:
            ret, frame = cap.read()
            if ret and frame is not None:
                found.append(idx)
            cap.release()
    return found


def dist2d(p1, p2):
    """Compute Euclidean distance between two 2D points."""
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])


def get_finger_states(lm, w, h):
    """Detect extended state of the four main fingers relative to the wrist (rotation-invariant)."""
    pts = [(lm[i].x * w, lm[i].y * h) for i in range(21)]
    wrist = pts[0]
    index_up = dist2d(pts[8], wrist) > dist2d(pts[6], wrist) * 1.06
    middle_up = dist2d(pts[12], wrist) > dist2d(pts[10], wrist) * 1.06
    ring_up = dist2d(pts[16], wrist) > dist2d(pts[14], wrist) * 1.06
    pinky_up = dist2d(pts[20], wrist) > dist2d(pts[18], wrist) * 1.06
    return pts, (index_up, middle_up, ring_up, pinky_up)


def draw_cyber_skeleton(frame, pts, accent_color):
    """Render a neon hand skeleton overlay on the video frame."""
    for a, b in HAND_CONNECTIONS:
        p1 = (int(pts[a][0]), int(pts[a][1]))
        p2 = (int(pts[b][0]), int(pts[b][1]))
        cv2.line(frame, p1, p2, (90, 105, 130), 1, cv2.LINE_AA)
    for i, (px, py) in enumerate(pts):
        r = 5 if i in (4, 8, 12, 16, 20) else 3
        col = accent_color if i in (4, 8, 12, 16, 20) else (160, 175, 200)
        cv2.circle(frame, (int(px), int(py)), r, col, -1, cv2.LINE_AA)


# Auto-download MediaPipe hand landmarker model on first run
if not os.path.exists(MODEL_PATH):
    print("Downloading hand tracking model (~7 MB, first time only)...")
    try:
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("Model downloaded successfully!")
    except Exception as e:
        print("Download failed! Check your network/VPN and download manually from:")
        print(MODEL_URL)
        raise SystemExit(e)

# Detect available cameras
available_cams = find_available_cameras()
if not available_cams:
    raise SystemExit("No camera detected!")

print(f"Found cameras: {available_cams}")
print("Shortcuts: [1-4/M] Mode | [C] Camera | [T] Always-On-Top | [H] Skeleton | [+/-] Speed | [X] Clear | [S] Save | [Q] Exit")

cam_pos = 0
current_cam_idx = available_cams[cam_pos]
cap = open_camera(current_cam_idx)
if cap is None:
    raise SystemExit(f"Failed to open camera {current_cam_idx}")

# System & PyAutoGUI settings
pyautogui.PAUSE = 0
pyautogui.FAILSAFE = False
screen_w, screen_h = pyautogui.size()

# Initialize MediaPipe HandLandmarker in VIDEO mode
base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    running_mode=vision.RunningMode.VIDEO,
    num_hands=1,
    min_hand_detection_confidence=0.72,
    min_hand_presence_confidence=0.72,
    min_tracking_confidence=0.72,
)
detector = vision.HandLandmarker.create_from_options(options)

# Clickable HUD button registry and pending UI action queue
ui_buttons = {}
pending_action = None


def on_mouse(event, x, y, flags, param):
    """Handle left-click events on HUD buttons inside the OpenCV window."""
    global pending_action
    if event == cv2.EVENT_LBUTTONDOWN:
        for name, (x1, y1, x2, y2) in ui_buttons.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                pending_action = name
                break


cv2.namedWindow(WINDOW_NAME)
cv2.setMouseCallback(WINDOW_NAME, on_mouse)

# Application state variables
mode_idx = 0
smoothing = BASE_SMOOTHING
always_on_top = False
show_skeleton = True

prev_x, prev_y = screen_w / 2, screen_h / 2
pinching = False
is_dragging = False
pinch_start_time = 0.0
last_right_click = 0.0
last_double_click = 0.0
scroll_prev_y = None

# Media, Zoom, and Swipe state variables
swipe_history = deque(maxlen=15)
last_swipe_time = 0.0
palm_hold_start = None
last_media_toggle = 0.0
vol_prev_y = None
zoom_anchor_ratio = None
last_zoom_time = 0.0

# Air Draw state variables
draw_canvas = None
draw_prev_pt = None
color_idx = 0
last_color_switch = 0.0
clear_hold_start = None

# Toast notification and FPS tracking state
toast_text = ""
toast_color = (255, 240, 0)
toast_until = 0.0
fps_prev_time = time.perf_counter()
fps_smooth = 30.0
last_timestamp_ms = 0


def show_toast(text, color=(255, 240, 0), duration=1.1):
    """Display a temporary status banner at the top-center of the HUD."""
    global toast_text, toast_color, toast_until
    toast_text = text
    toast_color = color
    toast_until = time.time() + duration


def safe_release_mouse():
    """Release any active mouse drag lock safely."""
    global is_dragging, pinching
    if is_dragging:
        pyautogui.mouseUp()
        is_dragging = False
    pinching = False


def set_topmost(enabled):
    """Toggle window always-on-top state."""
    try:
        cv2.setWindowProperty(WINDOW_NAME, cv2.WND_PROP_TOPMOST, 1 if enabled else 0)
    except Exception:
        pass


def reset_mode_states():
    """Reset gesture timers, histories, and drag locks when switching modes or cameras."""
    global scroll_prev_y, vol_prev_y, zoom_anchor_ratio, draw_prev_pt
    global palm_hold_start, clear_hold_start
    safe_release_mouse()
    swipe_history.clear()
    scroll_prev_y = None
    vol_prev_y = None
    zoom_anchor_ratio = None
    draw_prev_pt = None
    palm_hold_start = None
    clear_hold_start = None


try:
    while True:
        # --- Process queued HUD button actions ---
        if pending_action is not None:
            act = pending_action
            pending_action = None

            if act.startswith("MODE_"):
                new_m = int(act.split("_")[1])
                if new_m != mode_idx:
                    mode_idx = new_m
                    reset_mode_states()
                    show_toast(f"MODE: {MODES[mode_idx]}", MODE_COLORS[MODES[mode_idx]])

            elif act == "CAM":
                reset_mode_states()
                if cap is not None:
                    cap.release()
                if len(available_cams) <= 1:
                    rescanned = find_available_cameras()
                    if rescanned:
                        available_cams = rescanned
                cam_pos = (cam_pos + 1) % len(available_cams)
                new_idx = available_cams[cam_pos]
                new_cap = open_camera(new_idx)
                if new_cap is not None:
                    cap = new_cap
                    current_cam_idx = new_idx
                    show_toast(f"CAMERA {current_cam_idx}", (255, 240, 0))
                else:
                    cap = open_camera(current_cam_idx)
                    show_toast("CAMERA SWITCH FAILED", (80, 80, 255))

            elif act == "TOP":
                always_on_top = not always_on_top
                set_topmost(always_on_top)
                show_toast("PINNED ON TOP" if always_on_top else "UNPINNED", (0, 215, 255))

            elif act == "SKEL":
                show_skeleton = not show_skeleton
                show_toast("SKELETON ON" if show_skeleton else "SKELETON OFF", (180, 200, 255))

            elif act == "CLEAR":
                if draw_canvas is not None:
                    draw_canvas[:] = 0
                    show_toast("CANVAS CLEARED", (80, 80, 255))

        if cap is None or not cap.isOpened():
            break

        success, frame = cap.read()
        if not success:
            continue

        # Mirror frame horizontally for natural user interaction
        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape

        # Initialize or resize the neon drawing canvas
        if draw_canvas is None or draw_canvas.shape[:2] != (h, w):
            draw_canvas = np.zeros((h, w, 3), dtype=np.uint8)

        # Compute smoothed FPS
        now_perf = time.perf_counter()
        dt = max(now_perf - fps_prev_time, 1e-4)
        fps_prev_time = now_perf
        fps_smooth = fps_smooth * 0.9 + (1.0 / dt) * 0.1

        # Run MediaPipe hand landmark detection
        rgb = np.ascontiguousarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        timestamp_ms = int(now_perf * 1000)
        if timestamp_ms <= last_timestamp_ms:
            timestamp_ms = last_timestamp_ms + 1
        last_timestamp_ms = timestamp_ms

        results = detector.detect_for_video(mp_image, timestamp_ms)

        # Apply cinematic dark-mode tint to the camera feed
        frame = cv2.convertScaleAbs(frame, alpha=0.78, beta=-14)

        current_mode = MODES[mode_idx]
        accent = MODE_COLORS[current_mode]

        # Draw active movement boundary box in MOUSE mode
        margin_x = min(FRAME_MARGIN, w // 5)
        margin_y = min(FRAME_MARGIN, h // 5)
        if current_mode == "MOUSE":
            cv2.rectangle(
                frame,
                (margin_x, margin_y),
                (w - margin_x, h - margin_y),
                (55, 68, 92),
                1,
            )

        status_text = f"{current_mode} | SHOW HAND"
        status_color = (160, 170, 190)
        now = time.time()

        if results.hand_landmarks:
            lm = results.hand_landmarks[0]
            pts, (index_up, middle_up, ring_up, pinky_up) = get_finger_states(lm, w, h)

            if show_skeleton:
                draw_cyber_skeleton(frame, pts, accent)

            wrist = pts[0]
            thumb_pt = pts[4]
            index_pt = pts[8]
            middle_pt = pts[12]
            ring_pt = pts[16]
            palm_center = ((pts[0][0] + pts[9][0]) / 2.0, (pts[0][1] + pts[9][1]) / 2.0)

            # Normalize pinch distances by palm/hand scale so gestures work at varying distances
            hand_size = max(dist2d(pts[9], wrist), 1.0)
            pinch_idx_ratio = dist2d(index_pt, thumb_pt) / hand_size
            pinch_mid_ratio = dist2d(middle_pt, thumb_pt) / hand_size
            pinch_ring_ratio = dist2d(ring_pt, thumb_pt) / hand_size

            is_fist = not index_up and not middle_up and not ring_up and not pinky_up
            is_open_palm = index_up and middle_up and ring_up and pinky_up
            is_v_sign = index_up and middle_up and not ring_up and not pinky_up

            ix, iy = int(index_pt[0]), int(index_pt[1])
            tx, ty = int(thumb_pt[0]), int(thumb_pt[1])
            mid_pinch = ((ix + tx) // 2, (iy + ty) // 2)

            # =========================================================
            # MODE 1: MOUSE (Move, Left/Right/Double Click, Drag, Scroll, Pause)
            # =========================================================
            if current_mode == "MOUSE":
                if is_fist and not is_dragging:
                    # Closed fist pauses cursor movement
                    pinching = False
                    scroll_prev_y = None
                    status_text = "PAUSED (FIST)"
                    status_color = (140, 150, 170)
                    cv2.circle(frame, (int(palm_center[0]), int(palm_center[1])), 26, status_color, 2)

                elif is_v_sign and not is_dragging and pinch_idx_ratio > PINCH_START_RATIO:
                    # Two-finger V gesture controls vertical scrolling
                    pinching = False
                    v_mid_y = (index_pt[1] + middle_pt[1]) / 2.0
                    if scroll_prev_y is not None:
                        dy = scroll_prev_y - v_mid_y
                        if abs(dy) > 3.0:
                            pyautogui.scroll(int(dy * 6))
                    scroll_prev_y = v_mid_y
                    status_text = "SCROLL MODE (2 FINGERS)"
                    status_color = (100, 255, 180)
                    cv2.line(frame, (ix, iy), (int(middle_pt[0]), int(middle_pt[1])), status_color, 3)

                else:
                    scroll_prev_y = None

                    # Map index fingertip inside active frame to screen coordinates with adaptive smoothing
                    target_x = np.interp(ix, [margin_x, w - margin_x], [0, screen_w])
                    target_y = np.interp(iy, [margin_y, h - margin_y], [0, screen_h])

                    move_dist = math.hypot(target_x - prev_x, target_y - prev_y)
                    if move_dist > DEADZONE_PX:
                        if pinching and not is_dragging:
                            eff_smooth = PINCH_SMOOTHING
                        elif move_dist > 160:
                            eff_smooth = max(2.2, smoothing * 0.45)
                        else:
                            eff_smooth = smoothing

                        curr_x = prev_x + (target_x - prev_x) / eff_smooth
                        curr_y = prev_y + (target_y - prev_y) / eff_smooth
                        pyautogui.moveTo(int(curr_x), int(curr_y))
                        prev_x, prev_y = curr_x, curr_y

                    # 1) Left click and Drag & Drop (Thumb + Index pinch)
                    if not pinching:
                        if pinch_idx_ratio < PINCH_START_RATIO:
                            pinching = True
                            pinch_start_time = now
                            is_dragging = False
                    else:
                        hold_dur = now - pinch_start_time
                        if not is_dragging and hold_dur >= HOLD_TIME:
                            pyautogui.mouseDown()
                            is_dragging = True
                            show_toast("DRAG LOCKED", (100, 255, 130), 0.7)

                        if pinch_idx_ratio > PINCH_END_RATIO:
                            if is_dragging:
                                pyautogui.mouseUp()
                                is_dragging = False
                                show_toast("DROPPED", (100, 255, 130), 0.6)
                            else:
                                pyautogui.click()
                                show_toast("LEFT CLICK", (255, 120, 255), 0.45)
                            pinching = False

                    # 2) Right click (Thumb + Middle pinch)
                    if not pinching and not is_dragging and pinch_mid_ratio < PINCH_START_RATIO and pinch_idx_ratio > 0.36:
                        if now - last_right_click > 0.65:
                            pyautogui.rightClick()
                            last_right_click = now
                            show_toast("RIGHT CLICK", (0, 215, 255), 0.6)

                    # 3) Double click (Thumb + Ring pinch)
                    if not pinching and not is_dragging and pinch_ring_ratio < PINCH_START_RATIO and pinch_idx_ratio > 0.36:
                        if now - last_double_click > 0.75:
                            pyautogui.doubleClick()
                            last_double_click = now
                            show_toast("DOUBLE CLICK", (255, 240, 0), 0.6)

                    # Fingertip & pinch progress indicators
                    cv2.circle(frame, (ix, iy), 8, (255, 240, 0), -1)
                    cv2.circle(frame, (tx, ty), 6, (255, 100, 220), -1)

                    if is_dragging:
                        status_text = "DRAGGING (RELEASE TO DROP)"
                        status_color = (100, 255, 130)
                        cv2.circle(frame, mid_pinch, 22, status_color, 3)
                    elif pinching:
                        hold_dur = now - pinch_start_time
                        angle = int(min(hold_dur / HOLD_TIME, 1.0) * 360)
                        status_text = f"HOLDING... {hold_dur:.1f}s"
                        status_color = (0, 215, 255)
                        cv2.ellipse(frame, mid_pinch, (24, 24), -90, 0, angle, status_color, 3)
                    else:
                        status_text = "MOVING CURSOR"
                        status_color = accent

            # =========================================================
            # MODE 2: MEDIA / PRESENTATION (Slide Swipe, Volume, Play/Pause)
            # =========================================================
            elif current_mode == "MEDIA":
                palm_x_norm = palm_center[0] / max(w, 1)
                swipe_history.append((now, palm_x_norm))

                # 1) Volume up/down with two-finger V gesture
                if is_v_sign:
                    palm_hold_start = None
                    swipe_history.clear()
                    v_y = (index_pt[1] + middle_pt[1]) / 2.0
                    if vol_prev_y is not None:
                        dy = vol_prev_y - v_y
                        if dy > 16:
                            pyautogui.press("volumeup")
                            vol_prev_y = v_y
                            show_toast("VOLUME +", (100, 255, 130), 0.4)
                        elif dy < -16:
                            pyautogui.press("volumedown")
                            vol_prev_y = v_y
                            show_toast("VOLUME -", (0, 215, 255), 0.4)
                    else:
                        vol_prev_y = v_y
                    status_text = "VOLUME CONTROL (MOVE UP/DOWN)"
                    status_color = (100, 255, 180)
                    cv2.line(frame, (ix, iy), (int(middle_pt[0]), int(middle_pt[1])), status_color, 3)

                else:
                    vol_prev_y = None

                    # 2) Horizontal palm swipe for next/previous slide
                    if now - last_swipe_time > 0.75 and len(swipe_history) >= 5:
                        old_t, old_x = swipe_history[0]
                        if now - old_t <= 0.35:
                            dx = palm_x_norm - old_x
                            if dx > 0.22:
                                pyautogui.press("right")
                                last_swipe_time = now
                                swipe_history.clear()
                                palm_hold_start = None
                                show_toast("NEXT SLIDE >>", (255, 110, 230), 0.8)
                            elif dx < -0.22:
                                pyautogui.press("left")
                                last_swipe_time = now
                                swipe_history.clear()
                                palm_hold_start = None
                                show_toast("<< PREV SLIDE", (255, 240, 0), 0.8)

                    # 3) Hold open palm (0.6s) to toggle Play / Pause
                    if is_open_palm and (now - last_media_toggle > 1.4):
                        if palm_hold_start is None:
                            palm_hold_start = now
                        held = now - palm_hold_start
                        angle = int(min(held / 0.6, 1.0) * 360)
                        cv2.ellipse(
                            frame,
                            (int(palm_center[0]), int(palm_center[1])),
                            (34, 34),
                            -90,
                            0,
                            angle,
                            (255, 110, 230),
                            3,
                        )
                        status_text = "HOLD PALM -> PLAY/PAUSE"
                        status_color = (255, 110, 230)
                        if held >= 0.6:
                            pyautogui.press("playpause")
                            last_media_toggle = now
                            palm_hold_start = None
                            show_toast("PLAY / PAUSE", (255, 110, 230), 0.9)
                    else:
                        palm_hold_start = None
                        status_text = "SWIPE: SLIDE | V: VOL | PALM: PLAY"
                        status_color = accent

            # =========================================================
            # MODE 3: ZOOM / CREATIVE (Pinch/Spread Zoom + Undo/Redo Swipe)
            # =========================================================
            elif current_mode == "ZOOM":
                palm_x_norm = palm_center[0] / max(w, 1)
                swipe_history.append((now, palm_x_norm))

                if is_fist:
                    zoom_anchor_ratio = None
                    status_text = "ZOOM PAUSED (FIST)"
                    status_color = (140, 150, 170)

                else:
                    # 1) Horizontal open-palm swipe for Undo (Ctrl+Z) / Redo (Ctrl+Y)
                    if now - last_swipe_time > 0.85 and len(swipe_history) >= 5 and is_open_palm:
                        old_t, old_x = swipe_history[0]
                        if now - old_t <= 0.35:
                            dx = palm_x_norm - old_x
                            if dx < -0.24:
                                pyautogui.hotkey("ctrl", "z")
                                last_swipe_time = now
                                swipe_history.clear()
                                show_toast("UNDO (Ctrl+Z)", (0, 215, 255), 0.8)
                            elif dx > 0.24:
                                pyautogui.hotkey("ctrl", "y")
                                last_swipe_time = now
                                swipe_history.clear()
                                show_toast("REDO (Ctrl+Y)", (100, 255, 130), 0.8)

                    # 2) Zoom in/out by spreading or pinching thumb and index (only index extended)
                    if index_up and not middle_up and not ring_up and not pinky_up:
                        cv2.line(frame, (ix, iy), (tx, ty), (0, 215, 255), 3)
                        cv2.circle(frame, (ix, iy), 9, (0, 215, 255), -1)
                        cv2.circle(frame, (tx, ty), 9, (255, 100, 220), -1)

                        if zoom_anchor_ratio is None:
                            zoom_anchor_ratio = pinch_idx_ratio
                        elif now - last_zoom_time > 0.12:
                            delta = pinch_idx_ratio - zoom_anchor_ratio
                            if delta > 0.13:
                                pyautogui.keyDown("ctrl")
                                pyautogui.scroll(180)
                                pyautogui.keyUp("ctrl")
                                zoom_anchor_ratio = pinch_idx_ratio
                                last_zoom_time = now
                                show_toast("ZOOM IN (+)", (100, 255, 130), 0.45)
                            elif delta < -0.13:
                                pyautogui.keyDown("ctrl")
                                pyautogui.scroll(-180)
                                pyautogui.keyUp("ctrl")
                                zoom_anchor_ratio = pinch_idx_ratio
                                last_zoom_time = now
                                show_toast("ZOOM OUT (-)", (0, 215, 255), 0.45)

                        status_text = "PINCH/SPREAD -> ZOOM"
                        status_color = (0, 215, 255)
                    else:
                        zoom_anchor_ratio = None
                        status_text = "1 FINGER: ZOOM | PALM SWIPE: UNDO/REDO"
                        status_color = accent

            # =========================================================
            # MODE 4: DRAW (Mid-Air Neon Canvas Drawing)
            # =========================================================
            elif current_mode == "DRAW":
                color_name, brush_bgr = DRAW_PALETTE[color_idx]

                # 1) Hold open palm (0.8s) to clear the canvas
                if is_open_palm:
                    draw_prev_pt = None
                    if clear_hold_start is None:
                        clear_hold_start = now
                    held = now - clear_hold_start
                    angle = int(min(held / 0.8, 1.0) * 360)
                    cv2.ellipse(
                        frame,
                        (int(palm_center[0]), int(palm_center[1])),
                        (36, 36),
                        -90,
                        0,
                        angle,
                        (80, 80, 255),
                        3,
                    )
                    status_text = "HOLD PALM -> CLEAR CANVAS"
                    status_color = (80, 80, 255)
                    if held >= 0.8:
                        draw_canvas[:] = 0
                        clear_hold_start = None
                        show_toast("CANVAS CLEARED", (80, 80, 255), 0.8)

                else:
                    clear_hold_start = None

                    # 2) Pinch thumb + middle finger to cycle brush color
                    if pinch_mid_ratio < PINCH_START_RATIO and (now - last_color_switch > 0.65):
                        color_idx = (color_idx + 1) % len(DRAW_PALETTE)
                        last_color_switch = now
                        color_name, brush_bgr = DRAW_PALETTE[color_idx]
                        show_toast(f"COLOR: {color_name}", brush_bgr, 0.7)
                        draw_prev_pt = None

                    # 3) Draw neon stroke when only index finger is raised
                    elif index_up and not middle_up:
                        curr_pt = (ix, iy)
                        if draw_prev_pt is not None and dist2d(draw_prev_pt, curr_pt) < 160:
                            # Outer neon glow + colored stroke + bright core
                            glow_col = tuple(int(c * 0.45) for c in brush_bgr)
                            cv2.line(draw_canvas, draw_prev_pt, curr_pt, glow_col, 14, cv2.LINE_AA)
                            cv2.line(draw_canvas, draw_prev_pt, curr_pt, brush_bgr, 6, cv2.LINE_AA)
                            cv2.line(draw_canvas, draw_prev_pt, curr_pt, (255, 255, 255), 2, cv2.LINE_AA)
                        draw_prev_pt = curr_pt
                        cv2.circle(frame, curr_pt, 10, brush_bgr, -1)
                        status_text = f"DRAWING ({color_name})"
                        status_color = brush_bgr

                    # 4) Hover without drawing when multiple fingers are raised
                    else:
                        draw_prev_pt = None
                        cv2.circle(frame, (ix, iy), 11, brush_bgr, 2)
                        status_text = f"HOVER ({color_name}) | 1 FINGER TO DRAW"
                        status_color = brush_bgr

        else:
            # Hand left the camera view; reset active gestures safely
            safe_release_mouse()
            scroll_prev_y = None
            vol_prev_y = None
            zoom_anchor_ratio = None
            draw_prev_pt = None
            palm_hold_start = None
            clear_hold_start = None
            swipe_history.clear()

        # Composite neon drawing canvas in DRAW mode
        if current_mode == "DRAW":
            frame = cv2.add(frame, draw_canvas)

        # =========================================================
        # Dark-Mode HUD (Top & Bottom Bars with Clickable Controls)
        # =========================================================
        ui_buttons.clear()

        # Top status bar
        top_overlay = frame.copy()
        cv2.rectangle(top_overlay, (0, 0), (w, 54), (12, 16, 26), -1)
        frame = cv2.addWeighted(top_overlay, 0.82, frame, 0.18, 0)

        cv2.circle(frame, (22, 27), 7, status_color, -1, cv2.LINE_AA)
        cv2.putText(
            frame,
            status_text,
            (38, 33),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.56,
            status_color,
            2,
            cv2.LINE_AA,
        )

        # Right-aligned top bar controls (laid out right-to-left)
        bx = w - 12

        # FPS readout
        fps_label = f"{int(fps_smooth)} FPS"
        cv2.putText(frame, fps_label, (bx - 64, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (120, 135, 160), 1, cv2.LINE_AA)
        bx -= 74

        # Camera switch button
        cam_w = 96
        ui_buttons["CAM"] = (bx - cam_w, 11, bx, 43)
        cv2.rectangle(frame, (bx - cam_w, 11), (bx, 43), (28, 36, 54), -1)
        cv2.rectangle(frame, (bx - cam_w, 11), (bx, 43), (255, 240, 0), 1)
        cv2.putText(frame, f"CAM {current_cam_idx} (C)", (bx - cam_w + 9, 31), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (235, 242, 255), 1, cv2.LINE_AA)
        bx -= cam_w + 8

        # Always-On-Top toggle button
        top_w = 78
        ui_buttons["TOP"] = (bx - top_w, 11, bx, 43)
        top_bg = (0, 120, 150) if always_on_top else (28, 36, 54)
        cv2.rectangle(frame, (bx - top_w, 11), (bx, 43), top_bg, -1)
        cv2.rectangle(frame, (bx - top_w, 11), (bx, 43), (0, 215, 255), 1)
        cv2.putText(frame, "TOP (T)", (bx - top_w + 11, 31), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (235, 242, 255), 1, cv2.LINE_AA)
        bx -= top_w + 8

        # Clear canvas button (visible in DRAW mode)
        if current_mode == "DRAW":
            clr_w = 82
            ui_buttons["CLEAR"] = (bx - clr_w, 11, bx, 43)
            cv2.rectangle(frame, (bx - clr_w, 11), (bx, 43), (50, 25, 35), -1)
            cv2.rectangle(frame, (bx - clr_w, 11), (bx, 43), (90, 90, 255), 1)
            cv2.putText(frame, "CLR (X)", (bx - clr_w + 11, 31), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (255, 200, 200), 1, cv2.LINE_AA)

        # Top-center toast notification
        if now < toast_until and toast_text:
            (tw, th), _ = cv2.getTextSize(toast_text, cv2.FONT_HERSHEY_SIMPLEX, 0.72, 2)
            tx1 = (w - tw) // 2 - 18
            tx2 = (w + tw) // 2 + 18
            ty1, ty2 = 66, 66 + th + 20
            t_over = frame.copy()
            cv2.rectangle(t_over, (tx1, ty1), (tx2, ty2), (16, 20, 32), -1)
            frame = cv2.addWeighted(t_over, 0.85, frame, 0.15, 0)
            cv2.rectangle(frame, (tx1, ty1), (tx2, ty2), toast_color, 2)
            cv2.putText(frame, toast_text, (tx1 + 18, ty2 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.72, toast_color, 2, cv2.LINE_AA)

        # Bottom centered mode selector pills
        bot_overlay = frame.copy()
        cv2.rectangle(bot_overlay, (0, h - 54), (w, h), (12, 16, 26), -1)
        frame = cv2.addWeighted(bot_overlay, 0.82, frame, 0.18, 0)

        pill_w = min(130, (w - 60) // 4)
        gap = 10
        total_w = len(MODES) * pill_w + (len(MODES) - 1) * gap
        start_x = (w - total_w) // 2

        for i, m_name in enumerate(MODES):
            px1 = start_x + i * (pill_w + gap)
            px2 = px1 + pill_w
            py1, py2 = h - 44, h - 10
            ui_buttons[f"MODE_{i}"] = (px1, py1, px2, py2)

            m_col = MODE_COLORS[m_name]
            active = (i == mode_idx)
            bg = tuple(int(c * 0.25) for c in m_col) if active else (24, 30, 44)
            border = m_col if active else (65, 75, 95)

            cv2.rectangle(frame, (px1, py1), (px2, py2), bg, -1)
            cv2.rectangle(frame, (px1, py1), (px2, py2), border, 2 if active else 1)

            label = f"{i+1}:{m_name}"
            (lw, _), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.48, 1)
            cv2.putText(
                frame,
                label,
                (px1 + (pill_w - lw) // 2, py1 + 22),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.48,
                m_col if active else (170, 180, 200),
                2 if active else 1,
                cv2.LINE_AA,
            )

        cv2.imshow(WINDOW_NAME, frame)

        # --- Keyboard Shortcuts ---
        key = cv2.waitKey(1) & 0xFF
        if key == 27 or key in (ord("q"), ord("Q")):
            break
        elif key in (ord("1"), ord("2"), ord("3"), ord("4")):
            pending_action = f"MODE_{key - ord('1')}"
        elif key in (ord("m"), ord("M")):
            pending_action = f"MODE_{(mode_idx + 1) % len(MODES)}"
        elif key in (ord("c"), ord("C")):
            pending_action = "CAM"
        elif key in (ord("t"), ord("T")):
            pending_action = "TOP"
        elif key in (ord("h"), ord("H")):
            pending_action = "SKEL"
        elif key in (ord("x"), ord("X")):
            pending_action = "CLEAR"
        elif key in (ord("+"), ord("=")):
            smoothing = max(2.0, smoothing - 1.0)
            show_toast(f"FASTER (SMOOTH {smoothing:.0f})", (255, 240, 0), 0.7)
        elif key in (ord("-"), ord("_")):
            smoothing = min(15.0, smoothing + 1.0)
            show_toast(f"SMOOTHER (SMOOTH {smoothing:.0f})", (255, 240, 0), 0.7)
        elif key in (ord("s"), ord("S")):
            filename = f"air_os_{int(time.time())}.png"
            cv2.imwrite(filename, frame)
            show_toast(f"SAVED: {filename}", (100, 255, 130), 1.2)

finally:
    safe_release_mouse()
    try:
        pyautogui.keyUp("ctrl")
    except Exception:
        pass
    detector.close()
    if cap is not None:
        cap.release()
    cv2.destroyAllWindows()