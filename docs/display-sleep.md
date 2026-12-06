# Screen-off subtitle work

[简体中文](display-sleep.zh-CN.md)

Subtitles now pause while the screen sleeps and resume on wake; the owner verified
a 108-character fixture on the device. Previously, a long reply could leave a circular subtitle animation running after the backlight
turns off. The scene sleep hook previously paused only the whale. An ordinary
Wi-Fi device observation with the preserved 30-second timeout and owner-confirmed
black screen still showed about 40% LVGL task CPU several minutes after a reply.
This identifies unnecessary display work; it is not a current/power measurement.

The display now stores its sleep state. While asleep, subtitles use clipping,
which removes their scrolling animation without removing or changing text. New
text/layout updates also respect sleep. Waking restores the normal scrolling
mode; menus remain static. The scroll starts from its normal initial position
rather than preserving its previous offset. Audio, wake-word policy, persistent
settings and Flash layout are unchanged.

## Verification

`tests/test_display_sleep.py` compiles the actual production display methods with
real LVGL9.5.0. The regression first failed because an animation remained after
sleep. It now checks awake scrolling/redraw, sleeping quiescence, a late long-text
update, retained content, resumed scrolling on wake and a static menu across
sleep/wake. The scene visibility boundary and OS_NONE lock are minimal host
adapters; this does not test the hardware backlight or complete display driver.

Set `LVGL_TEST_ROOT` to the pinned LVGL source and `LVGL_TEST_LIBRARY_DIR` to a
`tools/lvgl_custom_draw_probe.py` library/config output, then run:

```sh
python -m pytest -q tests/test_display_sleep.py tests/test_static_menu.py
```

Without these inputs the real-LVGL case is explicitly skipped. The device display
checks below passed; a matched steady sleep CPU comparison and post-final-restore
conversation are not inferred. No battery-life gain follows from a host animation test.

## Device result, 2026-12-06

Source `3405c93` was merged in PR34 (`bab25dc`). All 423 host cases passed with
the actual-LVGL probes enabled; the vendor suite ran 83 tests with 27 skips. The
ordinary WakeNet C3 application is 2,350,784 bytes, 32 bytes above the previous
ordinary build. Assets are byte-identical and the bounded renderer remains off.
A fresh full 8 MiB backup/readback preceded app-only installation; boot regions,
partition table, NVS and CardID matched before boot.

The first request for a 100-character story produced only a short live answer.
The current backend prompt requests one short sentence, capped at 25 characters
when search capability is enabled (40 without it), so that was an unsuitable
long-subtitle fixture. The first offline test window then expired without a
request; it is not counted as a failed firmware test. A reopened offline test
sent a fixed 108-character subtitle and prerecorded audio. One completed reply
was retained, and the owner confirmed the long text appeared, the screen slept
after about 30 seconds and both subtitle and whale returned normally on wake.

Before any long reply, cold sleep samples reported LVGL 0% and total CPU
51–53%. After the long fixture ended at 47.504 seconds, awake samples were
98–99% total and about 45% LVGL. At 81.374 seconds the transition sample was
70% total / 18% LVGL, then the owner woke the screen before a steady sleep
interval was sampled. Do not describe this as a measured 99-to-52% improvement
after a long reply. Exact steady CPU reduction remains unquantified; original
and fixed reply contents also differ. No power/battery result is claimed.

The temporary fixture was stopped and the original live service verified active;
provider, voice and persistent configuration were not modified. No additional
live turn after this final restore was requested. Raw logs, backups and numeric
reports remain outside Git under `physical-acceptance-20261206`.

The lifecycle follow-up makes delayed initialization and menu closure respect
the current sleep state. A real-LVGL regression calls the actual initialization
and menu methods across sleep-before-initialization, repeated initialization,
menu closure while asleep and 1,000 transition/recreation cycles. That case adapts the scene, layout/status/render helpers, base message clearing,
settings and locking while exercising the production initialization/menu/sleep
methods. A separate probe runs the actual CompanionScene
for 1,000 lifecycles in each default/experimental form and checks source-buffer
release and LVGL child counts. It also initializes the actual scene behind a
menu or sleeping display with valid/missing assets and preserves the shared
heading: the scene starts hidden before its first timer tick. These are host
lifecycle observations, not device
interactive stress acceptance.
