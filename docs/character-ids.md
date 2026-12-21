# ASIM Character IDs

Canonical character IDs used by the KladLend ASIM music configuration.

## Killers and chase IDs

| Killer ID | Chase ID | Sound event |
|---|---|---|
| `anomaly` | `an` | `kladlend:chase_an` |
| `blind` | `bl` | `kladlend:chase_bl` |
| `denden` | `de` | `kladlend:chase_de` |
| `lastfighter` | `lf` | `kladlend:chase_lf` |
| `max` | `mx` | `kladlend:chase_mx` |
| `necromancer` | `nc` | `kladlend:chase_nc` |
| `project` | `pr` | `kladlend:chase_pr` |
| `samurai` | `sa` | `kladlend:chase_sa` |

## Survivors

- `dartikil`
- `dou`
- `ilya`
- `mayor`
- `mihuilong`
- `andrey`
- `kirill`
- `ratatuy`
- `vladimir`
- `detective`
- `myakshmyak`
- `sanya`
- `thomas`

## Available chase audio

| New sound event | Killer ID | Current OGG asset | Duration |
|---|---|---|---:|
| `kladlend:chase_an` | `anomaly` | `chase_a.ogg` | 124 sec |
| `kladlend:chase_de` | `denden` | `chase_d.ogg` | 113 sec |
| `kladlend:chase_nc` | `necromancer` | `chase_n.ogg` | 226 sec |

The three new sound events are aliases to the existing OGG assets, so the audio files do not need to be renamed immediately.

## Reserved chase IDs without audio

The following sound event IDs are assigned in the ASIM Skript configuration, but their OGG tracks have not been added yet:

- `kladlend:chase_bl` — Blind
- `kladlend:chase_lf` — Lastfighter
- `kladlend:chase_mx` — Max
- `kladlend:chase_pr` — Project
- `kladlend:chase_sa` — Samurai

Their chase duration is intentionally unset in Skript, which keeps playback disabled until a track and its duration are configured.

## Notes

- Character IDs are written exactly as supplied and are canonical Skript identifiers.
- Chase IDs are always two lowercase letters; sound events use the `kladlend:chase_[id]` format.
- Sound IDs use the resource-pack namespace `kladlend:`.
- The ASIM Skript selects and plays chase music. This document records the shared naming convention and current asset availability.
