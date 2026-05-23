import numpy as np


def autocorr(US, BW):
    y, x = np.where(BW)
    xmin, xmax = np.min(x), np.max(x)
    ymin, ymax = np.min(y), np.max(y)
    K = US[ymin:ymax + 1, xmin:xmax + 1].astype(float)
    R = (K / np.max(K))**2
    NR, MR = R.shape

    # Autocorrelation in depth
    Cy = np.zeros((NR - 1, MR))
    for n in range(NR - 1):
        a = R[n + 1:NR, :]
        b = R[0:NR - n - 1, :]
        Cy[n, :] = np.sum(a * b, axis=0)

    # Autocorrelation lateral
    Cy_bar = np.sum(Cy, axis=1)

    # Autocorrelation total
    x = np.sum(Cy_bar / Cy_bar[0])

    feat = ['AutoCorr']
    return x, feat


from flask_server.feature_extraction.US_Toolbox_Python.feature.echo.glcm import glcm
from flask_server.feature_extraction.US_Toolbox_Python.feature.echo.lawsenergy import lawsenergy
from flask_server.feature_extraction.US_Toolbox_Python.feature.echo.histfeatures import histfeatures
from flask_server.feature_extraction.US_Toolbox_Python.feature.echo.lbpv import lbpv

def echo_feats_US(I, BW):
    I = I.astype(float)
    J = I[BW.astype(np.bool8)] + 1
    EPi = np.mean(J)  # Average internal mass intensity
    N = np.sum(BW)
    H = np.histogram(J, bins=256, range=(1, 257))[0]

    p = 0.25 * N
    for i in range(256, 0, -1):
        if np.sum(H[i-1:]) > p:
            break
    EPc = (np.mean(J[J >= i]) - EPi) / EPi  # Intensity difference between the 25%
                                           # brighter pixels and whole tumor pixels
    # Intensity autocorrelation
    xa, fa = autocorr(I, BW)
    # GLCM Contrast, Correlation, Energy, Homogeneity
    D = [1, 2, 4, 8]  # Distances in pixels
    xglcm, fglcm = glcm(I, BW, 64, D, 1, 'mean', 'contr','corrm','energ','homom')
    # # Kurtosis
    xlaw, flaw = lawsenergy(I, BW, 1, 'kur')
    # # Histogram features
    xhis, fhis = histfeatures(I,BW,'bag','ag','ahg','sd','egy','diff')
    # # Local binary pattern variance
    xlbp, flbp = lbpv(I, BW)
    # Features
    # x = [EPi, EPc, xa, xglcm, xlaw, xhis, xlbp]
    # feats = ['eEPi', 'eEPc', 'eACOR', fglcm, flaw, fhis, flbp]
    x = np.hstack([EPi] + [EPc] + [xa] + xglcm + xlaw + xhis + xlbp)
    feats = np.hstack(['eEPi', 'eEPc'] + fa +fglcm + flaw + fhis + flbp)
    # 119个特征，完全版119个
    return x, feats
