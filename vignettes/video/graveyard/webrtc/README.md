# WebRTC proof of concept

This is an abandoned experiment that used [pyav] (ffmpeg) and [aiortc] to serve webcam video feeds over WebRTC.

While it worked, it wasn't a viable option due to it being **extremely** inefficient and complex, especially compared to `ustreamer`. Handling the capture and serving within Python causes a ton of CPU and memory usage. Since this must transcode MJPEG to H264 it consumes several of the RPi4's cores.
