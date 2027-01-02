# COOKER_LIGHTING_PRESET, version 4

{format, version, track{name, duration s, bpm}, settings{defaultColor}, sections[{start, label, type}], events[]}
Limits: 200,000 characters, 2000 events, 6000 triggers, 15 minutes. Times in seconds with millisecond precision.

Every event has `time` and `type`.

| type | fields |
|---|---|
| fade | groups, duration ≤30, color?, intensity? |
| set_color / set_intensity | groups, color / intensity |
| pulse, flash (≤0.5 s), strobe (≤3 s, rate 1-3) | groups, duration, intensity, color? (a red strobe turns warm white) |
| hits | groups, duration, intensity, times[] (seconds after `time`, rising, ≤300) |
| pattern | groups, pattern, duration ≤240, hold, intensity, color?, step or times[], fixtures? (1-based) |
| effect | groups, effect, speed |
| movement | pattern, speed, range |
| lasers | value (off, fan, cross, sweep, tunnel, wave, circle, bloom, liquid), colors? ("rainbow" or 2-8 of "#RRGGBB") |
| fan_speed | value |
| flame_burst | value, color? |
| fire | value: jets (2 s), columns (4 s), rings (8 s), finale (7 s); color? |
| fog | value 0-1 (floor fog above the room's resting level) |
| screen_strobe | duration 0.05-3, rate? 1-3 (default 3), color?; starts at least 8 s apart |
| smoke (0-4) | value |
| mirrorball (0-1) | value, color? (of the reflections) |
| sparks | duration ≤6 |
| confetti | color? (one colour of paper; many colours without it) |
| co2, reset | none |
| group_enable / group_disable | groups |

Fire, strobes, confetti and the mirror ball keep their usual look without `color`. A place with older scripts ignores the colour
of fire and the mirror ball.

Versions 1 to 3 still import. Unknown commands are rejected.

A screen strobe switches the whole room and a screen overlay between full and dark together. Players with Reduce Flash
or strobes switched off do not get it, and a red colour is replaced by warm white.

## Figures (`stage`)

An optional `stage` on a `lasers`, `movement` or `pattern` event names a figure. The ordinary `value` or `pattern` stays as
the fallback, so keep it. The laser mode `bloom` and the figure `bloom` are two different things.

| event | `stage` |
|---|---|
| lasers (not off) | wall, vortex, cage, punch, scissors, ceiling, helix, bloom |
| movement | arch, focus, pendulum |
| pattern, one group only | ring (DANCE_FLOOR), runway (DANCE_FLOOR or FLOOR_LEDS), heat (HEATING_ELEMENTS or MAIN_CEILING_LEDS), reactor (FAN_LIGHTING), comet (PIXEL_TUBES) |

| field | values |
|---|---|
| direction | 1 or -1 |
| cycle | 2-64 beats, default 8 |
| spread, lift | 0.5-1.4, default 1 (lasers) |
| blendBeats | 0.15-4 beats (lasers); without it the change adapts. The game keeps it between 0.14 and 1.35 s, and at least 0.55 s with reduced motion |
| banks | lasers: {front, side, rear: base or a laser figure; corners: base or cage} |

The same figure in consecutive events continues without a jump. `flame_burst` also accepts INWARD SWEEP and STAGE ECHO.

`track.beatSeconds` (optional) lists the beats in seconds, rising, 2 to 4000 of them, at least 0.15 s apart, so figures follow
changes of tempo. Without it the game counts from `bpm`.
