# gta-vanilla-parts

A searchable, per-bone parts library for kitbashing GTA V / FiveM vehicles, **built on your own machine from your own
game files**.

> **This repo contains no Rockstar assets, and nothing derived from them.** No models, textures, dumps, game files or
> catalogs of them, and none in its history. It holds only the tools that extract vehicles from *your own* GTA V
> install and build the library locally. Everything they produce (`library/`) is git-ignored: keep it out of any
> public repo.

## What you get (locally, after building)

Built from the legacy (gen8) install, every vehicle model in the base game and all DLC packs (the newest copy of a model wins):

| | |
|---|---|
| vehicle model files | 931 (930 in `vehicles.meta`, plus mod-kit and extra models) |
| parts | ~35,900, one Blender object per bone (`<car>__<bone>`) |
| per part | highest LOD only, Sollumz materials and textures linked, in the car's own frame (metres, +Y forward) |
| catalog (local) | `library/catalog/<car>.json`: per part class, tris, size, centre, bone position, LOD tris, shaders and textures; car bones, bbox, source archive |
| `library/vehicles_meta.json` | make, name, class, type, wheel scale, dashboard type per model |
| `library/INDEX.md`, `library/parts.csv` | the car table and every part as a row |

Part classes: `body door bonnet boot bumper wing window light wheel suspension steering exhaust seat mirror gauge extra misc plate engine fuel handle other`
(from Rockstar's bone names; see `tools/build_car.py`).

Not extractable: Enhanced-only (gen9) cars, whose legacy files are 2-triangle stubs and do not load in CodeWalker
(`arbitergt astron2 cyclone2 ignus2 s95`, flagged in `INDEX.md`). The wheel is one shared drawable per car
(`wheel_lf`); the other three wheel bones are in the catalog. Rockstar's `givemechecker` placeholder texture is
referenced by some models and does not exist as a file.

## Build the library

Needs Windows, a GTA V install (legacy gen8), Blender 5.2 with the [Sollumz](https://github.com/Sollumz/Sollumz) add-on
(2.9.x), the .NET 8 SDK and Python 3.

```powershell
git clone https://github.com/dexyfex/CodeWalker tools\CodeWalker        # not bundled: no licence, reference only
copy env.example.ps1 env.ps1                                              # set GTA5_DIR and BLENDER, then:
. .\env.ps1
dotnet build tools\scripts\partsdump -c Release -p:CodeWalkerDir=$KB\tools\CodeWalker
partsdump library meta                    # vehicles.meta facts -> library\vehicles_meta.json
partsdump library\raw export              # every vehicle yft + textures, ~19 GB, resumable
python tools\build_all.py library 8       # one .blend + catalog json per car, ~20 min on 16 threads, ~6 GB
python tools\make_index.py library        # index.json, parts.csv, INDEX.md
```

`partsdump library\raw export futo adder` exports just those models. `partsdump <out> list | find <texture> | tex <name>`
are for tracing where a file lives.

## Use it

```powershell
python tools\find_part.py library --class door --vclass SPORT --wheelbase 2.6 --wb-tol 0.1
python tools\find_part.py library --class bumper --size 1.6 0.6 0.35 --tol 0.1 --max-tris 3000
blender --background --python tools\render_preview.py -- library\blend\adder.blend out.png front
```

In Blender (set `KITBASH_LIB` or `grab.LIB` to the library folder):

```python
import sys; sys.path.append("tools"); import grab
door  = grab.part("futo", "door_dside_f")             # appended with its materials and textures
parts = grab.car("sultan", classes={"bumper", "bonnet"})
grab.find(cls="wheel", wheelbase=2.4)
```

Parts keep the place they had in their own car, so a part from another car lands where it sat there; move it onto
your body's matching spot. Sollumz materials do not render in Blender: `render_preview.py` swaps in plain materials for
the picture only. When you export a kitbash, parts keep their original shader materials.

## Layout

```
tools/scripts/partsdump   C# (CodeWalker.Core): export vehicle yft + ytd, meta, list, find, tex
tools/build_car.py        Blender: Sollumz import, split by bone, highest LOD, classify, catalog
tools/build_all.py        parallel driver
tools/make_index.py       catalog + vehicles.meta -> index.json, parts.csv, INDEX.md
tools/find_part.py        search by class, bone, size, tris, make, class, wheelbase, shader
tools/grab.py             append parts into a Blender scene
tools/render_preview.py   quick preview render
library/                  everything the tools generate: raw dumps, .blend parts, catalog, index (git-ignored)
```

## Licence and credits

Tools: GPLv3 (`LICENSE`). Game data stays Rockstar's and is never part of this repo. Extraction uses
[CodeWalker.Core](https://github.com/dexyfex/CodeWalker) (dexyfex) from a local clone and
[Sollumz](https://github.com/Sollumz/Sollumz) for import.
