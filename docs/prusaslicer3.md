# Install in PrusaSlicer 3

Tested with PrusaSlicer 3.0.0-alpha15 on macOS. PrusaSlicer 3 is still an alpha, and its preset format may change.

PrusaSlicer 3 takes presets from "sources". This adds one more source from a zip file on your computer.

## 1. Download

Get `snapmaker-u1-prusaslicer3-<version>.zip` from the [latest release](../../../releases/latest).
Keep the file where it will stay, such as your Documents folder. PrusaSlicer remembers where it was.

## 2. Add the source

Quit PrusaSlicer, then run these two commands in a terminal. Change the path to where you saved the zip.

macOS:

```sh
# the PrusaSlicer 3 app; an alpha is named like PrusaSlicer-3.0.0-alpha15.app
PS="/Applications/PrusaSlicer-3.0.0-alpha15.app/Contents/MacOS/PrusaSlicer"
"$PS" --preset-update-add-local ~/Documents/snapmaker-u1-prusaslicer3-0.2.1.zip
"$PS" --preset-update
```

On Windows and Linux, run the same two options with PrusaSlicer 3's own program. They were not tested there.

The first command prints the list of sources, with "Snapmaker U1 (community)" in it. The second installs
the presets, and also any update Prusa has published for its own.

## 3. Choose the printer

Start PrusaSlicer. "Snapmaker U1" is a printer of the vendor Snapmaker. Choose the nozzle each toolhead
has: 0.4 Stainless is what a new printer comes with, and it is the one the presets start with.

## Update

Download the new zip and run the two commands again with the new file name.

## Remove

```sh
"$PS" --preset-update-sources                 # find the uuid of "Snapmaker U1 (community)"
"$PS" --preset-update-remove-local <uuid>
```

## Prusa Connect

PrusaSlicer 3 matches a printer of a Prusa Connect server to a preset by the `model` and `base_model` the
server reports. These presets answer to `U1` for both.

- PrusaSlicer reads the nozzle of each toolhead from the server: its size, whether it is a high-flow one and
  whether it is hardened. A 0.4 mm nozzle is read as stainless unless the server says it is hardened.
- With these presets installed and a server that reports `U1`, the printer is matched and the warning icon
  in the Printers sidebar goes away.
- Without them, PrusaSlicer says the server "did not provide the printer model". That text is also shown
  when the server did provide it and no preset matches
  ([PrusaSlicer#16386](https://github.com/prusa3d/PrusaSlicer/issues/16386)).
- A Prusa Connect Local server reports no model for a printer that is not a Prusa printer today
  ([prusa-connect#184](https://github.com/prusa3d/prusa-connect/issues/184)).
