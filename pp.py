import dppf
import xarray as xr
import sys

# # DONT DELETE THESE PATHS!
# PIC_pp = '/rugenstein-archive/mariarug/model_output/cesm104/b.e104.B_1850_CN.f19_g16.control-im64.340/archive/atm/hist/b.e104.B_1850_CN.f19_g16.control-im64.340.cam2.h1.'
# abrupt2x_pp = '/rugenstein-archive/mariarug/model_output/cesm104/b.e104.B_1850_CN.f19_g16.2xCO2.420/archive/atm/hist/b.e104.B_1850_CN.f19_g16.2xCO2.420.cam2.h1.'
# abrupt8x_pp = '/rugenstein-archive/mariarug/model_output/cesm104/b.e104.B_1850_CN.f19_g16.8xCO2.420/atm/hist/b.e104.B_1850_CN.f19_g16.8xCO2.420.cam2.h1.'
# abrupt4x_pp = '/rugenstein-archive/mariarug/model_output/cesm104/b.e104.B_1850_CN.f19_g16.4xCO2/b.e104.B_1850_CN.f19_g16.4xCO2.420/atm/hist/b.e104.B_1850_CN.f19_g16.4xCO2.420.cam2.h1.'
# num = 425
# oneper_pp = f'/rugenstein-archive/mariarug/model_output/cesm104/1pcts/b.e104.B_1850_CN.f19_g16.1perCO2.{num}/archive/atm/hist/b.e104.B_1850_CN.f19_g16.1perCO2.{num}.cam2.h1.'
# # ---------------------------

ex = '1pct'
year = sys.argv[1]
var = "T"
window = 121
data = xr.open_dataarray(f'/scratch/c837215786/Data/Daily/{ex}/{var}/{var}_{year}.nc')
sub = data.sel(time=(data.time.dt.year >= int(year)))
subd = dppf.linear_detrend_by_doy(sub, window)
subd.to_netcdf(f'/scratch/c837215786/Data/Daily/{ex}/Detrended/{var}/{var}_{year}_doy_{window}.nc')
print('Done')