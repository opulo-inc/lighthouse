# Camera capture technical report

> @theacodes, Aug 20th, 2023

This technical report covers activities related to the *camera capture* vignette. It covers experiments and findings related to capturing and streaming video from webcams.

[TOC]

## Report summary

I have a solution for capturing and streaming 720p video from two USB cameras simultaneously on the Raspberry Pi 4 with low latency and minimal CPU usage. It also allows the application to fetch snapshots for machine vision with minimal latency, no memory overhead, and very little code.

However, the Lumen's USB cameras send a large amount of corrupted frames during capture (88% of all frames). This causes several issues and we'll either need to work around them in software or consider replacing the cameras.

## Requirements summary

To summarize the requirements of Glimmer's video subsystem:

* Must capture a 1280x720 stream from both of the Lumen's cameras.
* Must stream the video feed over HTTP with less than 1s of latency.
* Must support extracting a single frame from the stream for machine vision processing.
* Must run continuously on a Raspberry Pi 4B w/ 4GB of RAM without saturating system resources.

## Web cameras

* Most USB web cameras implement the generic [USB Video Device Class (UVC)][uvc] specification.
* UVC cameras can send their video stream to the host in various *formats*, such as `1280x720/YUYV/10`. This indicates the resolution (`1280x720`), the pixel format (`YUYV`), and framerate in frames per second (`10`).
* Almost all UVC cameras provide uncompressed streams using the [YUYV] pixel format. Encoding the image sensor's data into YUYV requires very little work from the camera's MCU and firmware. However, these uncompressed streams require a lot of bandwidth and can easily saturate a USB bus.
* Many cameras, even inexpensive ones, provide compressed [MJPEG] streams[^advanced-encoding]. The camera has to use a far more capable microcontroller and more advanced firmware to handle encoding the image data. The benefit, however, is that the bandwidth required is dramatically reduced. This allows for higher resolutions and framerates as well as happier coexistence with other USB devices.
* In order to capture both Lumen cameras simultaneously, we must capture the compressed MJPEG stream. Testing confirms that the uncompressed YUYV will completely saturate a USB 1.1 bus.
* Very few cameras provide any control over the MJPEG encoder and its parameters. In many cases this is insignificant, however, in some cases the quality of the MJPEG stream is significantly worse than the uncompressed stream.
* MJPEG is an extremely simple stream format, essentially consisting of just a series of JPEG images. In theory, this should make working with the captured stream relatively straightforward.

[uvc]: https://en.wikipedia.org/wiki/USB_video_device_class
[YUYV]: https://docs.kernel.org/userspace-api/media/v4l/yuv-formats.html
[MJPEG]: https://en.wikipedia.org/wiki/Motion_JPEG

[^advanced-encoding]: More expensive cameras, such as USB 3 4K cameras, support more advanced, modern compressed streams such as [H264](https://en.wikipedia.org/wiki/Advanced_Video_Coding) and [VP9](https://en.wikipedia.org/wiki/VP9).


## Linux & web cameras

* Linux uses the [uvcvideo] driver for communicating with UVC webcams.
* Userspace code talks to `uvcvideo` through the [v4l2] API.
* Regardless of which library or program is used, it ultimately has to go through the `v4l2` API to fetch frames from the camera.
* Common `v4l2` code examples largely focus on capturing video without losing frames as opposed to capturing video with the lowest latency possible. As such, many libraries and applications inherit the tradeoff and experience latency with no way to tune this behavior.
* The `v4l2` API for video capture is just for grabbing frames as-is from the camera's stream into RAM. By itself, it does not do any processing, decoding, or transcoding of the video stream.
* Once enumerated, `v4l2` creates a `/dev/videoN` devices for the camera. Typically one for the actual video stream (e.g. `/dev/video0`) and a second one for [stream metadata] (e.g. `/dev/video1`). It also creates aliases in `/dev/v4l/by-id` (named by USB device identifiers) and `/dev/v4l/by-path` (named by the physical bus location).
* [v4l2-ctl] can be used to talk to v4l2 devices, including querying their available stream formats, device controls, and performing capture and stream operations. See [v4l2-ctl snippets](#command-line-snippets) below.
* [qv4l2] can be used to test a device with all of the v4l2 options available.

[uvcvideo]: https://www.linuxtv.org/wiki/index.php/Uvcvideo
[v4l2]: https://docs.kernel.org/userspace-api/media/v4l/v4l2.html
[v4l2-ctl]: https://manpages.ubuntu.com/manpages/lunar/en/man1/v4l2-ctl.1.html
[qv4l2]: https://manpages.ubuntu.com/manpages/lunar/en/man1/qv4l2.1.html
[stream metadata]: https://docs.kernel.org/userspace-api/media/v4l/dev-meta.html

## Streaming video over HTTP

Networked video streaming is a complex topic with a variety of approaches, however, since the video stream needs to work from within a browser that basically leaves two options:

- [MJPEG over HTTP](https://en.wikipedia.org/wiki/Motion_JPEG#Video_streaming) which is simple, extremely low-latency, lightweight on CPU resources, but requires more network bandwidth.
- [h264 over WebRTC](https://en.wikipedia.org/wiki/WebRTC) which is very modern but demands sophisticated encoding, signaling, and serving.

Based on experiments, MJPEG seems to be the best option for our case. While [hardware accelerated h624 encoding](https://www.willusher.io/general/2020/11/15/hw-accel-encoding-rpi4) a 720p 30fps stream is possible via `h264_v4l2m2m`, we have to decode the camera's MJPEG stream first and this ends up fully consuming one of the Raspberry Pi's four cores.

On the other hand, streaming MJPEG over HTTP doesn't require us to transcode the frames at all, as they can be passed through straight to the HTTP server and onto the client. Given the low complexity of serving MJPEG and the very low latency, this appears to be our best option.

## Software landscape

At this point we've established the start and end of our pipeline: we must capture an MJPEG stream from the webcam and then serve those frames to clients using MJPEG over HTTP. The trick is to fill in the areas in between.

There's a *lot* of software related to this use case floating around out there which gives us a lot of possible options for building this pipeline.

The big, high-level multimedia tools are:

* [FFmpeg] is a swiss army knife with absurdly broad capabilities. It can handle capture, decoding, encoding, transcoding, and general conversions from a vast array of containers and formats. Webcam capture is done with the [v4l2 input device](https://ffmpeg.org/ffmpeg-all.html#video4linux2_002c-v4l2). While FFmpeg can handle streaming video to some extent, it does not have the ability to serve MJPEG or WebRTC alone.
* [GStreamer] is a project similar to ffmpeg with expansive capabilities. It's designed specifically for building media pipelines from a variety of plugins. It has similar capabilities to FFmpeg but it's designed to be [easily integrated into applications](https://gstreamer.freedesktop.org/documentation/tutorials/basic/short-cutting-the-pipeline.html?gi-language=c). Webcam capture is provided by the [v4l2src](https://gstreamer.freedesktop.org/documentation/video4linux2/v4l2src.html?gi-language=c) plugin. Like FFmpeg, it can handle some video streaming use cases and can even handle WebRTC largely by itself, but it can't serve MJPEG alone.

Smaller, special-purpose tools include:

* [ustreamer] is a lightweight, purpose-built server for capturing webcam streams directly through the v4l2 API and serving them as MJPEG over HTTP. Critically, ustreamer can handle MJPEG passthrough. It also has the capability to share frames with another application via the [shared memory API](https://man7.org/linux/man-pages/man7/shm_overview.7.html).
* [camera-streamer] is a similar purpose-built server, though with more focus on performance on single board computers, especially the Raspberry Pi. This project is experiemental.

Additionally, I took a look at [aiortc](https://github.com/aiortc/aiortc) which is a Python library for WebRTC that leverages [PyAV](https://github.com/PyAV-Org/PyAV). While this worked, a single stream consumed almost all of the Raspberry Pi's available CPU.

[ffmpeg]: https://www.ffmpeg.org/
[GStreamer]: https://en.wikipedia.org/wiki/GStreamer
[ustreamer]: https://github.com/pikvm/ustreamer
[camera-streamer]: https://github.com/ayufan/camera-streamer

## Working solution

My testing and experimentation points to `ustreamer` as an ideal solution- it's purpose built to handle webcam capture and streaming with MJPEG. It has extremely low CPU usage (<15% of a single core) and memory overhead. Additionally, the shared memory API allows us to easily capture a snapshot from Python with very little latency and overhead.

Glimmer's video subsystem would start and manage two `ustreamer` processes - one for each camera. It would provide the main application a simple `snapshot()` method to snag the latest frame from each camera. I made a proof of concept `UStreamerWorker` that does all of this.

The client's side of streaming is simple: all that would be needed to display the streams is a simple `<img>` element.

Alternatively, `gstreamer` is promising, though further exploration would needed to determine the best way to connect it to an MJPEG stream.

## Issues with the Lumen's ELP cameras

While initial experiments using off-the-shelf USB webcams with `ustreamer` were extremely successful, tests with the cameras included with the LumenPnP have revealed some major issues.

The Lumen includes two [ELP-USB100W03M] 720p USB 2.0 cameras. `v4l2-ctl` reports the following:

```
$ v4l2-ctl --info --list-formats-ext --device /dev/video2

Driver Info:
	Driver name      : uvcvideo
	Card type        : PnP Bottom Camera: PnP Bottom C
	Bus info         : usb-0000:01:00.0-1.4
	Driver version   : 6.1.21
	Capabilities     : 0x84a00001
		Video Capture
		Metadata Capture
		Streaming
		Extended Pix Format
		Device Capabilities
	Device Caps      : 0x04200001
		Video Capture
		Streaming
		Extended Pix Format
Media Driver Info:
	Driver name      : uvcvideo
	Model            : PnP Bottom Camera: PnP Bottom C
	Serial           : 2020062301
	Bus info         : usb-0000:01:00.0-1.4
	Media version    : 6.1.21
	Hardware revision: 0x00000000 (0)
	Driver version   : 6.1.21
Interface Info:
	ID               : 0x03000002
	Type             : V4L Video
Entity Info:
	ID               : 0x00000001 (1)
	Name             : PnP Bottom Camera: PnP Bottom C
	Function         : V4L2 I/O
	Flags         : default
	Pad 0x01000007   : 0: Sink
	  Link 0x02000010: from remote pad 0x100000a of entity 'Extension 4': Data, Enabled, Immutable
ioctl: VIDIOC_ENUM_FMT
	Type: Video Capture

	[0]: 'MJPG' (Motion-JPEG, compressed)
		Size: Discrete 1280x720
			Interval: Discrete 0.033s (30.000 fps)
		Size: Discrete 640x480
			Interval: Discrete 0.033s (30.000 fps)
		Size: Discrete 352x288
			Interval: Discrete 0.033s (30.000 fps)
		Size: Discrete 320x240
			Interval: Discrete 0.033s (30.000 fps)
		Size: Discrete 176x144
			Interval: Discrete 0.033s (30.000 fps)
		Size: Discrete 160x120
			Interval: Discrete 0.033s (30.000 fps)
		Size: Discrete 800x600
			Interval: Discrete 0.033s (30.000 fps)
		Size: Discrete 960x720
			Interval: Discrete 0.033s (30.000 fps)
	[1]: 'YUYV' (YUYV 4:2:2)
		Size: Discrete 1280x720
			Interval: Discrete 0.100s (10.000 fps)
		Size: Discrete 640x480
			Interval: Discrete 0.033s (30.000 fps)
		Size: Discrete 352x288
			Interval: Discrete 0.033s (30.000 fps)
		Size: Discrete 320x240
			Interval: Discrete 0.033s (30.000 fps)
		Size: Discrete 176x144
			Interval: Discrete 0.033s (30.000 fps)
		Size: Discrete 160x120
			Interval: Discrete 0.033s (30.000 fps)
		Size: Discrete 800x600
			Interval: Discrete 0.050s (20.000 fps)
		Size: Discrete 960x720
			Interval: Discrete 0.067s (15.000 fps)
```

As seen in the list of formats above, these cameras ostensibly support 1280x720 @ 30 FPS using MJPEG and 1280x720 @ 10 FPS using uncompressed YUYV. However, testing has shown that the MJPEG formats are broken. Streaming MJPEG in *any* resolution results in *many* frames (88%) containing incomplete, seemingly truncated, JPEGs. Even capturing frames one at a time using `v4l2-ctl` will demonstrate this behavior:

```
$ v4l2-ctl \
    --device /dev/video2 \
    --set-fmt-video=width=1280,height=720,pixelformat=MJPG --stream-mmap \
    --stream-to=frame.jpg \
    --stream-count=1 \
    && jpeginfo --verbose --info --check frame.jpg

frame.jpg 1280 x 720  24bit n/a   Normal Huffman   51048  Premature end of JPEG file  [WARNING]
```

Capturing the stream using FFmpeg will work but present a constant stream of warning and errors:

```
$ ffmpeg \
    -f v4l2 \
    -input_format mjpeg \
    -i /dev/video2 \
    -pix_fmt yuv420p \
    -vcodec h264_v4l2m2m \
    out.mp4

ffmpeg version 4.3.6-0+deb11u1+rpt3
...
[mjpeg @ 0x55a3556df0] mjpeg: unsupported coding type (c6)
[mjpeg @ 0x55a3556df0] EOI missing, emulating
    Last message repeated 5 times
[mjpeg @ 0x55a3556df0] bits 79 is invalid
Error while decoding stream #0:0: Invalid data found when processing input
...
```

Likewise capturing with GStreamer works but will result in a significant amount of warnings about invalid frames:

```
$ GST_DEBUG=2 gst-launch-1.0 -v 'v4l2src' 'device=/dev/video2' ! jpegdec discard-corrupted-frames=true max-errors=1 ! autovideosink 2>| grep jpegdec
WARN   videodecoder gstvideodecoder.c:4795:_gst_video_decoder_error:<jpegdec0> error: Failed to decode JPEG image
WARN   videodecoder gstvideodecoder.c:4797:_gst_video_decoder_error:<jpegdec0> error: Decode error #20: Improper call to JPEG library in state 210
WARN   videodecoder gstvideodecoder.c:4795:_gst_video_decoder_error:<jpegdec0> error: Failed to decode JPEG image
WARN   videodecoder gstvideodecoder.c:4797:_gst_video_decoder_error:<jpegdec0> error: Decode error #68: Unsupported marker type 0x31
WARN   videodecoder gstvideodecoder.c:4795:_gst_video_decoder_error:<jpegdec0> error: Failed to decode JPEG image
WARN   videodecoder gstvideodecoder.c:4797:_gst_video_decoder_error:<jpegdec0> error: Decode error #68: Unsupported marker type 0x18
WARN   videodecoder gstvideodecoder.c:4795:_gst_video_decoder_error:<jpegdec0> error: Failed to decode JPEG image
WARN   videodecoder gstvideodecoder.c:4797:_gst_video_decoder_error:<jpegdec0> error: Decode error #68: Unsupported marker type 0x98
WARN   videodecoder gstvideodecoder.c:4795:_gst_video_decoder_error:<jpegdec0> error: Failed to decode JPEG image
WARN   videodecoder gstvideodecoder.c:4797:_gst_video_decoder_error:<jpegdec0> error: Decode error #60: Unsupported JPEG process: SOF type 0xc8
WARN   videodecoder gstvideodecoder.c:4795:_gst_video_decoder_error:<jpegdec0> error: Failed to decode JPEG image
...
```

Like any application, FFMpeg and GStreamer use `v4l2` to get frames from the device. However, they both do additional work to validate the frames before passing them along their pipelines. This allows them to drop the broken frames and display a "working" stream. Libraries and applications that don't do this aren't as well behaved- `qv4l2` will display glitched video before exploding with a `SEGFAULT`.

Unfortunately, `ustreamer` is likewise impacted. It does not attempt to validate the MJPEG frames coming from the device and simply passes them through. This causes Chrome to display a flickering feed as it blanks the video whenever it encounters a bad frame, whereas Firefox will display the a flickering white bar at the bottom of the video since it just fills the missing pieces of the JPEG with white pixels. Python code using `ustreamer`'s shared memory API will also receive bad JPEG frames. Beyond just bad frames, the cameras seem to give `ustreamer` quite a lot of trouble- they tend to take a long time to connect and will timeout regularly.

This behavior was observed with four different ELP-USB100W03M cameras (three OEM customized cameras from Opulo and one directly from ELP) on a Raspberry Pi 4 B:

```
pi@rpi4-one
-----------
OS: Debian GNU/Linux 11 (bullseye) aarch64
Manufacturer: Raspberry Pi
Machine: Raspberry Pi 4 Model B Rev 1.4
Kernel: Linux 6.1.21-v8+
CPU: ARM Cortex-A72 BCM2835 @ 1.800GHz (4)
Memory: 7.58GiB
Memory split: arm=896M gpu=128M
Bootloader: version c2f8c388c4ee37ad709ace403467d163e8dd91ce
VideoCore firmware: Mar 17 2023 10:50:39 version 82f3750a65fadae9a38077e3c2e217ad158c8d54
VideoCore throttled: no (0x0)
USB controller: VIA Technologies, Inc. VL805 USB 3.0 Host Controller (rev 01) (XHCI) (xhci_hcd)
    /:  Bus 02.Port 1: Dev 1, Class=root_hub, Driver=xhci_hcd/4p, 5000M
    /:  Bus 01.Port 1: Dev 1, Class=root_hub, Driver=xhci_hcd/1p, 480M
```

And an x86_64 machine:

```
stargirl@tikal
--------------
OS: Debian GNU/Linux 12 (bookworm) x86_64
Manufacturer: CHUWI Innovation And Technology(ShenZhen)c0.,Ltd
Machine: GemiBook Pro JS131_V0.15.8
Kernel: Linux 6.1.0-11-amd64
CPU: Intel Celeron N5100 (4) @ 2.8GHz
GPU: Intel JasperLake [UHD Graphics]
Memory: 7.53GiB LPDDR4 2933 MT/s
USB controller: Intel Corporation Device 4ded (rev 01) (XHCI) (xhci_hcd, xhci_pci)
    /:  Bus 02.Port 1: Dev 1, Class=root_hub, Driver=xhci_hcd/6p, 10000M
    /:  Bus 01.Port 1: Dev 1, Class=root_hub, Driver=xhci_hcd/8p, 480M
```

Additionally, I tested the camera out on my macOS machine which has a completely different kernel, USB controller, and UVC driver. macOS's [AVFoundation](https://developer.apple.com/av-foundation/) handles frame decoding automatically, makes it difficult to choose which pixel format is used, and doesn't provide a lot of information about the internals, but I observed repeated `UVCFrameProcessorMJPEGDecode [0x13d305390] decode callback with error ffffcd9a` errors while using the camera.

```
stargirl@starlet
OS: macOS 13.4.1 22F82 arm64
Machine: MacBookPro18,4
Kernel: 22.5.0
CPU/GPU: Apple M1 Max (10) @
Memory: 32GiB LPDDR5
USB Controller: AppleT6000USBXHCI
```

Notably, this behavior was **not** observed with [*any* other webcams](#camera-test-results) I have. However, I only have one other camera with the OV9712/NT99141 sensor used by the ELP-USB100W03M and it doesn't demonstrate the same issues. Turns out that they're hard to find!

[ELP-USB100W03M]: http://www.webcamerausb.com/elp-10mp-free-driver-usb20-ov9712-cmos-sensor-hd-mjpeg-web-camera-board-720p-36mm-lens-p-116.html

## Camera test results

I tested things out with a bunch of camera modules:

camera                   | Sensor             | USB ID    | USB Manufacturer           | USB Product       | YUYV              | MJPEG              | Latency        | Invalid frames | Notes
-------------------------|--------------------|-----------|----------------------------|-------------------|-------------------|--------------------|----------------| ---------------|-------------------------------------------------
[ELP-USB100W03M]         | [OV9712]/[NT99141] | 32e4:9310 | PnP Bottom Camera          | PnP Bottom Camera | 1280x720 @ 10 fps | 1280x720 @ 30 fps  | 300ms to 2s    | 88%            | This is the Lumen camera; latency is highly variable
[HBVCAM-W20217 V22]      | [OV9732]           | 1e45:8022 | Generic                    | USB HD Camera     | 1280x720 @ 10 fps | 1280x720 @ 30 fps  | ~200ms         | None           |
[HBVCAM-W202012HD V33]   | [OV9726]           | 1e45:8022 | Suyin                      | HD Camera         | 1280x720 @ 10 fps | 1280x720 @ 30 fps  | ~200ms         | None           |
[HBVCAM-3W2111 V22]      | [OV3660]           | 0c45:6366 | Sonix Technology Co., Ltd. | Webcam            | 2048x1536 @ 5 fps | 2048x1536 @ 30 fps | ~500ms         | None           | Frame data can contain null padding bytes
[HBVCAM-1M1922-720P V22] | [OV9712]           | 058f:3822 | (empty)                    | HBVCAM CAMERA     | 1280x800 @ 10 fps | 1280x800 @ 30 fps  | ~200ms         | None           | Frame data can contain null padding bytes
[DCX-IMX179-V1]          | [IMX179]           | 0bda:5875 | Generic                    | USB Camera        | 3264x2448 @ 2 fps | 3264x2448 @ 15 fps | ~200ms         | None           | Uses a [Realtek RTS5822] camera controller IC
[1/2.7" OV2710 1080P]    | [OV2710]           | 0c45:6369 | Sonix Technology Co., Ltd. | USB 2.0 Camera    | 1920x1080 @ 5 fps | 1920x1080 @ 30 fps | ~300ms         | None           | Arducam
[SUSB1080P01]            | [IMX291]           | 32e4:3291 | 3.0 USB Camera             | 3.0 USB Camera    | 1920x1080 @ 5 fps | 1920x1080 @ 60 fps | ~1s            | None           | ELP USB 3 camera
[Orange Pi USB webcam]   | Unknown            | 1bcf:2281 | Q8 HD Webcam               | Q8 HD Webcam      | 1920x1080 @ 5 fps | 1920x1080 @ 30 fps | ~300ms         | None           | Uses a [Sunplus SPCA2281B3] camera controller IC


I also tested these cameras and none demonstrated issues, but didn't have a chance to capture all of their details before they got repurposed for other projects:

* [Waveshare OV5640 5MP USB camera](https://www.waveshare.com/ov5640-5mp-usb-camera-b.htm)
* [Coolshark 1080p USB camera](https://www.amazon.com/gp/product/B0BMKQ7KMG/ref=ppx_yo_dt_b_search_asin_title?ie=UTF8&th=1)

[Realtek RTS5822]: https://www.realtek.com/en/products/computer-peripheral-ics/item/rts5822
[1/2.7" OV2710 1080P]: https://www.arducam.com/product/arducam-2mp-wide-angle-usb2-0-camera-board-with-m12-lens-1-2-7-cmos-ov2710-uvc-usb-webcam-without-microphone-for-computer-laptop-android-device-and-raspberry-pi/
[DCX-IMX179-V1]: https://www.aliexpress.us/item/3256805557517652.html
[HBVCAM-W202012HD V33]: https://www.aliexpress.us/item/3256803429224113.html
[HBVCAM-W20217 V22]: https://www.aliexpress.us/item/3256803816369017.html
[HBVCAM-1M1922-720P V22]: https://www.aliexpress.us/item/3256803449910509.html
[HBVCAM-3W2111 V22]: https://www.aliexpress.us/item/3256803750830178.html
[SUSB1080P01]: http://www.webcamerausb.com/elp-high-speed-usb30-usb-camera-2mp-usb-camera-module-with-imx291-image-sensor-1920-108050fps-webcam-with-100-degree-no-distortion-lens-for-android-windows-linuxplugplay-webcam-p-249.html
[Sunplus SPCA2281B3]: https://www.sunplusit.com/EN/Product/PcCamera/SPCA2281B3
[Orange Pi USB webcam]: http://www.orangepi.org/orangepiwiki/index.php/USB_camera_test
[OV9712]: https://www.ovt.com/products/ov09712-v28a-1d/
[NT99141]: https://www.arducam.com/product/1-4-hd-nt99141-cmos-sensor-standalone-camera-uc99141-a/
[OV9732]: https://www.ovt.com/products/ov9732/
[OV9726]: https://www.kynix.com/uploadfiles/pdf8798/OV09726-A40A-1D.pdf
[OV3660]: https://m5stack.oss-cn-shenzhen.aliyuncs.com/resource/docs/datasheet/unit/OV3660_CSP3_DS_1.3_sida.pdf
[IMX179]: http://www.camera-module.com/upfile/2021/10/20211007212945_257.pdf
[OV2710]: https://www.ovt.com/products/ov02710-a68a-1e/
[IMX291]: https://www.1stvision.com/cameras/sensor_specs/IMX290-IMX291-sensor-spec.pdf


## Options for moving forward

Our first option is to try to use the current Lumen cameras with some software workarounds. That would involve modifying `ustreamer` to drop invalid JPEG frames. While this will work around the bad frame issue, it does not improve the issue with device timeouts. `ustreamer` already has some limited capability to work around a different type of bad frame, but getting it to drop bad JPEGs would require a non-trivial amount of work.

Another option would be to replace the cameras. This incurs additional cost, but ultimately is the correct solution to the problem. It's unclear why the current Lumen cameras are so uniquely problematic, as even less expensive cameras with more unknown components appear to work well.

It's also worth discussing the idea of using the uncompressed YUYV stream and only capturing the stream from a single camera at a time. While this works around the bad JPEG frames, it introduces a new set of challenges:

- Capturing a 720p YUYV stream consumes 20-25% the Raspberry Pi 4's CPU resources, ~20 MB/s USB bandwidth, and causes a ~10°C temperature rise.
- It takes `ustreamer` up to 2 seconds to start up, meaning we'd have to wait at least two seconds every time we switched cameras. We could modify `ustreamer` to support switching devices without a complete restart, but it's likely not going to make a huge difference since the majority of time is waiting for the camera. This matches up with using `v4l2-ctl` to snag a single frame, which takes around ~1.8s.
- It takes at least 500ms to teardown a `ustreamer` process and for the Kernel to free the resources associated with a stream.
- Every time we switch cameras the client would need to re-establish its connection to the video stream, adding even more latency for users.
- It does not solve the issue with device timeouts, further exacerbating `ustreamer`'s startup time and requiring us to implement retry logic for opening the camera stream.

## ustreamer modifications

> Added Tuesday, Sep 5th, 2023

I've made the necessary changes to `ustreamer` to get it to discard bad JPEG frames. This appears to work well enough with the current ELP cameras for us to continue our work. It demonstrates that the actual error rate is consistently 88%:

```plaintext
-- INFO  [1217399.000    stream] -- Discarded 38600 invalid frames out of 44100 total captured (88%).
```

My `ustreamer` fork is at [theacodes/ustreamer](https://github.com/theacodes/ustreamer) with an [PR sent upstream](https://github.com/pikvm/ustreamer/pull/229).

## Command-line snippets

List video capture devices:

```shell
v4l2-ctl --list-devices
```

List info and all formats for a capture device:

```shell
v4l2-ctl --info --list-formats-ext --device /dev/video2
```

Capture a single frame from a webcam using `v4l2-ctl`:

```shell
v4l2-ctl \
    --device /dev/video2 \
    --set-fmt-video=width=1280,height=720,pixelformat=MJPG \
    --stream-mmap \
    --stream-to=frame.jpg \
    --stream-count=1
```

Check if captured frame is a valid JPEG:

```shell
jpeginfo --verbose --info --check frame.jpg
```

Open `qv4l2` to test capturing a device:

```shell
qv4l2
```

Capture and transcode a webcam stream to a file:

```shell
ffmpeg \
    -f v4l2 \
    -input_format mjpeg \
    -i /dev/video2 \
    -pix_fmt yuv420p \
    -vcodec h264_v4l2m2m \
    out.mp4
```

Start `ustreamer` for a Lumen camera:

```shell
ustreamer \
    --device /dev/video0 \
    --format mjpeg \
    --resolution 1280x720 \
    --device-timeout 10 \
    --persistent \
    --host 0.0.0.0 \
    --port 8081
```

Use GStreamer to display a camera's video feed, and filter out log messages related to MJPEG decoding errors:

```shell
GST_DEBUG=2 gst-launch-1.0 \
    -v 'v4l2src' 'device=/dev/video2' ! jpegdec discard-corrupted-frames=true ! autovideosink \
    2>| grep jpegdec
```


## Appendix A: ELP-USBFHD01 & Arducam 5MP OV5648

This appendix is a report on the performance of both the [ELP-USBFHD01] and Arducam [5MP OV5648], candidates to replace the current [ELP-USB100W03M] cameras.

For the ELP camera, my exact model is the `ELP-USDFHD01-L21` which has a `2.1 mm` lens. This camera uses the same sensor as the Arducam [1/2.7" OV2710 1080P], so that camera is included in the comparison below. I don't have another camera with the same sensor as the new Arducam to compare against.


Camera                   | Sensor             | USB ID    | USB Manufacturer           | USB Product       | YUYV              | MJPEG              | Latency        | Invalid frames | Notes
-------------------------|--------------------|-----------|----------------------------|-------------------|-------------------|--------------------|----------------| ---------------|-------------------------------------------------
[ELP-USB100W03M]         | [OV9712]/[NT99141] | 32e4:9310 | PnP Bottom Camera          | PnP Bottom Camera | 1280x720 @ 10 fps | 1280x720 @ 30 fps  | 300ms to 2s    | 88%            | This is the current Lumen camera
Arducam [1/2.7" OV2710 1080P]    | [OV2710]           | 0c45:6369 | Sonix Technology Co., Ltd. | USB 2.0 Camera    | 1920x1080 @ 5 fps | 1920x1080 @ 30 fps | ~300ms         | None           | This my reference Arducam camera
Arducam [5MP OV5648]    | [OV5648]           | 1bcf:284c | Sunplus Innovation Technology Inc. | Arducam 5MP Camera Module    | 1920x1080 @ 5 fps | 1920x1080 @ 30 fps | ~300ms         | None           | This is the candidate Arducam camera
[ELP-USBFHD01] | [OV2710] | 32e4:9230 | HD USB Camera | HD USB Camera | 1920x1080 @ 6 fps | 1920x1080 @ 30 fps | ~300ms | None | This is the candidate ELP camera

Initial tests demonstrate that the new cameras work well during capture, and neither demonstrates the current ELP camera's unique incomplete frame issue. `ustreamer` at `720p` results in a smooth experience with decent latency, and `ffmpeg` is able to transcode the stream to h264 without any trouble or warnings about corrupted frames.

However, tests with controlling the manual exposure time revealed some interesting behavior across the cameras. The `exposure_time_absolute` UVC control is supposed to set the camera's exposure time in microseconds, but it seems this is wildly inconsistent across these cameras:

Camera | Exposure range | Behavior | Notes
-------|----------------|----------|-------
[ELP-USB100W03M] | 1-5000 | **Normal**: Actual exposure time increases with value |
[1/2.7" OV2710 1080P] | 1-5000 | **Normal**: Actual exposure time increases with value | ?
[5MP OV5648] | 3-2047 | **Inverted**: Actual exposure time decreases with value | Exposure step seems very coarse
[ELP-USBFHD01] | 1-5000 | **Weird**: see explanation below |

The first two cameras behave as expected, but things get weirder with the new two.

First, The [5MP OV5648]'s exposure time appears inverted, producing brighter frames at lower values. It's also rather coarse, further demonstrating that it's not treating the exposure time setting as "time in microseconds". It is, however, workable. The exposure is consistent and can be set low enough for us to use our ring lights to control the overall lighting and final exposure of the image.

Next, the new [ELP-USBFHD01] has some truly bizarre behavior which is unworkable: the exposure time value appears to be incorrectly interpreted by the camera. This video shows captured frames at increasing exposure time values (exposure time is shown in the top-left):

<video controls>
    <source src="../media/elp-exposure-issue.mp4" type="video/mp4" />
</video>

Ideally, this video would show frames going from darker (underexposed) to lighter (overexposed) in a linear fashion over the full duration of the video. Instead, it appears that at certain points the exposure "wraps around" and starts over, sort of like it's only taking in the first `n` bits of the value. However, it's weirder than that as the pattern doesn't repeat at regular intervals and there's also outliers where the true exposure jumps around. This is unworkable.

In summary:

- The old ELP camera remains uniquely terrible.
- The new ELP camera suffers exposure issues and will not work for us.
- The new Arducam camera has slightly unusual behavior but will work for us.
- The old Arducam in my possession seems totally fine across the board.


[ELP-USBFHD01]: https://www.elpcctv.com/wide-angle-full-hd-usb-camera-module-1080p-usb20-ov2710-color-sensor-mjpeg-with-21mm-lens-p-204.html
[5MP OV5648]: https://www.arducam.com/product/5mp-ov5648-usb-camera-module-with-wide-angle-m12-lens-and-single-microphone-for-windows-linux-android-and-mac-os/
[OV5648]: https://media.digikey.com/pdf/Data%20Sheets/OmniVision%20PDFs/OV5648.pdf
