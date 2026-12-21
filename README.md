# KladLend-music

Minecraft Java resource pack with custom KladLend sounds.

## Automatic sound registration

The build checks every `.ogg` file in `assets/kladlend/sounds/` and synchronizes it with `assets/kladlend/sounds.json`.

- The audio filename becomes the sound event ID. For example, `chase_d.ogg` is registered as `kladlend:chase_d`.
- New files are registered automatically with streaming enabled.
- New `chase_<suffix>.ogg` files also receive the subtitle key `kladlend.chase.<suffix>`, matching the existing chase-track convention.
- Existing sound-event settings and subtitles are preserved.
- A sound event that points to a missing OGG file makes the build fail rather than producing a broken pack.

The existing `chase_a.ogg`, `chase_d.ogg`, and `chase_n.ogg` files are already registered.

## Build and download

Changes to `pack.mcmeta`, `assets/kladlend/sounds.json`, or the OGG sound folder start the **Build resource pack** workflow. It synchronizes the registry, validates the pack, creates a ZIP, and uploads it as the `KladLend-Resource-Pack` artifact.

To download it, open the repository's **Actions** tab, select the latest successful **Build resource pack** run, and download the artifact named **KladLend-Resource-Pack**. The workflow can also be started manually with **Run workflow**.

The ZIP contains only:
- `pack.mcmeta`
- `assets/`

Developer files such as `incoming/`, `.github/`, `tools/`, and this README are not included in the distributable resource pack.

## Local build

Run:

```bash
python tools/build_resource_pack.py --output build/KladLend-Resource-Pack.zip
```

To verify registration without changing `sounds.json`:

```bash
python tools/build_resource_pack.py --check-only --output build/KladLend-Resource-Pack.zip
```
