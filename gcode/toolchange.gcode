; Change Tool[previous_extruder] -> Tool[next_extruder] (layer [layer_num])
{if complete_objects}
G90
G1 Z{(max_layer_z < ((max_print_height - z_offset) - 2) ? z_offset + min(((max_layer_z - z_offset) + 2), max_print_height) : max_print_height)} F600
{else}
G91
G1 Z1.5 F600
G90
{endif}
G1 F{min(travel_speed, 350.0) * 60}
{if not (layer_num < 0 and next_extruder == initial_tool)}
M109 S{(layer_num == 0 ? first_layer_temperature[next_extruder] : temperature[next_extruder])} T{next_extruder}
{endif}
M400
T{next_extruder}
{if filament_type[next_extruder] == "PVA"}SET_VELOCITY_LIMIT ACCEL=3000{endif}
{if previous_extruder != next_extruder and initial_tool != next_extruder}SM_PRINT_PREEXTRUDE_FILAMENT INDEX={next_extruder}{endif}
G90
