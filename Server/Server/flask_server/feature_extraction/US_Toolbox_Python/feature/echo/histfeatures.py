from flask_server.feature_extraction.US_Toolbox_Python.utils.requested_inputs import requested_inputs

import numpy as np
from scipy.ndimage import binary_dilation, binary_erosion


def histfeatures(US, BW, *args):
    # Check for options
    if not args:
        opts = ['all']
    else:
        opts = list(args)

    official_stats = ['BAG', 'AG', 'AHg', 'Egy', 'MEgy', 'Etp', 'MEtp', 'SD', 'MSD', 'Sk', 'MSk', 'Diff', 'Ctr']
    idx_stats = requested_inputs(official_stats,*opts)

    US = np.double(US)
    T = np.sum(BW)
    K = 255
    Ig = US[BW.astype(bool)]
    # C = np.logical_xor(np.pad(BW, 1, mode='constant', constant_values=0), np.pad(BW, 1, mode='constant', constant_values=1))
    dilated = binary_dilation(BW, structure=np.ones((3, 3)))
    eroded = binary_erosion(BW, structure=np.ones((3, 3)))
    C = dilated ^ eroded

    # Histogram of the lesion region
    N = np.zeros(K + 1)
    for j in range(K + 1):
        N[j] = np.sum(Ig == j)

    Pj = N / T
    PIg = np.zeros(T)
    for g in range(T):
        PIg[g] = N[int(Ig[g])] / T

    j = np.arange(K + 1)
    BAG = np.mean(US[C.astype(bool)])
    AG = np.mean(Ig)
    AHg = np.mean(N)
    Egy = np.sum(Pj ** 2)
    MEgy = np.sum(PIg ** 2)
    Etp = -np.sum(Pj[Pj > 0] * np.log2(Pj[Pj > 0]))
    MEtp = -np.sum(PIg[PIg > 0] * np.log2(PIg[PIg > 0]))
    SD = np.sqrt(np.sum(((j - AG) ** 2) * Pj))
    MSD = np.sqrt(np.sum(((Ig - AG) ** 2) * PIg))
    Sk = (1 / (SD ** 3)) * np.sum((((j - AG) ** 3) * Pj))
    MSk = (1 / (SD ** 3)) * np.sum(((Ig - AG) ** 3) * PIg)
    Dffe = AG - BAG
    Ctr = Dffe / (AG + BAG)
    
    # Outputs
    aux_x = [BAG, AG, AHg, Egy, MEgy, Etp, MEtp, SD, MSD, Sk, MSk, Dffe, Ctr]
    aux_f = ['hBAG', 'hAG', 'hAHg', 'hEgy', 'hMEgy', 'hEtp', 'hMEtp', 'hSD', 'hMSD', 'hSk', 'hMSk', 'hDiff', 'hCtr']
    x = [aux_x[i] for i in idx_stats]
    feats = [aux_f[i] for i in idx_stats]

    return x, feats
