# Copyright (C) 2026 Josh Kennedy
# This file is covered by the GNU General Public License version 2, or, at your option, any later version.
"""toggleX in a real, running Linda: every key of its layer, as somebody types it, with what is said and what beeps."""

import json
import pickle
import time

import pytest
from keySession import ENTRY_TEXT, entryState, waitForEntry
from lindaRig import Session, configFolder, plain
from webSession import startFirefox

pytestmark = pytest.mark.rigSession("x11")

LAYER, ON, OFF, WRONG = (100, 10), (700, 120), (270, 80), (120, 100)
#: The key that starts the layer, by keyboard layout, and the lines for nvda.ini that choose the layout.
LAYOUTS = {
	"desktop": ("Insert", "[keyboard]\nNVDAModifierKeys = 6\nkeyboardLayout = desktop"),
	"laptop": ("Caps_Lock", "[keyboard]\nNVDAModifierKeys = 1\nkeyboardLayout = laptop"),
}
#: Each key, the setting it changes, and its words.
BOOLEAN = {
	"t": ("documentFormatting", "reportTables", "Tables"),
	"h": ("documentFormatting", "reportHeadings", "Headings"),
	"l": ("documentFormatting", "reportLists", "Lists"),
	"c": ("documentFormatting", "reportTableCellCoords", "Cell coordinates"),
	"k": ("documentFormatting", "reportLinks", "Links"),
	"p": ("presentation", "reportObjectPositionInformation", "Position"),
	"u": ("presentation", "reportKeyboardShortcuts", "Shortcuts"),
	"m": ("speech", "autoLanguageSwitching", "Automatic language switching"),
	"r": ("speech", "trustVoiceLanguage", "Trust voice language"),
}
#: Each slot's key as the keyboard names it, and the number toggleX says.
SLOTS = {**{str(n): n for n in range(10)}, "minus": 11, "equal": 12, "grave": 13}

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Toggle page</title></head><body>
<h1>Top of the page</h1><h2>Second part</h2><p>Go to <a href="#end">the end</a> now.</p>
<ul><li>Apples</li><li>Pears</li></ul>
<table><tr><th>Name</th><th>Age</th></tr><tr><td>Ann</td><td>41</td></tr><tr><td>Bob</td><td>52</td></tr></table>
<p id="end">The end.</p></body></html>"""


@pytest.fixture
def start(desktop, tmp_path):
	"""start(...) gives a Session; every one of them is stopped at the end."""
	sessions = []

	def make(config=None, *, layout="desktop", files=None, more="", **options):
		if config is None:
			config = configFolder(tmp_path / f"config{len(sessions)}", files=files, more=LAYOUTS[layout][1] + "\n" + more)
		sessions.append(Session(desktop, tmp_path, config, **options))
		sessions[-1].key = LAYOUTS[layout][0]
		return sessions[-1]
	yield make
	for session in sessions:
		session.close()


def layer(session, key, *, wait=True):
	"""Linda+0 and then the key. The words and the beeps that came of it."""
	mark = session.mark()
	session.press(session.key + "+0")
	session.wait(lambda: LAYER in session.beeps(mark), mark, "the beep that starts the layer")
	# The keyboard is Linda's alone a moment later, as with input help.
	time.sleep(0.2)
	after = session.mark()
	session.press(key)
	if wait:
		session.wait(lambda: session.speech(after) or session.beeps(after), after, f"something for {key}")
	said = session.quiet(after, 0.5)
	return said, session.beeps(after)


def tabTo(session, *words):
	mark = session.mark()
	session.press("Tab")
	return session.heard(*words, since=mark)


def toEntry(session):
	mark = session.mark()
	session.press("Tab", "Tab", "Tab", "Tab")
	session.heard("Name: edit", since=mark)
	assert entryState()[0] == ENTRY_TEXT


@pytest.mark.parametrize("layout", LAYOUTS)
def test_loadsAndItsKeyIsFree(start, layout):
	session = start(layout=layout)
	bound = session.run("""
		import addonHandler, inputCore
		result = {"version": next(a.version for a in addonHandler.getRunningAddons() if a.name == "toggleX"), "keys": [], "category": []}
		for category, scripts in inputCore.manager.getAllGestureMappings().items():
			for name, info in scripts.items():
				for gesture in info.gestures:
					if set(gesture.lower().partition(":")[2].split("+")) == {"nvda", "0"}:
						result["keys"].append([category, name, gesture, info.moduleName])
	""")
	print(layout, bound)
	assert [key[3] for key in bound["keys"]] == ["globalPlugins.toggleX"], "Linda+0 belongs to something else as well"
	mark = session.mark()
	session.press(session.key + "+1", session.key + "+0", session.key + "+1")
	said = session.heard("input help on", "Press a single key afterwards to flip a setting", "input help off", since=mark)
	print(said)
	assert layer(session, "h") == (["Headings"], [OFF])
	assert layer(session, "h") == (["Headings"], [ON])
	session.end()


def test_eachSettingBothWays(start):
	session = start()
	for key, (section, name, words) in BOOLEAN.items():
		before = session.conf(section, name)
		for value in (not before, before):
			said, beeps = layer(session, key)
			assert session.conf(section, name) is value
			assert (said, beeps) == ([words], [ON if value else OFF]), key
			print(f"Linda+0, {key}: {said}, {'the high beep, on' if value else 'the low beep, off'}")
	for key, section, name, words, names in (
		("i", "documentFormatting", "reportLineIndentation", "Indentation", "ReportLineIndentation"),
		("o", "documentFormatting", "reportTableHeaders", "Table headers", "ReportTableHeaders"),
	):
		modes = session.run(f"from config.configFlags import {names} as flags\nresult = {{flag.value: flag.displayString for flag in flags}}")
		print(words, modes)
		before = session.conf(section, name)
		if before == 0:
			said, beeps = layer(session, key)
			assert (said, beeps) == ([f"{words} {modes[str(session.conf(section, name))]}"], [ON])
			print(f"Linda+0, {key}: {said}, on")
		for mode in (1, 2, 3):
			# The mode somebody chose in Linda's settings is the one that comes back.
			session.run(f"import config\nconfig.conf[{section!r}][{name!r}] = {mode}")
			said, beeps = layer(session, key)
			assert (said, beeps, session.conf(section, name)) == ([words], [OFF], 0)
			said, beeps = layer(session, key)
			assert (said, beeps, session.conf(section, name)) == ([f"{words} {modes[str(mode)]}"], [ON], mode)
			print(f"Linda+0, {key}: {said}, on")
	for key, words in (("d", "Dictionary"), ("z", "Text processing")):
		assert layer(session, key) == ([words], [OFF])
		assert layer(session, key) == ([words], [ON])
	session.end()


def test_whatTheSettingsDo(start, desktop):
	"""The difference each setting makes to what is said, in a program and on a page of Firefox."""
	# Keys through linda-keyd: the test's window manager would take Control+Alt and an arrow for itself.
	session = start(more="[speech]\nsymbolLevel = 300", route="kernel")

	def says(text):
		mark = session.mark()
		session.run(f"import ui\nui.message({text!r})")
		return " | ".join(session.quiet(mark, 0.4))
	session.run("""
		from speechDictHandler import definitions, types
		default = next(d for d in definitions._speechDictDefinitions if d.source == types.DictionaryType.DEFAULT)
		default.dictionary.append(types.SpeechDictEntry("Sona", "the Sona desktop"))
	""")
	assert "the Sona desktop" in says("Sona")
	layer(session, "d")
	assert says("Sona") == "Sona"
	layer(session, "d")
	assert "the Sona desktop" in says("Sona")
	processed = says("one (two)")
	assert "left paren" in processed
	layer(session, "z")
	assert says("one (two)") == "one (two)"
	layer(session, "z")
	assert says("one (two)") == processed
	mark = session.mark()
	session.press("Tab", "shift+Tab")
	assert "alt plus p" in session.heard("Press me", "Does nothing", since=mark) + plain(session.quiet(mark))
	layer(session, "u")
	mark = session.mark()
	session.press("Tab", "shift+Tab")
	session.heard("Press me", since=mark)
	assert "alt plus p" not in plain(session.quiet(mark))
	layer(session, "u")
	page = session.folder / "page.html"
	page.write_text(PAGE, encoding="utf-8")
	mark = session.mark()
	startFirefox(desktop, page.as_uri())
	session.heard("Toggle page", since=mark, timeout=60)
	time.sleep(2)

	def reads():
		"""The page from its top to its end, line by line."""
		session.press("control+Home")
		session.quiet(session.mark(), 1)
		mark = session.mark()
		for _ in range(12):
			session.press("Down", gap=0.35)
		return plain(" | ".join(session.quiet(mark, 1)))
	usual = reads()
	print("The page:", usual)
	for key, gone in (("h", "heading"), ("k", "link"), ("l", "list with 2 items"), ("t", "table with 3 rows")):
		assert gone in usual
		layer(session, key)
		without = reads()
		print(f"Without {BOOLEAN[key][2]}:", without)
		assert gone not in without
		layer(session, key)
	assert reads() == usual

	def cell():
		"""The cell under Age for Bob, come to from the left."""
		session.press("control+Home")
		session.quiet(session.mark(), 1)
		session.press("t", "control+alt+Down", "control+alt+Down", gap=0.5)
		session.quiet(session.mark(), 1)
		mark = session.mark()
		session.press("control+alt+Right")
		return plain(" | ".join(session.quiet(mark, 1)))
	assert "age" in (whole := cell()) and "52" in whole and "column 2" in whole
	print("The cell:", whole)
	layer(session, "c")
	assert "column 2" not in (without := cell()) and "age" in without
	print("Without Cell coordinates:", without)
	layer(session, "c")
	layer(session, "o")
	assert "age" not in (without := cell()) and "column 2" in without
	print("Without Table headers:", without)
	layer(session, "o")
	assert cell() == whole
	session.end()


@pytest.mark.parametrize("route", ("x11", "kernel"))
def test_theProgramGetsNoKeyOfTheLayer(start, route):
	"""A key the layer has no use for beeps low, and the program does not get it, nor the keys the layer uses."""
	session = start(route=route)
	toEntry(session)
	for key in ("q", "F7", "x", "Return", "BackSpace", "Left", "shift+b", "h", "h"):
		said, beeps = layer(session, key)
		assert beeps == ([WRONG] if key != "h" else beeps)
		assert not said if key != "h" else said == ["Headings"], f"after {key}, {said} was said"
		assert entryState()[0] == ENTRY_TEXT, f"{key} reached the program"
		assert not session.run("import api\nresult = api.getFocusObject().name != 'Name:'"), "the focus was lost"
	# The layer is left after one key: the next one is the program's.
	session.press("End")
	session.press("x")
	waitForEntry(ENTRY_TEXT + "x")
	session.press("BackSpace")
	waitForEntry(ENTRY_TEXT)
	# Two keys as fast as a person types them.
	mark = session.mark()
	session.press(session.key + "+0", "k", gap=0.0)
	session.wait(lambda: session.speech(mark), mark, "Links")
	assert session.quiet(mark) == ["Links"]
	assert entryState()[0] == ENTRY_TEXT
	session.press("y")
	waitForEntry(ENTRY_TEXT + "y")
	session.end()


@pytest.mark.parametrize("layout, route", (("desktop", "x11"), ("desktop", "kernel"), ("laptop", "x11")))
def test_twiceSendsTheKeyOn(start, layout, route):
	"""Linda+0 twice leaves the layer, and the program gets the key."""
	session = start(layout=layout, route=route)
	toEntry(session)
	session.press("End")
	mark = session.mark()
	session.press(session.key + "+0")
	session.wait(lambda: LAYER in session.beeps(mark), mark, "the beep that starts the layer")
	time.sleep(0.3)
	assert entryState()[0] == ENTRY_TEXT
	session.press(session.key + "+0")
	waitForEntry(ENTRY_TEXT + "0")
	assert session.quiet(mark) in ([], ["0"])
	assert session.beeps(mark) == [LAYER]
	session.press("z")
	deadline = time.monotonic() + 5
	while entryState()[0].lower() != (ENTRY_TEXT + "0z").lower():
		assert time.monotonic() < deadline, entryState()
		time.sleep(0.05)
	session.end()


FACTS = """
import synthDriverHandler
synth = synthDriverHandler.getSynth()
result = {"name": synth.name, **{part: getattr(synth, part) for part in ("voice", "variant", "rate", "pitch", "volume") if synth.isSupported(part)}}
"""


def choose(session, name, **settings):
	"""What somebody does in Linda's Speech settings: another synthesizer, and its voice and the rest."""
	return session.run(f"""
		import synthDriverHandler
		assert synthDriverHandler.setSynth({name!r})
		synth = synthDriverHandler.getSynth()
		wanted = dict({settings!r})
		voices = list(synth.availableVoices)
		variants = list(synth.availableVariants) if synth.isSupported("variant") else []
		if "voice" in wanted:
			wanted["voice"] = voices[wanted["voice"] % len(voices)]
			synthDriverHandler.changeVoice(synth, wanted.pop("voice"))
		if "variant" in wanted and synth.isSupported("variant"):
			synth.variant = variants[wanted.pop("variant") % len(variants)]
		for part, value in wanted.items():
			if synth.isSupported(part):
				setattr(synth, part, value)
		synth.saveSettings()
	""" + FACTS.replace("\n", "\n\t\t"))


def test_slotsWithTwoSynthesizersAndARestart(start):
	"""Two synthesizers with everything a slot holds, saved, changed, and back by one key; and all of it after a restart."""
	# So that only Linda+Control+C saves the settings, and not her end.
	session = start(more="[general]\nsaveConfigurationOnExit = False")
	for key, slot in SLOTS.items():
		if key not in ("1", "2", "3"):
			assert layer(session, key) == (["Empty slot"], []), key
			assert session.conf("toggleX", "activeSlot") == slot
	assert layer(session, "1") == (["Empty slot"], [])
	first = choose(session, "espeak", voice=20, variant=3, rate=35, pitch=62, volume=71)
	assert layer(session, "a")[0] == ["Saved to slot 1"]
	assert layer(session, "2")[0] == ["Empty slot"]
	second = choose(session, "openevv", voice=1, variant=2, rate=55, pitch=40, volume=80)
	assert layer(session, "a")[0] == ["Saved to slot 2"]
	assert layer(session, "3")[0] == ["Empty slot"]
	third = choose(session, "espeak", voice=5, variant=7, rate=70, pitch=30, volume=90)
	assert layer(session, "a")[0] == ["Saved to slot 3"]
	print("Slot 1:", first, "Slot 2:", second, "Slot 3:", third, sep="\n")
	assert len({json.dumps(facts, sort_keys=True) for facts in (first, second, third)}) == 3
	saved = json.loads((session.settings / "toggleX.json").read_text(encoding="utf-8"))
	assert saved == {"1": first, "2": second, "3": third}
	names = {}
	for key, facts in (("1", first), ("2", second), ("3", third), ("2", second), ("1", first), ("1", first)):
		mark = session.mark()
		said, _beeps = layer(session, key)
		assert session.run(FACTS) == facts, key
		spoke = [one for one in session.records(mark) if one["kind"] == "speech"][-1]
		assert {part: spoke.get(part) for part in facts if part != "name"} | {"name": spoke["synth"]} == facts
		names[key] = said
		print(f"Linda+0, {key}: {said}, with {spoke['synth']}, {spoke.get('voice')}")
	# The other keys hold a synthesizer just as well.
	for key, slot in SLOTS.items():
		if key not in ("1", "2", "3"):
			layer(session, key)
			assert layer(session, "a")[0] == [f"Saved to slot {slot}"]
	assert len(json.loads((session.settings / "toggleX.json").read_text(encoding="utf-8"))) == 13
	layer(session, "2")
	for key in ("k", "i", "o", "d", "z"):
		layer(session, key)
	mark = session.mark()
	session.press("Insert+control+c")
	session.heard("configuration saved", since=mark)
	# What is changed after that is not saved.
	layer(session, "h")
	session.end()
	assert list(session.sounds.rglob("*.wav")), "nothing was played"

	again = start(session, app=False)
	assert again.run(FACTS) == second
	assert again.conf("documentFormatting", "reportLinks") is False
	assert again.conf("documentFormatting", "reportHeadings") is True
	assert again.conf("documentFormatting", "reportLineIndentation") == 3
	assert again.conf("documentFormatting", "reportTableHeaders") == 0
	assert again.run("import globalVars\nresult = globalVars.speechDictionaryProcessing") is False
	mark = again.mark()
	again.run("import ui, config\nconfig.conf['speech']['symbolLevel'] = 300\nui.message('one (two)')")
	assert again.quiet(mark) == ["one (two)"], "text processing is not off after the restart"
	# Saving goes to the slot that was the last before the restart.
	assert layer(again, "a")[0] == ["Saved to slot 2"]
	for key, facts in (("1", first), ("3", third), ("2", second)):
		# Without text processing the name is said as it is written, eSpeak and not e Speak.
		assert [name.replace(" ", "") for name in layer(again, key)[0]] == [name.replace(" ", "") for name in names[key]]
		assert again.run(FACTS) == facts
	assert layer(again, "o") == (["Table headers Rows and columns"], [ON])
	assert layer(again, "z")[1] == [ON]
	mark = again.mark()
	again.run("import ui\nui.message('one (two)')")
	assert "left paren" in plain(again.quiet(mark))
	again.end()


def test_profiles(start):
	"""What toggleX changes in a configuration profile comes and goes with it."""
	session = start(more="[speech]\nsymbolLevel = 300")

	def says(text):
		mark = session.mark()
		session.run(f"import ui\nui.message({text!r})")
		return " ".join(session.quiet(mark, 0.4))

	def profile(name):
		session.run(f"import config\nconfig.conf.manualActivateProfile({name!r})")
	session.run("import config\nconfig.conf.createProfile('reading')")
	assert layer(session, "4")[0] == ["Empty slot"]
	assert "left paren" in says("(")
	profile("reading")
	for key in ("z", "d", "h"):
		assert layer(session, key)[1] == [OFF]
	assert layer(session, "5")[0] == ["Empty slot"]
	state = """
		import config, globalVars
		result = [config.conf["toggleX"]["activeSlot"], globalVars.speechDictionaryProcessing, config.conf["documentFormatting"]["reportHeadings"]]
	"""
	assert says("one (two)") == "one (two)"
	assert session.run(state) == [5, False, False]
	profile(None)
	assert "left paren" in says("one (two)")
	assert session.run(state) == [4, True, True]
	profile("reading")
	assert says("one (two)") == "one (two)"
	assert session.run(state) == [5, False, False]
	mark = session.mark()
	session.press("Insert+control+c")
	session.heard("configuration saved", since=mark)
	saved = (session.settings / "profiles" / "reading.ini").read_text(encoding="utf-8")
	print(saved)
	assert "textProcessing = False" in saved and "activeSlot = 5" in saved
	profile(None)
	session.end()


def test_oldSlotsAndSlotsThatCannotBeLoaded(start):
	"""The pickle file of toggleX 0.x is brought over once, and a synthesizer that is not there is said to be."""
	old = {
		1: {"name": "espeak", "voice": "en", "variant": "max", "rate": 41, "volume": 88, "pitch": 52},
		2: {"name": "ibmeci", "voice": "65536", "variant": "1", "rate": 50, "volume": 90, "pitch": 50},
	}
	session = start(files={"switch_synth.pickle": pickle.dumps(old, protocol=2)})
	assert "imported 2 synthesizer slots" in session.log
	assert json.loads((session.settings / "toggleX.json").read_text(encoding="utf-8")) == {str(slot): facts for slot, facts in old.items()}
	assert (session.settings / "switch_synth.pickle").exists()
	said, _beeps = layer(session, "1")
	assert session.run(FACTS) == old[1]
	said, _beeps = layer(session, "2")
	print("A synthesizer Linda does not have:", said)
	assert said == ["Could not load ibmeci"]
	assert session.run("import synthDriverHandler\nresult = synthDriverHandler.getSynth().name") == "espeak"
	session.end(allowed=("ibmeci",))


def test_aBrokenSlotsFileIsKept(start):
	session = start(files={"toggleX.json": "{ this is no JSON"})
	assert (session.settings / "toggleX.json.bad").read_text() == "{ this is no JSON"
	assert layer(session, "1")[0] == ["Empty slot"]
	session.end(allowed=("could not parse",))


def test_theBeepsAsTheySound(start):
	"""The beeps are sound: what Linda would play is written to files, and their pitch is measured there."""
	import array
	import wave

	session = start()
	layer(session, "h")
	layer(session, "h")
	layer(session, "q")
	session.end()
	heard = set()
	for path in sorted(session.sounds.rglob("*.wav")):
		with wave.open(str(path)) as file:
			rate, channels, width, frames = file.getframerate(), file.getnchannels(), file.getsampwidth(), file.readframes(file.getnframes())
		assert width == 2
		samples = array.array("h", frames)[::channels]
		# Stretches of sound, and how often each goes up through zero.
		start_, quiet = None, 0
		for at, sample in enumerate([*samples, *[0] * rate]):
			if abs(sample) > 200:
				start_, quiet = (at if start_ is None else start_), 0
			elif start_ is not None and (quiet := quiet + 1) > rate // 50:
				part = samples[start_:at - quiet]
				ups = sum(1 for one, two in zip(part, part[1:]) if one < 0 <= two)
				if len(part) > rate // 200:
					heard.add((round(ups * rate / len(part)), round(len(part) * 1000 / rate)))
				start_, quiet = None, 0
	print("Pitch and length of each stretch of sound:", sorted(heard))
	for hz, length in (ON, OFF, WRONG):
		assert any(abs(pitch - hz) < hz * 0.12 and abs(time_ - length) < 40 for pitch, time_ in heard), f"no beep of {hz} Hz and {length} ms in {sorted(heard)}"
