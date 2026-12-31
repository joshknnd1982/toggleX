# toggleX for Linda, on Sona Linux

toggleX changes common settings of the screen reader with two keys, and switches between saved synthesizers. This is the same
add-on that runs in NVDA on Windows. Linda, the screen reader of Sona Linux, is NVDA's own source brought to Linux.

## Put it into Linda

1. Install the package `togglex-linda`.
2. Open the applications menu and start "Add toggleX to Linda". A small window says what was done. Press Enter to close it.
3. Restart Linda: press Linda+Q, choose Restart, and press Enter.

In a terminal, `togglex-linda-setup` does the same as the menu entry, and says it there.

After an update of the package, do steps 2 and 3 again. An add-on belongs to one person, so everybody who uses the computer
does this for themselves.

## Use it

The Linda key is Insert, or Caps Lock where you chose it. Press Linda+0. You hear a short, low click. Then press one more key,
without Linda.

These keys turn something on or off. A high beep is on, a low beep is off.

- H: headings
- K: links
- L: lists
- T: tables
- C: cell coordinates
- O: table headers
- I: line indentation
- P: position, such as 2 of 5
- U: shortcut keys
- M: automatic language switching
- R: trust voice language
- D: speech dictionaries
- Z: all processing of text, symbols and dictionaries together

Line indentation and table headers have more than one way to be on. toggleX comes back to the way you chose in Linda's settings,
and says which it is.

These keys load a saved synthesizer, with its voice, variant, rate, pitch and volume: 1 to 9, 0, minus, equals, and grave, the
key left of 1. To save one, set up the synthesizer in Linda's settings. Press Linda+0 and the slot's key, which says "Empty
slot" the first time. Then press Linda+0 and A.

Any other key beeps very low and does nothing. Linda+0 twice sends the key on to the program.

Linda+Control+C saves the settings with the rest of Linda's. The slots are saved at once. Linda's add-on store opens the whole
guide, under Help for toggleX.

## Take it out

Start "Add toggleX to Linda" again, press Tab to come to "Take toggleX out of Linda", and press Space. Or run
`togglex-linda-setup --remove`. Your saved synthesizers stay in the file `toggleX.json` in `~/.config/linda`.

A toggleX that you put into Linda in another way is not touched without asking. If you say yes, the copy that was there is kept
in another folder, and the message says where.

## What is different from Windows

- Settings are in `~/.config/linda`. You can copy `toggleX.json` there from NVDA on Windows, and also `switch_synth.pickle` of
  toggleX 0.x, which is brought over once.
- A saved slot needs a synthesizer Linda has. For another one, such as an Eloquence of Windows, toggleX says "Could not load"
  and its name. Save the slot again with one of Linda's.
- The keys are the same. While toggleX waits for the second key, Linda keeps the whole keyboard to herself, so that no program
  gets that key. On Windows NVDA does this by itself.

## What was tested, and what was not

Every key was pressed in a real Linda on a desktop without a screen, and what she said was written down, with the desktop and
the laptop layout. eSpeak NG and OpenEVV were the synthesizers. The small window was tested with Linda and with Orca.

Not tested: a computer with real loudspeakers, a braille display, and synthesizers that do not come with Linda.

## Who made it

toggleX was written by Tyler Spivey and Erion, and is maintained by Josh Kennedy, who also brought it to Linda. It is free
software under the GNU General Public License, version 2.
