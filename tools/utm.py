import numpy as np
def ll2utm(lat,lon,zone=32):
    """WGS84/ETRS89 lat lon -> EPSG:258xx easting northing (Krueger series, mm accuracy)."""
    a=6378137.0;f=1/298.257222101;k0=.9996;n=f/(2-f);A=a/(1+n)*(1+n**2/4+n**4/64)
    al=[n/2-2*n**2/3+5*n**3/16,13*n**2/48-3*n**3/5,61*n**3/240]
    lat=np.radians(lat);dl=np.radians(np.asarray(lon)-(zone*6-183));s=np.sin(lat);e=2*np.sqrt(n)/(1+n)
    t=np.sinh(np.arctanh(s)-e*np.arctanh(e*s));xi=np.arctan2(t,np.cos(dl));eta=np.arctanh(np.sin(dl)/np.sqrt(1+t*t))
    E=eta.copy() if hasattr(eta,'copy') else eta;N=xi.copy() if hasattr(xi,'copy') else xi
    for j,aj in enumerate(al,1): E=E+aj*np.cos(2*j*xi)*np.sinh(2*j*eta);N=N+aj*np.sin(2*j*xi)*np.cosh(2*j*eta)
    return 500000+k0*A*E,k0*A*N
if __name__=='__main__':
    for p in [(46.0675,11.1223),(46.085,11.095),(46.035,11.165)]: print(p,ll2utm(*p))
