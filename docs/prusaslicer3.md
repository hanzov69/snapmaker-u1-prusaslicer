# Install in PrusaSlicer 3

Tested with PrusaSlicer 3.0.0-alpha15 on macOS, and installed once on Windows. PrusaSlicer 3 is still an alpha, and its preset format and its dialogs may change.

PrusaSlicer 3 takes presets from "sources". This adds one more source from a zip file on your computer.

## 1. Download

Get `snapmaker-u1-prusaslicer3-<version>.zip` from the [latest release](../../../releases/latest).
Keep the file where it will stay, such as your Documents folder. PrusaSlicer remembers where it was.

## 2. Add the source

There are two ways. Both end with the same presets installed.

### In PrusaSlicer

1. Open **Preset sources & updates**.
2. Under **Local sources**, click **Add ZIP** and pick the file you downloaded.
3. Apply the change the dialog then offers, which installs the new vendor Snapmaker.

This is how it was installed on Windows.

### From a terminal

Quit PrusaSlicer, then run these two commands. Change the path to where you saved the zip.

macOS:

```sh
# the PrusaSlicer 3 app; an alpha is named like PrusaSlicer-3.0.0-alpha15.app
PS="/Applications/PrusaSlicer-3.0.0-alpha15.app/Contents/MacOS/PrusaSlicer"
"$PS" --preset-update-add-local ~/Documents/snapmaker-u1-prusaslicer3-0.2.1.zip
"$PS" --preset-update
```

The first command prints the list of sources, with "Snapmaker U1 (community)" in it. The second installs
the presets, and also any update Prusa has published for its own.

Both commands print two errors about `coreone_bed.stl`. They come from PrusaSlicer's own presets and
appear without these presets too. Nothing is wrong.

## 3. Add the printer

Installing the presets does not put a U1 in your list of printers. PrusaSlicer 3 lists the printers you
have set up, and the preset menu only offers presets for the printer that is selected. So add a U1:

1. Open the printer settings, the dialog that lists your printers with the filters **All**, **Local**
   and **Connect**.
2. Click **Add printer** at the bottom of the list.
3. In **Choose a printer**, pick the vendor **Snapmaker**, then **Snapmaker U1**.
4. Give the printer a name and set the nozzle of each of the four toolheads. 0.4 Stainless is what a
   new printer comes with. **Add Connection** is optional.
5. Click **Save**, then select the new printer in the list.

The preset menu now offers the U1's print profiles and filaments.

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

### When the server reports the model

The U1 from the server is matched to these presets on its own. You do not need to add a printer by hand.
PrusaSlicer reads the nozzle of each toolhead from the server: its size, whether it is a high-flow one and
whether it is hardened. A 0.4 mm nozzle is read as stainless unless the server says it is hardened.

### When the server does not report the model

A Prusa Connect Local server reports no model for a printer that is not a Prusa printer today
([prusa-connect#184](https://github.com/prusa3d/prusa-connect/issues/184)). PrusaSlicer then shows a
warning icon on the printer and says the server "did not provide the printer model".

Selecting such a printer does not change the preset. If a Prusa printer was selected before, you stay on
its preset, and the preset menu offers nothing for the U1. To print on it with the U1 presets:

1. Add a U1 as a local printer, as in [step 3](#3-add-the-printer), and select it.
2. Then select the U1 from the server. PrusaSlicer keeps the U1 preset.

You set the nozzles yourself on the local printer in this case, because the server reports none of it to
the slicer without the model.

PrusaSlicer shows the same warning text when the server did report the model and no installed preset
matches it ([PrusaSlicer#16386](https://github.com/prusa3d/PrusaSlicer/issues/16386)). Installing these
presets clears that case.
