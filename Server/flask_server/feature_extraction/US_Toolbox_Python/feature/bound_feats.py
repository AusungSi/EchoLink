import numpy as np
from scipy.ndimage import distance_transform_edt, convolve
from skimage.measure import regionprops, perimeter, find_contours

import numpy as np
from skimage import measure

def find_perimeter(BW):
    # Find contours of the binary image
    contours = measure.find_contours(BW, 0.5, positive_orientation='low')

    # Select the longest contour (assuming it represents the perimeter)
    perimeter_contour = max(contours, key=len)

    # Convert contour coordinates to integer values
    perimeter_contour = np.round(perimeter_contour).astype(int)

    # Create an empty binary image
    perimeter = np.zeros_like(BW, dtype=bool)

    # Set the pixels corresponding to the perimeter to True
    perimeter[perimeter_contour[:, 0], perimeter_contour[:, 1]] = True

    return perimeter


def bound_feats(I, BW):
    M, N = I.shape
    I = I.astype(float)

    # Compute distance maps
    Din = distance_transform_edt(BW)  # U-shaped
    Dout = distance_transform_edt(np.logical_not(BW))  # Ω-shaped

    # Boundary features
    th = 10
    LB = np.mean(I[(Dout <= th) & (Dout > 0)]) - np.mean(I[(Din <= th) & (Din > 0)])

    # Using the distance that represents 25% of the mass area of the lesion
    LB_25 = bound_percentage(I, BW, Din, Dout, 0.25)
    
    # Using the distance that represents 50% of the mass area of the lesion
    LB_50 = bound_percentage(I, BW, Din, Dout, 0.50)
    
    # Using the distance that represents 100% of the mass area of the lesion
    LB_100 = bound_percentage(I, BW, Din, Dout, 1.00)

    # Normalized radial gradient
    sx = np.array([[-1, -2, 0, 2, 1],
                   [-4, -8, 0, 8, 4],
                   [-6, -12, 0, 12, 6],
                   [-4, -8, 0, 8, 4],
                   [-1, -2, 0, 2, 1]])

    sy = sx.T
    gx = convolve(I, sx, mode='constant', cval=0.0)
    gy = convolve(I, sy, mode='constant', cval=0.0)

    y, x = np.where(BW)
    xc, yc = np.mean(x), np.mean(y)

    x, y = np.meshgrid(np.arange(1, N + 1), np.arange(1, M + 1))
    x = x - xc
    y = y - yc
    n = np.sqrt(x**2 + y**2)
    xu = x / n
    yu = y / n

    F1 = gx * xu + gy * yu  # Normalized radial gradient
    F2 = np.sqrt(gx**2 + gy**2)  # Magnitude

    # Compute normalized radial gradient for the boundary
    C = find_perimeter(BW)
    nrg = np.sum(F1[C]) / np.sum(F2[C])

    # Features
    x = np.hstack([LB, LB_25, LB_50, LB_100, nrg])
    feats = np.hstack(['bLB10px', 'bLB25%', 'bLB50%', 'bLB100%', 'bNRG'])

    return x, feats

def bound_percentage(I, BW, Din, Dout, fsz1):
    k = 1
    while (np.sum(BW) * fsz1) > np.sum((Din <= k) & (Din > 0)) and (np.sum(BW) * fsz1) > np.sum((Dout <= k) & (Dout > 0)):
        k += 1

    Win1 = (Din <= k) & (Din > 0)
    Wout1 = (Dout <= k) & (Dout > 0)
    LB_1 = np.mean(I[Wout1]) - np.mean(I[Win1])
    
    return LB_1

# Example usage:
# Assuming 'I' is your gray-scale image and 'BW' is the binary shape of the lesion.
# x, feats = bound_feats(I, BW)
# print("Features:", feats)
# print("Values:", x)
