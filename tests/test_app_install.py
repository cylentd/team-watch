"""Team Watch installs to a phone's home screen: the page links its web app manifest and the iOS tags,
and the manifest names the icons an install needs.

Oracle: Chrome's install criteria ask for 192 and 512 pixel icons named in the manifest, and the
manifest only counts once the page links it. The title and icon paths come from the spec, not the code.
"""
import json
import pathlib

import pytest
from PIL import Image

import build

ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "manifest.webmanifest").read_text(encoding="utf-8"))


def test_the_page_head_links_the_manifest():
    assert '<link rel="manifest" href="manifest.webmanifest">' in build.document_head()


def test_the_page_head_names_the_home_screen_app():
    assert '<meta name="apple-mobile-web-app-title" content="Team Watch">' in build.document_head()


def test_the_manifest_declares_the_192_and_512_icons():
    assert {"192x192", "512x512"} <= {icon["sizes"] for icon in MANIFEST["icons"]}


@pytest.mark.parametrize("icon", MANIFEST["icons"], ids=lambda i: i["sizes"])
def test_each_manifest_icon_is_a_file_of_its_declared_size(icon):
    width, height = Image.open(ROOT / icon["src"]).size

    assert f"{width}x{height}" == icon["sizes"]
