import argparse
import asyncio
import errno
import json
import logging
import os
import threading
import uuid
import time

import av.logging

# monkey patch av.logging.restore_default_callback
restore_default_callback = lambda *args: args
av.logging.restore_default_callback = restore_default_callback
av.logging.set_level(av.logging.ERROR)

import av
import av.error
from av import VideoFrame
from aiohttp import web
from aiortc import (
    RTCPeerConnection,
    RTCSessionDescription,
    VideoStreamTrack,
)
from aiortc.rtcrtpsender import RTCRtpSender
from aiortc.contrib.media import MediaRelay

from PIL import Image
import pyav_capture

ROOT = os.path.dirname(__file__)

logging.basicConfig(level=logging.INFO)
logging.getLogger("aiortc").level = logging.INFO
logging.getLogger("aioice").level = logging.INFO
logger = logging.getLogger("pc")


class WebcamTrack(VideoStreamTrack):
    def __init__(self, get_frame):
        super().__init__()
        self._get_frame = get_frame
        self._img = Image.new("RGB", (1280, 720))

    async def recv(self):
        try:
            await asyncio.sleep(1 / 10)
            pts, time_base = await self.next_timestamp()

            # imgdata = frame.to_ndarray(format="bgr24")
            # new_frame = VideoFrame.from_ndarray(imgdata, format="bgr24").reformat(format="rgb24")

            # frame0, frame1 = self._get_frame()

            # self._img.paste(frame0.to_image())
            # self._img.paste(frame1.to_image(), (1280 // 2, 0))
            # new_frame = VideoFrame.from_image(self._img)

            new_frame = self._get_frame().reformat(width=640, height=360)

            new_frame.pts = pts
            new_frame.time_base = time_base

        except Exception as exc:
            print(exc)

        return new_frame


webcam1 = pyav_capture.open_camera("/dev/video2")
webcam1_capture = pyav_capture.WebcamCaptureThread(container=webcam1)
webcam1_capture.start()

webcam0 = pyav_capture.open_camera("/dev/video0")
webcam0_capture = pyav_capture.WebcamCaptureThread(container=webcam0)
webcam0_capture.start()

settings = dict(current_webcam=0)


def get_frame():
    if settings["current_webcam"] == 0:
        webcam0_capture.resume()
        webcam1_capture.pause()
        frame0 = webcam0_capture.frame
        return frame0
    else:
        webcam0_capture.pause()
        webcam1_capture.resume()
        frame1 = webcam1_capture.frame
        return frame1


webcam_track = WebcamTrack(get_frame)

pcs = set()
relay = MediaRelay()


async def offer(request):
    params = await request.json()
    offer = RTCSessionDescription(sdp=params["sdp"], type=params["type"])

    pc = RTCPeerConnection()
    pc_id = "PeerConnection(%s)" % uuid.uuid4()
    pcs.add(pc)

    print("Created for", request.remote)

    @pc.on("connectionstatechange")
    async def on_connectionstatechange():
        print("Connection state is", pc.connectionState)
        if pc.connectionState == "failed":
            await pc.close()
            pcs.discard(pc)

    @pc.on("datachannel")
    def on_datachannel(channel):
        @channel.on("message")
        def on_message(message):
            if isinstance(message, str) and message.startswith("switch"):
                print(f"> Got switch stream message: {message}")
                channel.send("ok " + message[4:])
                settings["current_webcam"] = 0 if settings["current_webcam"] == 1 else 1

                print("Active threads:")
                for thread in threading.enumerate():
                    print(thread.name)

    video_track = relay.subscribe(webcam_track, buffered=False)
    video_sender = pc.addTrack(video_track)

    # Limit codec
    codecs = RTCRtpSender.getCapabilities("video").codecs
    video_transceiver = next(
        t for t in pc.getTransceivers() if t.sender == video_sender
    )
    video_transceiver.setCodecPreferences(
        [codec for codec in codecs if codec.name == "H264"]
    )

    # handle offer
    await pc.setRemoteDescription(offer)

    # send answer
    answer = await pc.createAnswer()
    await pc.setLocalDescription(answer)

    return web.Response(
        content_type="application/json",
        text=json.dumps(
            {"sdp": pc.localDescription.sdp, "type": pc.localDescription.type}
        ),
    )


async def on_shutdown(app):
    # close peer connections
    coros = [pc.close() for pc in pcs]
    await asyncio.gather(*coros)
    pcs.clear()


async def index(request):
    content = open(os.path.join(ROOT, "index.html"), "r").read()
    return web.Response(content_type="text/html", text=content)


async def javascript(request):
    content = open(os.path.join(ROOT, "client.js"), "r").read()
    return web.Response(content_type="application/javascript", text=content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="WebRTC audio / video / data-channels demo"
    )
    parser.add_argument(
        "--host", default="0.0.0.0", help="Host for HTTP server (default: 0.0.0.0)"
    )
    parser.add_argument(
        "--port", type=int, default=8080, help="Port for HTTP server (default: 8080)"
    )
    args = parser.parse_args()

    app = web.Application()
    app.on_shutdown.append(on_shutdown)
    app.router.add_get("/", index)
    app.router.add_get("/client.js", javascript)
    app.router.add_post("/offer", offer)
    web.run_app(app, access_log=None, host=args.host, port=args.port, ssl_context=None)
