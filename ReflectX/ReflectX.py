import numpy as np
import astropy.constants as const
import astropy.units as u
import pandas as pd
import pickle
import scipy
import xarray as xr
import h5netcdf
import scipy


def LoadModel(path, Teff, Planet, CtoO, Teq, phase = None, clouds = None):
    """
    Args:
        path (str): Path to location of `Teffs` folders containing models
        Teff (int): Star effective temperature, must be 3000, 3500, 4000, 5000, or 7000
        Planet (str): Specify planet (see docs for details of each planet type); must be Neptune, SuperNeptune, Saturn, Jupiter, or SuperJupiter
        CtoO (float): Planet C/O ratio; must be 0.5, 1.0, or 1.5
        teq (int): Planet equilibrium temperature; must be 75, 100, 150, 180, 200, 250, 300, or 500
        phase (int): Planet viewing phase in degrees; must be 0, 45, 90, 120, or 140
        clouds (dict): Dictionary of cloud properties, must contain keys `fsed` and `kzz`; fsed must be 0.1, 0.5, 1, 3, 6, 0r 10; kzz must be 1e9 or 1e11

    Returns:
        dict or XArray: entire model set as a dictionary or single spectrum as an XArray
    """
    loaded = {}
    CtoO = str(CtoO).replace('.','')
    filename = path + '/Teff'+str(Teff)+'/'+Planet+'/CtoO'+CtoO+'/'+str(Teq)+'_model.nc'
    with h5netcdf.File(filename, "r") as f:
        def recurse(group, prefix=""):
            for name, subgrp in group.groups.items():
                full_path = f"{prefix}/{name}".strip("/")
                # If the subgroup contains variables, open it as an xarray dataset
                if subgrp.variables:
                    ds = xr.open_dataset(
                        filename,
                        engine="h5netcdf",
                        group=full_path,
                    )
                    loaded[full_path] = ds
                # Recurse deeper
                recurse(subgrp, full_path)
        recurse(f)
    if phase == None:
        return loaded
    else:
        key = 'teq'+str(Teq)+'/phase'+str(phase)
        if clouds == None:
            key += '/cloudfree'
        else:
            if type(clouds['kzz']) == float:
                kzz = '{:.0e}'.format(clouds['kzz'])
            elif type(clouds['kzz']) == str:
                kzz = clouds['kzz']
            key += '/fsed'+str(clouds['fsed']).replace('.','')+'/kzz'+kzz
        return loaded[key]

def CreateGrid(min_wavelength, max_wavelength, constant_R):
    """
    Simple function to create a wavelength grid defined with a constant R.
    Adapted from PICASO create_grid function
    https://github.com/natashabatalha/picaso/blob/defc72955ad468496a814c1300e0f57244a75cd6/picaso/opacity_factory.py#L667C1-L694C27

    Args:
        min_wavelength (float): min value of wavelength range
        max_wavelength (float): max value of wavelength range
        constant_R (int): R value, ex: 10000

    Returns:
        arr: new wavelength grid at specified R value
    """
    spacing = (2.*constant_R+1.)/(2.*constant_R-1.)
    
    npts = np.log(max_wavelength/min_wavelength)/np.log(spacing)
    
    wsize = int(np.ceil(npts))+1
    newwl = np.zeros(wsize)
    newwl[0] = min_wavelength
    
    for j in range(1,wsize):
        newwl[j] = newwl[j-1]*spacing
    
    return newwl
    
def MeanRegrid(x, y, newx=None, R=None):
    """
    Rebin the spectrum. Adapted from PICASO mean_regrid function
    https://github.com/natashabatalha/picaso/blob/defc72955ad468496a814c1300e0f57244a75cd6/picaso/justplotit.py#L31C1-L63C19
    
    Args:
        x (arr): wavelength array to be rebinned
        y (arr): flux values to map to new wavelength grid
        newx (arr): new wavelength array to map flux onto, required if R = None
        R (int): desired R to construct new wavelength array to map flux onto, required if newx = None

    Returns:
        tuple containing

        - newx (arr): new wavelength array
        - newy (float): new flux array mapped onto new wavelength at desired R
    """
    from scipy.stats import binned_statistic
    if (isinstance(newx, type(None)) & (not isinstance(R, type(None)))) :
        newx = CreateGrid(min(x), max(x), R)
    elif (not isinstance(newx, type(None)) & (isinstance(R, type(None)))) :  
        d = np.diff(newx)
        binedges = np.array([newx[0]-d[0]/2] + list(newx[0:-1]+d/2.0) + [newx[-1]+d[-1]/2])
        newx = binedges
    else: 
        raise Exception('Please either enter a newx or a R') 
    newy, edges, binnum = binned_statistic(x,y,bins=newx)
    newx = (edges[0:-1]+edges[1:])/2.0

    return newx, newy

def LoadFilters():
    '''
    Load XArray of filter transmission profiles

    Args:
        None
    
    Returns:
        filter profile XArray
    '''
    import os
    file = os.path.join(os.path.dirname(__file__),"filters.nc")
    filt = xr.open_dataset(file, engine="h5netcdf")
    return filt

def MultiplySpectrumByFilter(spectrum, spectrumwavelength, filterkey):
    '''
    Multiply a filter transmission function by a model spectrum using the built in filter curves

    Args:
        spectrum (XArray): spectrum to be multiplied. Ex: model fpfs or planetflux
        spectrumwavelength (XArray): model wavelength array
        filterkey (str): Key for desired filter. Must be one of the keys from the LoadFilter() XArray

    Returns:
        arr: filter profile times spectrum
    '''

    from ReflectX import LoadFilters, MeanRegrid
    filters = LoadFilters()
    newfiltwav, newfilttrans = MeanRegrid(filters[filterkey].wavelength, filters[filterkey].data, newx = spectrumwavelength)
    return newfilttrans * spectrum.data

def ScaleModelToStar(model, distance):
    """
    Scale star and planet flux arrays from surface to flux arriving at Earth

    Args:
        model (XArray): model XArray
        distance (float): distance to star in parsecs

    Returns:
        XArray: XArray of model with star and planet flux scaled to flux arriving at Earth
    """
    omega = ((float(model.attrs['star.radius'])*u.Rsun / (distance*u.pc)).decompose())**2
    data_vars=dict(starflux = (["wavelength"], 
                                      model['starflux'].data * omega,
                                      {'units': 'erg/cm**2/s/cm/'}),
                   albedo = (["wavelength"], model['albedo'].data,{'units': ''}),
                  fpfs = (["wavelength"], model['fpfs'].data,{'units': 'erg/cm**2/s/cm/'}),
                  planetflux = (["wavelength"], model['starflux'].data * omega * model['fpfs'].data,{'units': 'erg/cm**2/s/cm/'})
                  )
    coords=dict(
                wavelength=(["wavelength"], model.wavelength.values,{'units': 'micron'})
            )
    scaled_model = xr.Dataset(
                data_vars=data_vars,
                coords=coords,
            )
    return scaled_model

def GetFluxInFilter(wavelength, flux, filtername = None, filterwavelength = None, filtertransmission = None):
    ''' Compute the average flux in a filter by multiplying the spectrum by the filter transmission curve
    and dividing by the filter transmission curve
    Eqn 7 in Pearce, Batalha, & Males 2026
    
    Args:
        wavelength (arr): wavelength array
        flux (arr): flux array
        filterwavelength (arr): filter wavelength array
        filtertransmission (arr): filter transmission curve

    Returns:
        float: weighted average flux in filter
    '''
    # resample if necessary:  
    if filtername is not None:
        filters = LoadFilters()
        filterwavelength = filters.wavelength
        filtertransmission = filters[filtername]
    else:
        pass

    if wavelength.shape[0] != filtertransmission.shape[0]:
        from scipy.interpolate import interp1d
        filterwavelength = np.pad(filterwavelength,(1,1),constant_values=(2.01,0.2))
        filtertransmission = np.pad(filtertransmission,(1,1), constant_values=(0,0))
        func = interp1d(filterwavelength,filtertransmission)
        filtertransmission = func(wavelength)
        
    dl = [wavelength[i] - wavelength[i-1] for i in range(1,len(wavelength))]
    dl.append(dl[-1])
    filter_weighted_average = np.nansum(flux * filtertransmission * wavelength * dl) / np.nansum(filtertransmission * wavelength * dl)
    return filter_weighted_average


def VegaToAB(filt):
    ''' The SDSS system uses AB mags not Vega mags.  To convert Vega mags to AB mag, add this  
    value to the Vega mag to convert to AB. These factors = AB - Vega
    From https://www.astronomy.ohio-state.edu/martini.10/usefuldata.html
    '''
    Dict = {
        'U':0.79,
        'B':-0.09,
        'V':0.02,
        'R':0.21,
        'I':0.45,
        'J':0.91,
        'H':1.39,
        'Ks':1.85,
        'u':0.91,
        'g':-0.08,
        'r':0.16,
        'i':0.37,
        'z':0.54,
        'Y':0.634
    }
    return Dict[filt]

def GetMagInFilter(wavelength, flux, filtername = None, filterwavelength = None, filtertransmission = None):
    ''' For a given stellar spectrum in a specific filter, return the Vega magnitude of the star in 
    that filter.
    
    Args:
        spectrum_wavelength [arr]: spectrum wavelength
        spectrum_flux [arr]: spectrum flux
        filter_lamda0 [astropy unit object]: central wavelength of filter. Must include astropy unit
                Ex: 1.2*u.um
        spectrum_wavelength_unit [astropy unit]: astropy unit for wavelengths. Ex: u.um

    Returns:
        flt: ratio of spectrum to Vega flux in that filter in magnitudes, with correction to AB mags for SDSS filters.
    
    '''
    filters = LoadFilters()
    specflux = GetFluxInFilter(wavelength, flux, filtername = filtername, filterwavelength = filterwavelength, 
                               filtertransmission = filtertransmission)
    vegaflux = GetFluxInFilter(filters.vegawave[::-1], filters.vega[::-1], filtername = filtername, filterwavelength = filterwavelength, 
                               filtertransmission = filtertransmission)
    # return ratio of spectrum to vega in magnitudes:
    if 'SDSS' in filtername:
        factor = VegaToAB(filtername.replace('SDSS',''))
        return -2.5*np.log10(specflux/vegaflux) + factor
    else:
        return -2.5*np.log10(specflux/vegaflux)


def LoadCustomModel(filename):
    """ Function for loading a ReflectX model not part of the main grid. Ex: to load the bespoke GJ 876 b models of
    Pearce, Batalha, and Males 2026, model = LoadCustomModel(path+'ctoo{}-model.nc'.format(CtoO)) returns a dictionary
    of phase and cloud permutations. 

    Args:
        filename (str): Complete path to model .nc file

    Returns:
        dict: Dictionary of ReflectX models contained in .nc file
    """
    loaded = {}
    with h5netcdf.File(filename, "r+") as f:
        def recurse(group, prefix=""):
            for name, subgrp in group.groups.items():
                full_path = f"{prefix}/{name}".strip("/")
                # If the subgroup contains variables, open it as an xarray dataset
                if subgrp.variables:
                    ds = xr.open_dataset(
                        filename,
                        engine="h5netcdf",
                        group=full_path,
                    )
                    loaded[full_path] = ds
                # Recurse deeper
                recurse(subgrp, full_path)
        recurse(f)
    return loaded

def InterpolateModel(path, teff, planet, CtoO, teq, phase=0, interpolate='teff',
                      bracket=None, clouds = None):
    """Load a model or linearly interpolate it along stellar or equilibrium temperature.

    Args:
        path (str): Root directory containing the model grid.
        teff (int): Stellar effective temperature to load or interpolate to.
        planet (str): Planet model category accepted by :func:`LoadModel`.
        CtoO (float): Planet carbon-to-oxygen ratio accepted by :func:`LoadModel`.
        teq (int): Planet equilibrium temperature to load or interpolate to.
        phase (int): Viewing phase in degrees; defaults to 0.
        interpolate (str): Parameter to interpolate, either ``"teff"`` or ``"teq"``.
        bracket (tuple, optional): Lower and upper grid values to use. If omitted,
            the nearest grid values enclosing the requested temperature are used.
        clouds (dict, optional): Cloud parameters accepted by :func:`LoadModel`.

    Returns:
        tuple: Wavelength, planet-to-star flux ratio, and stellar flux arrays.
        For an exact grid match, wavelength is a NumPy array; for an interpolated
        result, it is the wavelength coordinate from the loaded xarray dataset.

    Raises:
        ValueError: If ``interpolate`` is not ``"teff"`` or ``"teq"``.
    """
    TeffDict = {
            3000:{'Radius':0.2, 'Mass':0.16},
            3500:{'Radius':0.45, 'Mass':0.44},
            4000:{'Radius':0.63, 'Mass':0.64},
            5000:{'Radius':0.8, 'Mass':0.8},
            7000:{'Radius':1.7, 'Mass':1.5},
        }
    Teqs = [75, 100, 150, 180, 200, 250, 300, 500]
    if interpolate == 'teff':
        # Choose the stellar-temperature grid endpoints, unless explicitly supplied.
        if bracket is not None:
            t_lo, t_hi = bracket
        else:
            t_lo = max(t for t in TeffDict if t <= teff)
            t_hi = min(t for t in TeffDict if t >= teff)
        lo = LoadModel(path, t_lo, planet, CtoO, teq, phase=phase, clouds = clouds).sortby("wavelength")
        if t_lo == t_hi:
            return lo.wavelength.values, lo.fpfs.values, lo.starflux.values
        hi = LoadModel(path, t_hi, planet, CtoO, teq, phase=phase, clouds = clouds).sortby("wavelength")
        # Weight the upper model by the requested temperature's position in the bracket.
        w = (teff - t_lo) / (t_hi - t_lo)

    elif interpolate == 'teq':
        # Choose the equilibrium-temperature grid endpoints.
        if bracket is not None:
                t_lo, t_hi = bracket
        else:
            t_lo = max(t for t in Teqs if t <= teq)
            t_hi = min(t for t in Teqs if t >= teq)
        lo = LoadModel(path, teff, planet, CtoO, t_lo, phase=phase, clouds = clouds).sortby("wavelength")
        if t_lo == t_hi:
            return lo.wavelength.values, lo.fpfs.values, lo.starflux.values
        hi = LoadModel(path, teff, planet, CtoO, t_hi, phase=phase, clouds = clouds).sortby("wavelength")
        # Weight the upper model by the requested temperature's position in the bracket.
        w = (teq - t_lo) / (t_hi - t_lo)

    else:
        raise ValueError(f"Unknown interpolation mode: {interpolate!r}")
    wave = lo.wavelength
    # Blend the planet-to-star flux ratio and stellar flux with the same weight.
    fpfs = (1 - w) * lo.fpfs.values + w * hi.fpfs.values
    star = (1 - w) * lo.starflux.values + w * hi.starflux.values
    return wave, fpfs, star
