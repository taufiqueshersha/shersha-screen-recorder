import sys
import os
import time
import threading
import subprocess
from datetime import datetime
import dxcam
import cv2
import imageio_ffmpeg
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QComboBox, QMessageBox, QFrame
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont


class ShershaScreenRecorder(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shersha Screen Recorder Pro - 4K 120FPS")
        self.setFixedSize(520, 400)
        self.setStyleSheet("""
            QMainWindow { background-color: #0f172a; }
            QLabel { color: #f8fafc; font-family: 'Segoe UI', sans-serif; }
            QComboBox {
                background-color: #1e293b; color: #f8fafc;
                border: 1px solid #334155; border-radius: 6px; padding: 6px 12px;
            }
            QPushButton {
                border-radius: 8px; padding: 12px; font-weight: bold; font-size: 14px;
            }
        """)

        self.is_recording = False
        self.camera = dxcam.create(output_color="BGR")
        self.output_dir = os.path.join(os.path.expanduser("~"), "Videos", "ShershaRecordings")
        os.makedirs(self.output_dir, exist_ok=True)
        self.ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        self.record_thread = None
        self.start_time = 0

        self.init_ui()

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("SHERSHA SCREEN RECORDER")
        title.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        title.setStyleSheet("color: #38bdf8; letter-spacing: 1px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("Ultra HD 4K • 120 FPS Hardware Accelerated Engine")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 12px;")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)

        card = QFrame()
        card.setStyleSheet("background-color: #1e293b; border-radius: 12px; padding: 12px;")
        card_layout = QVBoxLayout(card)

        res_row = QHBoxLayout()
        res_row.addWidget(QLabel("Resolution:"))
        self.res_combo = QComboBox()
        self.res_combo.addItems(["Native (Auto 4K)", "3840x2160 (4K UHD)", "2560x1440 (2K QHD)", "1920x1080 (Full HD)"])
        res_row.addWidget(self.res_combo)
        card_layout.addLayout(res_row)

        fps_row = QHBoxLayout()
        fps_row.addWidget(QLabel("Frame Rate:"))
        self.fps_combo = QComboBox()
        self.fps_combo.addItems(["120 FPS (Ultra Smooth)", "60 FPS (Standard)", "30 FPS (Lite)"])
        fps_row.addWidget(self.fps_combo)
        card_layout.addLayout(fps_row)

        enc_row = QHBoxLayout()
        enc_row.addWidget(QLabel("Encoder:"))
        self.enc_combo = QComboBox()
        self.enc_combo.addItems(["Auto (CPU Fast / x264)", "NVIDIA GPU (NVENC)", "Intel QuickSync (QSV)", "AMD GPU (AMF)"])
        enc_row.addWidget(self.enc_combo)
        card_layout.addLayout(enc_row)

        layout.addWidget(card)

        self.status_label = QLabel("Ready • 00:00:00")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("color: #cbd5e1; font-size: 15px; font-weight: bold;")
        layout.addWidget(self.status_label)

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_timer)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        self.rec_btn = QPushButton("● Start Recording")
        self.rec_btn.setStyleSheet("background-color: #ef4444; color: white;")
        self.rec_btn.clicked.connect(self.toggle_recording)
        btn_row.addWidget(self.rec_btn)

        self.snap_btn = QPushButton("📷 4K Screenshot")
        self.snap_btn.setStyleSheet("background-color: #0284c7; color: white;")
        self.snap_btn.clicked.connect(self.take_screenshot)
        btn_row.addWidget(self.snap_btn)

        layout.addLayout(btn_row)

        folder_btn = QPushButton("📂 Open Recordings Folder")
        folder_btn.setStyleSheet("background-color: #334155; color: #e2e8f0; padding: 8px; font-size: 12px;")
        folder_btn.clicked.connect(lambda: os.startfile(self.output_dir))
        layout.addWidget(folder_btn)

    def get_target_fps(self):
        text = self.fps_combo.currentText()
        if "120" in text:
            return 120
        elif "60" in text:
            return 60
        return 30

    def get_target_resolution(self, native_w, native_h):
        text = self.res_combo.currentText()
        if "3840x2160" in text:
            return 3840, 2160
        elif "2560x1440" in text:
            return 2560, 1440
        elif "1920x1080" in text:
            return 1920, 1080
        return native_w, native_h

    def get_codec(self):
        text = self.enc_combo.currentText()
        if "NVENC" in text:
            return "h264_nvenc"
        elif "QSV" in text:
            return "h264_qsv"
        elif "AMF" in text:
            return "h264_amf"
        return "libx264"

    def take_screenshot(self):
        frame = self.camera.grab()
        if frame is not None:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            path = os.path.join(self.output_dir, f"Shersha_Screenshot_{ts}.png")
            cv2.imwrite(path, frame)
            self.status_label.setText(f"Screenshot Saved: Shersha_Screenshot_{ts}.png")
        else:
            QMessageBox.warning(self, "Error", "Screen capture failed. Try again.")

    def toggle_recording(self):
        if not self.is_recording:
            self.start_recording()
        else:
            self.stop_recording()

    def start_recording(self):
        self.is_recording = True
        self.rec_btn.setText("■ Stop Recording")
        self.rec_btn.setStyleSheet("background-color: #16a34a; color: white;")
        self.start_time = time.time()
        self.timer.start(500)

        self.record_thread = threading.Thread(target=self.record_loop, daemon=True)
        self.record_thread.start()

    def stop_recording(self):
        self.is_recording = False
        self.timer.stop()
        self.rec_btn.setText("● Start Recording")
        self.rec_btn.setStyleSheet("background-color: #ef4444; color: white;")
        self.status_label.setText("Saving Video... Please wait")

    def update_timer(self):
        elapsed = int(time.time() - self.start_time)
        hrs, rem = divmod(elapsed, 3600)
        mins, secs = divmod(rem, 60)
        self.status_label.setText(f"● REC  {hrs:02d}:{mins:02d}:{secs:02d}")

    def record_loop(self):
        target_fps = self.get_target_fps()
        sample = self.camera.grab()
        while sample is None:
            sample = self.camera.grab()
            time.sleep(0.01)

        native_h, native_w, _ = sample.shape
        out_w, out_h = self.get_target_resolution(native_w, native_h)
        codec = self.get_codec()

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_file = os.path.join(self.output_dir, f"Shersha_4K_{ts}.mp4")

        cmd = [
            self.ffmpeg_exe,
            "-y",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-s", f"{native_w}x{native_h}",
            "-pix_fmt", "bgr24",
            "-r", str(target_fps),
            "-i", "-",
            "-vf", f"scale={out_w}:{out_h}",
            "-c:v", codec,
            "-preset", "ultrafast" if codec == "libx264" else "p1",
            "-b:v", "45M",
            "-pix_fmt", "yuv420p",
            out_file
        ]

        process = subprocess.Popen(cmd, stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
        self.camera.start(target_fps=target_fps, video_mode=True)

        try:
            while self.is_recording:
                frame = self.camera.get_latest_frame()
                if frame is not None:
                    process.stdin.write(frame.tobytes())
        finally:
            self.camera.stop()
            if process.stdin:
                process.stdin.close()
            process.wait()
            self.status_label.setText("Saved Successfully! Ready • 00:00:00")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ShershaScreenRecorder()
    window.show()
    sys.exit(app.exec())
