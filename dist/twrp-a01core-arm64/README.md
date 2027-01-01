# TWRP 11 ARM64 recovery — Samsung Galaxy A01 Core (SM-A013F)

64-битный (AArch64) TWRP 11 в разделе `recovery`, 32-битный Android в `boot` не затрагивается.

- `recovery.img` — 33 554 432 Б (ровно 32 МиБ), SHA256 `3bbca60b1b0ab8b4c4eb54a3bc9a128d30e9a0a2b6e9e3491c9afd8e897879cf`
- `recovery.img.sha256` — контрольная сумма образа
- Сам образ приложен к GitHub Release `twrp-a01core-arm64-2027-01-01`
  (`twrp-a01core-arm64-recovery.zip`, 28 824 804 Б, SHA256 zip
  `25a163ace0a80e4fdc73aaa124653359205ff9ad19f25b94f1e16c9cc7db7b5d`).

Параметры (проверено `scripts/verify-recovery-img.py`):

- Android boot image header **v2**, page size 2048, board `SRPTE06B004`,
  cmdline `bootopt=64S3,32S1,32S1 androidboot.selinux=permissive buildvariant=eng`
- kernel: 8 960 741 Б @ `0x40080000` (gzip → 24 027 148 Б, AArch64 `Image`, magic `ARMd`)
- ramdisk: 19 893 490 Б @ `0x45000000`
- dtb: 64 787 Б @ `0x44000000` (ARM64 `mtk.dtb`)
- recovery_dtbo: 292 685 Б @ 29 216 768 (magic `d7b7ab1e`)
- AVB footer v1.0: original_image_size 29 216 768, vbmeta 2 432 Б

Сборка: GitHub Actions run
<https://github.com/timofejaleksandrovic953-cyber/Sam_Mobile/actions/runs/53123754060>
(workflow `.github/workflows/build-twrp.yml`, device tree в `a01core-twrp-bundle.tar.gz`).

На телефон образ ещё **не прошивался**. Перед прошивкой — бэкап текущего `recovery`
и план отката из `docs/ARM64-PORT.md`; прошивать только раздел `recovery`.
