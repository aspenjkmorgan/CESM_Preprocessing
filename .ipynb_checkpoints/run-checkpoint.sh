#!/bin/bash
#SBATCH --partition=all
#SBATCH --job-name=test
#SBATCH --nodes=1

export MPLCONFIGDIR=/scratch/c837215786/anaconda_environments/mplconfig

python3 pp.py