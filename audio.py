import numpy as np
import sounddevice as sd
import threading
import time


class AudioMonitor:
    def __init__(self, noise_gate):
        self.noise_gate = noise_gate
        self.volume_level = 0.0
        self.is_talking = False
        self.running = False
        self._thread = None

    def start(self):
        self.running = True
        self._thread = threading.Thread(target=self._stream, daemon=True)
        self._thread.start()

    def stop(self):
        self.running = False
        if self._thread:
            self._thread.join(timeout=1.0)

    def _stream(self):
        try:
            with sd.InputStream(
                callback=self._audio_callback,
                channels=1,
                samplerate=44100,
                blocksize=1024,
            ):
                while self.running:
                    time.sleep(0.1)
        except Exception as e:
            print(f"Audio error: {e}")

    def _audio_callback(self, indata, frames, time_info, status):
        data = indata.flatten()
        data = data - np.mean(data)

        rms = np.sqrt(np.mean(data**2))

        gate_open = self.noise_gate
        gate_close = self.noise_gate * 0.6

        if self.is_talking:
            if rms < gate_close:
                self.is_talking = False
        else:
            if rms > gate_open:
                self.is_talking = True

        target_vol = rms if self.is_talking else 0.0

        if target_vol > self.volume_level:
            self.volume_level = self.volume_level * 0.3 + target_vol * 0.7
        else:
            self.volume_level = self.volume_level * 0.9 + target_vol * 0.1
