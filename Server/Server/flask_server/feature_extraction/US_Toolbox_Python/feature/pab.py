import numpy as np
from scipy.ndimage import label

from flask_server.feature_extraction.US_Toolbox_Python.utils.requested_inputs import requested_inputs

def pab(US, BW, *args):
    # Check for options
    if not args:
        opts = ['all']
    else:
        opts = args

    official_stats = ['psd', 'msd']
    idx_stats = requested_inputs(official_stats)

    # Convert to double
    US = US.astype(float)
    BW = np.array(BW, dtype=bool)
    N, M = US.shape
    y, x = np.where(BW)
    xmin, xmax = np.min(x), np.max(x)
    ymin, ymax = np.min(y), np.max(y)
    gap = round((xmax - xmin) / 6)

    # Posterior Acoustic Feature Class
    UScrop = US[ymin:N, xmin + gap:xmax - gap]
    BWcrop = BW[ymin:N, xmin + gap:xmax - gap]
    BWl, num_labels = label(~BWcrop)

    N2, M2 = UScrop.shape
    BWpos = BWl == BWl[N2-1,round(M2/2)]
    d = np.sum(BWpos, axis=0)


    if np.any(d > 100):
        a = np.max(d) - 100
        BWpos = BWpos[0:N2 - a, 0:M2]
        UScrop = UScrop[0:N2 - a, 0:M2]

    PS_d = np.mean(UScrop[BWpos]) - np.mean(US[BW])

    # Minimum side difference
    USpos = US[ymax:N, xmin + gap:xmax - gap]
    USlft = US[ymax:N, :xmin - 1]
    USrgt = US[ymax:N, xmax + 1:]

    MSD = np.min([np.median(USpos) - np.median(USlft), np.median(USpos) - np.median(USrgt)])

    # Outputs
    aux_x = [PS_d, MSD]
    aux_f = ['PS_D', 'MSD']
    x = np.hstack([aux_x[i] for i in idx_stats])
    feats = np.hstack([aux_f[i] for i in idx_stats])

    return x, feats
