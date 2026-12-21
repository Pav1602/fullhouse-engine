## Sealed look 1: ev2g minus skantbot8, BB/100 [95% bootstrap over seeds]
| family | scenario | seeds | skantbot8 | ev2g | difference [95%] |
|---|---|---|---|---|---|
| house | sealed_one_station | 40 | +43.5 | +80.3 | +36.8 [+28.4, +44.9] |
| house | sealed_one_trapper | 40 | +23.9 | +83.1 | +59.3 [+50.6, +67.2] |
| container | sealed_field | 24 | +3.5 | +33.5 | +30.0 [+19.6, +40.4] |

| row | seeds | skantbot8 level | ev2g level | difference [95%] | bust skantbot8 | bust ev2g | failed |
|---|---|---|---|---|---|---|---|
| house | 40 | +33.7 | +81.7 | +48.0 [+42.3, +53.5] | 0.392 (188/480) | 0.198 (95/480) | 0 |
| container | 24 | +3.5 | +33.5 | +30.0 [+19.5, +40.5] | 0.535 (77/144) | 0.361 (52/144) | 0 |
| overall (equal-weight mean of the two families) | - | - | - | +39.0 [+32.8, +45.2] | | | |

Worst scenario: sealed_field +30.0 [+19.6, +40.4]

## ev2g counters per 100 hero hands, errors, decision time
| family | hero hands | re-raise (ev.fired) | steal (evs.fired) | free-check guard | matches w/o counters | hero errors / timeouts (ev2g; skantbot8) | worst decision s | time source |
|---|---|---|---|---|---|---|---|---|
| house | 136570 | 29.82 | 15.71 | 0.000 | 0 | 0 / 0; 0 / 0 | 0.2900 | shim |
| container | 42179 | 16.71 | 16.89 | 0.000 | 0 | 0 / 0; 0 / 0 | 0.0470 | hero_dec_ms (host round trip) |

**Reading: confirms**
(overall +39.0 [+32.8, +45.2]; scenarios below -5 with whole interval below zero: none)
