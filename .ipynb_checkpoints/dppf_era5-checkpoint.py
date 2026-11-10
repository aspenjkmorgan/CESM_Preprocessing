import xarray as xr
import numpy as np

# regrid to cesm104 and save as two periods [1980-2003) and [2003-2026]
def regrid_and_save():
    ex_grid = xr.open_dataarray('/scratch/c837215786/Data/Regions/LANDFRAC.nc')
    path_prefix = '/rugenstein-archive/senne/data/ERA5_dailyT/T_daily_'
    periods = [np.arange(1980, 2003), np.arange(2003, 2026)]
    per_names = ['1980_2003', '2003_2026']
    for i, per in enumerate(periods):
        data = []
        for year in per:
            for month in range(1, 13):
                if month < 10:
                    month = '0' + str(month)
                T = xr.open_dataarray(path_prefix + f'{year}_{month}.nc')
                T = T.assign_coords(lon=T.lon % 360).sortby('lon').sortby('lat')
                left = T.isel(lon=slice(-1, None)).assign_coords(lon=T.lon.isel(lon=slice(-1, None)) - 360)
                right = T.isel(lon=slice(0, 1)).assign_coords(lon=T.lon.isel(lon=slice(0, 1)) + 360)
                T = xr.concat([left, T, right], dim='lon')
                T_cesm = T.interp(lat=ex_grid.lat, lon=ex_grid.lon % 360, method='linear')
                T_cesm = T_cesm.assign_coords(lat=ex_grid.lat, lon=ex_grid.lon)
                data.append(T_cesm)
        ds = xr.concat(data, dim='time')
        ds = ds.convert_calendar('noleap', use_cftime=True)
        ds.to_netcdf(f'/scratch/c837215786/Data/Daily/ERA5/T_{per_names[i]}.nc')

# detrend
def __get_linear_trend(data):
    dbuf = data.assign_coords(time=np.arange(data.sizes['time'], dtype=float))
    fit = dbuf.polyfit(dim='time', deg=1, skipna=True)
    return fit.polyfit_coefficients.sel(degree=1, drop=True)

def detrend(data):
    trend = __get_linear_trend(data)
    ts = xr.DataArray(np.arange(data.sizes['time'], dtype=float), dims='time', coords={'time': data.time})
    return data - trend * (ts - ts.mean('time'))

# get climate of earlier period
def get_detrended_climate(var):
    variable = detrend(var)
    cli_w_noise = variable.groupby(variable.time.dt.dayofyear).mean("time")
    padded = cli_w_noise.pad(dayofyear=15, mode='wrap')
    smoothed_padded = padded.rolling(dayofyear=31, center=True).mean()
    cli = smoothed_padded.isel(dayofyear=slice(15, -15)) # remove padding
    return cli

# remove seasonal cycle of 1st period
def get_anomalies(variable, climate):
    return variable.groupby(variable.time.dt.dayofyear) - climate
                                                       
# detrend by doy
def __get_doy_trend(data):
    years = data.time.dt.year.values.astype(float)
    dbuf = data.assign_coords(time=years - years[0])
    return dbuf.polyfit(dim='time', deg=1, skipna=True).polyfit_coefficients.sel(degree=1, drop=True)

def linear_detrend_by_doy(data, window): 
    trends = data.groupby('time.dayofyear').map(__get_doy_trend) # get trends by doy
    # smooth trends
    pad = window // 2
    wrapped = xr.concat([trends.isel(dayofyear=slice(-pad, None)), trends, trends.isel(dayofyear=slice(0, pad))], dim="dayofyear") # adds 15 day buf to both ends of calendar year
    smooth = wrapped.rolling(dayofyear=window, center=True).mean().isel(dayofyear=slice(pad, -pad)) # rolling mean
    # remove trends by doy (smoothed)
    d = data.copy()
    for doy in trends.dayofyear.values:
        mask = d.where(d.time.dt.dayofyear == doy, drop=True).time # select current day of year
        ts = mask.dt.year.astype(float)
        ts = ts - ts.mean('time')
        d.loc[dict(time=mask)] = d.sel(time=mask) - smooth.sel(dayofyear=doy) * ts
    return d
