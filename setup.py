import os
import re
import sys

from setuptools import setup

HERE = os.path.abspath(os.path.dirname(__file__))

# extras_require is derived from the same manifests that produce
# aaa_requirements.txt, so the wheel and the requirements file cannot disagree.
sys.path.insert(0, os.path.join(HERE, "scripts"))
from sync_requirements import compute_extras  # noqa: E402

# Path fragments that are excluded from the wheel.
# three.js ships docs/examples/manual that are not needed at runtime.
# static/description contains large GIFs/PNGs only used by the Odoo app store.
EXCLUDE_DIR_FRAGMENTS = [
    os.path.join("three.js", "manual"),
    os.path.join("three.js", "examples"),
    os.path.join("three.js", "test"),
    os.path.join("three.js", "docs"),
    os.path.join("three.js", "editor"),
    os.path.join("three.js", "utils"),
    os.path.join("three.js", "src"),
    os.path.join("three.js", "files"),
    os.path.join("static", "description"),
]

# Modules that live in the repository but are deliberately not published.
#
# plm_demo is an evaluation artefact: its own manifest says not to install it on
# a production database, which is what a pip install is for. It also carries ~5
# MB of CAD payload that every installation would drag along. It stays available
# where evaluation actually happens — a git clone and the Docker -demo tags.
#
# qt_views is local experimental work, never committed; excluding it keeps a
# local `python -m build` producing the same distribution as CI does.
EXCLUDE_ADDONS = {
    "plm_demo",
    "qt_views",
}

ASSET_EXTENSIONS = {
    ".xml", ".csv", ".po", ".pot",
    ".png", ".gif", ".jpg", ".jpeg", ".svg", ".ico",
    ".scss", ".css", ".js", ".ts", ".html", ".json",
    ".ttf", ".woff", ".woff2", ".eot", ".map",
    ".hdr",  # the environments of the 3D viewer
}


def get_version():
    manifest = os.path.join(HERE, "plm", "__manifest__.py")
    with open(manifest) as f:
        content = f.read()
    match = re.search(r'"version"\s*:\s*"([^"]+)"', content)
    return match.group(1)


def get_addons():
    addons = []
    for item in sorted(os.listdir(HERE)):
        path = os.path.join(HERE, item)
        if (
            os.path.isdir(path)
            and os.path.exists(os.path.join(path, "__manifest__.py"))
            and not item.startswith(".")
            and item not in EXCLUDE_ADDONS
        ):
            addons.append(item)
    return addons


def _is_excluded(abs_path):
    for fragment in EXCLUDE_DIR_FRAGMENTS:
        if fragment in abs_path:
            return True
    return False


def build_package_info(addons):
    packages = []
    package_dir = {}
    package_data = {}

    for addon in addons:
        addon_abs = os.path.join(HERE, addon)
        root_pkg = "odoo.addons.{}".format(addon)

        # Register all Python sub-packages (dirs with __init__.py)
        for root, dirs, files in os.walk(addon_abs):
            dirs[:] = sorted(
                d for d in dirs if not d.startswith(".") and d != "__pycache__"
            )
            rel_from_addon = os.path.relpath(root, addon_abs)
            rel_from_repo = os.path.relpath(root, HERE)

            if rel_from_addon == ".":
                pkg = root_pkg
            elif "__init__.py" not in files:
                continue
            else:
                pkg = "odoo.addons.{}.{}".format(
                    addon, rel_from_addon.replace(os.sep, ".")
                )
            packages.append(pkg)
            package_dir[pkg] = rel_from_repo

        # Collect all asset files for this addon, attached to the root package.
        # Paths are relative to the addon root directory.
        assets = []
        for root, dirs, files in os.walk(addon_abs):
            dirs[:] = sorted(
                d for d in dirs if not d.startswith(".") and d != "__pycache__"
            )
            if _is_excluded(root):
                dirs.clear()
                continue
            # The upgrade scripts live in directories named after a version,
            # which are not python packages: they are shipped as data, or Odoo
            # would update a database without running them.
            is_upgrade = os.path.relpath(root, addon_abs).split(os.sep)[0] == "upgrades"
            for fname in files:
                ext = os.path.splitext(fname)[1].lower()
                if ext in ASSET_EXTENSIONS or (is_upgrade and ext == ".py"):
                    rel = os.path.relpath(os.path.join(root, fname), addon_abs)
                    assets.append(rel)

        if assets:
            package_data[root_pkg] = assets

    return packages, package_dir, package_data


addons = get_addons()
packages, package_dir, package_data = build_package_info(addons)

setup(
    name="odooplm",
    version=get_version(),
    description="OdooPLM — Product Lifecycle Management suite for Odoo 20",
    long_description=open(os.path.join(HERE, "README.md")).read(),
    long_description_content_type="text/markdown",
    author="OmniaSolutions",
    author_email="info@omniasolutions.eu",
    url="https://odooplm.omniasolutions.website",
    project_urls={
        "Source": "https://github.com/OmniaGit/odooplm",
        "Documentation": "https://odooplm.omniasolutions.website",
        "Bug Tracker": "https://github.com/OmniaGit/odooplm/issues",
        "Docker images": "https://github.com/OmniaGit/DockerOdooPLM",
    },
    # The distribution bundles every module of the suite: plm and the six
    # modules of the Enterprise bridges are LGPL-3, the others are AGPL-3. The
    # SPDX `AND` says exactly that — both licences apply, to different parts — instead of flattening the
    # aggregate to the stricter one and hiding the LGPL core from the metadata.
    # Per-module licensing is declared in each __manifest__.py; LICENSING.md
    # maps the whole suite.
    #
    # PEP 639 forbids `License ::` classifiers next to a license expression:
    # setuptools raises InvalidConfigError if both are present, so the AGPL
    # classifier that used to sit below is gone on purpose, not by oversight.
    license_expression="AGPL-3.0-or-later AND LGPL-3.0-or-later",
    license_files=["LICENSE", "LICENSES/*.txt"],
    classifiers=[
        "Programming Language :: Python :: 3",
        # no "Framework :: Odoo :: 20.0" classifier exists yet, and PyPI refuses
        # an upload that declares an unknown one: switch when it is published
        "Framework :: Odoo",
        "Topic :: Office/Business",
        "Intended Audience :: Manufacturing",
    ],
    python_requires=">=3.11",
    install_requires=[
        "odoo>=20.0,<21.0",
    ],
    extras_require=compute_extras(HERE),
    packages=packages,
    package_dir=package_dir,
    package_data=package_data,
    include_package_data=False,
)
