from ctypes import *
import ctypes 
import numpy as np
import xarray as xr
import xradar as xd

base_path = "/Users/brenda/PROJECTS/benchmarks/VAD"
filename = base_path + "/RadxVolumeCanonicalSin.nc"

div_dt = xd.open_datatree(filename)

nsweeps = div_dt.dims['sweep']

azs = div_dt['/sweep_0'].azimuth.data
print("nsweeps: ", nsweeps)
print("azs: ", azs)

sweep0 = div_dt['/sweep_0']

# sweep0.elevation.data[0]

nGates = sweep0.dims['range']
startRangeKm = sweep0.range.data[0] / 1000.0
gateSpacingKm = (sweep0.range.data[1] - sweep0.range.data[0]) / 1000.0
print("gateSpacingKm = ", gateSpacingKm)
# But, we are sending the spacing as a parameter; see the RadxEvad parameter file
# delta_range = 1;

# NOTE: the RadxEvad parameter range_gate_geom_equal = TRUE is important!  The RadxEvad code will then use the startRange, and gateSpacing from the data file.

radarLatitudeDeg = np.float64(div_dt.latitude)
radarLongitudeDeg = np.float64(div_dt.longitude)
radarAltitude = np.float64(div_dt.altitude)
nyquist = 25.0  # THIS CANNOT BE ZERO!

nrays = sweep0.dims['azimuth']    #  nrays is number of rays per sweep
print("nrays = ", nrays)

isweep = 0
sweep_index = np.empty([nsweeps])
a = np.empty((nsweeps*nrays,nGates), dtype=np.float32)          # velocity data: [all_rays, nGates] =  [nsweeps*nrays, nGates]
# a = np.empty([nrays,nGates])                                  # velocity data: [all_rays, nGates] =  [nsweeps*nrays, nGates]
nAz = azs.size

print("rays shape = ", a.shape)
elevs = np.ones(1, dtype=np.float32)   # TODO fix this magic number 1 for number of sweeps
elevs[0] = sweep0.elevation.data[0]

sweep_index[0] = nAz-1; # zero index array

for group in div_dt.match("/sweep_*"):
    print(f"Node Name: {group}")
    print(f"filling a[{isweep*nAz} : {isweep*nAz+nAz},:]")
    a[isweep*nAz:isweep*nAz+nAz,:] = div_dt[group]["VEL"].data   # from shape (36,2) into shape (4,5)
    if (isweep > 0):
        sweep_index[isweep] = sweep_index[isweep-1] +  nAz  # div_dt[group].azimuth.size
    elevs[isweep] = div_dt[group]["elevation"][0].item()
    isweep += 1

# subsitute missing value for nans
rays = np.nan_to_num(a, copy=False, nan=-9999.0)

# make the same as PyArt ...
# zlevels = np.arange(100, 5000, 100)  # height above radar
profile_max_height = 5
profile_min_height = 0.1
profile_height_interval = 0.1

slice_delta_azimuth = 10   # this should be the difference in azimuths; match value in params file
min_vel_values_per_slice = 1
max_to_from_direction_error = 45  # 45 is the default; I was using 120 for the ones canonical test 

nZ = (int) ((profile_max_height - profile_min_height) / profile_height_interval) + 1

#  uu,vv are calculated for each elevation and one elevation per sweep
ht = np.zeros(nZ, dtype=np.float32) # initialize to all zeros
uu = np.zeros(nZ, dtype=np.float32) # initialize to all zeros
vv = np.zeros(nZ, dtype=np.float32) # initialize to all zeros
ww = np.zeros(nZ, dtype=np.float32) # initialize to all zeros
div = np.zeros(nZ, dtype=np.float32) # initialize to all zeros

# create a pointer type ...
c_float_p = ctypes.POINTER(ctypes.c_float)
c_size_t_p = ctypes.POINTER(ctypes.c_size_t)

# make sure the in and out arrays are of the correct type ...
sweep_index = sweep_index.astype(np.uintp)
 
#  
## load the library ...
cdll.LoadLibrary("lroselite.dylib")
## <CDLL 'lroselite.dylib', handle 760e4eb0 at 0x1058fefd0>
lroselite = CDLL("lroselite.dylib")
lroselite.RadxEvad
## <_FuncPtr object at 0x105998790>
#
#
## set the in and out arrays ...
#
## call the C++ library ...
lroselite.RadxEvad(sweep_index.ctypes.data_as(c_size_t_p),  
    c_size_t(nsweeps),
    rays.ctypes.data_as(c_float_p), 
    c_size_t(nrays),
    elevs.ctypes.data_as(c_float_p), 
    azs.ctypes.data_as(c_float_p), 
    c_size_t(nGates),
    c_float(startRangeKm),
    c_float(gateSpacingKm),
    c_float(radarLatitudeDeg),
    c_float(radarLongitudeDeg),
    c_float(radarAltitude),
    c_float(nyquist),
    ht.ctypes.data_as(c_float_p),
    uu.ctypes.data_as(c_float_p),
    vv.ctypes.data_as(c_float_p),
    ww.ctypes.data_as(c_float_p),
    div.ctypes.data_as(c_float_p),
    c_float(profile_max_height),
    c_float(profile_min_height),
    c_float(profile_height_interval),
    c_float(slice_delta_azimuth),
    c_int(min_vel_values_per_slice),
    c_float(max_to_from_direction_error)
    )
### 55625936

###
#### notice the changed output array ...
###ht
###uu
###
###

# plot the windspeed and direction (taken from PyArt example)
