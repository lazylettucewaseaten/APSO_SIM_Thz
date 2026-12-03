#!/bin/bash

echo -e "Starting parallel runs for Antenna Beamwidth vs. EIRP scenarios...\n"

ANGLES=(135)
EIRPS=(49.49)


for i in "${!ANGLES[@]}"; do
    
    bw="${ANGLES[$i]}"
    eirp="${EIRPS[$i]}"
    
    out_dir="Results_BW_${bw}deg_EIRP_${eirp}dBm"
    
    mkdir -p "$out_dir"
    
    echo "Launching Beamwidth=${bw}° | EIRP=${eirp} dBm in ./$out_dir/"
    
    (
        cd "$out_dir" || exit
        BEAMWIDTH=$bw EIRP_GR=$eirp LAMBDA_LIN=3.16 ETA=0.90 python3 ../placement.py > solver_log.txt 2>&1
    ) &
    
done


echo -e "\nAll beamwidth simulations finished successfully!"
