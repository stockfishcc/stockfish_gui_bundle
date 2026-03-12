"""
Configuration for Stockfish Chess Bundle.
Defines all components (engine + GUIs) with download sources and metadata.
"""

APP_NAME = "Stockfish Chess Bundle"
APP_VERSION = "1.0.0"
APP_PUBLISHER = "Stockfish Chess Bundle"
APP_URL = "https://stockfish.cc"

STOCKFISH_REPO = "official-stockfish/Stockfish"

COMPONENTS = {
    "stockfish": {
        "name": "Stockfish Chess Engine",
        "description": "The strongest open-source chess engine in the world",
        "url": "https://stockfishch.cc",
        "license": "GPL-3.0",
        "required": True,
        "github_repo": "official-stockfish/Stockfish",
        "windows": {
            "asset_pattern": "stockfish-windows-x86-64-avx2.zip",
            "asset_fallback": "stockfish-windows-x86-64.zip",
            "executable": "stockfish-windows-x86-64-avx2.exe",
        },
        "macos": {
            "asset_pattern": "stockfish-macos-x86-64-avx2.tar",
            "asset_fallback": "stockfish-macos-x86-64.tar",
            "executable": "stockfish",
        },
    },
    "arena": {
        "name": "Arena Chess GUI",
        "description": "Feature-rich chess GUI with UCI/WinBoard support",
        "url": "http://www.playwitharena.de",
        "license": "Freeware",
        "required": False,
        "platforms": ["windows"],
        "windows": {
            "download_url": "http://www.playwitharena.de/downloads/arena_3.5.1.zip",
            "executable": "Arena.exe",
            "install_dir": "Arena",
        },
    },
    "cutechess": {
        "name": "Cute Chess",
        "description": "Lightweight cross-platform chess GUI",
        "url": "https://cutechess.com",
        "license": "GPL-3.0",
        "required": False,
        "github_repo": "cutechess/cutechess",
        "windows": {
            "asset_pattern": "cutechess-*-win64.zip",
            "executable": "cutechess.exe",
        },
        "macos": {
            "asset_pattern": "cutechess-*-macos.dmg",
            "app_name": "Cute Chess.app",
        },
    },
    "tarrasch": {
        "name": "Tarrasch Chess GUI",
        "description": "Simple, beginner-friendly chess GUI with built-in database",
        "url": "https://triplehappy.com",
        "license": "MIT",
        "required": False,
        "platforms": ["windows"],
        "windows": {
            "download_url": "https://triplehappy.com/downloads/portable-tarrasch-v3.13b-g.zip",
            "executable": "Tarrasch.exe",
            "install_dir": "Tarrasch",
        },
    },
    "encroissant": {
        "name": "En Croissant",
        "description": "Modern chess toolkit with analysis, databases and more",
        "url": "https://encroissant.org",
        "license": "GPL-3.0",
        "required": False,
        "github_repo": "franciscoBSalgueiro/en-croissant",
        "windows": {
            "asset_pattern": "en-croissant_*_x64-setup.exe",
            "is_installer": True,
        },
        "macos": {
            "asset_pattern": "en-croissant_*_x64.dmg",
            "app_name": "En Croissant.app",
        },
    },
    "scidvspc": {
        "name": "SCID vs. PC",
        "description": "Powerful chess database and analysis tool",
        "url": "https://scidvspc.sourceforge.net",
        "license": "GPL-2.0",
        "required": False,
        "windows": {
            "download_url": "https://sourceforge.net/projects/scidvspc/files/windows-64bit/Scid vs PC-4.26.x64.exe/download",
            "is_installer": True,
        },
        "macos": {
            "download_url": "https://sourceforge.net/projects/scidvspc/files/mac/ScidvsMac-4.26.dmg/download",
            "app_name": "Scid vs. PC.app",
        },
    },
    "lucaschess": {
        "name": "Lucas Chess",
        "description": "Full-featured chess training and playing program",
        "url": "https://lucaschess.pythonanywhere.com",
        "license": "GPL-3.0",
        "required": False,
        "platforms": ["windows"],
        "github_repo": "lukasmonk/lucaschessR2",
        "windows": {
            "asset_pattern": "InsLucasChessR*.exe",
            "is_installer": True,
        },
    },
}

VCREDIST_URL = "https://aka.ms/vs/17/release/vc_redist.x64.exe"
VCREDIST_FILENAME = "vc_redist.x64.exe"

WINDOWS_COMPONENTS = [
    k for k, v in COMPONENTS.items()
    if "windows" in v and v.get("platforms", ["windows", "macos"]).__contains__("windows")
]

MACOS_COMPONENTS = [
    k for k, v in COMPONENTS.items()
    if "macos" in v and v.get("platforms", ["windows", "macos"]).__contains__("macos")
]
