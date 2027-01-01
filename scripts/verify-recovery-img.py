#!/usr/bin/env python3
"""Quick sanity checker for a TWRP/AOSP Android boot image (v0/v1/v2).

Usage: python verify-recovery-img.py path\to\recovery.img
Checks: header magic, version, fields, gzip'd kernel -> ARM64 Image magic, DTB size, AVB footer.
"""
import gzip
import hashlib
import struct
import sys


def main(path: str) -> int:
    with open(path, "rb") as f:
        data = f.read()
    size = len(data)
    print(f"file: {path}")
    print(f"size: {size} bytes ({size / 1048576:.2f} MiB)")
    print(f"sha256: {hashlib.sha256(data).hexdigest()}")
    if data[:8] != b"ANDROID!":
        print("ERROR: bad magic (expected ANDROID!)")
        return 1
    (kernel_size, kernel_addr, ramdisk_size, ramdisk_addr, second_size, second_addr,
     tags_addr, page_size, header_version, os_version) = struct.unpack_from("<10I", data, 8)
    name = data[48:64].split(b"\0")[0].decode("ascii", "replace")
    cmdline = data[64:64 + 512].split(b"\0")[0].decode("ascii", "replace")
    print(f"header_version: {header_version}")
    print(f"page_size: {page_size}")
    print(f"kernel: size={kernel_size} addr=0x{kernel_addr:08x}")
    print(f"ramdisk: size={ramdisk_size} addr=0x{ramdisk_addr:08x}")
    print(f"second: size={second_size} addr=0x{second_addr:08x}")
    print(f"tags_addr: 0x{tags_addr:08x}")
    print(f"name: {name!r}")
    print(f"cmdline: {cmdline!r}")
    recovery_dtbo_size = recovery_dtbo_offset = dtb_size = 0
    if header_version >= 1:
        recovery_dtbo_size, recovery_dtbo_offset, header_size = struct.unpack_from("<IQI", data, 1632)
        print(f"recovery_dtbo: size={recovery_dtbo_size} offset={recovery_dtbo_offset}")
    if header_version >= 2:
        dtb_size, dtb_addr = struct.unpack_from("<IQ", data, 1648)
        print(f"dtb: size={dtb_size} addr=0x{dtb_addr:016x}")
    # locate kernel payload
    page = page_size
    off = page
    kernel = data[off:off + kernel_size]
    if kernel[:2] == b"\x1f\x8b":
        try:
            raw = gzip.decompress(kernel)
            print(f"kernel: gzip, decompressed {len(raw)} bytes")
            if len(raw) >= 0x40:
                magic = raw[0x38:0x3C]
                print(f"kernel ARM64 Image magic @0x38: {magic!r}")
                if magic != b"ARMd":
                    print("WARN: expected ARM64 Image magic b'ARMd'")
        except Exception as e:  # noqa: BLE001
            print(f"WARN: gzip decompress failed: {e}")
    else:
        print(f"kernel: not gzip (first bytes {kernel[:8]!r})")
    if header_version >= 1 and recovery_dtbo_size:
        blob = data[recovery_dtbo_offset:recovery_dtbo_offset + recovery_dtbo_size]
        print(f"recovery_dtbo: first bytes {blob[:8]!r} (magic 0xd7b7ab1e expected)")
    if dtb_size:
        blob = data[page + ((kernel_size + page - 1) // page) * page + ((ramdisk_size + page - 1) // page) * page:]
        # not always exactly there; just report header value
        print(f"dtb header size: {dtb_size}")
    # AVB footer: last 64 bytes
    footer = data[-64:]
    if footer[:4] == b"AVBf":
        (ver_major, ver_minor, orig_size, vbmeta_off, vbmeta_size) = struct.unpack_from(">IIQQQ", footer, 4)
        print(f"AVB footer: v{ver_major}.{ver_minor} original_image_size={orig_size} vbmeta_off={vbmeta_off} vbmeta_size={vbmeta_size}")
    else:
        print("AVB footer: not present")
    limit = 33554432
    print(f"fits 32 MiB recovery partition: {'yes' if size <= limit else 'NO'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "recovery.img"))
