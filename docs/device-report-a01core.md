# Отчёт с реального устройства: Samsung Galaxy A01 Core в TWRP

Дата: 2026-12-26. Подключение: USB к ПК, TWRP Sideload → установка `dist/wm-setup.zip` → TWRP recovery shell (adb).

## Устройство и окружение

| Параметр | Значение |
|---|---|
| Модель | SM-A013F, `a01core`, серийник R58R131H3NK |
| Прошивка | CrDroid 6 (Android 11), userspace 32-бит: `ro.product.cpu.abi=armeabi-v7a`, `abilist=armeabi-v7a,armeabi` |
| TWRP | `3.7.0_11-0`, `twrp_a01core-eng 10 RQ1A.210205.004` (сборка almond) |
| Ядро | `Linux 4.14.141+ #1 SMP PREEMPT Sun Jun 25 21:29:00 +07 2023 armv7l` — **32-битное ядро** |
| SoC | MT6739WW, 4× Cortex-A53 (ARMv7 rev4), до 1.495 ГГц (все ядра на 1495 МГц) |
| CPU flags | half thumb fastmult vfp edsp neon vfpv3 tls vfpv4 idiva idivt vfpd32 lpae evtstrm aes pmull sha1 sha2 crc32 |
| RAM | 980 976 кБ (~1 ГБ), MemAvailable ~818 МБ в TWRP |
| /data | `/dev/block/mmcblk0p47`, f2fs, 12 ГБ, свободно 5.0 ГБ; `/sdcard` = `/data` (TWRP его видит) |
| /tmp | tmpfs 479 МБ |
| Exploit | cmdline: `buildvariant=eng`, `androidboot.selinux=permissive`, `androidboot.verifiedbootstate=orange` |

## Установка wm-setup.zip

- `adb sideload dist/wm-setup.zip` → успешно доставлен TWRP, установка прошла.
- `/data/wm` создался и доступен TWRP из `/data` без расшифровки (как и предупреждал пользователь).
- Файлы: `wm-probe`, `wm-probe32`, `hello64`, `hello32`, `wm-twrp`, `wm-twrp32`, `wmcore-cli`, `wmcore-cli32`, скрипты, `VERSION=0.2.0`.

## Проверка AArch64 / ARM32

- `hello64` → `not executable: 64-bit ELF file` (exit 1).
- `hello32` → `ARM32 OK` (exit 0).
- Вывод: 64-битные процессы на этом ядре **невозможны**. Работает только 32-битный ARM.
- 32-битные сборки (`wm-probe32`, `wm-twrp32`, `wmcore-cli32`, ELF32 ARM DYN) запускаются:
  - `wm-twrp32 --help`, `wmcore-cli32 --help` — ОК;
  - `wm-twrp32 --rom /nonexistent.BIN` → `wm-twrp: framebuffer /dev/graphics/fb0: 720x1480, 32 bpp, line_length=2944`,
    `W JIT unavailable, using the interpreter` → ожидаемое сообщение об отсутствии ROM.

## Диагностика (wm-probe32, отчёт `logs/device/wm-probe-a01core.txt`)

- **Framebuffer**: `/dev/graphics/fb0` (`mtkfb`), 720×1480, virtual 736×2960, 32 bpp, stride 2944, R0/8 G8/8 B16/8 A24/8; mmap 13 283 328 байт — ОК.
- **DRM**: `/dev/dri/card0` есть, но `No such device` → не используется; fbdev достаточно.
- **Ввод**: 10 evdev-устройств. Тач: `/dev/input/event3` `sec_touchscreen` (synaptics_tcm):
  - MT-протокол: `ABS_X/Y` 0..719 / 0..1479, `ABS_PRESSURE` 0..255, `ABS_MT_SLOT` 0..4,
    `ABS_MT_POSITION_X/Y` 0..719 / 0..1479, `ABS_MT_TRACKING_ID` 0..65535, `ABS_MT_PRESSURE` 0..255,
    `BTN_TOUCH` (0x14a) + KEY 0x145, 0x2be; `INPUT_PROP_DIRECT`.
  - Координаты тача совпадают с экраном 1:1 (720×1480) → поворот/swap не нужны.
  - Интерактивный тест wm-probe за 15 с: касаний не было (`events=0`, пользователь не трогал экран);
    отрисовка кадра: 6 кадров за 306 мс ≈ 19.6 FPS, ~80 МБ/с.
- **Звук**: ALSA `/dev/snd`, card 0 `mt-snd-card`; открываются `pcmC0D0p` (MultiMedia1 playback),
  `pcmC0D3p/…`; `pcmC0D6c` — EPERM; `pcmC0D18p/c` — EINVAL. Для будущего вывода звука — `pcmC0D0p`.
- **Питание**: `/sys/class/power_supply` — `battery`, `usb` (online=1), `ac` (online=0), `s2mu005-fuelgauge/charger`.
  На момент проверки: `status=Charging`, `charge_type=Slow`, `capacity=0` (!), `voltage_now=3.39 В`,
  `current_now=-266…-318` (заряд идёт медленно ~0.3 А), `temp=27.9 °C`, `HEALTH=Good`.
  Батарея была практически разряжена — нужно заряжать, тяжёлые запуски отложить.
- **Backlight**: `/sys/class/backlight/panel`, brightness 120 / max 365.
- **CPU**: governor schedutil, все 4 ядра 1495 МГц; thermal_zone0 (`mtktsAP`) 34 °C.

## Следствия для проекта

1. **JIT PocketStylus требует AArch64 и на этом устройстве недоступен** → остаётся только
   интерпретатор ARMv5TE (`jitCreate()` возвращает nullptr на не-AArch64). По README upstream
   интерпретатор даёт ~21 MIPS против 380–420 MIPS у JIT; загрузка WM 6.5 на интерпретаторе
   ожидается очень медленной (минуты и более), плавность под вопросом. Нужно измерить на реальном ROM.
2. Варианты ускорения в будущем:
   - 32-битный JIT (порт JIT-бэкенда ARM→ARM32/Thumb2) — большая работа;
   - QEMU TCG (armv7 host, system-arm) — сборка под Android armv7 и интеграция DE-устройств;
   - 64-битное ядро для A01 Core (если/когда появится) — маловероятно.
     *Обновление 2027-01-01:* 64-битное ядро 4.14.141 и 64-битный TWRP 11 уже собраны
     (`dist/kernel-arm64/`, `dist/twrp-a01core-arm64/recovery.img`), но на телефон ещё
     не прошивались — см. `docs/ARM64-PORT.md`.
3. **ROM-образа нет**: `/data/wm/roms/` пуст, в `firmware/roms/` тоже. Без легально полученного
   образа Microsoft Device Emulator (например, `PPC_USA_GSM_FWVGA_VR.BIN`) запуск WM невозможен.
4. Тач уже подходит по осям (0..719 / 0..1479), `wm-twrp32` использует MT-протокол с TRACKING_ID
   (как и `wm_twrp.cpp`), но реальные касания в `wm-twrp32` ещё не проверялись (нет ROM).

## Что сделать дальше

1. Дождаться зарядки батареи (сейчас 0%, медленная зарядка ~0.3 А; PS4-адаптер слабый).
2. Положить ROM в `/data/wm/roms/` (`adb push <ROM>.BIN /data/wm/roms/` в TWRP).
3. Прогнать `sh /data/wm/run.sh --headless 30` (wmcore-cli32, интерпретатор) и оценить время/скорость;
   снять скриншот `/data/wm/logs/headless-30s.ppm`.
4. Если скорость неприемлема — решать вопрос ускорения (JIT ARM32 / QEMU / другое ядро).
