// Grab one raw frame from a V4L2 device and write it to a file. Read-only towards the device.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <linux/videodev2.h>
int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "usage: %s /dev/videoN out.bin\n", argv[0]); return 2; }
    int fd = open(argv[1], O_RDWR); if (fd < 0) { perror("open"); return 1; }
    struct v4l2_capability cap; memset(&cap, 0, sizeof cap);
    if (ioctl(fd, VIDIOC_QUERYCAP, &cap)) { perror("QUERYCAP"); return 1; }
    printf("driver=%s card=%s caps=0x%x devcaps=0x%x\n", cap.driver, cap.card, cap.capabilities, cap.device_caps);
    struct v4l2_format fmt; memset(&fmt, 0, sizeof fmt); fmt.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if (ioctl(fd, VIDIOC_G_FMT, &fmt)) perror("G_FMT");
    printf("fmt=%.4s %ux%u bytesperline=%u sizeimage=%u\n", (char*)&fmt.fmt.pix.pixelformat,
           fmt.fmt.pix.width, fmt.fmt.pix.height, fmt.fmt.pix.bytesperline, fmt.fmt.pix.sizeimage);
    unsigned want = fmt.fmt.pix.sizeimage ? fmt.fmt.pix.sizeimage : 640*480*2;
    struct v4l2_requestbuffers req; memset(&req, 0, sizeof req);
    req.count = 1; req.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; req.memory = V4L2_MEMORY_MMAP;
    if (ioctl(fd, VIDIOC_REQBUFS, &req)) { perror("REQBUFS"); return 1; }
    struct v4l2_buffer b; memset(&b, 0, sizeof b);
    b.type = req.type; b.memory = req.memory; b.index = 0;
    if (ioctl(fd, VIDIOC_QUERYBUF, &b)) { perror("QUERYBUF"); return 1; }
    void *p = mmap(NULL, b.length, PROT_READ | PROT_WRITE, MAP_SHARED, fd, b.m.offset);
    if (p == MAP_FAILED) { perror("mmap"); return 1; }
    if (ioctl(fd, VIDIOC_QBUF, &b)) { perror("QBUF"); return 1; }
    enum v4l2_buf_type t = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if (ioctl(fd, VIDIOC_STREAMON, &t)) { perror("STREAMON"); return 1; }
    struct v4l2_buffer d; memset(&d, 0, sizeof d); d.type = t; d.memory = req.memory;
    if (ioctl(fd, VIDIOC_DQBUF, &d)) { perror("DQBUF"); return 1; }
    FILE *f = fopen(argv[2], "wb"); fwrite(p, 1, b.length, f); fclose(f);
    ioctl(fd, VIDIOC_STREAMOFF, &t); munmap(p, b.length); close(fd);
    printf("wrote %u bytes, used=%u\n", b.length, d.bytesused); return 0; }
