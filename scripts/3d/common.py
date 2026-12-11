"""Shared constants for the 3D showpiece data prep (docs/3d).

The scene uses a local equirectangular frame centred on the two-county study
area. Every coordinate is stored normalised to [-1, 1] over a square of half
side S metres, so it can be packed as SNORM16 and handed to the GPU as-is.
"""
import math

LON0, LAT0 = -94.2164, 36.1250          # centre of Benton + Washington bbox
S = 43_500.0                            # half side of the square domain, metres

KX = 111_412.84 * math.cos(math.radians(LAT0)) - 93.5 * math.cos(math.radians(3 * LAT0))
KY = 111_132.92 - 559.82 * math.cos(math.radians(2 * LAT0)) + 1.175 * math.cos(math.radians(4 * LAT0))


def to_norm(lon, lat):
    """lon/lat (deg) -> normalised scene coords in [-1, 1]."""
    return (lon - LON0) * KX / S, (lat - LAT0) * KY / S


def from_norm(x, y):
    return LON0 + x * S / KX, LAT0 + y * S / KY


# domain corners in lon/lat
LON_MIN, LAT_MIN = from_norm(-1, -1)
LON_MAX, LAT_MAX = from_norm(1, 1)
