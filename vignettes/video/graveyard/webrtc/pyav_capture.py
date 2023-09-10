import errno
import threading

import av
import av.error


class WebcamCaptureThread:
    max_capture_rate = 1 / 60

    def __init__(self, container):
        self.container = container
        self._paused = False
        self._thread = None
        self._quit = threading.Event()
        self._lock = threading.Lock()
        self._frame = None

    @property
    def frame(self) -> av.VideoFrame:
        with self._lock:
            return self._frame

    def start(self):
        if self._thread is not None:
            raise RuntimeError("Webcam thread already started")

        self._thread = threading.Thread(
            name=f"webcam-capture-{self.container}",
            target=self.main,
        )
        self._thread.daemon = True
        self._thread.start()

    def stop(self):
        self._quit.set()
        self._thread.join()

    def pause(self):
        self._paused = True

    def resume(self):
        self._paused = False

    def main(self):
        # self.container.streams.video[0].thread_type = "AUTO"
        packet_iter = self.container.demux(video=0)

        print("Camera capture thread started")

        while True:
            if self._quit.wait(timeout=self.max_capture_rate):
                return

            try:
                packet = next(packet_iter)

                if self._paused:
                    continue

                for frame in packet.decode():
                    with self._lock:
                        self._frame = frame

            except av.error.BlockingIOError as exc:
                if exc.errno == errno.EAGAIN:
                    continue
                else:
                    raise exc


def open_camera(video_device, framerate=30, video_size="1280x720"):
    options = {
        "framerate": f"{framerate}",
        "video_size": video_size,
        "fflags": "nobuffer",
        "flags": "low_delay",
        "avioflags": "direct",
        "input_format": "mjpeg",
    }
    device = av.open(
        file=video_device, format="video4linux2", mode="r", options=options
    )
    print("Camera device opened")
    return device
