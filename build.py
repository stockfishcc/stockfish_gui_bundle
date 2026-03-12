#!/usr/bin/env python3
"""
Stockfish Chess Bundle — build orchestrator.

Downloads Stockfish engine and popular chess GUIs, then packages them
into a single-file installer for Windows (EXE via Inno Setup) or
macOS (DMG / PKG).

Usage:
    python build.py --platform windows   # build Windows installer
    python build.py --platform macos     # build macOS installer
    python build.py --download-only      # just fetch components
"""

import argparse
import fnmatch
import json
import os
import platform
import shutil
import ssl
import subprocess
import sys
import tarfile
import tempfile
import urllib.parse
import urllib.request
import warnings
import zipfile
from pathlib import Path

from config import (
    APP_NAME,
    APP_VERSION,
    COMPONENTS,
    MACOS_COMPONENTS,
    VCREDIST_FILENAME,
    VCREDIST_URL,
    WINDOWS_COMPONENTS,
)

ROOT_DIR = Path(__file__).parent.resolve()
BUILD_DIR = ROOT_DIR / "build"
STAGING_DIR = BUILD_DIR / "staging"
DOWNLOAD_DIR = BUILD_DIR / "downloads"
OUTPUT_DIR = BUILD_DIR / "output"

GITHUB_API = "https://api.github.com"
USER_AGENT = "StockfishBundleBuilder/1.0"


def log(msg: str) -> None:
    print(f"[build] {msg}", flush=True)


def ensure_dirs() -> None:
    for d in (BUILD_DIR, STAGING_DIR, DOWNLOAD_DIR, OUTPUT_DIR):
        d.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Download helpers
# ---------------------------------------------------------------------------

def _build_ssl_context() -> ssl.SSLContext:
    """Build an SSL context that works across platforms.

    Tries, in order:
    1. SSL_CERT_FILE / SSL_CERT_DIR environment variables
    2. certifi CA bundle (pip install certifi)
    3. Windows certificate store via ssl.enum_certificates()
    4. Default system certificates via set_default_verify_paths()

    Returns a context with verification enabled. If every source fails
    the function still returns a verifying context (the caller will get
    a clear SSL error rather than silently skipping verification).
    """

    def _try_connect(ctx: ssl.SSLContext) -> bool:
        """Quick probe: can we TLS-handshake with a known host?"""
        import socket
        try:
            with socket.create_connection(("api.github.com", 443), timeout=10) as raw:
                with ctx.wrap_socket(raw, server_hostname="api.github.com"):
                    return True
        except (OSError, ssl.SSLError):
            return False

    ctx = ssl.create_default_context()

    # 1. Honour explicit env vars (standard OpenSSL variables).
    cert_file = os.environ.get("SSL_CERT_FILE")
    cert_dir = os.environ.get("SSL_CERT_DIR")
    if cert_file or cert_dir:
        try:
            ctx.load_verify_locations(
                cafile=cert_file or None,
                capath=cert_dir or None,
            )
            return ctx
        except OSError:
            pass

    # 2. certifi bundle.
    try:
        import certifi  # type: ignore[import-untyped]
        ctx.load_verify_locations(certifi.where())
        return ctx
    except (ImportError, OSError):
        pass

    # 3. Quick check: maybe the default context already works.
    if _try_connect(ctx):
        return ctx

    # 4. Windows certificate store via ssl.enum_certificates().
    if sys.platform == "win32":
        try:
            pem_certs: list[str] = []
            for store_name in ("ROOT", "CA"):
                for cert_data, encoding, _trust in ssl.enum_certificates(store_name):
                    if encoding == "x509_asn":
                        import base64
                        b64 = base64.b64encode(cert_data).decode("ascii")
                        lines = [b64[i:i + 64] for i in range(0, len(b64), 64)]
                        pem = (
                            "-----BEGIN CERTIFICATE-----\n"
                            + "\n".join(lines)
                            + "\n-----END CERTIFICATE-----"
                        )
                        pem_certs.append(pem)

            if pem_certs:
                pem_bundle = "\n".join(pem_certs)
                tmp = Path(tempfile.gettempdir()) / "stockfish_build_cacert.pem"
                tmp.write_text(pem_bundle, encoding="utf-8")
                ctx.load_verify_locations(str(tmp))
                if _try_connect(ctx):
                    return ctx
        except (AttributeError, OSError):
            pass

    # 5. Last-ditch: set_default_verify_paths (works on most Linux/macOS).
    try:
        ctx.set_default_verify_paths()
        if _try_connect(ctx):
            return ctx
    except (AttributeError, OSError):
        pass

    return ctx


_ssl_context: ssl.SSLContext | None = None


def _get_ssl_context() -> ssl.SSLContext | None:
    """Return the SSL context, honouring --no-ssl-verify / SSL_NO_VERIFY."""
    global _ssl_context
    if _ssl_context is not None:
        return _ssl_context
    if os.environ.get("SSL_NO_VERIFY", "").strip().lower() in ("1", "true", "yes"):
        warnings.warn(
            "SSL certificate verification is disabled (SSL_NO_VERIFY). "
            "Downloads are NOT authenticated!",
            stacklevel=2,
        )
        _ssl_context = ssl.create_default_context()
        _ssl_context.check_hostname = False
        _ssl_context.verify_mode = ssl.CERT_NONE
        return _ssl_context
    _ssl_context = _build_ssl_context()
    return _ssl_context


def _sanitize_url(url: str) -> str:
    """Percent-encode unsafe characters (e.g. spaces) in the URL path."""
    parts = urllib.parse.urlsplit(url)
    quoted_path = urllib.parse.quote(parts.path, safe="/:@!$&'()*+,;=-._~")
    return urllib.parse.urlunsplit(parts._replace(path=quoted_path))


def _request(url: str, *, headers: dict | None = None) -> bytes:
    hdrs = {"User-Agent": USER_AGENT}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(_sanitize_url(url), headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=120, context=_get_ssl_context()) as resp:
            return resp.read()
    except urllib.error.URLError as exc:
        if "CERTIFICATE_VERIFY_FAILED" in str(exc):
            raise RuntimeError(
                "SSL certificate verification failed. Fix options:\n"
                "  1. pip install certifi                    (recommended)\n"
                "  2. Set SSL_CERT_FILE env var to a CA bundle path\n"
                "  3. Set SSL_NO_VERIFY=1 to skip verification (not recommended)\n"
                "  4. On Windows, update root certs via Windows Update"
            ) from exc
        raise


def _download_file(url: str, dest: Path) -> Path:
    if dest.exists():
        log(f"  cached: {dest.name}")
        return dest
    log(f"  downloading {url}")
    data = _request(url)
    dest.write_bytes(data)
    log(f"  saved {dest.name} ({len(data) / 1024 / 1024:.1f} MB)")
    _warn_if_html(dest, data)
    return dest


def _warn_if_html(dest: Path, data: bytes) -> None:
    """Delete and abort if the server returned an HTML page instead of a file."""
    snippet = data[:512].lower()
    if b"<html" in snippet or b"<!doctype" in snippet:
        dest.unlink(missing_ok=True)
        raise RuntimeError(
            f"Download of '{dest.name}' returned an HTML page instead of a "
            f"binary file. The URL may be wrong, expired, or behind a redirect "
            f"that requires a browser. Check the download URL and try again."
        )


def _github_latest_release(repo: str) -> dict:
    url = f"{GITHUB_API}/repos/{repo}/releases/latest"
    token = os.environ.get("GITHUB_TOKEN", "")
    headers = {}
    if token:
        headers["Authorization"] = f"token {token}"
    data = _request(url, headers=headers)
    return json.loads(data)


def _find_asset(assets: list[dict], pattern: str) -> dict | None:
    for a in assets:
        if fnmatch.fnmatch(a["name"], pattern):
            return a
    return None


def _download_github_asset(repo: str, pattern: str, fallback: str | None = None) -> Path:
    release = _github_latest_release(repo)
    tag = release.get("tag_name", "unknown")
    log(f"  latest release: {tag}")
    asset = _find_asset(release["assets"], pattern)
    if not asset and fallback:
        asset = _find_asset(release["assets"], fallback)
    if not asset:
        available = [a["name"] for a in release["assets"]]
        raise RuntimeError(
            f"No asset matching '{pattern}' in {repo} release {tag}. "
            f"Available: {available}"
        )
    dest = DOWNLOAD_DIR / asset["name"]
    return _download_file(asset["browser_download_url"], dest)


# ---------------------------------------------------------------------------
# Extraction helpers
# ---------------------------------------------------------------------------

def _detect_archive_type(archive: Path) -> str | None:
    """Sniff the actual archive format from magic bytes."""
    try:
        with open(archive, "rb") as f:
            header = f.read(512)
    except OSError:
        return None

    if not header:
        return None

    if header[:4] in (b"PK\x03\x04", b"PK\x05\x06"):
        return "zip"
    if header[:2] == b"\x1f\x8b":
        return "tar.gz"
    if header[:6] == b"\xfd7zXZ\x00":
        return "tar.xz"
    if header[:3] == b"BZh":
        return "tar.bz2"
    if header[:6] == b"7z\xbc\xaf\x27\x1c":
        return "7z"
    if len(header) >= 262 and header[257:262] == b"ustar":
        return "tar"

    return None


def _extract(archive: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    name_lower = archive.name.lower()

    detected = _detect_archive_type(archive)

    if detected is None and name_lower.endswith(".zip"):
        _raise_bad_download(archive)

    fmt = detected
    if fmt is None:
        if name_lower.endswith((".tar.gz", ".tgz")):
            fmt = "tar.gz"
        elif name_lower.endswith(".tar.xz"):
            fmt = "tar.xz"
        elif name_lower.endswith(".tar.bz2"):
            fmt = "tar.bz2"
        elif name_lower.endswith(".tar"):
            fmt = "tar"
        elif name_lower.endswith(".7z"):
            fmt = "7z"

    if fmt == "zip":
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(dest)
    elif fmt in ("tar", "tar.gz", "tar.xz", "tar.bz2"):
        with tarfile.open(archive) as tf:
            tf.extractall(dest)
    elif fmt == "7z":
        subprocess.run(["7z", "x", str(archive), f"-o{dest}", "-y"], check=True)
    elif detected is not None:
        shutil.copy2(archive, dest / archive.name)
    else:
        shutil.copy2(archive, dest / archive.name)


def _raise_bad_download(archive: Path) -> None:
    """Give a clear diagnostic when a downloaded file is not a valid archive."""
    size = archive.stat().st_size
    try:
        snippet = archive.read_bytes()[:512]
        looks_html = b"<html" in snippet.lower() or b"<!doctype" in snippet.lower()
    except OSError:
        looks_html = False

    if looks_html:
        raise RuntimeError(
            f"Downloaded file '{archive.name}' is an HTML page, not an archive. "
            f"The server likely returned an error or redirect page. "
            f"Delete '{archive}' and re-run, or check the download URL."
        )
    raise RuntimeError(
        f"Downloaded file '{archive.name}' ({size} bytes) is not a valid "
        f"archive. The file may be corrupted or the server returned "
        f"unexpected content. Delete '{archive}' and re-run."
    )


# ---------------------------------------------------------------------------
# Download all components for a platform
# ---------------------------------------------------------------------------

def download_components(plat: str) -> dict[str, Path]:
    """Download all components and return {component_key: archive_path}."""
    components = WINDOWS_COMPONENTS if plat == "windows" else MACOS_COMPONENTS
    archives: dict[str, Path] = {}

    for key in components:
        comp = COMPONENTS[key]
        plat_cfg = comp[plat]
        log(f"Fetching {comp['name']}...")

        if "github_repo" in comp and "asset_pattern" in plat_cfg:
            archive = _download_github_asset(
                comp["github_repo"],
                plat_cfg["asset_pattern"],
                plat_cfg.get("asset_fallback"),
            )
        elif "download_url" in plat_cfg:
            url = plat_cfg["download_url"]
            fname = url.split("/")[-1]
            if fname == "download":
                fname = url.split("/")[-2]
            archive = _download_file(url, DOWNLOAD_DIR / fname)
        else:
            log(f"  WARNING: no download source for {key}/{plat}, skipping")
            continue

        archives[key] = archive

    return archives


# ---------------------------------------------------------------------------
# Stage components into a clean directory tree
# ---------------------------------------------------------------------------

def _download_vcredist() -> Path:
    """Download the Visual C++ Redistributable installer."""
    log("Fetching Visual C++ Redistributable...")
    return _download_file(VCREDIST_URL, DOWNLOAD_DIR / VCREDIST_FILENAME)


def stage_components(plat: str, archives: dict[str, Path]) -> None:
    if STAGING_DIR.exists():
        shutil.rmtree(STAGING_DIR)
    STAGING_DIR.mkdir(parents=True)

    for key, archive in archives.items():
        comp = COMPONENTS[key]
        plat_cfg = comp[plat]
        dest = STAGING_DIR / key
        log(f"Staging {comp['name']} -> {dest.name}/")

        if plat_cfg.get("is_installer"):
            dest.mkdir(parents=True, exist_ok=True)
            shutil.copy2(archive, dest / archive.name)
        else:
            _extract(archive, dest)
            _flatten_single_subdir(dest)

    if plat == "windows":
        vcredist = _download_vcredist()
        dest = STAGING_DIR / "vcredist"
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(vcredist, dest / VCREDIST_FILENAME)
        log(f"Staged VC++ Redistributable -> vcredist/")


def _flatten_single_subdir(d: Path) -> None:
    """If extracted archive has a single top-level directory, flatten it."""
    children = list(d.iterdir())
    if len(children) == 1 and children[0].is_dir():
        sub = children[0]
        for item in sub.iterdir():
            shutil.move(str(item), str(d / item.name))
        sub.rmdir()


# ---------------------------------------------------------------------------
# Windows installer (Inno Setup)
# ---------------------------------------------------------------------------

def build_windows_installer() -> Path:
    iss_file = ROOT_DIR / "windows" / "installer.iss"
    if not iss_file.exists():
        raise FileNotFoundError(f"Inno Setup script not found: {iss_file}")

    log("Building Windows installer with Inno Setup...")

    log("Generating installer assets...")
    subprocess.run(
        [sys.executable, str(ROOT_DIR / "windows" / "generate_assets.py")],
        check=True,
    )

    iscc = shutil.which("ISCC") or shutil.which("iscc")
    if not iscc:
        candidate = Path("C:/Program Files (x86)/Inno Setup 6/ISCC.exe")
        if candidate.exists():
            iscc = str(candidate)
        else:
            raise RuntimeError(
                "Inno Setup compiler (ISCC) not found. "
                "Install from https://jrsoftware.org/issetup.html"
            )

    subprocess.run(
        [
            iscc,
            str(iss_file),
            f"/DAppVersion={APP_VERSION}",
            f"/DStagingDir={STAGING_DIR}",
            f"/DOutputDir={OUTPUT_DIR}",
        ],
        check=True,
    )

    installer = next(OUTPUT_DIR.glob("*.exe"), None)
    if installer:
        log(f"Windows installer created: {installer}")
    return installer


# ---------------------------------------------------------------------------
# macOS installer (PKG via pkgbuild / productbuild)
# ---------------------------------------------------------------------------

def build_macos_installer() -> Path:
    script = ROOT_DIR / "macos" / "build_macos.sh"
    if not script.exists():
        raise FileNotFoundError(f"macOS build script not found: {script}")

    log("Building macOS installer...")
    subprocess.run(
        ["bash", str(script), str(STAGING_DIR), str(OUTPUT_DIR), APP_VERSION],
        check=True,
    )

    pkg = next(OUTPUT_DIR.glob("*.pkg"), None)
    dmg = next(OUTPUT_DIR.glob("*.dmg"), None)
    result = pkg or dmg
    if result:
        log(f"macOS installer created: {result}")
    return result


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Build Stockfish Chess Bundle installer")
    parser.add_argument(
        "--platform",
        choices=["windows", "macos"],
        default=None,
        help="Target platform (default: auto-detect)",
    )
    parser.add_argument(
        "--download-only",
        action="store_true",
        help="Only download components, do not build installer",
    )
    parser.add_argument(
        "--no-ssl-verify",
        action="store_true",
        help="Disable SSL certificate verification for downloads (not recommended)",
    )
    args = parser.parse_args()

    if args.no_ssl_verify:
        os.environ["SSL_NO_VERIFY"] = "1"

    plat = args.platform
    if not plat:
        system = platform.system().lower()
        plat = {"windows": "windows", "darwin": "macos"}.get(system)
        if not plat:
            parser.error(
                f"Cannot auto-detect platform on {system}. Use --platform."
            )

    log(f"Target platform: {plat}")
    log(f"App: {APP_NAME} v{APP_VERSION}")
    ensure_dirs()

    archives = download_components(plat)
    stage_components(plat, archives)

    if args.download_only:
        log("Download complete. Staged files are in build/staging/")
        return

    if plat == "windows":
        build_windows_installer()
    else:
        build_macos_installer()

    log("Done!")


if __name__ == "__main__":
    main()
