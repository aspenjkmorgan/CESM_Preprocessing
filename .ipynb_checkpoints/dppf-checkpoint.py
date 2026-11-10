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
    dbuf = data.assign_coords(time=np.arange(data.sizes['time'], dtype=float))
    fit = dbuf.polyfit(dim='time', deg=1, skipna=True)
    return fit.polyfit_coefficients.sel(degree=1, drop=True)

def detrend(data):
    trend = __get_linear_trend(data)
    ts = xr.DataArray(np.arange(data.sizes['time'], dtype=float), dims='time', coords={'time': data.time})
    return data - trend * (ts - ts.mean('time'))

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

def get_weighted_average(data):
    weights = np.cos(np.deg2rad(data.lat))
    weighted_mean = data.weighted(weights).mean(("lon", "lat"))
    return weighted_mean

def get_anomalies(variable, climate):
    return variable.groupby(variable.time.dt.dayofyear) - climate

def get_1pct_years(local=True):
    landfrac = xr.open_dataarray('/scratch/c837215786/Data/Regions/LANDFRAC.nc')
    ab2x = xr.open_dataarray(f'/rugenstein-analysis/C837215786/CESM_Extreme_Heat/Daily/Data/Ab2x/T/T_1000.nc')[-500*365:]
    ann_ab2x = ab2x.groupby('time.year').mean(dim='time')
    if local:
        ann_ab2x = ann_ab2x.sel(lat=slice(-15, 15)).where(landfrac>0)
    ab2x_spat_mean = get_weighted_average(ann_ab2x)
    ab2x_spat_time_mean = ab2x_spat_mean.mean(dim='year')
    best_start_years = []
    for i, year in enumerate(range(400, 450, 5)):
        # subselect -15, 15, and land
        onepct = xr.open_dataarray(f'/rugenstein-analysis/C837215786/CESM_Extreme_Heat/Daily/Data/1pct/T/T_{year}.nc')
        ann = onepct.groupby('time.year').mean(dim='time')
        if local:
            ann = ann.sel(lat=slice(-15, 15)).where(landfrac>0)
        spat_mean = get_weighted_average(ann)
        years = spat_mean.year.values.astype(int)
        candidate_starts = years[np.isin(years + 49, years)]

        chunk_means = []
        for start in candidate_starts:
            chunk = spat_mean.sel(year=slice(int(start), int(start + 49)))
            if chunk.sizes['year'] != 50:
                raise ValueError(f"Window starting in {start} does not contain 50 annual values.")
            chunk_means.append(float(chunk.mean(dim='year').values))

        chunk_means = np.asarray(chunk_means)
        target_mean = float(ab2x_spat_time_mean.values)
        errors = np.abs(chunk_means - target_mean)
        best_index = int(np.nanargmin(errors))
        best_start_years.append(int(candidate_starts[best_index]))
    name = 'best_start_years' if local else 'gmt_match_years'
    np.save(f'/scratch/c837215786/Data/Daily/1pct/Times/{name}.npy', best_start_years)
    
def get_matched_warming(local=True): 
    pic_climate= xr.open_dataarray('/scratch/c837215786/Data/Daily/PIC/Detrended/Climate/climate_500.nc')
    name = 'best_start_years' if local else 'gmt_match_years'
    best_start_years = np.load(f'/scratch/c837215786/Data/Daily/1pct/Times/{name}.npy')
    means, detrended_subs = [], []
    for i, year in enumerate(range(400, 450, 5)):
        onepct = xr.open_dataarray(f'/rugenstein-analysis/C837215786/CESM_Extreme_Heat/Daily/Data/1pct/T/T_{year}.nc')
        best_start_year = best_start_years[i]
        
        # get mean of whole map for Tbar
        onepct_sub = onepct.sel(time=(onepct.time.dt.year >= best_start_year) & (onepct.time.dt.year < best_start_year + 50))
        # remove PIC climatology
        Tpp = get_anomalies(onepct_sub, pic_climate)
        mean = Tpp.mean(dim='time')
        means.append(mean)
        
        # select data, detrend, remove pic climate
        onepct_sub_detrended = detrend(onepct_sub) 
        Tpp_detrended = get_anomalies(onepct_sub_detrended, pic_climate)
        dt = xr.open_dataarray(f'/scratch/c837215786/Data/Daily/1pct/Times/best_{i}.nc')
        Tpp_detrended['time'] = dt
        detrended_subs.append(Tpp_detrended)
    name = 'best' if local else 'gmt_match'
    Tppbar = xr.concat(means, dim='start_year').mean(dim='start_year')
    Tppbar.to_netcdf(f'/scratch/c837215786/Data/Daily/1pct/Tpp/Tpp_bar_500_{name}_match.nc')
    Tpp = xr.concat(detrended_subs, dim='time')
    Tpp.to_netcdf(f'/scratch/c837215786/Data/Daily/1pct/Detrended/Tpp/Tpp_500_{name}_match.nc')