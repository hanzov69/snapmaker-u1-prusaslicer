# Install in PrusaSlicer 2

Tested by slicing every print profile with PrusaSlicer 2.9.7 on macOS, from the command line. Older versions were not tried.

PrusaSlicer 2 takes the presets as a config bundle, one `.ini` file.

## 1. Download

Get `Snapmaker-U1-PrusaSlicer2-<version>.ini` from the [latest release](../../../releases/latest).

## 2. Import

In PrusaSlicer, choose **File**, **Import**, **Import Config Bundle** and pick the file.

## 3. Choose the printer

Five printers are added. Pick the one for the nozzles you have:

| printer | nozzle |
|---|---|
| Snapmaker U1 0.4 | 0.4 mm, stainless or hardened |
| Snapmaker U1 0.4 High Flow | 0.4 mm high flow |
| Snapmaker U1 0.2 | 0.2 mm |
| Snapmaker U1 0.6 | 0.6 mm |
| Snapmaker U1 0.8 | 0.8 mm |

Each printer shows the print profiles and the filaments made for its nozzle. A filament is named with the
nozzle size, such as "Generic PLA @U1 0.4".

All four toolheads of a printer have the same nozzle. For a mix of nozzles, copy a printer and change the
nozzle diameter of each extruder in **Printer Settings**.

## Update

Import the new file. PrusaSlicer replaces the presets of the same name. A preset you changed and saved
under your own name stays.

## Remove

Delete the presets in PrusaSlicer, one at a time.

## Differences from the PrusaSlicer 3 presets

- A filament's pressure advance is sent as `SET_PRESSURE_ADVANCE` in its start G-code.
- There is one preset for each filament and nozzle size, because PrusaSlicer 2 cannot change a preset's
  values by nozzle.
