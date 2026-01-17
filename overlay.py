import sys
from PyQt6.QtWidgets import QWidget, QApplication
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPixmap, QPainter, QColor


class VTuberOverlay(QWidget):
    def __init__(self, args, audio_monitor):
        super().__init__()
        self.args = args
        self.audio = audio_monitor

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

        self.is_dragging = False
        self.last_mouse_y = 0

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
        self.current_scale *= 1.0 + delta * 0.0005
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

    def update_animation(self):
        vol_level = self.audio.volume_level
        self.vol_ratio = min(vol_level / self.args.threshold, 1.0)
        target_y = self.args.bounce * (1.0 - self.vol_ratio)
        self.current_y += (target_y - self.current_y) * 0.15
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        brightness = int((0.5 + 0.5 * self.vol_ratio) * 255)
        draw_y = int(self.current_y)

        is_talking = self.audio.volume_level > self.args.noise_gate
        current_pixmap = self.talking_pixmap if is_talking else self.idle_pixmap

        painter.setOpacity(1.0)
        painter.drawPixmap(0, draw_y, current_pixmap)

        if brightness < 255:
            painter.setCompositionMode(
                QPainter.CompositionMode.CompositionMode_SourceAtop
            )
            overlay_color = QColor(0, 0, 0, 255 - brightness)
            painter.fillRect(0, draw_y, self.width, self.height, overlay_color)
