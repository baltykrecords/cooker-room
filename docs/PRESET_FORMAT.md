# COOKER_LIGHTING_PRESET, version 3

{format, version, track{name, duration s, bpm}, settings{defaultColor}, sections[{start, label, type}], events[]}
Limits: 200,000 characters, 2000 events, 6000 triggers, 15 minutes. Times in seconds with millisecond precision.

Every event has `time` and `type`.

| type | fields |
|---|---|
| fade | groups, duration ≤30, color?, intensity? |
| set_color / set_intensity | groups, color / intensity |
| pulse, flash (≤0.5 s), strobe (≤3 s, rate 1-3) | groups, duration, intensity, color? |
| hits | groups, duration, intensity, times[] (seconds after `time`, rising, ≤300) |
| pattern | groups, pattern, duration ≤240, hold, intensity, color?, step or times[], fixtures? (1-based) |
| effect | groups, effect, speed |
| movement | pattern, speed, range |
| lasers, fan_speed, flame_burst | value |
| smoke (0-4), mirrorball (0-1) | value |
| sparks | duration ≤6 |
| co2, confetti, reset | none |
| group_enable / group_disable | groups |

Versions 1 and 2 still import. Unknown commands are rejected.
