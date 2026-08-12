#!/bin/bash
#SBATCH --partition=all
#SBATCH --job-name=sea121
#SBATCH --nodes=1
#SBATCH --array=400-445:5

export MPLCONFIGDIR=/scratch/c837215786/anaconda_environments/mplconfig

python3 pp.py ${SLURM_ARRAY_TASK_ID}