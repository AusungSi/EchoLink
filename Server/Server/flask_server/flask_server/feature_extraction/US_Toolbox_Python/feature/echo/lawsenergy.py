import numpy as np
from scipy import ndimage
from flask_server.feature_extraction.US_Toolbox_Python.utils.requested_inputs import requested_inputs

def lawskernels():
    L5 = np.array([1, 4, 6, 4, 1])   # Low-pass or average gray values
    E5 = np.array([-1, -2, 0, 2, 1])  # Edges
    S5 = np.array([-1, 0, 2, 0, -1])  # Spots
    R5 = np.array([1, -4, 6, -4, 1])  # Ripples
    W5 = np.array([-1, 2, 0, -2, 1])  # Waves

    K = np.empty((5, 5), dtype=object)

    K[0, 0] = np.outer(L5, L5)
    K[1, 0] = np.outer(L5, E5)
    K[2, 0] = np.outer(L5, S5)
    K[3, 0] = np.outer(L5, W5)
    K[4, 0] = np.outer(L5, R5)

    K[0, 1] = np.outer(E5, L5)
    K[1, 1] = np.outer(E5, E5)
    K[2, 1] = np.outer(E5, S5)
    K[3, 1] = np.outer(E5, W5)
    K[4, 1] = np.outer(E5, R5)

    K[0, 2] = np.outer(S5, L5)
    K[1, 2] = np.outer(S5, E5)
    K[2, 2] = np.outer(S5, S5)
    K[3, 2] = np.outer(S5, W5)
    K[4, 2] = np.outer(S5, R5)

    K[0, 3] = np.outer(W5, L5)
    K[1, 3] = np.outer(W5, E5)
    K[2, 3] = np.outer(W5, S5)
    K[3, 3] = np.outer(W5, W5)
    K[4, 3] = np.outer(W5, R5)

    K[0, 4] = np.outer(R5, L5)
    K[1, 4] = np.outer(R5, E5)
    K[2, 4] = np.outer(R5, S5)
    K[3, 4] = np.outer(R5, W5)
    K[4, 4] = np.outer(R5, R5)

    np.save('lawskernels.npy', K)

    return K 


def lawsenergy(I, BW, opt, *args):
    # Check for options
    if not args:
        opts = ['all']
    else:
        opts = list(args)

    official_stats = ['mean', 'std', 'skw', 'kur', 'egy']
    idx_stats = requested_inputs(official_stats, *opts)

    # Convert I to double and adjust indices
    I = I.astype(float) + 1
    y, x = np.nonzero(BW)
    xmin, xmax = np.min(x), np.max(x)
    ymin, ymax = np.min(y), np.max(y)

    # Load or generate law's kernels
    try:
        kernels = np.load('lawskernels.npy', allow_pickle=True)
    except FileNotFoundError:
        kernels = lawskernels()

    TIn = ndimage.convolve(I, kernels[0, 0], mode='constant', cval=0)
    
    # Compute texture energy images
    TEM = []
    for i in range(5):
        for j in range(5):
            TI1 = ndimage.convolve(I, kernels[i, j], mode='constant', cval=0) / TIn
            TI2 = ndimage.convolve(np.abs(TI1), np.ones((15, 15)), mode='constant', cval=0)
            TEM.append(TI2[ymin:ymax + 1, xmin:xmax + 1])

    # Compute rotationally-invariant texture energy images
    TR = np.zeros((TEM[0].shape[0], TEM[0].shape[1], 15))
    k = 0
    for i in range(5):
        for j in range(i, 5):
            TR[:, :, k] = 0.5 * (TEM[i * 5 + j] + TEM[j * 5 + i])
            k += 1
    TR = np.delete(TR, 0, axis=2)  # Remove the first image

    # Compute statistical parameters
    fnames = ['eE5L5', 'eS5L5', 'eW5L5', 'eR5L5', 'eE5E5', 'eS5E5', 'eW5E5', 'eR5E5', 'eS5S5', 'eW5S5', 'eR5S5', 'eW5W5', 'eR5W5', 'eR5R5']
    x = np.zeros(70)
    feats = [None] * 70
    j = np.arange(5)
    MN = TR.shape[0] * TR.shape[1]
    BW = BW[ymin:ymax + 1, xmin:xmax + 1]

    for i in range(14):
        aux = TR[:, :, i]
        if opt:
            TRi = aux[BW.astype(np.bool8)]
        else:
            TRi = aux.flatten()

        mn = np.sum(TRi) / MN
        sd = np.sqrt(np.sum((TRi - mn) ** 2) / MN)
        x[j[0] - 1] = mn
        feats[j[0] - 1] = f'{fnames[i]}_mean'  # Mean
        x[j[1] - 1] = sd
        feats[j[1] - 1] = f'{fnames[i]}_std'  # Standard deviation
        x[j[2] - 1] = np.sum((TRi - mn) ** 3) / (MN * sd ** 3)
        feats[j[2] - 1] = f'{fnames[i]}_skw'  # Skewness
        x[j[3] - 1] = (np.sum((TRi - mn) ** 4) / (MN * sd ** 4)) - 3
        feats[j[3] - 1] = f'{fnames[i]}_kur'  # Kurtosis
        x[j[4] - 1] = np.sum(TRi ** 2) / MN
        feats[j[4] - 1] = f'{fnames[i]}_egy'  # Energy
        j += 5

    feats2 = []
    x2 = []

    for i in range(len(idx_stats)):
        idx = [official_stats[idx_stats[i]] in feat for feat in feats]
        feats2.extend([feat for feat, include in zip(feats, idx) if include])
        x2.extend([val for val, include in zip(x, idx) if include])


# feats2 and x2 now contain the selected features and their corresponding values


    return x2, feats2
