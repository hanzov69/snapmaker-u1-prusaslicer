#!/usr/bin/env python3
"""Builds the Snapmaker U1 presets for PrusaSlicer 3 and PrusaSlicer 2 from
the U1 profiles that ship with Snapmaker Orca.

    python3 tools/convert.py [path to Snapmaker Orca's profiles/Snapmaker folder]

It writes:
    prusaslicer3/src/           the vendor bundle PrusaSlicer 3 loads
    dist/snapmaker-u1-prusaslicer3-<version>.zip   that bundle as a local preset source
    dist/Snapmaker-U1-PrusaSlicer2-<version>.ini   a config bundle for PrusaSlicer 2

The G-code in gcode/ is written by hand in PrusaSlicer's placeholder syntax.
Everything else is read from Orca's profiles, so a new Orca release is taken
in by running this again.
"""
import base64
import glob
import hashlib
import io
import json
import os
import re
import shutil
import sys
import zipfile

VERSION = "0.2.0"
MIN_SLICER = "3.0.0-alpha14"
VENDOR = "Snapmaker"
SOURCE_ID = "snapmaker-u1-community"
MODEL = "U1"

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORCA = sys.argv[1] if len(sys.argv) > 1 else "/Applications/Snapmaker Orca.app/Contents/Resources/profiles/Snapmaker"

NOZZLES = ["0.2", "0.4", "0.6", "0.8"]

# The tools a U1 head can carry. Orca ships the 0.4 as stainless steel and the
# other sizes as hardened steel; a hardened 0.4 and a high-flow 0.4 are sold
# separately. The first is what a new printer has.
TOOLS = [
    # id, name, diameter, high flow, hardened
    ("0.4SS", "0.4 Stainless", "0.4", False, False),
    ("0.4", "0.4 Hardened", "0.4", False, True),
    ("0.4HF", "0.4 High Flow", "0.4", True, False),
    ("0.2", "0.2 Hardened", "0.2", False, True),
    ("0.6", "0.6 Hardened", "0.6", False, True),
    ("0.8", "0.8 Hardened", "0.8", False, True),
]

# Filament types that are printed with the chamber kept warm. The start
# G-code names the same list.
WARM_TYPES = ("ABS", "ASA", "PA", "PA-CF", "PA-GF", "PC", "PPA", "PPS")


# ── Orca's profiles ───────────────────────────────────────────────────

def raw(kind, name):
    with open(os.path.join(ORCA, kind, name + ".json"), encoding="utf-8-sig") as f:
        return json.load(f)


def load(kind, name):
    """One profile with everything it inherits."""
    data = raw(kind, name)
    parent = data.get("inherits")
    base = load(kind, parent) if parent and os.path.exists(os.path.join(ORCA, kind, parent + ".json")) else {}
    base.update(data)
    return base


def pick(value, index=0):
    """Orca writes a setting as text or as a list. A list of two is the
    value for a standard nozzle and the value for a high-flow one."""
    if isinstance(value, list):
        if not value:
            return None
        value = value[index] if index < len(value) else value[0]
    return None if value in (None, "nil") else str(value)


def num(text):
    number = float(text)
    return int(number) if number == int(number) else number


# ── Print profiles ────────────────────────────────────────────────────

# What a print profile holds before Orca's values are laid over it: the
# settings Orca has no word for.
PRINT_BASE = {
    "bridge_flow_ratio": 1, "brim_separation": 0.1, "dont_support_bridges": 0,
    "enable_dynamic_overhang_speeds": 1, "first_layer_acceleration_over_raft": 0, "first_layer_speed_over_raft": 30,
    "gap_fill_enabled": 1, "infill_anchor": 2.5, "infill_anchor_max": 12, "infill_every_layers": 1,
    "max_volumetric_extrusion_rate_slope_negative": 0, "max_volumetric_extrusion_rate_slope_positive": 0,
    "max_volumetric_speed": 0, "min_bead_width": "85%", "min_feature_size": "25%", "overhangs": 1,
    "raft_contact_distance": 0.15, "raft_expansion": 1.5, "raft_first_layer_density": "90%",
    "raft_first_layer_expansion": 3, "seam_position": "aligned", "over_bridge_speed": "50%",
    "support_material": "enforcers_only", "support_material_angle": 0, "support_material_buildplate_only": 0,
    "support_material_closing_radius": 2, "support_material_enforce_layers": 0, "support_material_extruder": 0,
    "support_material_interface_contact_loops": 0, "support_material_interface_extruder": 0,
    "support_material_interface_pattern": "auto", "support_material_pattern": "rectilinear",
    "support_material_style": "organic", "support_material_synchronize_layers": 0, "support_material_with_sheath": 0,
    "support_tree_angle": 45, "support_tree_angle_slow": 25, "support_tree_branch_diameter": 2,
    "support_tree_branch_diameter_angle": 5, "support_tree_branch_diameter_double_wall": 8,
    "support_tree_branch_distance": 1, "support_tree_tip_diameter": 0.8, "support_tree_top_rate": "30%",
    "thick_bridges": 0, "travel_speed_z": 12, "wipe_tower_extra_flow": "100%",
    "arc_fitting": "disabled", "external_perimeters_first": 0, "extra_perimeters": 0, "gcode_comments": 0,
    "gcode_label_objects": "firmware", "infill_extruder": 1, "infill_first": 0, "ironing": 0,
    "min_skirt_length": 4, "perimeter_extruder": 1, "solid_infill_extruder": 1,
    "single_extruder_multi_material_priming": 0, "slice_closing_radius": 0.049, "solid_infill_every_layers": 0,
    "output_filename_format": "{input_filename_base}_{layer_height}mm_{printing_filament_types}_{printer_model}_{print_time}.gcode",
}

# Orca's name, PrusaSlicer's name.
PRINT_SAME = {
    "layer_height": "layer_height", "initial_layer_print_height": "first_layer_height",
    "wall_loops": "perimeters", "top_shell_layers": "top_solid_layers", "bottom_shell_layers": "bottom_solid_layers",
    "top_shell_thickness": "top_solid_min_thickness", "bottom_shell_thickness": "bottom_solid_min_thickness",
    "sparse_infill_density": "fill_density", "infill_direction": "fill_angle", "infill_wall_overlap": "infill_overlap",
    "line_width": "extrusion_width", "initial_layer_line_width": "first_layer_extrusion_width",
    "inner_wall_line_width": "perimeter_extrusion_width", "outer_wall_line_width": "external_perimeter_extrusion_width",
    "sparse_infill_line_width": "infill_extrusion_width", "internal_solid_infill_line_width": "solid_infill_extrusion_width",
    "top_surface_line_width": "top_infill_extrusion_width", "support_line_width": "support_material_extrusion_width",
    "inner_wall_speed": "perimeter_speed", "outer_wall_speed": "external_perimeter_speed",
    "sparse_infill_speed": "infill_speed", "internal_solid_infill_speed": "solid_infill_speed",
    "top_surface_speed": "top_solid_infill_speed", "gap_infill_speed": "gap_fill_speed",
    "support_speed": "support_material_speed", "support_interface_speed": "support_material_interface_speed",
    "bridge_speed": "bridge_speed", "travel_speed": "travel_speed", "initial_layer_speed": "first_layer_speed",
    "default_acceleration": "default_acceleration", "outer_wall_acceleration": "external_perimeter_acceleration",
    "inner_wall_acceleration": "perimeter_acceleration", "top_surface_acceleration": "top_solid_infill_acceleration",
    "initial_layer_acceleration": "first_layer_acceleration", "elefant_foot_compensation": "elefant_foot_compensation",
    "brim_object_gap": "brim_separation", "skirt_loops": "skirts", "skirt_distance": "skirt_distance",
    "skirt_height": "skirt_height", "support_threshold_angle": "support_material_threshold",
    "support_top_z_distance": "support_material_contact_distance",
    "support_bottom_z_distance": "support_material_bottom_contact_distance",
    "support_object_xy_distance": "support_material_xy_spacing",
    "support_interface_top_layers": "support_material_interface_layers",
    "support_interface_bottom_layers": "support_material_bottom_interface_layers",
    "support_interface_spacing": "support_material_interface_spacing",
    "support_base_pattern_spacing": "support_material_spacing", "resolution": "gcode_resolution",
    "enable_prime_tower": "wipe_tower", "prime_tower_width": "wipe_tower_width",
    "prime_tower_brim_width": "wipe_tower_brim_width", "wipe_tower_cone_angle": "wipe_tower_cone_angle",
    "wipe_tower_extra_spacing": "wipe_tower_extra_spacing", "ooze_prevention": "ooze_prevention",
    "standby_temperature_delta": "standby_temperature_delta", "detect_thin_wall": "thin_walls",
    "bridge_flow": "bridge_flow_ratio", "spiral_mode": "spiral_vase", "raft_layers": "raft_layers",
    "interface_shells": "interface_shells", "reduce_crossing_wall": "avoid_crossing_perimeters",
    "reduce_infill_retraction": "only_retract_when_crossing_perimeters", "detect_overhang_wall": "overhangs",
    "minimum_sparse_infill_area": "solid_infill_below_area", "wall_generator": "perimeter_generator",
    "seam_position": "seam_position", "sparse_infill_pattern": "fill_pattern",
}

SURFACE_PATTERNS = {"monotonic": "monotonic", "monotonicline": "monotoniclines", "zig-zag": "rectilinear",
                    "concentric": "concentric"}
FILL_PATTERNS = {"grid", "gyroid", "cubic", "honeycomb", "triangles", "rectilinear", "line", "concentric",
                 "adaptivecubic", "supportcubic", "lightning", "3dhoneycomb", "stars", "alignedrectilinear"}


def print_values(orca, flow=0):
    """One Orca process as PrusaSlicer print settings. flow 1 reads the
    values Orca keeps for a high-flow nozzle."""
    out = dict(PRINT_BASE)

    for theirs, ours in PRINT_SAME.items():
        value = pick(orca.get(theirs), flow)
        if value is None or value == "":
            continue
        out[ours] = value if value.endswith("%") or not re.fullmatch(r"-?[0-9.]+", value) else num(value)

    if out.get("fill_pattern") not in FILL_PATTERNS:
        out["fill_pattern"] = "grid"

    for theirs, ours in (("top_surface_pattern", "top_fill_pattern"), ("bottom_surface_pattern", "bottom_fill_pattern")):
        out[ours] = SURFACE_PATTERNS.get(pick(orca.get(theirs)), "monotonic")

    # Orca counts the overhang bands from the mildest, PrusaSlicer from the
    # steepest. Orca's 0 means "do not slow down", which here is the speed of
    # the outer wall.
    outer = out.get("external_perimeter_speed", 200)
    for band, theirs in enumerate(("overhang_4_4_speed", "overhang_3_4_speed", "overhang_2_4_speed", "overhang_1_4_speed")):
        value = pick(orca.get(theirs), flow)
        speed = num(value) if value else 0
        out[f"overhang_speed_{band}"] = speed if speed > 0 else outer

    first_infill = pick(orca.get("initial_layer_infill_speed"), flow)
    if first_infill:
        out["first_layer_solid_infill_speed"] = num(first_infill)

    # The accelerations Orca leaves to the default.
    default = out.get("default_acceleration", 10000)
    for ours in ("infill_acceleration", "solid_infill_acceleration", "travel_acceleration", "bridge_acceleration"):
        out[ours] = default
    out.setdefault("perimeter_acceleration", default)
    out["small_perimeter_speed"] = out.get("external_perimeter_speed", 200)
    out["max_print_speed"] = max(v for k, v in out.items() if k.endswith("_speed") and isinstance(v, (int, float)))
    out["infill_every_layers"] = 1
    out["brim_width"] = 0  # Orca's brim is automatic; PrusaSlicer's is not, so it starts off.
    out["perimeter_generator"] = "arachne" if out.get("perimeter_generator") == "arachne" else "classic"
    out["top_one_perimeter_type"] = "topmost" if pick(orca.get("only_one_wall_top")) == "1" else "none"
    out["wipe_tower_cone_angle"] = out.get("wipe_tower_cone_angle", 15)
    # PrusaSlicer refuses an organic support whose tip is thinner than its line.
    out["support_tree_tip_diameter"] = max(0.8, round(float(out.get("support_material_extrusion_width", 0.42)) + 0.2, 2))

    return out


def process_profiles():
    """Every U1 process Orca ships: (nozzle, layer height, label, profile)."""
    found = []
    for path in sorted(glob.glob(os.path.join(ORCA, "process", "*@Snapmaker U1 (* nozzle).json"))):
        name = os.path.basename(path)[:-5]
        match = re.fullmatch(r"([0-9.]+)(?:mm)? (.+) @Snapmaker U1 \(([0-9.]+) nozzle\)", name)
        if not match:
            continue
        profile = load("process", name)
        if profile.get("instantiation") != "true":
            continue
        found.append((match.group(3), float(match.group(1)), match.group(2), profile))
    return found


def print_name(nozzle, height, label):
    return f"{height:.2f}mm {label} @U1 {nozzle}"


# ── Filaments ─────────────────────────────────────────────────────────

FILAMENT_SAME = {
    "filament_type": "filament_type", "filament_vendor": "filament_vendor", "filament_density": "filament_density",
    "filament_cost": "filament_cost", "filament_diameter": "filament_diameter",
    "filament_flow_ratio": "extrusion_multiplier", "filament_max_volumetric_speed": "filament_max_volumetric_speed",
    "nozzle_temperature": "temperature", "nozzle_temperature_initial_layer": "first_layer_temperature",
    "textured_plate_temp": "bed_temperature", "textured_plate_temp_initial_layer": "first_layer_bed_temperature",
    "fan_min_speed": "min_fan_speed", "fan_max_speed": "max_fan_speed", "overhang_fan_speed": "bridge_fan_speed",
    "close_fan_the_first_x_layers": "disable_fan_first_layers", "full_fan_speed_layer": "full_fan_speed_layer",
    "fan_cooling_layer_time": "fan_below_layer_time", "slow_down_layer_time": "slowdown_below_layer_time",
    "slow_down_min_speed": "min_print_speed", "slow_down_for_layer_cooling": "cooling",
    "filament_soluble": "filament_soluble", "filament_minimal_purge_on_wipe_tower": "filament_minimal_purge_on_wipe_tower",
}


def filament_values(orca, flow=0):
    out = {"fan_always_on": 1, "filament_colour": "", "start_filament_gcode": "; Filament gcode",
           "end_filament_gcode": "; Filament-specific end gcode"}

    for theirs, ours in FILAMENT_SAME.items():
        value = pick(orca.get(theirs), flow)
        if value is None or value == "":
            continue
        out[ours] = value if not re.fullmatch(r"-?[0-9.]+", value) else num(value)

    # Orca sends a pressure advance only where the profile switches it on.
    # Otherwise the printer keeps the value its own flow calibration found.
    if pick(orca.get("enable_pressure_advance"), flow) == "1" and pick(orca.get("pressure_advance"), flow):
        out["pressure_advance"] = "enabled"
        out["pressure_advance_value"] = num(pick(orca.get("pressure_advance"), flow))
    else:
        out["pressure_advance"] = "disabled"

    hardness = pick(orca.get("required_nozzle_HRC"))
    out["filament_abrasive"] = 1 if hardness and float(hardness) >= 40 else 0

    return out


def filament_profiles():
    """Every U1 filament Orca ships: name -> {nozzle: profile}."""
    found = {}
    for path in sorted(glob.glob(os.path.join(ORCA, "filament", "* @U1 * nozzle.json"))):
        name = os.path.basename(path)[:-5]
        match = re.fullmatch(r"(.+) @U1 ([0-9.]+) nozzle", name)
        profile = load("filament", name)
        if match and profile.get("instantiation") == "true":
            found.setdefault(match.group(1), {})[match.group(2)] = profile
    return found


def has_high_flow(orca):
    return "high_flow" in (orca.get("filament_flow_support") or orca.get("process_flow_support") or [])


# ── The printer ───────────────────────────────────────────────────────

def gcode(name):
    with open(os.path.join(HERE, "gcode", name + ".gcode")) as f:
        return f.read().rstrip("\n") + "\n"


def machine(nozzle):
    return load("machine", f"Snapmaker U1 ({nozzle} nozzle)")


def printer_values():
    """The settings every U1 has, whatever its nozzles."""
    orca = machine("0.4")

    def pair(key):
        return [num(v) for v in orca[key]]

    return {
        "bed_shape": ["0.5x1", "270.5x1", "270.5x271", "0.5x271"],
        "max_print_height": 270, "printer_technology": "FFF", "gcode_flavor": "klipper", "binary_gcode": 0,
        "machine_limits_usage": "time_estimate_only",
        "machine_max_acceleration_e": pair("machine_max_acceleration_e"),
        "machine_max_acceleration_extruding": pair("machine_max_acceleration_extruding"),
        "machine_max_acceleration_retracting": pair("machine_max_acceleration_retracting"),
        "machine_max_acceleration_travel": pair("machine_max_acceleration_travel"),
        "machine_max_acceleration_x": pair("machine_max_acceleration_x"),
        "machine_max_acceleration_y": pair("machine_max_acceleration_y"),
        "machine_max_acceleration_z": pair("machine_max_acceleration_z"),
        "machine_max_feedrate_e": pair("machine_max_speed_e"), "machine_max_feedrate_x": pair("machine_max_speed_x"),
        "machine_max_feedrate_y": pair("machine_max_speed_y"), "machine_max_feedrate_z": pair("machine_max_speed_z"),
        "machine_max_jerk_e": pair("machine_max_jerk_e"), "machine_max_jerk_x": pair("machine_max_jerk_x"),
        "machine_max_jerk_y": pair("machine_max_jerk_y"), "machine_max_jerk_z": pair("machine_max_jerk_z"),
        "machine_min_extruding_rate": [0, 0], "machine_min_travel_rate": [0, 0],
        "remaining_times": 0, "silent_mode": 0, "single_extruder_multi_material": 0,
        "thumbnails": ["48x48/PNG", "300x300/PNG"], "use_firmware_retraction": 0, "use_relative_e_distances": 1,
        "use_volumetric_e": 0, "variable_layer_height": 1, "z_offset": 0,
        "color_change_gcode": "M600", "pause_print_gcode": "M600",
        "start_gcode": gcode("start"), "end_gcode": gcode("end"), "toolchange_gcode": gcode("toolchange"),
        "before_layer_gcode": gcode("before_layer"), "layer_gcode": gcode("layer"),
    }


def retraction(nozzle):
    """What changes with the nozzle: retraction and the layer heights it can lay."""
    orca = machine(nozzle)
    return {
        "retract_length": num(pick(orca["retraction_length"])),
        "retract_before_travel": num(pick(orca["retraction_minimum_travel"])),
        "max_layer_height": num(pick(orca["max_layer_height"])),
        "min_layer_height": num(pick(orca["min_layer_height"])),
    }


def retraction_common():
    orca = machine("0.4")
    return {
        "retract_layer_change": 1, "retract_length_toolchange": num(pick(orca["retract_length_toolchange"])),
        "retract_lift_above": 0, "retract_lift_below": 269, "retract_restart_extra": 0,
        "retract_restart_extra_toolchange": 0, "travel_ramping_lift": 1, "travel_slope": num(pick(orca["travel_slope"])),
        "travel_max_lift": num(pick(orca["z_hop"])), "retract_lift": num(pick(orca["z_hop"])), "wipe": 1,
        "retract_before_wipe": "0%", "retract_speed": num(pick(orca["retraction_speed"])),
        "deretract_speed": num(pick(orca["deretraction_speed"])),
    }


def default_print(nozzle):
    name = machine(nozzle)["default_print_profile"]
    match = re.fullmatch(r"([0-9.]+)(?:mm)? (.+) @Snapmaker U1 \(([0-9.]+) nozzle\)", name)
    return print_name(match.group(3), float(match.group(1)), match.group(2))


# ── YAML for PrusaSlicer 3 ────────────────────────────────────────────

def preset_id(name):
    return base64.b64encode(hashlib.sha256(("snapmaker-u1:" + name).encode()).digest()[:16]).decode().rstrip("=")


def scalar(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    text = str(value)
    if text == "" or re.search(r"^[\s'\"%@&*!|>{\[#-]|[:#]|^(true|false|null|yes|no|~)$|^[0-9.+-]", text, re.I):
        return "'" + text.replace("'", "''") + "'"
    return text


def yaml_values(values, indent):
    pad = " " * indent
    out = []
    for key, value in values.items():
        if isinstance(value, list):
            out.append(f"{pad}{key}: [{', '.join(scalar(v) for v in value)}]")
        elif isinstance(value, str) and "\n" in value:
            out.append(f"{pad}{key}: |")
            out.extend((pad + "  " + line) if line.strip() else "" for line in value.rstrip("\n").split("\n"))
        else:
            out.append(f"{pad}{key}: {scalar(value)}")
    return "\n".join(out) + "\n"


def differing(values, base):
    return {k: v for k, v in values.items() if base.get(k) != v}


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def vendor_yaml():
    out = f"""kind: vendor
id: {VENDOR}
name: {VENDOR}
version: {VERSION}
features:
  printer:
    multi_extruder:
      default: true
  tool:
    nozzle_diameter:
      default: 0.4
      user_editable: false
    nozzle_high_flow:
      default: false
      user_editable: false
    nozzle_hardened:
      default: false
      user_editable: false
  presets:
    material:
      generic:
        default: false
printer_families:
  - label: "U1"
    base_model: {MODEL}
    printer_configs_order:
      - u1
---
kind: printer
technology: FFF
name: Snapmaker U1
id: {MODEL}
model:
  base_model: {MODEL}
  model: {MODEL}
tool_count: 4
visual:
  bed_model: u1_bed.stl
  bed_texture: u1.svg
  thumbnail: U1_thumbnail.png
"""
    for tool, name, diameter, high_flow, hardened in TOOLS:
        out += f"""---
kind: tool
technology: FFF
id: '{tool}'
name: '{name}'
features:
  nozzle_diameter:
    default: {diameter}
  nozzle_high_flow:
    default: {scalar(high_flow)}
  nozzle_hardened:
    default: {scalar(hardened)}
"""
    out += f"""---
kind: sheet
id: pei_textured
name: Textured PEI
type: pei_textured
---
kind: printer_config
id: u1
name: Snapmaker U1
printer: {MODEL}
legacy_printer_model: [{MODEL}]
tool_count: 4
tools:
- tool: '{TOOLS[0][0]}'
sheet: pei_textured
"""
    return out


def printer_yaml():
    out = "id: '*default_print_U1*'\nkind: printer\nvariants:\n"
    for nozzle in NOZZLES:
        out += f"- condition: tool.nozzle_diameter == {nozzle}\n  id: {preset_id('default print ' + nozzle)}\n"
        out += f"  values:\n    default_print: {scalar(default_print(nozzle))}\n"
    out += f"""---
id: {preset_id('printer root')}
kind: printer
inherits:
- '*default_print_U1*'
variants:
- condition: printer.model == "{MODEL}"
  name: Snapmaker U1
  id: {preset_id('printer')}
  values:
"""
    values = printer_values()
    values["extruder_offset"] = ["0x0"]
    values["filament_change_time"] = 5
    return out + yaml_values(values, 4)


def print_yaml(processes):
    root = print_values(next(p for n, h, label, p in processes if n == "0.4" and abs(h - 0.2) < 1e-6 and label == "Standard"))
    out = f"""kind: print
id: '*common U1*'
values:
  default_material: Generic PLA
variants:
- condition: printer.model == "{MODEL}"
  id: {preset_id('print common')}
  values:
{yaml_values(retraction_common(), 4)}  variants:
"""
    for nozzle in NOZZLES:
        out += f"  - condition: tool.nozzle_diameter == {nozzle}\n    id: {preset_id('print common ' + nozzle)}\n"
        out += "    values:\n" + yaml_values(retraction(nozzle), 6)
    out += f"""---
id: {preset_id('print root')}
kind: print
inherits:
- '*common U1*'
variants:
- condition: printer.model == "{MODEL}"
  id: {preset_id('print')}
  values:
{yaml_values(root, 4)}  variants:
"""
    for nozzle in NOZZLES:
        out += f"  - condition: tool.nozzle_diameter == {nozzle}\n    id: {preset_id('print ' + nozzle)}\n    variants:\n"
        for n, height, label, profile in sorted((p for p in processes if p[0] == nozzle), key=lambda p: (p[1], p[2])):
            name = print_name(n, height, label)
            values = print_values(profile)
            out += f"    - name: {scalar(name)}\n      id: {preset_id('print ' + name)}\n      values:\n"
            out += yaml_values(differing(values, root) or {"layer_height": values["layer_height"]}, 8)
            fast = differing(print_values(profile, 1), values) if has_high_flow(profile) else {}
            if fast:
                out += f"      variants:\n      - condition: tool.nozzle_high_flow\n        id: {preset_id('print hf ' + name)}\n"
                out += "        values:\n" + yaml_values(fast, 10)
    return out


def filament_yaml(name, by_nozzle):
    base_nozzle = "0.4" if "0.4" in by_nozzle else sorted(by_nozzle)[0]
    base = filament_values(by_nozzle[base_nozzle])
    kind = base.get("filament_type", "PLA")
    missing = [n for n in NOZZLES if n not in by_nozzle]
    condition = f'printer.base_model == "{MODEL}"' + "".join(f" and tool.nozzle_diameter != {n}" for n in missing)
    out = f"""kind: filament
name: {scalar(name)}
id: {scalar(name)}
features:
  $.type: {scalar(kind)}
  generic: {scalar(name.startswith('Generic'))}
condition: {condition}
values:
{yaml_values(base, 2)}"""
    variants = ""
    for nozzle in NOZZLES:
        if nozzle == base_nozzle or nozzle not in by_nozzle:
            continue
        changed = differing(filament_values(by_nozzle[nozzle]), base)
        if changed:
            variants += f"- condition: tool.nozzle_diameter == {nozzle}\n  id: {preset_id(f'filament {name} {nozzle}')}\n"
            variants += "  values:\n" + yaml_values(changed, 4)
    if "0.4" in by_nozzle and has_high_flow(by_nozzle["0.4"]):
        changed = differing(filament_values(by_nozzle["0.4"], 1), filament_values(by_nozzle["0.4"]))
        if changed:
            variants += f"- condition: tool.nozzle_diameter == 0.4 and tool.nozzle_high_flow\n"
            variants += f"  id: {preset_id(f'filament {name} hf')}\n  values:\n" + yaml_values(changed, 4)
    if variants:
        out += "variants:\n" + variants
    return out, missing


def build_ps3(processes, filaments):
    src = os.path.join(HERE, "prusaslicer3", "src")
    shutil.rmtree(src, ignore_errors=True)
    os.makedirs(os.path.join(src, "assets"))
    for asset in os.listdir(os.path.join(HERE, "assets")):
        shutil.copy(os.path.join(HERE, "assets", asset), os.path.join(src, "assets", asset))

    write(os.path.join(src, "vendor.yaml"), vendor_yaml())
    write(os.path.join(src, "preset-printer-u1.yaml"), printer_yaml())
    write(os.path.join(src, "preset-tool-u1.yaml"),
          f"kind: tool_print\nid: common U1\nvariants:\n- condition: printer.model == \"{MODEL}\"\n"
          f"  name: no tool\n  id: {preset_id('tool print')}\n")
    write(os.path.join(src, "preset-print-u1.yaml"), print_yaml(processes))

    gaps = {}
    for name, by_nozzle in filaments.items():
        text, missing = filament_yaml(name, by_nozzle)
        kind = filament_values(next(iter(by_nozzle.values()))).get("filament_type", "PLA")
        write(os.path.join(src, f"preset-filament-{kind}-{name.replace(' ', '-')}.yaml"), text)
        if missing:
            gaps[name] = missing

    files = sorted(
        os.path.relpath(os.path.join(root, f), src).replace(os.sep, "/")
        for root, _, names in os.walk(src) for f in names if not f.startswith(".")
    )
    listing = [{"filename": f, "filehash": hashlib.sha256(open(os.path.join(src, f), "rb").read()).hexdigest()}
               for f in files]
    indices = io.BytesIO()
    with zipfile.ZipFile(indices, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{VENDOR}.idx", f"min_slic3r_version = {MIN_SLICER}\n{VERSION} Snapmaker U1 presets.\n")
    source = {"name": "Snapmaker U1 (community)",
              "description": "Snapmaker U1 presets from the community, not from Prusa or Snapmaker",
              "visibility": "", "id": SOURCE_ID, "version": 2, "url": "", "index_url": ""}
    out = os.path.join(HERE, "dist", f"snapmaker-u1-prusaslicer3-{VERSION}.zip")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(source))
        z.writestr("vendor_indices.zip", indices.getvalue())
        z.writestr(f"{VENDOR}/{VERSION}/manifest.json", json.dumps(listing))
        for f in files:
            z.write(os.path.join(src, f), f"{VENDOR}/{VERSION}/{f}")
    return out, gaps


# ── The config bundle for PrusaSlicer 2 ───────────────────────────────

def ini_value(value):
    if isinstance(value, list):
        return ",".join(str(v) for v in value)
    if isinstance(value, bool):
        return "1" if value else "0"
    return str(value).rstrip("\n").replace("\n", "\\n")


def ini_section(kind, name, values):
    return f"[{kind}:{name}]\n" + "".join(f"{k} = {ini_value(v)}\n" for k, v in sorted(values.items())) + "\n"


PS2_PRINTERS = [
    # name, nozzle, high flow
    ("Snapmaker U1 0.4", "0.4", False),
    ("Snapmaker U1 0.4 High Flow", "0.4", True),
    ("Snapmaker U1 0.2", "0.2", False),
    ("Snapmaker U1 0.6", "0.6", False),
    ("Snapmaker U1 0.8", "0.8", False),
]
HIGH_FLOW_NOTE = "NOZZLE_HIGH_FLOW"


def ps2_condition(nozzle, high_flow=None):
    condition = f'printer_model=="{MODEL}" and nozzle_diameter[0]=={nozzle}'
    if high_flow is True:
        condition += f" and printer_notes=~/.*{HIGH_FLOW_NOTE}.*/"
    elif high_flow is False:
        condition += f" and ! (printer_notes=~/.*{HIGH_FLOW_NOTE}.*/)"
    return condition


def build_ps2(processes, filaments):
    out = f"# Snapmaker U1 presets for PrusaSlicer 2, version {VERSION}.\n"
    out += "# Made from Snapmaker Orca's profiles by tools/convert.py. Not made by Prusa or Snapmaker.\n\n"

    def ps2_print(values):
        # PrusaSlicer 2 has no first-layer infill speed, and its supports are
        # two switches: on or off, and automatic or only where enforced.
        values = {k: v for k, v in values.items() if k not in ("default_material", "first_layer_solid_infill_speed")}
        values["support_material"] = 0
        values["support_material_auto"] = 1
        return values

    for nozzle, height, label, profile in processes:
        name = print_name(nozzle, height, label)
        values = ps2_print(print_values(profile))
        fast = print_values(profile, 1) if has_high_flow(profile) else None
        differs = fast is not None and differing(fast, print_values(profile))
        values["compatible_printers_condition"] = ps2_condition(nozzle, False if differs else None)
        out += ini_section("print", name, values)
        if differs:
            values = ps2_print(fast)
            values["compatible_printers_condition"] = ps2_condition(nozzle, True)
            out += ini_section("print", name + " High Flow", values)

    def ps2_filament(values):
        values = dict(values)
        if values.pop("pressure_advance", "disabled") == "enabled":
            values["start_filament_gcode"] = f"SET_PRESSURE_ADVANCE ADVANCE={values.get('pressure_advance_value')}"
        values.pop("pressure_advance_value", None)
        return values

    for name, by_nozzle in filaments.items():
        for nozzle, profile in sorted(by_nozzle.items()):
            values = ps2_filament(filament_values(profile))
            fast = ps2_filament(filament_values(profile, 1)) if nozzle == "0.4" and has_high_flow(profile) else None
            differs = fast is not None and differing(fast, values)
            values["compatible_printers_condition"] = ps2_condition(nozzle, False if differs else None)
            out += ini_section("filament", f"{name} @U1 {nozzle}", values)
            if differs:
                fast["compatible_printers_condition"] = ps2_condition(nozzle, True)
                out += ini_section("filament", f"{name} @U1 {nozzle} High Flow", fast)

    for name, nozzle, high_flow in PS2_PRINTERS:
        values = printer_values()
        values.update(retraction_common())
        values.update(retraction(nozzle))
        for key in ("travel_ramping_lift", "travel_slope", "travel_max_lift", "retract_lift", "wipe", "retract_before_wipe",
                    "retract_speed", "deretract_speed", "retract_layer_change", "retract_length_toolchange",
                    "retract_lift_above", "retract_lift_below", "retract_restart_extra",
                    "retract_restart_extra_toolchange", "retract_length", "retract_before_travel", "max_layer_height",
                    "min_layer_height"):
            values[key] = [values[key]] * 4
        values["bed_shape"] = ",".join(values["bed_shape"])
        values["thumbnails"] = ",".join(values["thumbnails"])
        values["nozzle_diameter"] = [nozzle] * 4
        values["nozzle_high_flow"] = [1 if high_flow else 0] * 4
        values["extruder_offset"] = ["0x0"] * 4
        values["extruder_colour"] = ["#FCE94F"] * 4
        values["printer_model"] = MODEL
        values["printer_variant"] = nozzle
        values["printer_vendor"] = VENDOR
        values["printer_notes"] = "Do not remove the keywords below.\\nPRINTER_VENDOR_SNAPMAKER\\nPRINTER_MODEL_U1" + (
            "\\n" + HIGH_FLOW_NOTE if high_flow else "")
        values["default_print_profile"] = default_print(nozzle)
        values["default_filament_profile"] = f"Generic PLA @U1 {nozzle}"
        values["host_type"] = "moonraker"
        out += ini_section("printer", name, values)

    path = os.path.join(HERE, "dist", f"Snapmaker-U1-PrusaSlicer2-{VERSION}.ini")
    write(path, out)
    return path


def main():
    processes = process_profiles()
    filaments = filament_profiles()
    bundle, gaps = build_ps3(processes, filaments)
    config = build_ps2(processes, filaments)
    print(f"{len(processes)} print profiles, {len(filaments)} filaments")
    print(bundle)
    print(config)
    if gaps:
        print("filaments Orca has no profile of for a nozzle size:")
        for name, missing in sorted(gaps.items()):
            print(f"  {name}: {', '.join(missing)}")


if __name__ == "__main__":
    main()
