# AIR OS — Hand Gesture Desktop Controller

[English](#english) | [فارسی](#persian)

---

<a id="english"></a>

## English

**AIR OS** is a real-time, webcam-based hand gesture controller built with **Python**, **OpenCV**, **MediaPipe HandLandmarker**, and **PyAutoGUI**. It lets you control your cursor, media playback, presentations, zoom/undo workflows, and neon mid-air drawing using hand gestures and a dark-mode HUD.

### Key Features

- **4 Interactive Modes**: Switch seamlessly via on-screen HUD buttons or keyboard hotkeys (`1`–`4` or `M`):
  - **MOUSE**: Cursor movement with adaptive smoothing and deadzone, left click, drag-and-drop (hold pinch), right click, double click, two-finger vertical scrolling, and closed-fist pause.
  - **MEDIA**: Horizontal palm swipe for next/previous slide (`Right` / `Left`), two-finger vertical movement for system volume up/down, and open-palm hold (`0.6s`) for Play/Pause.
  - **ZOOM**: Thumb-index pinch/spread to zoom in/out (`Ctrl` + scroll) and horizontal open-palm swipe for Undo (`Ctrl+Z`) / Redo (`Ctrl+Y`).
  - **DRAW**: Mid-air neon brush strokes with glowing trails, thumb-middle pinch to cycle brush colors, and open-palm hold (`0.8s`) to clear the canvas.
- **Automatic Model Download**: Automatically downloads `hand_landmarker.task` (~7 MB) on first run if not present locally.
- **Multi-Camera Support**: Scans available cameras (`0`–`3`) and lets you switch live via HUD button or `C`.
- **Dark-Mode HUD & Hotkeys**: Real-time FPS counter, status indicators, toast notifications, always-on-top toggle, skeleton toggle, and screenshot capture.

### Project Structure

```text
hand-gesture-mouse/
├── air_mouse.py          # Main application script
├── requirements.txt      # Python dependencies
├── .gitignore            # Ignored local & model files
├── hand_landmarker.task  # Auto-downloaded on first run (ignored in Git)
└── README.md             # Documentation (EN / FA)
```

### Requirements

- **OS**: Windows (recommended, uses `CAP_DSHOW`), macOS, or Linux with a working webcam
- **Python**: Python 3.10 – 3.13
- **Packages** (`requirements.txt`):
  ```text
  opencv-python
  numpy
  pyautogui
  mediapipe
  ```

### Installation & Usage

1. **Clone the repository and enter the project folder**:
   ```bash
   git clone https://github.com/amiryalali/hand-gesture-mouse.git
   cd hand-gesture-mouse
   ```

2. **Create and activate a virtual environment** *(recommended)*:
   - **Windows (PowerShell / CMD)**:
     ```bash
     python -m venv .venv
     .venv\Scripts\activate
     ```
   - **Windows (Git Bash)**:
     ```bash
     python -m venv .venv
     source .venv/Scripts/activate
     ```
   - **macOS / Linux**:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run AIR OS**:
   ```bash
   python air_mouse.py
   ```
   *(If multiple Python versions are installed on Windows, you can run `py -3.13 air_mouse.py`.)*

### Gesture Guide

#### `MOUSE` Mode
| Gesture | Action |
| :--- | :--- |
| **Index fingertip** inside frame | Move cursor smoothly |
| **Thumb + Index pinch** (quick tap & release) | Left click |
| **Thumb + Index pinch & hold (`1.0s`)** | Lock drag, move hand to drag, release to drop |
| **Thumb + Middle pinch** | Right click |
| **Thumb + Ring pinch** | Double click |
| **Index + Middle up (V shape)**, move up/down | Vertical scroll |
| **Closed fist** | Pause cursor movement |

#### `MEDIA` Mode
| Gesture | Action |
| :--- | :--- |
| **Swipe palm right / left** | Next slide (`Right`) / Previous slide (`Left`) |
| **Index + Middle up (V shape)**, move up/down | Volume up / Volume down |
| **Open palm hold (`0.6s`)** | Toggle Play / Pause |

#### `ZOOM` Mode
| Gesture | Action |
| :--- | :--- |
| **Only index up**, spread/pinch thumb & index | Zoom in / Zoom out (`Ctrl` + scroll) |
| **Open palm swipe left / right** | Undo (`Ctrl+Z`) / Redo (`Ctrl+Y`) |
| **Closed fist** | Pause zoom gesture |

#### `DRAW` Mode
| Gesture | Action |
| :--- | :--- |
| **Only index up** | Draw neon stroke |
| **Two or more fingers up** | Hover without drawing |
| **Thumb + Middle pinch** | Cycle brush color (`CYAN`, `PURPLE`, `GREEN`, `GOLD`, `RED`, `WHITE`) |
| **Open palm hold (`0.8s`)** | Clear drawing canvas |

### Keyboard Shortcuts & HUD Controls

| Key / HUD | Action |
| :--- | :--- |
| `1` – `4` / `M` / Bottom pills | Switch mode (`MOUSE`, `MEDIA`, `ZOOM`, `DRAW`) |
| `C` / `CAM` button | Cycle to next available camera |
| `T` / `TOP` button | Toggle Always-On-Top window pinning |
| `H` | Toggle 21-point neon hand skeleton overlay |
| `+` / `-` | Increase cursor speed (less smoothing) / Decrease speed (more smoothing) |
| `X` / `CLR` button | Clear canvas in `DRAW` mode |
| `S` | Save current HUD frame as `air_os_<timestamp>.png` |
| `Q` / `Esc` | Exit application cleanly |

### Configuration

You can tune behavior at the top of `air_mouse.py`:
- `HOLD_TIME`: Pinch hold duration in seconds before drag locks (default: `1.0`).
- `BASE_SMOOTHING` & `PINCH_SMOOTHING`: Cursor smoothing factors.
- `DEADZONE_PX`: Minimum pixel movement required to update cursor position.
- `FRAME_MARGIN`: Inner padding around the camera frame for reaching screen edges.
- `PINCH_START_RATIO` & `PINCH_END_RATIO`: Pinch detection and release thresholds normalized by hand scale.

### Troubleshooting

- **`No module named 'cv2'` or wrong Python version**: Ensure your virtual environment is activated or run with the exact Python interpreter where packages are installed (e.g., `py -3.13 air_mouse.py`).
- **Model download fails on first run**: Ensure internet/VPN access is active so `hand_landmarker.task` can download from Google Storage, or place `hand_landmarker.task` manually next to `air_mouse.py`.
- **Camera not opening or frame frozen**: Close other apps using the webcam (browsers, video calls, screen recorders) and press `C` to switch camera index.
- **macOS / Linux permissions**: Grant camera and accessibility/input permissions to your terminal or IDE if cursor/key events are blocked by the OS.

---

<div dir="rtl">

<a id="persian"></a>

## فارسی

**AIR OS** یک کنترل‌کننده بلادرنگ دسکتاپ با حرکت دست و وب‌کم است که با **Python**، **OpenCV**، **MediaPipe HandLandmarker** و **PyAutoGUI** ساخته شده است. با استفاده از ژست‌های حرکتی دست و رابط کاربری دارک‌مود (HUD) می‌توانید مکان‌نما، پخش مدیا، ارائه اسلایدها، زوم/Undo و نقاشی نئونی در هوا را کنترل کنید.

### قابلیت‌های اصلی

- **۴ حالت تعاملی**: جابه‌جایی سریع با دکمه‌های کلیکی HUD یا کلیدهای میانبر (`1` تا `4` یا `M`):
  - **MOUSE**: حرکت روان مکان‌نما با تثبیت هوشمند و حذف لرزش، کلیک چپ، درگ و دراپ (نگه داشتن حالت pinch)، کلیک راست، دبل کلیک، اسکرول عمودی با دو انگشت و توقف حرکت با مشت بسته.
  - **MEDIA**: سوایپ افقی کف دست برای اسلاید بعدی/قبلی (`Right` / `Left`)، حرکت عمودی دو انگشت برای کم و زیاد کردن صدا و نگه داشتن کف دست باز (`۰.۶ ثانیه`) برای Play/Pause.
  - **ZOOM**: باز و بسته کردن شست و اشاره برای زوم (`Ctrl` + اسکرول) و سوایپ افقی کف دست باز برای Undo (`Ctrl+Z`) و Redo (`Ctrl+Y`).
  - **DRAW**: نقاشی نئونی در هوا با هاله درخشان، تغییر رنگ قلم با چسباندن شست و انگشت وسط و پاک کردن بوم با نگه داشتن کف دست باز (`۰.۸ ثانیه`).
- **دانلود خودکار مدل**: در صورت نبود فایل `hand_landmarker.task` (حدود ۷ مگابایت)، در اولین اجرا به‌صورت خودکار دانلود می‌شود.
- **پشتیبانی از چند دوربین**: اسکن دوربین‌های `0` تا `3` و امکان تعویض لحظه‌ای دوربین با دکمه HUD یا کلید `C`.
- **رابط کاربری دارک‌مود و میانبرها**: نمایش زنده FPS، وضعیت لحظه‌ای، نوتیفیکیشن Toast، پین کردن پنجره روی صفحه (`Always on Top`)، نمایش/مخفی کردن اسکلت دست و ذخیره اسکرین‌شات.

### ساختار پروژه

<div dir="ltr">

```text
hand-gesture-mouse/
├── air_mouse.py          # Main application script
├── requirements.txt      # Python dependencies
├── .gitignore            # Ignored local & model files
├── hand_landmarker.task  # Auto-downloaded on first run (ignored in Git)
└── README.md             # Documentation (EN / FA)
```

</div>

### پیش‌نیازها

- **سیستم‌عامل**: ویندوز (پیشنهادی، با پشتیبانی از `CAP_DSHOW`)، مک یا لینوکس دارای وب‌کم فعال
- **پایتون**: نسخه ۳.۱۰ تا ۳.۱۳
- **کتابخانه‌ها** (`requirements.txt`):

<div dir="ltr">

```text
opencv-python
numpy
pyautogui
mediapipe
```

</div>

### نصب و اجرا

1. **دریافت مخزن و ورود به پوشه پروژه**:

<div dir="ltr">

```bash
git clone https://github.com/amiryalali/hand-gesture-mouse.git
cd hand-gesture-mouse
```

</div>

2. **ساخت و فعال‌سازی محیط مجازی** *(پیشنهادی)*:
   - **ویندوز (PowerShell / CMD)**:

<div dir="ltr">

```bash
python -m venv .venv
.venv\Scripts\activate
```

</div>

   - **ویندوز (Git Bash)**:

<div dir="ltr">

```bash
python -m venv .venv
source .venv/Scripts/activate
```

</div>

   - **مک / لینوکس**:

<div dir="ltr">

```bash
python3 -m venv .venv
source .venv/bin/activate
```

</div>

3. **نصب وابستگی‌ها**:

<div dir="ltr">

```bash
pip install -r requirements.txt
```

</div>

4. **اجرای برنامه**:

<div dir="ltr">

```bash
python air_mouse.py
```

</div>

   *(اگر چند نسخه پایتون روی ویندوز نصب دارید، می‌توانید با `py -3.13 air_mouse.py` اجرا کنید.)*

### راهنمای ژست‌های حرکتی

#### حالت `MOUSE`
| حرکت دست | عملکرد |
| :--- | :--- |
| **نوک انگشت اشاره** داخل کادر | حرکت روان مکان‌نما |
| **شست و اشاره بهم چسبیده** (تماس سریع و رها کردن) | کلیک چپ |
| **نگه داشتن شست و اشاره بهم چسبیده (`۱.۰ ثانیه`)** | قفل درگ، حرکت دست برای کشیدن و رها کردن برای دراپ |
| **شست و انگشت وسط بهم چسبیده** | کلیک راست |
| **شست و انگشت حلقه بهم چسبیده** | دبل کلیک |
| **اشاره و وسط بالا (حالت V)** و حرکت بالا/پایین | اسکرول عمودی |
| **مشت بسته** | توقف موقت حرکت مکان‌نما |

#### حالت `MEDIA`
| حرکت دست | عملکرد |
| :--- | :--- |
| **سوایپ کف دست به راست / چپ** | اسلاید بعدی (`Right`) / اسلاید قبلی (`Left`) |
| **اشاره و وسط بالا (حالت V)** و حرکت بالا/پایین | افزایش / کاهش صدای سیستم |
| **نگه داشتن کف دست باز (`۰.۶ ثانیه`)** | تغییر وضعیت Play / Pause |

#### حالت `ZOOM`
| حرکت دست | عملکرد |
| :--- | :--- |
| **فقط اشاره بالا**، باز و بسته کردن شست و اشاره | زوم داخل / خارج (`Ctrl` + اسکرول) |
| **سوایپ کف دست باز به چپ / راست** | Undo (`Ctrl+Z`) / Redo (`Ctrl+Y`) |
| **مشت بسته** | توقف موقت حالت زوم |

#### حالت `DRAW`
| حرکت دست | عملکرد |
| :--- | :--- |
| **فقط اشاره بالا** | کشیدن خط نئونی |
| **دو انگشت یا بیشتر بالا** | جابه‌جایی قلم بدون کشیدن خط |
| **شست و انگشت وسط بهم چسبیده** | تغییر رنگ قلم (`CYAN`, `PURPLE`, `GREEN`, `GOLD`, `RED`, `WHITE`) |
| **نگه داشتن کف دست باز (`۰.۸ ثانیه`)** | پاک کردن کامل بوم نقاشی |

### کلیدهای میانبر و دکمه‌های HUD

| کلید / دکمه HUD | عملکرد |
| :--- | :--- |
| `1` تا `4` / `M` / دکمه‌های پایین | تغییر حالت (`MOUSE`, `MEDIA`, `ZOOM`, `DRAW`) |
| `C` / دکمه `CAM` | تعویض به دوربین در دسترس بعدی |
| `T` / دکمه `TOP` | پین کردن پنجره روی سایر پنجره‌ها (`Always on Top`) |
| `H` | نمایش یا مخفی کردن اسکلت ۲۱ نقطه‌ای دست |
| `+` / `-` | افزایش سرعت حرکت مکان‌نما / افزایش نرمی و تثبیت |
| `X` / دکمه `CLR` | پاک کردن بوم در حالت `DRAW` |
| `S` | ذخیره تصویر فعلی HUD با نام `air_os_<timestamp>.png` |
| `Q` / `Esc` | خروج ایمن از برنامه |

### تنظیمات قابل تغییر

در ابتدای فایل `air_mouse.py` می‌توانید پارامترهای زیر را تنظیم کنید:
- `HOLD_TIME`: مدت زمان نگه داشتن pinch به ثانیه برای فعال شدن درگ (پیش‌فرض: `1.0`).
- `BASE_SMOOTHING` و `PINCH_SMOOTHING`: میزان نرمی حرکت مکان‌نما.
- `DEADZONE_PX`: حداقل جابه‌جایی به پیکسل برای حرکت مکان‌نما.
- `FRAME_MARGIN`: حاشیه داخلی کادر دوربین برای رسیدن راحت‌تر به لبه‌های مانیتور.
- `PINCH_START_RATIO` و `PINCH_END_RATIO`: آستانه‌های تشخیص شروع و رها کردن pinch نرمال‌شده بر اساس اندازه دست.

### عیب‌یابی رایج

- **خطای `No module named 'cv2'` یا اجرای نسخه اشتباه پایتون**: مطمئن شوید محیط مجازی فعال است یا با همان نسخه پایتونی که پکیج‌ها روی آن نصب شده‌اند اجرا کنید (مثلاً `py -3.13 air_mouse.py`).
- **عدم موفقیت در دانلود خودکار مدل**: اینترنت یا VPN را بررسی کنید تا `hand_landmarker.task` دانلود شود، یا فایل را دستی کنار `air_mouse.py` قرار دهید.
- **باز نشدن دوربین یا فریز شدن تصویر**: برنامه‌هایی که از وب‌کم استفاده می‌کنند (مرورگر، تماس تصویری، ضبط صفحه) را ببندید و با `C` دوربین را عوض کنید.
- **دسترسی‌ها در مک یا لینوکس**: در صورت مسدود شدن حرکت مکان‌نما یا کلیدها، دسترسی دوربین و Accessibility/Input را برای ترمینال یا محیط کدنویسی فعال کنید.

</div>