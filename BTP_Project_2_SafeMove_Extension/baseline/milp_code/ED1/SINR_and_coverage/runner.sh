#!/bin/bash

echo -e "Starting parallel runs. Each folder will generate its own physics data...\n"

LAMBDAS=(1.26 10)
ETAS=(0.9 1.0)

for lam in "${LAMBDAS[@]}"; do
    for eta in "${ETAS[@]}"; do
        
        out_dir="Results_Lam_${lam}_Eta_${eta}"
        
        mkdir -p "$out_dir"
        
        echo "Launching Lambda=${lam} | Eta=${eta} in ./$out_dir/"
        
        (
            cd "$out_dir" || exit
            LAMBDA_LIN=$lam ETA=$eta python3 ../placement.py > solver_log.txt 2>&1
        ) &
        
    done
done

echo -e "\nAll parallel simulations finished successfully!"
