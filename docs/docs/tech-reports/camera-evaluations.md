# Camera evaluations

> @theacodes, Jul 31, 2024

This report contains evaluation results and notes for various cameras. This report is supplementary to the [camera capture](./camera-capture.md) and [camera control](./camera-control.md) reports.

[TOC]

## Initial evaluations

This table is from the [camera capture](./camera-capture.md) report and is included as-is.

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

## ELP-USBFHD01 & Arducam 5MP OV5648

This section evaluates both the [ELP-USBFHD01] and Arducam [5MP OV5648], candidates to replace the current [ELP-USB100W03M] cameras.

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
[1/2.7" OV2710 1080P] | 1-5000 | **Normal**: Actual exposure time increases with value |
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
