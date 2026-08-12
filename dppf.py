import xarray as xr

from glob2 import glob
import numpy as np

# Daily data preprocessing functions
def get_var(VAR, prefix, control, start_year, end_year, isT=True, getAll=False):
    # create list of path names
    names = []
    
    # start at s_y-1 and end at ey+1 due to naming issue in data
    # include end year
    if getAll:
        names.append(prefix + "*.nc")
    elif (start_year == 340 and control) or (start_year == 420 and not control):
        for y in range(start_year, end_year+1):     
            if y  < 1000:
                year = '0' + str(y)
            else:
                year = str(y)
            names.append(prefix + year + '-*.nc')
    else:
        for y in range(start_year-1, end_year+1):     
            if y  < 1000:
                year = '0' + str(y)
            else:
                year = str(y)
            names.append(prefix + year + '-*.nc')

    # convert names to paths and paths to dataarrays starting with first group
    paths = sorted(glob(names[0]))
    if isT:
        dataarrays = [xr.open_dataset(p, engine='netcdf4')[VAR]-273.15 for p in paths]
    else: 
        dataarrays = [xr.open_dataset(p, engine='netcdf4')[VAR] for p in paths]
    var = xr.concat(dataarrays, 'time')

    # remaining groups 
    for i in range(1, len(names)):
        paths = sorted(glob(names[i]))
        if isT:
            dataarrays = [xr.open_dataset(p, engine='netcdf4')[VAR]-273.15 for p in paths]
        else: 
            dataarrays = [xr.open_dataset(p, engine='netcdf4')[VAR] for p in paths]
        group = xr.concat(dataarrays, 'time')
        var = xr.concat([var , group], 'time')

    # make sure dates work
    if not getAll:
        var = var.sel(time=((var.time.dt.year >= start_year) & (var.time.dt.year <= end_year)))
    return var

def __get_linear_trend(data):
    dbuf = data.copy()
    dbuf['time'] = np.arange(len(dbuf.time)) # MUST CONVERT TIME TO INTS!!!
    lin_trend = dbuf.polyfit(dim='time', deg=1, skipna=False)
    lin_trend = lin_trend.assign_coords({'time': data.time})
    return lin_trend.polyfit_coefficients.sel(degree=1)

def detrend(data):
    d = data.copy()
    trend = __get_linear_trend(d)
    ts = xr.DataArray(np.arange(data.sizes["time"]), dims="time", coords={"time": data.time})
    return d - trend*ts

def linear_detrend_by_doy(data, window): 
    trends = data.groupby('time.dayofyear').map(__get_linear_trend) # get trends by doy
    # smooth trends
    pad = window // 2
    wrapped = xr.concat([trends.isel(dayofyear=slice(-pad, None)), trends, trends.isel(dayofyear=slice(0, pad))], dim="dayofyear") # adds 15 day buf to both ends of calendar year
    smooth = wrapped.rolling(dayofyear=window, center=True).mean().isel(dayofyear=slice(pad, -pad)) # rolling mean
    # remove trends by doy (smoothed)
    d = data.copy()
    for doy in trends.dayofyear.values:
        mask = d.where(d.time.dt.dayofyear == doy, drop=True).time # select current day of year
        n = len(mask) # number of days for this doy
        ts = xr.DataArray(np.arange(n), dims="time", coords={"time": mask}) # create time series for the doy to multiply by the trend
        d.loc[dict(time=mask)] = d.sel(time=mask) - smooth.sel(dayofyear=doy) * ts # save detrended data for this doy
    return d

def shift_1pct_timeseries_to_bw(year, method):
    # open T
    T = xr.open_dataarray(f'/scratch/c837215786/Data/Daily/1pct/T/T_{year}.nc')
    # get GMT
    ann = T.groupby(T.time.dt.year).mean(dim='time')
    GMT = get_weighted_average(ann)
    # get mean over 50 years and subtract first year to get shift
    shift = GMT.mean(dim='year') - GMT[0]
    # open T_detrended
    T_detrended = xr.open_dataarray(f'/scratch/c837215786/Data/Daily/1pct/Detrended/T/{method}/T_{year}.nc')
    # add to T_detrended
    shifted_data = T_detrended + shift
    return shifted_data

def get_weighted_average(data):
    weights = np.cos(np.deg2rad(data.lat))
    weighted_mean = data.weighted(weights).mean(("lon", "lat"))
    return weighted_mean