import sys
import signal
import argparse
from PyQt6.QtWidgets import QApplication
from audio import AudioMonitor
from overlay import VTuberOverlay


def main():
    parser = argparse.ArgumentParser(description="VTuber Overlay CLI")
    parser.add_argument(
        "--idle-image",
        type=str,
        default="avatar_idle.png",
        help="Path to idle PNG image",
    )
    parser.add_argument(
        "--talking-image",
        type=str,
        default="avatar_talking.png",
        help="Path to talking PNG image",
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

    audio_monitor = AudioMonitor(args.noise_gate)
    audio_monitor.start()

    app = QApplication(sys.argv)

    def signal_handler(sig, frame):
        audio_monitor.stop()
        app.quit()

    signal.signal(signal.SIGINT, signal_handler)

    overlay = VTuberOverlay(args, audio_monitor)
    overlay.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
