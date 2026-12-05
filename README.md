# Snapmaker U1 presets for PrusaSlicer

Printer, print and filament presets for the Snapmaker U1, for PrusaSlicer 3 and PrusaSlicer 2.

They are converted from the U1 profiles in Snapmaker Orca, with the start, end and tool-change G-code
rewritten in PrusaSlicer's syntax. This is a community project. Snapmaker and Prusa Research have nothing to do with it.

> [!WARNING]
> These presets slice correctly in both slicers, and the G-code has been read against Snapmaker Orca's.
> **Nobody has reported a print made with them yet.** Watch the first print, and compare a sliced file
> with one from Snapmaker Orca before you trust a long job.

## What you get

| | |
|---|---|
| Printer | Snapmaker U1, four toolheads, 270 × 270 × 270 mm |
| Nozzles | 0.2, 0.4, 0.6 and 0.8 mm hardened steel, 0.4 mm stainless steel, 0.4 mm high flow |
| Print profiles | 18, from 0.08 mm to 0.40 mm layers, the same set Snapmaker Orca has |
| Filaments | 48: Generic, Snapmaker and Polymaker PLA, PETG, ABS, ASA, TPU, PA, PC, PVA and their filled variants |

A filament is offered only for the nozzle sizes Snapmaker has a profile for. The 0.2 mm nozzle has 21 filaments.

## Install

Installing the presets is two steps in PrusaSlicer 3: add the presets, then add a U1 to your printers.
The second step is easy to miss.

- [PrusaSlicer 3](docs/prusaslicer3.md)
- [PrusaSlicer 2](docs/prusaslicer2.md)

Download the files from the [latest release](../../releases/latest).

## Things to know

**Top cover or no top cover.** The presets are the same for both. Snapmaker Orca has one U1 printer and
no separate profile for a covered machine, and neither does this. What changes is the chamber: the start
G-code keeps it warm for ABS, ASA, PA and PC, and cools it for every other filament, by the type of the
first filament the print uses. Print ABS, ASA, PA and PC with the top cover on.

**Chamber cooling is chosen for you.** Snapmaker Orca asks for a chamber cooling mode when you send a print.
PrusaSlicer has no such question, so the choice above is made from the filament type. To change it, edit
the `SET_PURIFIER_MODE` lines at the top of the start G-code.

**The side fan.** For PLA and TPU the layer-change G-code switches the side fan to 70 % from the second
layer, as Snapmaker's filament profiles ask. It looks at the first filament of the print only.

**The build plate.** The presets are for the textured PEI plate. Snapmaker Orca lowers the nozzle by
0.07 mm for the smooth high-temperature plate and the graphic-effect plate, and these presets do not.

**Pressure advance.** A filament sends a pressure advance only where Snapmaker's profile switches it on.
For the others the printer keeps the value its own flow calibration found.

**Stainless and hardened 0.4 mm nozzles** use the same settings. Stainless is the one the presets start with,
because it is what a new printer has, and a printer cannot tell which of the two is fitted. A filament with carbon or glass fibre is
marked as abrasive. Do not print it with the stainless nozzle.

**High flow.** The 0.4 mm high-flow nozzle uses the faster values Snapmaker ships: the speeds of
"0.20mm Standard", and the flow limits of the Snapmaker filaments that have them. Other filaments print
at their standard flow limit.

**A warning in the slicer's log.** PrusaSlicer writes "invalid toolchange (TIMELAPSE_TAKE_FRAME)" while it
reads the G-code it made. The printer's `TIMELAPSE_…` commands start with a T, and PrusaSlicer's own reader
takes them for a tool change. The G-code is correct.

**What is not converted.** Ironing, fuzzy skin, and Orca settings PrusaSlicer has no setting for, such
as the "by object" tool-change height, scarf seams and filament-specific retraction.

## Prusa Connect

The presets name the printer model `U1`, which is what PrusaSlicer 3 matches against the printer list of a
Prusa Connect server. See the [PrusaSlicer 3 page](docs/prusaslicer3.md#prusa-connect).

## Build it yourself

You need Python 3 and Snapmaker Orca installed.

```sh
python3 tools/convert.py                      # reads Snapmaker Orca from /Applications
python3 tools/convert.py /path/to/profiles/Snapmaker
```

It writes the PrusaSlicer 3 source to `prusaslicer3/src/`, and both downloads to `dist/`. The G-code is in
`gcode/`, written by hand. Everything else comes from Orca's profiles.

## Licence

AGPL-3.0, the licence of the profiles these are converted from. See [NOTICE.md](NOTICE.md).
