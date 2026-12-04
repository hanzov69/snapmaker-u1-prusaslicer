PRINT_START
DEFECT_DETECTION_START
SET_PRINT_STATS_INFO TOTAL_LAYER={total_layer_count} CURRENT_LAYER=0
TIMELAPSE_START
M140 S{first_layer_bed_temperature[initial_extruder]}
M104 T{initial_extruder} S140
M204 S10000
; chamber: kept warm for the filaments that need it, cooled for the others
{if filament_type[initial_extruder] == "ABS" or filament_type[initial_extruder] == "ASA" or filament_type[initial_extruder] == "PA" or filament_type[initial_extruder] == "PA-CF" or filament_type[initial_extruder] == "PA-GF" or filament_type[initial_extruder] == "PC" or filament_type[initial_extruder] == "PPA" or filament_type[initial_extruder] == "PPS"}
SET_PURIFIER_MODE MODE=3 DESIRE_TEMP=45 FAN_SPEED=0.6 DELAY_OFF=600
{else}
SET_PURIFIER_MODE MODE=1 DESIRE_TEMP=45 ALARM_TEMP=51 FAN_SPEED=0.6 DELAY_OFF=0
{endif}
G28 X Y
DEFECT_DETECT_NOODLE_FIRST
; bed check
T{initial_extruder}
G90
DEFECT_DETECTION_DETECT_BED
; tool pick-up check
SM_PRINT_CHECK_SWITCH_EXTRUDER

; auto feed and flow calibration
SM_PRINT_EXTRUDER_PREHEAT EXTRUDER=1 TEMP=140
SM_PRINT_AUTO_FEED EXTRUDER=0
SM_PRINT_FLOW_CALIBRATE EXTRUDER=0
SM_PRINT_EXTRUDER_PREHEAT EXTRUDER=2 TEMP=140
SM_PRINT_AUTO_FEED EXTRUDER=1
SM_PRINT_FLOW_CALIBRATE EXTRUDER=1
SM_PRINT_EXTRUDER_PREHEAT EXTRUDER=3 TEMP=140
SM_PRINT_AUTO_FEED EXTRUDER=2
SM_PRINT_FLOW_CALIBRATE EXTRUDER=2
SM_PRINT_AUTO_FEED EXTRUDER=3
SM_PRINT_FLOW_CALIBRATE EXTRUDER=3
M104 S0 T0 A0
M104 S0 T1 A0
M104 S0 T2 A0
M104 S0 T3 A0

; pre-extrude
M104 T{initial_extruder} S{temperature[initial_extruder]}
T{initial_extruder}
M109 T{initial_extruder} S{temperature[initial_extruder]}
SM_PRINT_PREEXTRUDE_FILAMENT INDEX={initial_extruder}
G1 E-2 F1200
M104 T{initial_extruder} S{temperature[initial_extruder] - 60}

; rough homing
T{initial_extruder}
M106 S255
M106 P2 S0
MOVE_TO_DISCARD_FILAMENT_POSITION
M109 T{initial_extruder} S{temperature[initial_extruder] - 60}
ROUGHLY_CLEAN_NOZZLE_WITH_DISCARD
M109 T{initial_extruder} S{temperature[initial_extruder] - (temperature[initial_extruder] < 265 ? 90 : 100)}
ROUGHLY_CLEAN_NOZZLE_WITH_DISCARD
MOVE_TO_XY_IDLE_POSITION_EXTRUDER
M107
G28 Z I140 J140

; detect the plate
M107
DETECT_BED_PLATE

; clean the nozzle
M106 S255
G90
G0 Z5 F10000
MOVE_TO_DISCARD_FILAMENT_POSITION
M109 S{temperature[initial_extruder] - 60}
ROUGHLY_CLEAN_NOZZLE
MOVE_TO_XY_IDLE_POSITION_EXTRUDER
FINELY_CLEAN_NOZZLE_STAGE_1
M104 T{initial_extruder} S{temperature[initial_extruder] - (temperature[initial_extruder] < 265 ? 90 : 100)}
G0 Z5 F10000
MOVE_TO_DISCARD_FILAMENT_POSITION
ROUGHLY_CLEAN_NOZZLE
MOVE_TO_XY_IDLE_POSITION_EXTRUDER
FINELY_CLEAN_NOZZLE_STAGE_2

; fine homing
M106 S255
M109 T{initial_extruder} S{temperature[initial_extruder] - (temperature[initial_extruder] < 265 ? 90 : 100)}
M190 S{first_layer_bed_temperature[initial_extruder]}
M107 P2
G90
G0 Z5 F10000
WAIT_CHAMBER_TEMP TIMEOUT=180
M107
G28 Z

; bed mesh
M107
BED_MESH_CALIBRATE PROBE_COUNT=11,11

; intro line
G90
G1 Z1.5
G0 X85 Y1 Z2 F18000
M109 S{first_layer_temperature[initial_extruder]}
G1 Z0.2
M83
G1 X185 E15 F360
G1 Z1.5

G90
M106 S0
