# camera-probe — one-frame V4L2 grab from the projector's built-in camera

`v4lgrab.c` opens a V4L2 device, prints its capability and format, captures ONE frame into
memory-mapped buffer and writes it to a file. It does not change any persistent state.

## What it was used for (2026-12-27)
Established that the TD98 Pro front camera (the one the OEM uses for auto-focus / keystone) is a
**monochrome UVC webcam**:
- `/dev/video0` = capture (default `MJPG 1280x720`), `/dev/video1` = metadata node
- card `Integrated Camera`, driver `uvcvideo`
- a decoded frame has R=G=B in every pixel (0.0 % chroma) → greyscale sensor
- the Android HAL only exposes 640x480 YUV/JPEG at 15–30 fps

So it can measure **luminance** (grey-ramp response, relative black/white level, where DV lifts
the shadows) but not colour gamut, white point or absolute nits.

## Build (NDK r30, 32-bit ARM — the projector kernel is armv7l)
```
clang --target=armv7a-linux-androideabi30 -O1 -o v4lgrab v4lgrab.c
adb push v4lgrab /data/local/tmp/ && adb shell chmod 755 /data/local/tmp/v4lgrab
adb shell /data/local/tmp/v4lgrab /dev/video0 /data/local/tmp/cap0.bin
adb pull /data/local/tmp/cap0.bin cap0.jpg      # the file is the JPEG; the used length is printed
```
Git Bash on Windows: set `MSYS_NO_PATHCONV=1` first, otherwise adb paths are rewritten.

Not done yet: locking exposure/gain (`VIDIOC_G/S_EXT_CTRLS`) — required before using frames as
measurements; the webcam's AE state is currently whatever the sensor decides.
