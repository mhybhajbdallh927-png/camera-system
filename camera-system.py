# -*- coding: utf-8 -*-
"""
نظام مراقبة الكاميرات المتقدم - Advanced Camera Monitoring System
PyQt6 Edition - Professional UI
المتطلبات: PyQt6, opencv-python, psutil, Pillow
تثبيت: pip install PyQt6 opencv-python psutil Pillow
"""

import sys
import os
import json
import hashlib
import threading
import queue
import time
from datetime import datetime

# ── Optional libs ───────────────────────────────────────────────────────────
try:
    import cv2
    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False

# ── PyQt6 ────────────────────────────────────────────────────────────────────
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGridLayout, QLabel, QPushButton, QLineEdit, QTextEdit, QTabWidget,
    QFrame, QScrollArea, QListWidget, QListWidgetItem, QDialog,
    QRadioButton, QButtonGroup, QMessageBox, QInputDialog, QSizePolicy,
    QSpacerItem, QStackedWidget, QProgressBar
)
from PyQt6.QtCore import (
    Qt, QTimer, QThread, pyqtSignal, QSize, QPropertyAnimation,
    QEasingCurve
)
from PyQt6.QtGui import (
    QFont, QPixmap, QImage, QColor, QPalette, QIcon, QPainter,
    QLinearGradient, QBrush, QPen, QFontDatabase
)

# ═══════════════════════════════════════════════════════════════════════════════
#  GLOBAL STATE
# ═══════════════════════════════════════════════════════════════════════════════
frame_queue        = {i: queue.Queue(maxsize=1) for i in range(1, 5)}
camera_status      = {i: "غير متصل"            for i in range(1, 5)}
camera_memory      = {i: 0.0                    for i in range(1, 5)}
camera_start_time  = {i: None                   for i in range(1, 5)}
camera_stop_time   = {i: None                   for i in range(1, 5)}
camera_run_count   = {i: 0                      for i in range(1, 5)}
log_lock           = threading.Lock()
event_log          = []
running            = False

# Recordings dirs
os.makedirs("recordings", exist_ok=True)
for _i in range(1, 5):
    os.makedirs(os.path.join("recordings", f"cam{_i}"), exist_ok=True)

# ═══════════════════════════════════════════════════════════════════════════════
#  STYLESHEET
# ═══════════════════════════════════════════════════════════════════════════════
DARK_QSS = """
/* ── Base ── */
* { font-family: 'Segoe UI', 'Arial', sans-serif; color: #E0E0F0; }
QMainWindow, QDialog { background: #0D0D1A; }
QWidget { background: transparent; }

/* ── Scrollbar ── */
QScrollBar:vertical { background: #111122; width: 8px; border-radius: 4px; }
QScrollBar::handle:vertical { background: #334466; border-radius: 4px; min-height: 20px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QScrollBar:horizontal { background: #111122; height: 8px; border-radius: 4px; }
QScrollBar::handle:horizontal { background: #334466; border-radius: 4px; }

/* ── Tabs ── */
QTabWidget::pane { border: 1px solid #1E2A4A; border-radius: 8px; background: #0D0D1A; }
QTabBar::tab {
    background: #141428; color: #8888AA; padding: 10px 24px;
    border: 1px solid #1E2A4A; border-bottom: none;
    border-top-left-radius: 6px; border-top-right-radius: 6px;
    min-width: 100px; font-size: 12px;
}
QTabBar::tab:selected { background: #1A1A3A; color: #00D4AA; border-bottom: 2px solid #00D4AA; }
QTabBar::tab:hover:!selected { background: #1A1A30; color: #AAAACC; }

/* ── Buttons ── */
QPushButton {
    border-radius: 6px; padding: 8px 20px;
    font-size: 13px; font-weight: bold; border: none;
}
QPushButton:hover { background-color: #1A1A2E; }
QPushButton:pressed { opacity: 0.85; }
QPushButton:disabled { background: #2A2A3A; color: #555566; }

QPushButton#btn_start  { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #00C49A, stop:1 #00A880); color: #0D0D1A; }
QPushButton#btn_stop   { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #E94560, stop:1 #C03050); color: #FFF; }
QPushButton#btn_config { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #4A90E2, stop:1 #2E6ABF); color: #FFF; }
QPushButton#btn_save   { background: #00D4AA; color: #0D0D1A; }
QPushButton#btn_play   { background: #4A90E2; color: #FFF; }
QPushButton#btn_login  { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #00C49A, stop:1 #00A880); color: #0D0D1A; min-height: 40px; }
QPushButton#btn_register { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #4A90E2, stop:1 #2E6ABF); color: #FFF; min-height: 40px; }
QPushButton#btn_small_cfg { background: #2A2A44; color: #8899CC; padding: 4px 8px; font-size: 11px; border-radius: 4px; }
QPushButton#btn_small_cfg:hover { background: #3A3A55; }

/* ── Line edits ── */
QLineEdit {
    background: #111126; border: 1px solid #2A2A44;
    border-radius: 6px; padding: 8px 12px;
    font-size: 13px; color: #E0E0F0;
}
QLineEdit:focus { border: 1px solid #00D4AA; }

/* ── Text / Log ── */
QTextEdit {
    background: #080812; border: 1px solid #1E2A4A;
    border-radius: 6px; padding: 8px; font-size: 11px;
    color: #9999BB; font-family: 'Consolas', 'Courier New', monospace;
}

/* ── List widget ── */
QListWidget {
    background: #080812; border: 1px solid #1E2A4A;
    border-radius: 6px; padding: 4px; font-size: 12px; color: #AAAACC;
}
QListWidget::item:selected { background: #1E3A5A; color: #00D4AA; }
QListWidget::item:hover    { background: #141428; }

/* ── Frames ── */
QFrame#card  { background: #111126; border: 1px solid #1E2A4A; border-radius: 10px; }
QFrame#header_bar { background: #0A0A1E; border-bottom: 1px solid #1E2A4A; }
QFrame#ctrl_bar   { background: #0F1830; border-bottom: 1px solid #1E2A4A; }
QFrame#cam_header { background: #0F1830; border-radius: 6px; }
QFrame#panel      { background: #111126; border: 1px solid #1E2A4A; border-radius: 8px; }

/* ── Labels ── */
QLabel#title_main { font-size: 22px; font-weight: bold; color: #E94560; }
QLabel#subtitle   { font-size: 11px; color: #6666AA; }
QLabel#user_label { font-size: 12px; color: #00D4AA; }
QLabel#section_title { font-size: 15px; font-weight: bold; color: #FFFFFF; }
QLabel#stat_value    { font-size: 20px; font-weight: bold; color: #00D4AA; }
QLabel#stat_label    { font-size: 11px; color: #6666AA; }
QLabel#page_title    { font-size: 18px; font-weight: bold; color: #E94560; }
QLabel#form_label    { font-size: 12px; font-weight: bold; color: #AAAACC; }
QLabel#hint_label    { font-size: 10px; color: #555577; }
QLabel#opencv_badge  { font-size: 11px; color: #00D4AA; background: #0A2A20; border: 1px solid #00D4AA; border-radius: 12px; padding: 3px 10px; }
QLabel#status_active  { color: #00D4AA; font-size: 11px; font-weight: bold; }
QLabel#status_idle    { color: #F5A623; font-size: 11px; }
QLabel#status_error   { color: #E94560; font-size: 11px; }
QLabel#cam_name_label { font-size: 12px; font-weight: bold; color: #FFFFFF; }
QLabel#active_count   { font-size: 14px; font-weight: bold; color: #00D4AA; }
QLabel#msg_error   { color: #E94560; font-size: 11px; }
QLabel#msg_success { color: #7ED321; font-size: 11px; }
QLabel#msg_warn    { color: #F5A623; font-size: 11px; }

/* ── Progress bar ── */
QProgressBar {
    background: #111126; border: 1px solid #1E2A4A;
    border-radius: 4px; height: 8px; text-align: center; font-size: 0px;
}
QProgressBar::chunk { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #00C49A, stop:1 #4A90E2); border-radius: 4px; }
"""

# ═══════════════════════════════════════════════════════════════════════════════
#  USER MANAGEMENT
# ═══════════════════════════════════════════════════════════════════════════════
USERS_FILE = "users_data.json"

def hash_password(p: str) -> str:
    return hashlib.sha256(p.encode()).hexdigest()

def load_users() -> dict:
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_users(u: dict):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(u, f, ensure_ascii=False, indent=2)

def register_user(full_name, username, password):
    u = load_users()
    if username in u:
        return False, "⚠️ اسم المستخدم موجود بالفعل"
    u[username] = {
        "full_name": full_name,
        "password": hash_password(password),
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    save_users(u)
    return True, "✅ تم التسجيل بنجاح!"

def authenticate_user(username, password):
    u = load_users()
    if username not in u:
        return False, "❌ اسم المستخدم غير موجود"
    if u[username]["password"] != hash_password(password):
        return False, "❌ كلمة المرور غير صحيحة"
    return True, u[username]["full_name"]

# ═══════════════════════════════════════════════════════════════════════════════
#  CAMERA THREAD
# ═══════════════════════════════════════════════════════════════════════════════
class CameraThread(threading.Thread):
    def __init__(self, camera_id, source, is_laptop=True):
        super().__init__(daemon=True)
        self.camera_id  = camera_id
        self.source     = source
        self.is_laptop  = is_laptop
        self.cap        = None
        self.out        = None
        self.proc       = None

    def _now(self):
        return datetime.now().strftime("%H:%M:%S")

    def run(self):
        global running
        if not OPENCV_AVAILABLE:
            with log_lock:
                camera_status[self.camera_id] = "⚠️ OpenCV غير متاح"
            return
        try:
            if PSUTIL_AVAILABLE:
                self.proc = psutil.Process(os.getpid())

            src = int(self.source) if self.is_laptop else self.source
            self.cap = cv2.VideoCapture(src)
            if self.is_laptop:
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  320)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)
                self.cap.set(cv2.CAP_PROP_FPS,          15)

            if not self.cap.isOpened():
                with log_lock:
                    camera_status[self.camera_id] = "❌ فشل الاتصال"
                    event_log.append(f"[{self._now()}] 🔴 كاميرا {self.camera_id}: فشل الاتصال")
                return

            fourcc   = cv2.VideoWriter_fourcc(*"mp4v")
            fname    = datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".mp4"
            path     = os.path.join("recordings", f"cam{self.camera_id}", fname)
            w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)  or 320)
            h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 240)
            self.out = cv2.VideoWriter(path, fourcc, 15.0, (w, h))

            with log_lock:
                camera_status[self.camera_id]     = "🟢 نشطة"
                camera_start_time[self.camera_id] = self._now()
                camera_run_count[self.camera_id] += 1
                event_log.append(f"[{self._now()}] 🟢 كاميرا {self.camera_id}: تم التشغيل → {fname}")

            fc = 0
            while running:
                ret, frame = self.cap.read()
                if not ret:
                    break
                frame = self._overlay(frame)
                if self.out:
                    self.out.write(frame)
                fc += 1
                if PSUTIL_AVAILABLE and fc % 10 == 0:
                    try:
                        camera_memory[self.camera_id] = self.proc.memory_info().rss / (1024 * 1024)
                    except Exception:
                        pass
                try:
                    frame_queue[self.camera_id].put_nowait(frame)
                except queue.Full:
                    pass
                time.sleep(0.05)

        except Exception as e:
            with log_lock:
                camera_status[self.camera_id] = "❌ خطأ"
                event_log.append(f"[{self._now()}] ❌ كاميرا {self.camera_id}: {str(e)[:50]}")
        finally:
            if self.cap: self.cap.release()
            if self.out: self.out.release()
            camera_memory[self.camera_id] = 0.0
            with log_lock:
                camera_stop_time[self.camera_id] = self._now()
                if camera_status[self.camera_id] == "🟢 نشطة":
                    camera_status[self.camera_id] = "غير متصل"
                event_log.append(f"[{self._now()}] 🔴 كاميرا {self.camera_id}: توقفت")

    def _overlay(self, frame):
        h, w = frame.shape[:2]
        cv2.rectangle(frame, (0, 0), (w, 35), (0, 0, 0), -1)
        cv2.putText(frame, f"Camera {self.camera_id}", (5, 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 1)
        cv2.putText(frame, self._now(), (w - 120, 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        return frame

# ═══════════════════════════════════════════════════════════════════════════════
#  CAMERA CONFIG DIALOG
# ═══════════════════════════════════════════════════════════════════════════════
class CameraConfigDialog(QDialog):
    def __init__(self, parent, cam_id, config):
        super().__init__(parent)
        self.cam_id = cam_id
        self.config = config
        self.setWindowTitle(f"⚙️ إعدادات كاميرا {cam_id}")
        self.setFixedSize(460, 320)
        self.setStyleSheet(DARK_QSS)
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setSpacing(16)
        lay.setContentsMargins(24, 24, 24, 24)

        lbl = QLabel(f"📷 إعدادات الكاميرا {self.cam_id}")
        lbl.setObjectName("page_title")
        lay.addWidget(lbl)

        # type
        type_lbl = QLabel("نوع الكاميرا:")
        type_lbl.setObjectName("form_label")
        lay.addWidget(type_lbl)

        self.rb_laptop = QRadioButton("📱 كاميرا اللابتوب / Webcam")
        self.rb_url    = QRadioButton("🔗 كاميرا عبر URL / IP Camera")
        self.rb_laptop.setStyleSheet("color:#AAAACC; font-size:12px;")
        self.rb_url.setStyleSheet("color:#AAAACC; font-size:12px;")

        bg = QButtonGroup(self)
        bg.addButton(self.rb_laptop)
        bg.addButton(self.rb_url)

        if self.config.get("is_laptop", True):
            self.rb_laptop.setChecked(True)
        else:
            self.rb_url.setChecked(True)

        rh = QHBoxLayout()
        rh.addWidget(self.rb_laptop)
        rh.addWidget(self.rb_url)
        lay.addLayout(rh)

        # source
        src_lbl = QLabel("مصدر الكاميرا:")
        src_lbl.setObjectName("form_label")
        lay.addWidget(src_lbl)

        self.source_input = QLineEdit(self.config.get("source", ""))
        self.source_input.setPlaceholderText("مثال: 0 أو 1 (لابتوب) | http://192.168.x.x:8080/video (URL)")
        lay.addWidget(self.source_input)

        hint = QLabel("💡 للابتوب: 0 أو 1    |    للـ URL: http://192.168.x.x:8080/video")
        hint.setObjectName("hint_label")
        lay.addWidget(hint)

        lay.addStretch()

        save_btn = QPushButton("💾 حفظ الإعدادات")
        save_btn.setObjectName("btn_save")
        save_btn.clicked.connect(self._save)
        lay.addWidget(save_btn)

    def _save(self):
        self.config["is_laptop"] = self.rb_laptop.isChecked()
        self.config["source"]    = self.source_input.text().strip()
        idx = (self.cam_id - 1) // 2 + 1 if self.config["is_laptop"] else (self.cam_id - 3) % 2 + 1
        self.config["label"] = (
            f"كاميرا اللابتوب {idx}" if self.config["is_laptop"] else f"كاميرا URL {idx}"
        )
        self.accept()

# ═══════════════════════════════════════════════════════════════════════════════
#  CAMERA CARD WIDGET
# ═══════════════════════════════════════════════════════════════════════════════
class CameraCard(QFrame):
    configure_requested = pyqtSignal(int)

    def __init__(self, cam_id, label):
        super().__init__()
        self.cam_id = cam_id
        self.setObjectName("card")
        self.setMinimumSize(280, 280)
        self._build(label)

    def _build(self, label):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)

        # header row
        hdr = QFrame()
        hdr.setObjectName("cam_header")
        hdr_lay = QHBoxLayout(hdr)
        hdr_lay.setContentsMargins(10, 6, 10, 6)

        self.name_lbl = QLabel(f"📷 {label}")
        self.name_lbl.setObjectName("cam_name_label")
        hdr_lay.addWidget(self.name_lbl)

        self.status_lbl = QLabel("غير متصل")
        self.status_lbl.setObjectName("status_idle")
        self.status_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        hdr_lay.addWidget(self.status_lbl)

        cfg_btn = QPushButton("⚙️")
        cfg_btn.setObjectName("btn_small_cfg")
        cfg_btn.setFixedSize(28, 28)
        cfg_btn.clicked.connect(lambda: self.configure_requested.emit(self.cam_id))
        hdr_lay.addWidget(cfg_btn)

        lay.addWidget(hdr)

        # video
        self.video_lbl = QLabel()
        self.video_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_lbl.setStyleSheet(
            "background:#080812; border: 1px solid #1E2A4A; border-radius:6px;"
        )
        self.video_lbl.setMinimumHeight(220)
        self.video_lbl.setText("📷\nلا يوجد إشارة")
        self.video_lbl.setStyleSheet(
            "background:#080812; border:1px solid #1E2A4A; border-radius:6px;"
            "color:#333355; font-size:24px;"
        )
        lay.addWidget(self.video_lbl)

    def set_frame(self, bgr_frame):
        import cv2
        rgb = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        img = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)
        pix = QPixmap.fromImage(img).scaled(
            self.video_lbl.width(), self.video_lbl.height(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.video_lbl.setPixmap(pix)

    def set_status(self, text):
        self.status_lbl.setText(text)
        if "نشطة" in text:
            self.status_lbl.setObjectName("status_active")
        elif "فشل" in text or "خطأ" in text:
            self.status_lbl.setObjectName("status_error")
        else:
            self.status_lbl.setObjectName("status_idle")
        self.status_lbl.setStyle(self.status_lbl.style())

# ═══════════════════════════════════════════════════════════════════════════════
#  MAIN WINDOW
# ═══════════════════════════════════════════════════════════════════════════════
class MainWindow(QMainWindow):
    def __init__(self, username="", full_name=""):
        super().__init__()
        self.username  = username
        self.full_name = full_name
        self.threads   = {}
        self.camera_config = {
            1: {"source": "0", "is_laptop": True,  "label": "كاميرا اللابتوب 1"},
            2: {"source": "",  "is_laptop": True,  "label": "كاميرا اللابتوب 2"},
            3: {"source": "",  "is_laptop": False, "label": "كاميرا URL 1"},
            4: {"source": "",  "is_laptop": False, "label": "كاميرا URL 2"},
        }
        self.setWindowTitle("🎥 نظام مراقبة الكاميرات المتقدم")
        self.resize(1400, 860)
        self.setStyleSheet(DARK_QSS)
        self._build_ui()

        # Timers
        self._timer_log   = QTimer(self); self._timer_log.timeout.connect(self._update_log);     self._timer_log.start(1000)
        self._timer_frame = QTimer(self); self._timer_frame.timeout.connect(self._update_video); self._timer_frame.start(50)
        self._timer_mem   = QTimer(self); self._timer_mem.timeout.connect(self._update_memory);  self._timer_mem.start(1000)
        self._timer_hist  = QTimer(self); self._timer_hist.timeout.connect(self._update_history); self._timer_hist.start(1000)
        self._timer_rec   = QTimer(self); self._timer_rec.timeout.connect(self._update_recordings); self._timer_rec.start(3000)
        self._update_recordings()

    # ── UI BUILD ───────────────────────────────────────────────────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root_lay = QVBoxLayout(central)
        root_lay.setContentsMargins(0, 0, 0, 0)
        root_lay.setSpacing(0)

        root_lay.addWidget(self._make_header())
        root_lay.addWidget(self._make_ctrl_bar())

        tabs_container = QWidget()
        tabs_lay = QVBoxLayout(tabs_container)
        tabs_lay.setContentsMargins(12, 12, 12, 12)
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        tabs_lay.addWidget(self.tabs)
        root_lay.addWidget(tabs_container)

        self.tabs.addTab(self._make_cameras_page(), "📷  الكاميرات")
        self.tabs.addTab(self._make_memory_page(),  "📊  الذاكرة")
        self.tabs.addTab(self._make_history_page(), "⏱️  سجل التشغيل")
        self.tabs.addTab(self._make_records_page(), "📁  التسجيلات")

    def _make_header(self):
        hdr = QFrame()
        hdr.setObjectName("header_bar")
        hdr.setFixedHeight(64)
        lay = QHBoxLayout(hdr)
        lay.setContentsMargins(20, 0, 20, 0)

        left = QWidget()
        ll   = QVBoxLayout(left)
        ll.setSpacing(2)
        t = QLabel("🎥  نظام مراقبة الكاميرات المتقدم")
        t.setObjectName("title_main")
        sub = QLabel("Advanced Camera Monitoring System")
        sub.setObjectName("subtitle")
        ll.addWidget(t)
        ll.addWidget(sub)
        lay.addWidget(left)

        lay.addStretch()

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setAlignment(Qt.AlignmentFlag.AlignRight)
        rl.setSpacing(4)
        user_lbl = QLabel(f"👤  {self.full_name}  ({self.username})")
        user_lbl.setObjectName("user_label")
        user_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        rl.addWidget(user_lbl)
        opencv_lbl = QLabel("✅ OpenCV متاح" if OPENCV_AVAILABLE else "⚠️ OpenCV غير متاح")
        opencv_lbl.setObjectName("opencv_badge")
        opencv_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        rl.addWidget(opencv_lbl)
        lay.addWidget(right)
        return hdr

    def _make_ctrl_bar(self):
        bar = QFrame()
        bar.setObjectName("ctrl_bar")
        bar.setFixedHeight(56)
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(16, 8, 16, 8)
        lay.setSpacing(10)

        self.btn_start = QPushButton("▶  تشغيل")
        self.btn_start.setObjectName("btn_start")
        self.btn_start.clicked.connect(self.start_monitoring)
        lay.addWidget(self.btn_start)

        self.btn_stop = QPushButton("■  إيقاف")
        self.btn_stop.setObjectName("btn_stop")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self.stop_monitoring)
        lay.addWidget(self.btn_stop)

        btn_cfg = QPushButton("⚙️  إعدادات الكاميرات")
        btn_cfg.setObjectName("btn_config")
        btn_cfg.clicked.connect(self.open_camera_config)
        lay.addWidget(btn_cfg)

        lay.addStretch()

        lay.addWidget(QLabel("الكاميرات النشطة:"))
        self.active_lbl = QLabel("0 / 4")
        self.active_lbl.setObjectName("active_count")
        lay.addWidget(self.active_lbl)
        return bar

    # ── CAMERAS PAGE ──────────────────────────────────────────────────────────
    def _make_cameras_page(self):
        page = QWidget()
        h_lay = QHBoxLayout(page)
        h_lay.setContentsMargins(8, 8, 8, 8)
        h_lay.setSpacing(12)

        # Grid of 4 cameras
        grid_w = QWidget()
        grid   = QGridLayout(grid_w)
        grid.setSpacing(10)

        self.cam_cards: dict[int, CameraCard] = {}
        for cam_id in range(1, 5):
            r, c = (cam_id - 1) // 2, (cam_id - 1) % 2
            card = CameraCard(cam_id, self.camera_config[cam_id]["label"])
            card.configure_requested.connect(self.configure_camera)
            grid.addWidget(card, r, c)
            self.cam_cards[cam_id] = card

        h_lay.addWidget(grid_w, stretch=3)

        # Event log panel
        log_panel = QFrame()
        log_panel.setObjectName("panel")
        log_panel.setFixedWidth(320)
        lp_lay = QVBoxLayout(log_panel)
        lp_lay.setContentsMargins(10, 10, 10, 10)

        log_title = QLabel("📋  سجل الأحداث")
        log_title.setObjectName("section_title")
        lp_lay.addWidget(log_title)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        lp_lay.addWidget(self.log_text)

        h_lay.addWidget(log_panel, stretch=1)
        return page

    # ── MEMORY PAGE ──────────────────────────────────────────────────────────
    def _make_memory_page(self):
        page = QWidget()
        lay  = QVBoxLayout(page)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(16)

        t = QLabel("📊  مراقبة استخدام الذاكرة")
        t.setObjectName("page_title")
        lay.addWidget(t)

        # System memory row
        sys_card = QFrame()
        sys_card.setObjectName("card")
        sys_lay = QHBoxLayout(sys_card)
        sys_lay.setContentsMargins(20, 16, 20, 16)
        sys_lay.setSpacing(40)

        self.sys_mem_labels: dict[str, QLabel] = {}
        for key, title in [("total", "إجمالي الذاكرة"), ("used", "المستخدم"), ("free", "المتاح")]:
            col = QWidget()
            cl  = QVBoxLayout(col)
            cl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            val = QLabel("-- GB")
            val.setObjectName("stat_value")
            val.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl = QLabel(title)
            lbl.setObjectName("stat_label")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cl.addWidget(val)
            cl.addWidget(lbl)
            sys_lay.addWidget(col)
            self.sys_mem_labels[key] = val

        lay.addWidget(sys_card)

        # Per-camera table
        t2 = QLabel("استخدام الذاكرة لكل كاميرا")
        t2.setObjectName("section_title")
        lay.addWidget(t2)

        tbl_card = QFrame()
        tbl_card.setObjectName("card")
        tbl_lay = QVBoxLayout(tbl_card)
        tbl_lay.setContentsMargins(0, 0, 0, 0)
        tbl_lay.setSpacing(0)

        # table header
        hdr = QFrame()
        hdr.setObjectName("cam_header")
        hdr.setFixedHeight(40)
        hdr_lay = QHBoxLayout(hdr)
        hdr_lay.setContentsMargins(10, 0, 10, 0)
        for col_name in ["📷 الكاميرا", "📊 الحالة", "💾 RAM", "📈 النسبة", "⏱️ آخر تحديث"]:
            lbl = QLabel(col_name)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet("font-weight: bold; font-size: 12px;")
            hdr_lay.addWidget(lbl, stretch=1)
        tbl_lay.addWidget(hdr)

        self.mem_rows: dict[int, dict] = {}
        for cam_id in range(1, 5):
            row = QFrame()
            row.setStyleSheet(
                "background:#0D1020; border-bottom:1px solid #1A1A2E;" if cam_id % 2 == 0
                else "background:#111126; border-bottom:1px solid #1A1A2E;"
            )
            row.setFixedHeight(48)
            rl = QHBoxLayout(row)
            rl.setContentsMargins(10, 0, 10, 0)

            cells = {}
            for key, text, color in [
                ("cam",     f"كاميرا {cam_id}", "#FFFFFF"),
                ("status",  "غير متصل",         "#F5A623"),
                ("mem",     "0 MB",              "#00D4AA"),
                ("pct",     "0%",                "#7ED321"),
                ("time",    "--:--:--",          "#666688"),
            ]:
                l = QLabel(text)
                l.setAlignment(Qt.AlignmentFlag.AlignCenter)
                l.setStyleSheet(f"color:{color}; font-size:12px;")
                rl.addWidget(l, stretch=1)
                cells[key] = l

            tbl_lay.addWidget(row)
            self.mem_rows[cam_id] = cells

        lay.addWidget(tbl_card)
        lay.addStretch()
        return page

    # ── HISTORY PAGE ─────────────────────────────────────────────────────────
    def _make_history_page(self):
        page = QWidget()
        lay  = QVBoxLayout(page)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(16)

        t = QLabel("⏱️  سجل تشغيل الكاميرات")
        t.setObjectName("page_title")
        lay.addWidget(t)

        card = QFrame()
        card.setObjectName("card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(0)

        # header
        hdr = QFrame()
        hdr.setObjectName("cam_header")
        hdr.setFixedHeight(40)
        hl  = QHBoxLayout(hdr)
        hl.setContentsMargins(10, 0, 10, 0)
        for h in ["📷 الكاميرا", "▶️ بداية التشغيل", "■ وقت الإيقاف", "🔄 مرات التشغيل", "📌 الحالة"]:
            lb = QLabel(h)
            lb.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lb.setStyleSheet("font-weight:bold; font-size:12px;")
            hl.addWidget(lb, stretch=1)
        cl.addWidget(hdr)

        self.hist_rows: dict[int, dict] = {}
        for cam_id in range(1, 5):
            row = QFrame()
            row.setFixedHeight(48)
            row.setStyleSheet(
                "background:#0D1020;" if cam_id % 2 == 0 else "background:#111126;"
            )
            rl = QHBoxLayout(row)
            rl.setContentsMargins(10, 0, 10, 0)
            cells = {}
            for key, txt, color in [
                ("cam",    f"كاميرا {cam_id}", "#FFFFFF"),
                ("start",  "--:--:--",          "#7ED321"),
                ("stop",   "--:--:--",          "#E94560"),
                ("count",  "0",                 "#00D4AA"),
                ("status", "غير نشطة",          "#F5A623"),
            ]:
                l = QLabel(txt)
                l.setAlignment(Qt.AlignmentFlag.AlignCenter)
                l.setStyleSheet(f"color:{color}; font-size:12px;")
                rl.addWidget(l, stretch=1)
                cells[key] = l
            cl.addWidget(row)
            self.hist_rows[cam_id] = cells

        lay.addWidget(card)
        lay.addStretch()
        return page

    # ── RECORDINGS PAGE ───────────────────────────────────────────────────────
    def _make_records_page(self):
        page = QWidget()
        lay  = QVBoxLayout(page)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(12)

        t = QLabel("📁  تسجيلات الكاميرات")
        t.setObjectName("page_title")
        lay.addWidget(t)

        self.rec_tabs = QTabWidget()
        self.rec_lists: dict[int, QListWidget] = {}

        for cam_id in range(1, 5):
            cam_page = QWidget()
            cp_lay   = QVBoxLayout(cam_page)
            cp_lay.setContentsMargins(12, 12, 12, 12)

            lw = QListWidget()
            cp_lay.addWidget(lw)

            play_btn = QPushButton("▶️  تشغيل الفيديو المحدد")
            play_btn.setObjectName("btn_play")
            play_btn.clicked.connect(lambda _, c=cam_id, l=lw: self._play_recording(c, l))
            cp_lay.addWidget(play_btn)

            self.rec_tabs.addTab(cam_page, f"📁 كاميرا {cam_id}")
            self.rec_lists[cam_id] = lw

        lay.addWidget(self.rec_tabs)
        return page

    # ── MONITORING CONTROL ────────────────────────────────────────────────────
    def start_monitoring(self):
        global running
        if not OPENCV_AVAILABLE:
            QMessageBox.critical(self, "خطأ", "OpenCV غير متاح. ثبّت: pip install opencv-python")
            return
        if running:
            return
        running = True
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)

        active = 0
        for cam_id, cfg in self.camera_config.items():
            src = cfg["source"].strip()
            if not src:
                camera_status[cam_id] = "غير متصل"
                continue
            t = CameraThread(cam_id, src, cfg["is_laptop"])
            self.threads[cam_id] = t
            t.start()
            active += 1
        self.active_lbl.setText(f"{active} / 4")

    def stop_monitoring(self):
        global running
        if not running:
            return
        running = False
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        for cam_id in self.threads:
            camera_status[cam_id] = "غير متصل"
        self.threads.clear()
        self.active_lbl.setText("0 / 4")

    def configure_camera(self, cam_id):
        cfg = self.camera_config[cam_id]
        dlg = CameraConfigDialog(self, cam_id, cfg)
        if dlg.exec():
            self.cam_cards[cam_id].name_lbl.setText(f"📷 {cfg['label']}")

    def open_camera_config(self):
        val, ok = QInputDialog.getInt(self, "اختيار كاميرا", "رقم الكاميرا (1-4):", 1, 1, 4)
        if ok:
            self.configure_camera(val)

    # ── TIMER UPDATES ─────────────────────────────────────────────────────────
    def _update_log(self):
        with log_lock:
            logs = list(event_log[-300:])
        html = ""
        for e in logs:
            if "❌" in e or "🔴" in e:
                color = "#E94560"
            elif "🟢" in e or "✅" in e:
                color = "#7ED321"
            else:
                color = "#00D4AA"
            html += f'<span style="color:{color};">{e}</span><br>'
        self.log_text.setHtml(html)
        sb = self.log_text.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _update_video(self):
        if not OPENCV_AVAILABLE:
            return
        for cam_id, card in self.cam_cards.items():
            try:
                frame = frame_queue[cam_id].get_nowait()
                card.set_frame(frame)
            except queue.Empty:
                pass
            card.set_status(camera_status.get(cam_id, "غير متصل"))

    def _update_memory(self):
        if PSUTIL_AVAILABLE:
            vm = psutil.virtual_memory()
            self.sys_mem_labels["total"].setText(f"{vm.total / 2**30:.2f} GB")
            self.sys_mem_labels["used"].setText(f"{vm.used  / 2**30:.2f} GB")
            self.sys_mem_labels["free"].setText(f"{vm.available / 2**30:.2f} GB")
            total_mb = vm.total / (1024 * 1024)
        else:
            total_mb = 1

        for cam_id, cells in self.mem_rows.items():
            mem_mb = camera_memory.get(cam_id, 0.0)
            pct    = (mem_mb / total_mb * 100) if total_mb else 0
            cells["status"].setText(camera_status.get(cam_id, "غير متصل"))
            cells["mem"].setText(f"{mem_mb:.2f} MB")
            cells["pct"].setText(f"{pct:.2f}%")
            cells["time"].setText(datetime.now().strftime("%H:%M:%S"))

    def _update_history(self):
        for cam_id, cells in self.hist_rows.items():
            st   = camera_start_time.get(cam_id)
            sp   = camera_stop_time.get(cam_id)
            cnt  = camera_run_count.get(cam_id, 0)
            stat = camera_status.get(cam_id, "غير متصل")
            cells["start"].setText(st if st else "--:--:--")
            cells["stop"].setText(sp if sp else "--:--:--")
            cells["count"].setText(str(cnt))
            if "نشطة" in stat:
                cells["status"].setText("🟢 نشطة")
                cells["status"].setStyleSheet("color:#00D4AA; font-size:12px;")
            else:
                cells["status"].setText("⛔ متوقفة")
                cells["status"].setStyleSheet("color:#E94560; font-size:12px;")

    def _update_recordings(self):
        for cam_id, lw in self.rec_lists.items():
            folder = os.path.join("recordings", f"cam{cam_id}")
            try:
                files = sorted(os.listdir(folder))
            except Exception:
                files = []
            lw.clear()
            for f in files:
                lw.addItem(QListWidgetItem(f"🎞️  {f}"))

    def _play_recording(self, cam_id, lw: QListWidget):
        sel = lw.currentItem()
        if not sel:
            QMessageBox.warning(self, "تنبيه", "الرجاء اختيار ملف فيديو أولاً")
            return
        fname = sel.text().replace("🎞️  ", "").strip()
        path  = os.path.abspath(os.path.join("recordings", f"cam{cam_id}", fname))
        try:
            os.startfile(path)
        except AttributeError:
            cmd = f'xdg-open "{path}"' if sys.platform.startswith("linux") else f'open "{path}"'
            os.system(cmd)

# ═══════════════════════════════════════════════════════════════════════════════
#  LOGIN WINDOW
# ═══════════════════════════════════════════════════════════════════════════════
class LoginWindow(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🔐 تسجيل الدخول")
        self.setFixedSize(480, 580)
        self.setStyleSheet(DARK_QSS)
        self.authenticated = False
        self.username  = ""
        self.full_name = ""
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # header
        hdr = QFrame()
        hdr.setObjectName("header_bar")
        hdr.setFixedHeight(90)
        hl  = QVBoxLayout(hdr)
        hl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        t1 = QLabel("🔐  نظام الكاميرات الموحد")
        t1.setObjectName("title_main")
        t1.setAlignment(Qt.AlignmentFlag.AlignCenter)
        t2 = QLabel("Unified Camera Monitoring System")
        t2.setObjectName("subtitle")
        t2.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hl.addWidget(t1)
        hl.addWidget(t2)
        lay.addWidget(hdr)

        # tabs
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(DARK_QSS)
        lay.addWidget(self.tabs, stretch=1)

        self.tabs.addTab(self._make_login_tab(),    "🔓  تسجيل الدخول")
        self.tabs.addTab(self._make_register_tab(), "📝  حساب جديد")

    def _make_login_tab(self):
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(36, 24, 36, 24)
        lay.setSpacing(12)

        def _lbl(t):
            l = QLabel(t); l.setObjectName("form_label"); return l

        lay.addWidget(_lbl("اسم المستخدم:"))
        self.l_user = QLineEdit(); self.l_user.setPlaceholderText("أدخل اسم المستخدم")
        lay.addWidget(self.l_user)

        lay.addWidget(_lbl("كلمة المرور:"))
        self.l_pass = QLineEdit(); self.l_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.l_pass.setPlaceholderText("••••••••")
        lay.addWidget(self.l_pass)

        lay.addStretch()
        self.l_msg = QLabel(""); self.l_msg.setObjectName("msg_error")
        self.l_msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.l_msg)

        btn = QPushButton("▶  دخول"); btn.setObjectName("btn_login")
        btn.clicked.connect(self._login)
        lay.addWidget(btn)

        self.l_user.returnPressed.connect(self._login)
        self.l_pass.returnPressed.connect(self._login)
        return w

    def _make_register_tab(self):
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(36, 24, 36, 24)
        lay.setSpacing(10)

        def _lbl(t):
            l = QLabel(t); l.setObjectName("form_label"); return l

        lay.addWidget(_lbl("الاسم الكامل:"))
        self.r_name = QLineEdit(); self.r_name.setPlaceholderText("اسمك الكامل")
        lay.addWidget(self.r_name)

        lay.addWidget(_lbl("اسم المستخدم:"))
        self.r_user = QLineEdit(); self.r_user.setPlaceholderText("3 أحرف على الأقل")
        lay.addWidget(self.r_user)

        lay.addWidget(_lbl("كلمة المرور:"))
        self.r_pass = QLineEdit(); self.r_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.r_pass.setPlaceholderText("6 أحرف على الأقل")
        lay.addWidget(self.r_pass)

        lay.addWidget(_lbl("تأكيد كلمة المرور:"))
        self.r_conf = QLineEdit(); self.r_conf.setEchoMode(QLineEdit.EchoMode.Password)
        self.r_conf.setPlaceholderText("••••••••")
        lay.addWidget(self.r_conf)

        lay.addStretch()
        self.r_msg = QLabel(""); self.r_msg.setObjectName("msg_error")
        self.r_msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.r_msg)

        btn = QPushButton("📝  إنشاء حساب"); btn.setObjectName("btn_register")
        btn.clicked.connect(self._register)
        lay.addWidget(btn)
        return w

    def _login(self):
        u = self.l_user.text().strip()
        p = self.l_pass.text()
        if not u or not p:
            self._set_msg(self.l_msg, "⚠️ الرجاء ملء جميع الحقول", "warn")
            return
        ok, res = authenticate_user(u, p)
        if ok:
            self.authenticated = True
            self.username  = u
            self.full_name = res
            self.accept()
        else:
            self._set_msg(self.l_msg, res, "error")
            self.l_pass.clear()

    def _register(self):
        fn = self.r_name.text().strip()
        u  = self.r_user.text().strip()
        p  = self.r_pass.text()
        pc = self.r_conf.text()
        if not fn or not u or not p:
            self._set_msg(self.r_msg, "⚠️ الرجاء ملء جميع الحقول", "warn"); return
        if len(u) < 3:
            self._set_msg(self.r_msg, "⚠️ اسم المستخدم 3 أحرف على الأقل", "warn"); return
        if len(p) < 6:
            self._set_msg(self.r_msg, "⚠️ كلمة المرور 6 أحرف على الأقل", "warn"); return
        if p != pc:
            self._set_msg(self.r_msg, "❌ كلمات المرور غير متطابقة", "error")
            self.r_pass.clear(); self.r_conf.clear(); return
        ok, msg = register_user(fn, u, p)
        if ok:
            self._set_msg(self.r_msg, "✅ تم التسجيل! اذهب للدخول", "success")
            self.tabs.setCurrentIndex(0)
            self.l_user.setText(u)
        else:
            self._set_msg(self.r_msg, msg, "error")

    def _set_msg(self, lbl: QLabel, text: str, kind: str):
        color = {"error": "#E94560", "warn": "#F5A623", "success": "#7ED321"}.get(kind, "#AAAACC")
        lbl.setStyleSheet(f"color:{color}; font-size:11px;")
        lbl.setText(text)

# ═══════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════
def main():
    app = QApplication(sys.argv)
    app.setApplicationName("نظام مراقبة الكاميرات")

    # High-DPI support (compatible with installed PyQt6)
    try:
        app.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)
    except AttributeError:
        pass

    login = LoginWindow()
    if login.exec() != QDialog.DialogCode.Accepted or not login.authenticated:
        sys.exit(0)

    win = MainWindow(username=login.username, full_name=login.full_name)
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()