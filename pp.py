import dppf
import dppf_era5
import xarray as xr
import sys

# window = 61
# per_names = ['1980_2003', '2003_2026']
# climate = xr.open_dataarray('/scratch/c837215786/Data/Daily/ERA5/Detrended/Climate/climate_1980_2003.nc')
# for i, per in enumerate(per_names):
#     # detrend annually
#     T = xr.open_dataarray(f'/scratch/c837215786/Data/Daily/ERA5/T/T_{per}.nc')
#     T_detrended = dppf_era5.detrend(T)
#     T_detrended.to_netcdf(f'/scratch/c837215786/Data/Daily/ERA5/Detrended/T_{per}.nc')

#     # get anomalies
#     Tpp = dppf_era5.get_anomalies(T_detrended, climate)
#     Tpp.to_netcdf(f'/scratch/c837215786/Data/Daily/ERA5/Detrended/Tpp/Tpp_{per_names[i]}.nc')
    
#     # detrend by doy
#     T_doy_detrended = dppf_era5.linear_detrend_by_doy(T, window)
#     T_doy_detrended.to_netcdf(f'/scratch/c837215786/Data/Daily/ERA5/Detrended/T/T_{per_names[i]}_doy_{window}.nc')
    
#     # get anomalies
#     Tpp_doy = dppf_era5.get_anomalies(T_doy_detrended, climate)
#     Tpp_doy.to_netcdf(f'/scratch/c837215786/Data/Daily/ERA5/Detrended/Tpp/Tpp_{per_names[i]}_doy_{window}.nc')
    
#     if per == '2003_2026':
#         cli2 = dppf_era5.get_detrended_climate(T)
#         cli2.to_netcdf(f'/scratch/c837215786/Data/Daily/ERA5/Detrended/Climate/climate_{per}.nc')
dppf.get_1pct_years(local=True)     
print('Done')
