;AFTER_LAYER_CHANGE
;[layer_z]
SET_PRINT_STATS_INFO TOTAL_LAYER={total_layer_count} CURRENT_LAYER={layer_num+1}
{if layer_num == 1 and (filament_type[initial_extruder] == "PLA" or filament_type[initial_extruder] == "PLA-CF" or filament_type[initial_extruder] == "TPU")}M106 P2 S178 ; side fan for the filaments Snapmaker cools with it{endif}
