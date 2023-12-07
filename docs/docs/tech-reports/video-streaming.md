# Video streaming technical report

> @theacodes, Sep 10th, 2023

This technical report covers activities related to the *video streaming* vignette. It covers findings and solutions for streaming webcam video and application-generated frames over HTTP.

[TOC]

## Report summary

Glimmer's `./vignettes/src/vignettes/video/main.py` contains working code for:

- Streaming webcam feeds to the browser over MJPEG-HTTP
- Grabbing snapshots from the camera feed within Python
- Streaming application-generated images to the browser over MJPEG-HTTP

This code works efficiently on the Raspberry Pi 4, consuming about ~50% of one of the cores at most and using minimal amounts of RAM.

You can run it using:

```bash
cd vignettes/
hatch run video-streaming
```

## Details

As detailed in the [Camera Capture Technical Report](./camera-capture.md), [ustreamer] was identified as the best existing solution for capturing and streaming video from the USB webcams. Lumen's current cameras have a significant hardware bug that causes it to send large amounts of invalid frames (~88%), so I [added the ability for ustreamer to discard invalid frames][invalid-frame-patch].

The `UstreamerWorker` class manages configuring, starting, and running a `ustreamer` process. Glimmer will use two of these to capture both cameras simultaneously. The client can switch between them by simply changing the `src` attribute on the preview's `<img>`.

`UstreamWorker` also exposes ustreamer's [Memsink]- this has ustreamer write the current frame into [POSIX shared memory]. The [ustreamer Python library] can then grab the frame from this shared memory. Together, this allows Glimmer to use `UstreamWorker.snapshot()` to easily grab the latest frame from the camera. Using shared memory is significantly faster and more efficient than alternatives such as pipes, files, or HTTP.

Altogether, `UstreamerWorker` satisfies Glimmer's requirements to capture, stream, and grab frames from Lumen's cameras.

Glimmer also needs to be able to show the user images that it generates - such as the result of running a vision script over a camera snapshot. `VisionStreamManager` provides this functionality. It's a simplified MJPEG-HTTP server (just like ustreamer) implemented using [aiohttp]. Glimmer can start the stream manager and then use `VisionStreamManager.update_frame()` to send frames to the client. The client can show this feed in the exact same way as it does the camera feeds.

[ustreamer]: https://github.com/pikvm/ustreamer
[invalid-frame-patch]: https://github.com/pikvm/ustreamer/pull/229
[Memsink]: https://github.com/pikvm/ustreamer/blob/master/src/libs/memsink.h
[POSIX shared memory]: https://manpages.ubuntu.com/manpages/trusty/en/man7/shm_overview.7.html
[ustreamer Python library]: https://github.com/pikvm/ustreamer/tree/master/python
[aiohttp]: https://docs.aiohttp.org/en/stable/

## Follow ups

The code in `./vignettes/video` works, but will need at least a few modifications once incorporated into Glimmer's host:

- `ustreamer` generates a lot of logs that clutter stdout/stderr. `UstreamerWorker` will need to redirect these logs to somewhere useful.
- `UstreamerWorker` isn't currently able to detect if there's a camera failure. Due to the poor behavior of the Lumen cameras, we have to start `ustreamer` with the `--persistent` flag which prevents it from exiting when the camera times out. `ustreamer` does show a default "NO SIGNAL" blank image if the camera has failed. It might make sense to check for those frames before running machine vision scripts on them.
- `UstreamWorker.snapshot()` is blocking because `Memsink.wait_frame()` blocks on IO, that call should be run asynchronously in a worker thread.
- `VisionStreamManager.update_frame()` is blocking because `encode_frame()` calls the CPU-bound `cv2.imencode()`. `imencode()` does indeed properly release the GIL, so this call should be run asynchronously in a worker thread.
