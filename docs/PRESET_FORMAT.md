# COOKER_LIGHTING_PRESET, version 4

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
| lasers | value (off, fan, cross, sweep, tunnel, wave, circle, bloom, liquid), colors? ("rainbow" or 2-8 of "#RRGGBB") |
| fan_speed, flame_burst | value |
| fire | value: jets (2 s), columns (4 s), rings (8 s), finale (7 s) |
| fog | value 0-1 (floor fog above the room's resting level) |
| screen_strobe | duration 0.05-3, rate? 1-3 (default 3), color?; starts at least 8 s apart |
| smoke (0-4), mirrorball (0-1) | value |
| sparks | duration ≤6 |
| confetti | color? (one colour of paper; many colours without it) |
| co2, reset | none |
| group_enable / group_disable | groups |

Versions 1 to 3 still import. Unknown commands are rejected.

A screen strobe switches the whole room and a screen overlay between full and dark together. Players with Reduce Flash
or strobes switched off do not get it, and a red colour is replaced by warm white.

## Analyzer 4.0 / Music Sync v4

Keep the original lasers.value as fallback. Optional stage now accepts scissors, ceiling, helix and bloom in addition to wall, vortex, cage and punch. The base bloom mode is distinct from stage bloom. lift ranges from 0.5 to 1.4 (default 1). blendBeats ranges from 0.15 to 4. Omit for adaptive interpolation. The renderer limits transition time to 0.14–1.35 seconds with a 0.55 s minimum in reduced motion. Consecutive identical stage names continue phase. Corners support only cage or base. No audio is embedded.
