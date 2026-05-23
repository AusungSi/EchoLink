import numpy as np
from scipy.ndimage import convolve
from scipy.sparse import coo_matrix

def custom_graycomatrix(I, offset=None, num_levels=None, gray_limits=None, symmetric=False):
    if offset is None:
        offset = np.array([[0, 1]])
    else:
        offset = np.array(offset)

    if num_levels is None:
        num_levels = 2 if np.issubdtype(I.dtype, np.bool_) else 8

    if gray_limits is None:
        gray_limits = [0, 1] if np.issubdtype(I.dtype, np.float_) else [0, 255]

    # Scale I so that it contains integers between 1 and num_levels.
    if gray_limits[1] == gray_limits[0]:
        scaled_image = np.ones_like(I)
    else:
        slope = num_levels / (gray_limits[1] - gray_limits[0])
        intercept = 1 - (slope * gray_limits[0])
        scaled_image = np.floor(slope * I + intercept)

    # Clip values if user had a value that is outside of the range
    scaled_image[scaled_image > num_levels] = num_levels
    scaled_image[scaled_image < 1] = 1

    num_offsets = offset.shape[0]

    if num_levels != 0:
        # Create vectors of row and column subscripts for every pixel and its neighbor.
        r, c = np.meshgrid(np.arange(I.shape[0]), np.arange(I.shape[1]))
        r = r.flatten()
        c = c.flatten()

        # Compute GLCMS
        glcms = np.zeros((num_levels, num_levels, num_offsets))
        for k in range(num_offsets):
            glcms[:, :, k] = compute_glcm(r, c, offset[k, :], scaled_image, num_levels)

            if symmetric:
                # Reflect glcm across the diagonal
                glcm_transpose = glcms[:, :, k].T
                glcms[:, :, k] += glcm_transpose

        return glcms

    else:
        return np.zeros((0, 0, num_offsets)), np.zeros_like(I)


def compute_glcm(r, c, offset, si, nl):
    r2 = r + offset[0]
    c2 = c + offset[1]

    n_row, n_col = si.shape
    # Determine locations where subscripts are outside the image boundary
    outside_bounds = np.where((c2 < 0) | (c2 >= n_col) | (r2 < 0) | (r2 >= n_row))

    # Create vector containing si(r1,c1)
    v1 = si.flatten(order='F')
    v1 = np.delete(v1, outside_bounds)

    # Create vector containing si(r2,c2)
    r2 = np.delete(r2, outside_bounds)
    c2 = np.delete(c2, outside_bounds)
    index = r2  + c2 * n_row

    v2 = si.flatten(order='F')[index]

    # Remove pixel and its neighbor if their value is NaN.
    bad = np.isnan(v1) | np.isnan(v2)
    # if np.any(bad):
    #     print("Warning: Scaled image contains NaN values.")

    ind = np.column_stack((v1, v2))
    ind = ind[~bad]

    if ind.size == 0:
        return np.zeros((nl, nl))
    else:
        oneGLCM = coo_matrix((np.ones(ind.shape[0]), (ind[:, 0]-1, ind[:, 1]-1)), shape=(nl, nl)).toarray()

        return oneGLCM

