# Third-party notices and asset provenance

The MIT license applies to original project code, documentation and original project illustrations to the extent the author holds the applicable rights. It does not relicense third-party dependencies or material.

| Component | Source / treatment |
|---|---|
| Python | [Python Software Foundation license](https://docs.python.org/3/license.html); installed separately for source execution. |
| Pygame | [Pygame project and license](https://github.com/pygame/pygame/blob/main/LICENSE); LGPL-2.1 (see installed version's terms). Runtime dependency installed separately. Its wheels may include SDL and other third-party libraries under their respective licenses. |
| PyInstaller | Optional build-only tool; [license and bootloader exception](https://pyinstaller.org/en/stable/license.html). Review version-specific terms and actual bundled libraries before distributing a frozen binary. |
| Optional documentation tools | Matplotlib, Pillow and CairoSVG may be used by development preview scripts; not required to run the game. Obtain them separately under their own licenses. |
| Game and car references | Stunts / 4D Sports Driving and vehicle names describe design inspiration and recognizable fictionalized models. No affiliation, endorsement, copied original game resources, factory drawings or manufacturer logos are intended. |
| Runtime assets | The current source generates meshes, textures/overlays and engine sounds in code; system/Pygame fonts are used at runtime. No separate game asset archive or soundtrack is included in the source distribution. |
| Documentation imagery | Procedural previews, technical SVGs and original game captures. GenAI-assisted illustrations are distinguished from actual screenshots. Contributors must have permission to distribute added material. |

## Track design and geographic inspiration

The game features fictional, procedurally designed tracks inspired by the landscapes and geography of Montenegro. No external map datasets are knowingly distributed with the current release.

Contributions incorporating OpenStreetMap or other third-party geographic data must comply with the applicable licensing and attribution requirements, including the [OpenStreetMap ODbL terms](https://www.openstreetmap.org/copyright) where applicable.

## Binary distribution

The source archive does not include a native executable; any Windows package is a separate release asset. Before distributing a frozen binary, review the actual bundled Python, Pygame, SDL, font and other components and include their applicable notices and license texts. Satisfy any applicable source, relinking and other distribution obligations. See [Distribution](DISTRIBUTION.md). The project MIT license does not replace third-party terms.
