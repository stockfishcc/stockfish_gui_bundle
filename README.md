# Stockfish Chess Bundle

All-in-one installer that bundles the **Stockfish** chess engine together with
the most popular free chess GUIs into a single setup file for
**Windows** (EXE) and **macOS** (PKG / DMG).

One-click Windows installer for Stockfish chess engine + top GUI shells (Arena, CuteChess, Lucas Chess, Banksia). Auto-detects AVX2, registers engine in each GUI automatically. Built with Inno Setup. Free & open source.

https://stockfish.cc
---

## Included software

| Component | Platforms | License | Description |
|-----------|-----------|---------|-------------|
| **Stockfish** | Win, Mac | GPL-3.0 | Strongest open-source chess engine |
| **Arena Chess GUI** | Win | Freeware | Classic feature-rich GUI |
| **Cute Chess** | Win, Mac | GPL-3.0 | Lightweight cross-platform GUI |
| **Tarrasch Chess GUI** | Win | MIT | Beginner-friendly GUI with built-in database |
| **En Croissant** | Win, Mac | GPL-3.0 | Modern chess analysis toolkit |
| **SCID vs. PC** | Win, Mac | GPL-2.0 | Powerful chess database tool |
| **Lucas Chess** | Win | GPL-3.0 | Chess training and playing program |

## Building locally

### Prerequisites

| Tool | Required for | Install |
|------|-------------|---------|
| Python 3.10+ | Build script | https://python.org |
| Inno Setup 6 | Windows installer | https://jrsoftware.org/issetup.html |
| `pkgbuild` / `productbuild` | macOS installer | Built into macOS (Xcode CLT) |

### Steps

```bash
# 1. Clone the repo
git clone https://github.com/stockfishcc/stockfish_gui_bundle.git
cd stockfish_exe

# 2. Download all components
python build.py --platform windows --download-only   # or macos

# 3. Build the installer
python build.py --platform windows                    # or macos
```

The resulting installer will be in `build/output/`.

### Generating placeholder installer assets (Windows)

If you don't have custom icon/image files yet:

```bash
python windows/generate_assets.py
```

## CI / CD

A GitHub Actions workflow builds both installers automatically:

- **On tag push** (`v*`): builds Windows + macOS installers and creates a
  GitHub Release with all artifacts attached.
- **Manual dispatch**: run from the Actions tab to build on demand.

### Triggering a release

```bash
git tag v1.0.0
git push origin v1.0.0
```

## Project structure

```
.
├── build.py                    # Main build orchestrator
├── config.py                   # Component definitions & download URLs
├── windows/
│   ├── installer.iss           # Inno Setup script
│   ├── license.txt             # Bundle license text
│   └── generate_assets.py      # Creates placeholder icons/images
├── macos/
│   └── build_macos.sh          # macOS PKG/DMG builder
├── .github/
│   └── workflows/
│       └── build.yml           # CI/CD pipeline
└── README.md
```

## How it works

1. `build.py` downloads pre-built binaries of Stockfish and each GUI from
   their official sources (GitHub Releases, SourceForge, project websites).
2. Archives are extracted and staged in `build/staging/`.
3. The platform-specific installer tool packages everything into a single
   file:
   - **Windows**: Inno Setup compiles `windows/installer.iss` into an EXE
     with component selection (users choose which GUIs to install).
   - **macOS**: `pkgbuild` + `productbuild` create a PKG installer; an
     optional DMG wrapper is also generated.

## Customising

- Edit `config.py` to add/remove components or update download URLs.
- Edit `windows/installer.iss` to change the Windows installer layout,
  icons, or behaviour.
- Edit `macos/build_macos.sh` to adjust the macOS package structure.
- Replace files in `windows/` (icon, wizard images) with your own branding.

## License

This bundler/packaging project itself is released under the MIT License.
Each bundled component retains its own license — see `windows/license.txt`
for details.
