{if complete_objects}
G91
G1 X2 Y2 Z1 F24000
G90
G1 Z{(max_layer_z < ((max_print_height - z_offset) - 2) ? z_offset + min(((max_layer_z - z_offset) + 2), max_print_height) : max_print_height)} F600
{endif}
PRINT_END
TIMELAPSE_STOP
