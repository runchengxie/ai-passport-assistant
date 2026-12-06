# Screen-off subtitle work

[简体中文](display-sleep.zh-CN.md)

A long reply can leave a circular subtitle animation running after the backlight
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

Without these inputs the real-LVGL case is explicitly skipped. Device CPU,
backlight and post-wake conversation checks remain required before claiming
physical acceptance. No battery-life gain follows from a host animation test.
