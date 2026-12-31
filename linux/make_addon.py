#!/usr/bin/env python3
# Copyright (C) 2026 Josh Kennedy
# This file is covered by the GNU General Public License version 2, or, at your option, any later version.
"""Lays out toggleX as an add-on for Linda, the screen reader of Sona Linux, which is NVDA's own source brought to Linux.

  python3 linux/make_addon.py OUT

OUT becomes the add-on's folder. The program is the one for Windows, not changed. The manifest gets the line
"platforms = windows, linux", which Linda needs to load an add-on, and the manifest and the user's guide say Linda where they
mean the screen reader it is in, and what is different there.
"""

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLATFORMS = "platforms = windows, linux"
#: What stands in the guide in the place of its section about versions of NVDA.
REQUIREMENTS = """<h2>In Linda, on Sona Linux</h2>

<p>This is toggleX for Linda, the screen reader of Sona Linux. Linda is NVDA's own source, brought to Linux, and toggleX is the
same add-on that runs in NVDA on Windows, with the same commands. The Linda key is Insert, or Caps Lock where you chose it.</p>

<p>The slots are in the file <code>toggleX.json</code> in <code>~/.config/linda</code>. You can copy that file from NVDA on
Windows. A slot works where Linda has the synthesizer it was saved with, such as eSpeak NG. For any other, toggleX says that it
could not load it, and the slot can be saved again with a synthesizer of Linda's.</p>

<p>toggleX comes as a package. <code>togglex-linda-setup</code>, or the entry "Add toggleX to Linda" in the applications menu,
puts it into Linda, updates it and takes it out again.</p>

"""


def replaceOnce(text, old, new):
	if text.count(old) != 1:
		sys.exit(f"Expected this once, and found it {text.count(old)} times: {old!r}")
	return text.replace(old, new)


def forLinda(text):
	"""The screen reader by its name, with the article that goes with it."""
	return re.sub(r"\bNVDA\b", "Linda", re.sub(r"\b([Aa])n NVDA\b", r"\1 Linda", text))


def manifest(text):
	version = re.search(r"^version = .*$", text, re.MULTILINE)
	if version is None or re.search(r"^platforms\s*=", text, re.MULTILINE):
		sys.exit("The manifest has no line that begins with: version =, or it names platforms already.")
	text = replaceOnce(text, version[0], version[0] + "\n" + PLATFORMS)
	before, start, description = text.partition('description = """')
	if not start:
		sys.exit("The manifest has no description in three quotes.")
	return before + start + forLinda(description)


def guide(text):
	before, start, rest = text.partition("<h2>Requirements</h2>")
	_requirements, authors, rest = rest.partition("<h2>Authors</h2>")
	if not start or not authors:
		sys.exit("The guide has no sections Requirements and Authors.")
	return forLinda(before) + REQUIREMENTS + authors + rest


def make(out):
	shutil.copytree(ROOT / "addon", out, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
	for path, change in ((out / "manifest.ini", manifest), (out / "doc" / "en" / "readme.html", guide)):
		text = path.read_text(encoding="utf-8")
		path.chmod(0o644)
		path.write_text(change(text), encoding="utf-8", newline="\n")


if __name__ == "__main__":
	if len(sys.argv) != 2:
		sys.exit("usage: make_addon.py OUT")
	make(Path(sys.argv[1]))
