# Shared projection: ETRS89 / UTM 32N shifted to a local origin. x = east, z = -north (south positive), y = altitude - Y0.
import numpy as np
from utm import ll2utm
E0,N0,Y0=664500.0,5102500.0,190.0
def ll2xz(lat,lon):
    E,N=ll2utm(np.asarray(lat,float),np.asarray(lon,float)); return E-E0,-(N-N0)
