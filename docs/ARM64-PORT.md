# ARM64-порт для Samsung Galaxy A01 Core (SM-A013F)

Статус: **TWRP 11 ARM64 собран** (2027-01-01, GitHub Actions run #2, коммит `dc8f7c6`),
образ проверен и лежит в `dist/twrp-a01core-arm64/recovery.img`. На телефоне ничего не
прошивалось. Цель — 64-битное ядро Linux 4.14 + 64-битный TWRP 11 в разделе `recovery`,
при этом 32-битный Android в `boot` не трогаем.

## 1. Зачем

- Штатная система на A01 Core 32-битная (CrDroid 6 / Android 11, `armeabi-v7a`) на 32-битном
  ядре `armv7l`: JIT PocketStylus работает только на AArch64, поэтому сейчас доступны
  только сборки `*32` через интерпретатор.
- MT6739 — ARMv8-A (4× Cortex-A53), поддерживает AArch64. Стоковое ядро Samsung 4.14.141
  (A013GXXU4AVF4) собрано под 32 бита; в cmdline уже есть `bootopt=64S3,32S1,32S1`,
  т.е. загрузчик LK умеет запускать 64-битное ядро.
- 64-битный TWRP в `recovery` даёт AArch64 userspace (и JIT) без изменения `boot`.

## 2. ARM64-ядро

- Исходники: `~/work/kernel-a01core` (WSL), база — Samsung A01 Core 4.14.141 (A013GXXU4AVF4,
  MT6739 / k39tv1 / titan), подход из A02-порта (`vendor/upstream/galaxy-a02-arm64-port`).
- Конфигурация: `ARCH=arm64 MTK_PLATFORM=mt6739`, Clang r383902 + Android GCC/binutils 4.9,
  `CC=clang LD=ld.lld`, `CROSS_COMPILE=~/toolchain/aarch64-linux-android-`,
  `CONFIG_SEC_DEBUG=n`.
- Артефакты (WSL): `~/work/out_arm64_a01cfg/arch/arm64/boot/{Image,Image.gz}`,
  `~/work/out_arm64_a01cfg/vmlinux`, `System.map`.
- Скопировано в `dist/kernel-arm64/`:
  - `Image.gz` — 8 960 741 Б, SHA256 `cd2c4232de956904bf32aa662fd0cd8ec9bb28f1c7995b1017dba94329f5fd17`
    (сжат из `Image` 24 027 148 Б, SHA256 `79d2319bedd6dd801e9797482572efa47dd556774511d45e10dee08e78965570`).
  - `mtk.dtb` — 64 787 Б, SHA256 `78f405d24813b9df140cb80ac7e9a1894aa851cc84bb34dad265750bdaac8400`.
  - `dtbo.img` — 292 685 Б, SHA256 `01e54d2bae1251faf0be3f731fe361a3e48437a3669aa038ec3d83dc4e760723`
    (совпадает со стоковым `dtbo.bin`).
- Патчи (8 файлов, 14 insertions/15 deletions, не закоммичены в `~/work/kernel-a01core`):
  `patches/kernel-a01core-arm64/0001-a01core-arm64-bringup.patch`.

### DTB/DTBO

- Base DTB: `mtk.dts` с заменой PMU `arm,cortex-a7-pmu` → `arm,armv8-pmuv3`.
  Из-за `CONFIG_SEC_DEBUG=n` отсутствуют 3 reserved-memory узла (`sec-log-*`,
  `sec-lastklog`, `sec-logger-*`), которые есть в prebuilt (тот собран с SEC_DEBUG).
- Board-оверлеи A01 — `mtk6739_a01core_cis_ser_00..04.dts` (включают
  `k39tv1_bsp_1g_titan-*`); `overlay-cis-00..04.dtb` байт-в-байт совпадают с prebuilt.
- Упаковка `dtbo.img` — Android DTBO table (magic `d7b7ab1e`, 5 записей, custom[0]/[1] =
  `dtbo-hw_rev`/`dtbo-hw_rev_end`), `scripts/build-a01core-dtb.sh` + `scripts/pack-dtbo.py`.
- `fdtoverlay` для всех 5 merged-вариантов проходит; merged-0..4.dtb — в
  `work/dtb-a01core/build/`.

## 3. 64-битный TWRP 11

- Дерево: `~/android/twrp11` (TWRP 11, `repo sync --depth=1`, `SYNC_RC=0`).
- Device tree: `device/samsung/a01core` (копия `twrp-a01core` без `.git`).
- Ключевые изменения относительно исходного дерева:
  - `TARGET_BUILD_64BIT := true` → `TARGET_ARCH=arm64` (armv8-a, cortex-a53), 2nd arch `arm` (armeabi-v7a).
  - `twrp_a01core.mk`: подключён `core_64_bit.mk` перед `aosp_base.mk`.
  - `TARGET_PREBUILT_KERNEL := prebuilt/Image.gz`, `BOARD_KERNEL_IMAGE_NAME := Image.gz`
    (сырой `Image` 24 МБ не влезает в 32-МиБ раздел recovery вместе с ramdisk).
  - `BOARD_PREBUILT_DTBIMAGE := prebuilt/mtk.dtb` (наш 64 787 Б), `BOARD_PREBUILT_DTBOIMAGE := prebuilt/dtbo.img`.
  - Boot header v2, `BOARD_KERNEL_OFFSET := 0x80000` (AArch64 `text_offset=0x80000` ⇒
    kernel addr `0x40080000`), `--dtb` передаётся через `BOARD_MKBOOTIMG_ARGS` + `--dtb_offset 0x04000000`.
  - AVB включён (`BOARD_AVB_ENABLE=true`, testkey_rsa4096, `--flag 2`).
- Сборка: `lunch twrp_a01core-eng && make -j1 recoveryimage` (хост 6 ГБ RAM / WSL 2.8 ГБ,
  поэтому `-j1`; для `python` в WSL сделан шим `~/bin/python -> /usr/bin/python3`).

### Сборка в GitHub Actions

- Репозиторий: `https://github.com/timofejaleksandrovic953-cyber/Sam_Mobile` (private).
- `a01core-twrp-bundle.tar.gz` (10.9 МБ) содержит `device/samsung/a01core/**` (device tree + prebuilt).
- `.github/workflows/build-twrp.yml` (`ubuntu-22.04`, `timeout-minutes: 240`):
  - `jlumbroso/free-disk-space@main` освобождает ~26 ГБ (до 39 ГБ свободно);
  - `repo init --depth=1 --git-lfs -u https://github.com/minimal-manifest-twrp/platform_manifest_twrp_aosp.git -b twrp-11`
    + `repo sync -c -j4 --no-clone-bundle --no-tags --force-sync` (~10 мин);
  - после sync удаляются `.repo` (~8.8 ГБ), лишние версии clang (остаются `clang-r383902b`,
    `clang-r383902`), `prebuilts/vndk`, `prebuilts/rust`, `prebuilts/remoteexecution-client`
    (итого ~21 ГБ свободно);
  - `ALLOW_MISSING_DEPENDENCIES=true`, `source build/envsetup.sh`, `lunch twrp_a01core-eng`,
    `mka recoveryimage` (без `set -u` — иначе `mka` падает на `TOP: unbound variable`);
  - артефакт `twrp-a01core-arm64-recovery`: `recovery.img` + `recovery.img.sha256` (14 дней),
    при ошибке — `twrp-build-log` (`build.log`).
- Локальная сборка в WSL (`-j1`, 2.8 ГБ RAM) остановлена: Soong analysis шёл >30 мин,
  поэтому сборка перенесена на GitHub Actions.
- История запусков:
  - run #1 (`e96fe2c`) — упал: после `repo sync` осталось 1,1 ГБ из 39 ГБ, `recovery.img` не собран
    (и `set -u` ломал `mka` на `TOP: unbound variable`).
  - run #2 (`dc8f7c6`, https://github.com/timofejaleksandrovic953-cyber/Sam_Mobile/actions/runs/53123754060) —
    **успех** за 1 ч 10 мин: Free disk space 3m53s → deps 29s → sync 10m01s → trim 11s →
    Build recoveryimage **55m28s** (16 931 шаг Ninja) → Verify 1s → Upload 2s.
    Артефакт `twrp-a01core-arm64-recovery` (ID `18397958115`, zip 28 824 804 Б,
    SHA256 zip `25a163ace0a80e4fdc73aaa124653359205ff9ad19f25b94f1e16c9cc7db7b5d`).

### Результат сборки (проверено `scripts/verify-recovery-img.py`)

- Файлы: `dist/twrp-a01core-arm64/recovery.img` (33 554 432 Б = ровно 32 МиБ, размер раздела recovery),
  `recovery.img.sha256`, `twrp-a01core-arm64-recovery.zip` (копия артефакта).
- SHA256 `recovery.img`: `3bbca60b1b0ab8b4c4eb54a3bc9a128d30e9a0a2b6e9e3491c9afd8e897879cf`.
- Заголовок Android boot image **v2**, page size 2048, board name `SRPTE06B004`,
  cmdline `bootopt=64S3,32S1,32S1 androidboot.selinux=permissive buildvariant=eng`:
  - kernel: 8 960 741 Б @ `0x40080000` — gzip, распаковывается в 24 027 148 Б (совпадает с
    нашим `Image`), magic `ARMd` @0x38 → **AArch64 Image**;
  - ramdisk: 19 893 490 Б @ `0x45000000`;
  - recovery_dtbo: 292 685 Б @ offset 28 858 368, magic `d7b7ab1e` (наш `dtbo.img`);
  - dtb: 64 787 Б @ `0x44000000` (наш `mtk.dtb`, SHA256 `78f405d2…c8400`);
  - AVB footer v1.0: original_image_size 29 216 768, vbmeta offset 29 216 768, size 2432.

### План отката (перед любой прошивкой)

- Стоковые образы: `firmware/stock-a013f/{boot,recovery,lk,dtbo,vbmeta}.bin`.
- Прошивка только `recovery` (Odin/Download Mode, кнопки Vol− + Vol+ при подключении USB),
  предварительно сняв бэкап текущего recovery. `boot`, `lk`, `preloader`, `efs` не трогать.
- При ошибке — вернуть стоковый `recovery.bin` тем же способом; система в `boot` остаётся рабочей.

## 4. Следующие шаги

1. ~~Собрать `recovery.img` и проверить заголовок/ядро/DTB/AVB/размер~~ — готово (см. выше).
2. Залить свежие `dist/payload/{wm-twrp32,wm-twrp,wmcore-cli}` в `/data/wm`, проверить
   тач/кнопки/сон/MIPS (только после явного разрешения пользователя).
3. Прошить `dist/twrp-a01core-arm64/recovery.img` в раздел `recovery` (после бэкапа текущего
   recovery и по плану отката) и проверить загрузку 64-битного TWRP, `hello64`, `wmcore-cli`.
   Только после явного разрешения пользователя; прошивать через `dd` из текущего TWRP или
   Odin в Download Mode.
