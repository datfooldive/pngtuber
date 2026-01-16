import sys
import numpy as np
import sounddevice as sd
import threading
import time
import argparse
from PyQt6.QtWidgets import QApplication, QWidget
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPixmap, QPainter, QColor


class VTuberOverlay(QWidget):
    def __init__(self, args):
        super().__init__()
        self.args = args

        self.original_idle = QPixmap(args.idle_image)
        if self.original_idle.isNull():
            print(f"Error: Could not load idle image {args.idle_image}")
            sys.exit(1)

        self.original_talking = QPixmap(args.talking_image)
        if self.original_talking.isNull():
            print(f"Error: Could not load talking image {args.talking_image}")
            sys.exit(1)

        self.current_scale = args.scale
        self.current_y = float(args.bounce)
        self.vol_ratio = 0.0
        self.volume_level = 0.0
        
        self.is_dragging = False
        self.last_mouse_y = 0
        self.is_talking_state = False

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.X11BypassWindowManagerHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        self.apply_scale()

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_animation)
        self.timer.start(16)

        self.start_audio()

    def apply_scale(self):
        self.current_scale = max(0.1, self.current_scale)

        self.width = int(self.original_idle.width() * self.current_scale)
        self.height = int(self.original_idle.height() * self.current_scale)

        self.idle_pixmap = self.original_idle.scaled(
            self.width,
            self.height,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        
        self.talking_pixmap = self.original_talking.scaled(
            self.width,
            self.height,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        self.window_height = self.height + self.args.bounce
        
        self.resize(self.width, self.window_height)
        self.move_to_position()

    def move_to_position(self):
        screen = QApplication.primaryScreen().geometry()

        if self.args.position == "bottom-right":
            x = screen.width() - self.width
            y = screen.height() - self.window_height + self.args.sink
        elif self.args.position == "bottom-left":
            x = 0
            y = screen.height() - self.window_height + self.args.sink
        elif self.args.position == "top-right":
            x = screen.width() - self.width
            y = 0
        elif self.args.position == "top-left":
            x = 0
            y = 0
        else:
            x = (screen.width() - self.width) // 2
            y = (screen.height() - self.window_height) // 2

        self.move(x, y)

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        self.current_scale *= (1.0 + delta * 0.0005)
        self.apply_scale()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_dragging = True
            self.last_mouse_y = event.globalPosition().y()

    def mouseMoveEvent(self, event):
        if self.is_dragging:
            current_y = event.globalPosition().y()
            dy = self.last_mouse_y - current_y
            self.last_mouse_y = current_y
            
            self.current_scale += dy * 0.005
            self.apply_scale()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_dragging = False

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Plus or event.key() == Qt.Key.Key_Equal:
            self.current_scale *= 1.1
            self.apply_scale()
        elif event.key() == Qt.Key.Key_Minus:
            self.current_scale *= 0.9
            self.apply_scale()

    def audio_callback(self, indata, frames, time_info, status):
        data = indata.flatten()
        data = data - np.mean(data)
        
        rms = np.sqrt(np.mean(data**2))
        
        gate_open = self.args.noise_gate
        gate_close = self.args.noise_gate * 0.6
        
        if self.is_talking_state:
            if rms < gate_close:
                self.is_talking_state = False
        else:
            if rms > gate_open:
                self.is_talking_state = True
        
        target_vol = rms if self.is_talking_state else 0.0
        
        if target_vol > self.volume_level:
            self.volume_level = self.volume_level * 0.3 + target_vol * 0.7
        else:
            self.volume_level = self.volume_level * 0.9 + target_vol * 0.1

    def start_audio(self):
        def _stream():
            try:
                with sd.InputStream(
                    callback=self.audio_callback,
                    channels=1,
                    samplerate=44100,
                    blocksize=1024,
                ):
                    while True:
                        time.sleep(0.1)
            except Exception as e:
                print(f"Audio error: {e}")

        threading.Thread(target=_stream, daemon=True).start()

    def update_animation(self):
        self.vol_ratio = min(self.volume_level / self.args.threshold, 1.0)
        target_y = self.args.bounce * (1.0 - self.vol_ratio)
        self.current_y += (target_y - self.current_y) * 0.15
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        brightness = int((0.5 + 0.5 * self.vol_ratio) * 255)
        draw_y = int(self.current_y)

        is_talking = self.volume_level > self.args.noise_gate
        current_pixmap = self.talking_pixmap if is_talking else self.idle_pixmap

        painter.setOpacity(1.0)
        painter.drawPixmap(0, draw_y, current_pixmap)

        if brightness < 255:
            painter.setCompositionMode(
                QPainter.CompositionMode.CompositionMode_SourceAtop
            )
            overlay_color = QColor(0, 0, 0, 255 - brightness)
            painter.fillRect(0, draw_y, self.width, self.height, overlay_color)


def main():
    parser = argparse.ArgumentParser(description="VTuber Overlay CLI")
    parser.add_argument(
        "--idle-image", type=str, default="avatar_idle.png", help="Path to idle PNG image"
    )
    parser.add_argument(
        "--talking-image", type=str, default="avatar_talking.png", help="Path to talking PNG image"
    )
    parser.add_argument(
        "--scale", type=float, default=0.6, help="Scale factor for the image"
    )
    parser.add_argument(
        "--position",
        type=str,
        default="bottom-right",
        choices=["bottom-right", "bottom-left", "top-right", "top-left", "center"],
        help="Window position",
    )
    parser.add_argument(
        "--noise-gate", type=float, default=0.005, help="Noise gate threshold"
    )
    parser.add_argument(
        "--threshold", type=float, default=0.02, help="Volume threshold for max bounce"
    )
    parser.add_argument(
        "--bounce", type=int, default=20, help="Maximum bounce height in pixels"
    )
    parser.add_argument(
        "--sink", type=int, default=30, help="Pixels to sink below screen edge"
    )

    args = parser.parse_args()

    app = QApplication(sys.argv)
    overlay = VTuberOverlay(args)
    overlay.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
