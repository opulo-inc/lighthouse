# Video streaming technical report

> @theacodes, Nov 13th, 2023

This technical report covers activities related to the *camera control* vignette. It covers findings and solutions for controlling and persisting camera settings such as brightness, contrast, and exposure during operation.

[TOC]

## Report summary

Glimmer's `./vignettes/src/vignettes/camera` contains working code for:

- Getting a list of available camera settings, their current values, and their parameters.
- Displaying a webpage with a form for changing camera settings.
- Applying settings when changed.
- Saving and loading settings from disk.

You can run it using:

```bash
hatch run camera-control
```

## Details

Control over camera settings (referred to simply as ["controls"]) is done via the [v4l2] userspace API which is accessed through the [v4l2py] Python library. v4l2py is a relatively thin layer over the v4l2 API using [ctypes], so in the event that we need it do something differently it should be relatively straightforward for us to adapt it to our needs.

Controls come in a few different types, and this proof of concept is designed to handle the three most common: numeric, boolean, and menu. This covers all the controls available on the current LumenPnP cameras. Numeric controls are presented as a [range] input, boolean controls are presented as a [checkbox], and menu controls are shown as a [select].

An interesting aspect of controls is that they can be enabled or disabled by the device based on the value of other controls. For example, when "Auto Exposure" is turned on, the "Exposure Time" control is disabled and can not be changed. If Auto Exposure is turned off, Exposure Time will be enabled. The state of each control is managed by the camera's firmware, and userspace programs must explicitly query the camera for changes to the controls. This means that when loading settings from a file, it's necessary to *refresh* the control states after each control value is modified. This proof of concept handles this throughout, even disabling the HTML controls for disabled controls.

["controls"]: https://linuxtv.org/downloads/v4l-dvb-apis/userspace-api/v4l/control.html
[v4l2]: https://docs.kernel.org/userspace-api/media/v4l/control.html
[v4l2py]: https://github.com/tiagocoutinho/v4l2py
[ctypes]: https://docs.python.org/3/library/ctypes.html
[range]: https://developer.mozilla.org/en-US/docs/Web/HTML/Element/input/range
[checkbox]: https://developer.mozilla.org/en-US/docs/Web/HTML/Element/input/checkbox
[select]: https://developer.mozilla.org/en-US/docs/Web/HTML/Element/select

## Another ELP bug discovered

As detailed in the [camera capture](camera-capture.md) report, the [ELP-USB100W03M] cameras used in current Lumen machines are uniquely buggy. I discovered a new bug during this vignette: setting the camera's "Power Line Frequency" control will silently re-enable "Auto Exposure". The camera will report that it's in manual exposure mode, but any attempts to change the exposure time will get immediately reverted by the auto exposure mechanism. The only way to switch back to manual exposure is to switch the "Auto Exposure" control back "on" and then off again. This also happens if you set the "Power Line Frequency" to its current value, which would presumably have no effect but actually causes auto exposure to get re-enabled. As far as I can tell the "Power Line Frequency" control is the only one that causes this.

This would explain why some users, including myself, have experienced issues with the cameras "losing" settings in OpenPnP, as even in the best of times when OpenPnP manages to save your camera settings, if it doesn't apply them in exactly the right way it can trigger this extremely frustrating bug.

[ELP-USB100W03M]: http://www.webcamerausb.com/elp-10mp-free-driver-usb20-ov9712-cmos-sensor-hd-mjpeg-web-camera-board-720p-36mm-lens-p-116.html
