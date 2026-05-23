import numpy as np

from flask_server.feature_extraction.US_Toolbox_Python.utils.requested_inputs import  requested_inputs
from flask_server.feature_extraction.US_Toolbox_Python.feature.echo.custom_graycomatrix import custom_graycomatrix

def quantization(I, NL, GL=None):
    I = I.astype(float)
    
    if GL is None or len(GL) == 0:
        GL = [np.min(I), np.max(I)]
    
    slope = NL / (GL[1] - GL[0])
    intercept = 1 - (slope * GL[0])
    
    SI = np.round(slope * I + intercept).astype(int)
    SI[SI > NL] = NL
    SI[SI < 1] = 1
    
    return SI


def glcm(US, BW, Q, D, opt1, opt2, *varargin):
    # Check for options
    if not varargin:
        opts = ['all']
    else:
        opts = list(varargin)
    
    official_stats = ['autoc', 'contr', 'corrm', 'corrh', 'cprom', 'cshad',
                      'dissi', 'energ', 'entro', 'homom', 'maxpr', 'sosvh',
                      'savgh', 'svarh', 'senth', 'dvarh', 'denth', 'inf1h',
                      'inf2h', 'indnc', 'idmnc']
    
    idx_stats = requested_inputs(official_stats, *opts)
    idx_stats = sorted(idx_stats)

    opt1 = bool(opt1)
    opt2 = opt2.lower()

    if opt2 in ['mean', 'mad', 'range']:
        fun = getattr(np, opt2)
    else:
        raise ValueError("Only the statistics mean, mean absolute deviation (mad), and range are accepted.")

    y, x = np.where(BW)
    xmin, xmax = np.min(x), np.max(x)
    ymin, ymax = np.min(y), np.max(y)
    J = quantization(US[ymin:ymax+1, xmin:xmax+1], Q).astype(float)  # Intensity quantization

    if opt1:
        B = BW[ymin:ymax+1, xmin:xmax+1].astype(np.bool8)
        J[~B] = np.nan

    theta = np.array([[0, 1], [-1, 1], [-1, 0], [-1, -1]])  # Four orientations 0, 45, 90, and 135
    D = np.unique(D)
    offset = np.concatenate([D[i] * theta for i in range(len(D))])
    
    CMs = custom_graycomatrix(I=J, offset=offset, num_levels=Q, gray_limits=[1,Q])
    # CMs = graycomatrix(J.astype(np.uint8), distances=D, angles=np.rad2deg(np.arctan2(offset[:, 0], offset[:, 1])), 
    #                    levels=Q, symmetric=True, normed=True)

    # Promedia las caracteristicas a la misma distancia
    # Combine features at the same distance
    size_CM_1, size_CM_2, _ = CMs.shape
    d = np.max(np.abs(offset), axis=1)
    nd = np.unique(d)
    size_CM_3 = len(nd)
    CM = np.zeros((size_CM_3, 4, size_CM_1, size_CM_2))


    pixd = np.zeros(size_CM_3, dtype=int)

    for i in range(size_CM_3):
        idx = d == nd[i]
        pixd[i] = nd[i]
        CMaux = CMs[:, :, idx]
        for j in range(4):
            CM[i][j] = CMaux[:,:,j]
    # checked
    out = {}
    for stat in official_stats:
        out[stat] = np.zeros(size_CM_3)

    # Indices
    i, j = np.meshgrid(np.arange(1, size_CM_1+1), np.arange(1, size_CM_2+1))
    idx1 = (i + j) - 1
    idx2 = np.abs(i - j) + 1
    ii = np.arange(1, (2 * size_CM_1 - 1) + 1)
    jj = np.arange(0, size_CM_1)

    for k in range(size_CM_3):  # number of CMs
        autoc = np.zeros(4)
        contr = np.zeros(4)
        corrm = np.zeros(4)
        corrh = np.zeros(4)
        cprom = np.zeros(4)
        cshad = np.zeros(4)
        dissi = np.zeros(4)
        energ = np.zeros(4)
        entro = np.zeros(4)
        homom = np.zeros(4)
        maxpr = np.zeros(4)
        sosvh = np.zeros(4)
        savgh = np.zeros(4)
        svarh = np.zeros(4)
        senth = np.zeros(4)
        dvarh = np.zeros(4)
        denth = np.zeros(4)
        inf1h = np.zeros(4)
        inf2h = np.zeros(4)
        indnc = np.zeros(4)
        idmnc = np.zeros(4)

        for l in range(4):
            CMaux = CM[k, l]
            # Normalize GLCM
            CM_sum = np.sum(CMaux)
            Pij = CMaux / CM_sum  # Normalize each CM
            CM_mean = np.mean(Pij)  # compute mean after norm

            p_x = np.sum(Pij, axis=1).reshape(-1,1)
            p_y = np.sum(Pij, axis=0).reshape(-1,1)
            u_x = np.sum(np.sum(i * Pij))
            u_y = np.sum(np.sum(j * Pij))

            p_xplusy = np.zeros(2 * size_CM_1 - 1)
            p_xminusy = np.zeros(size_CM_1)

            for aux in range(1, np.max(idx1) + 1):
                p_xplusy[aux - 1] = np.sum(Pij[idx1 == aux])

            for aux in range(1, np.max(idx2) + 1):
                p_xminusy[aux - 1] = np.sum(Pij[idx2 == aux])

            # Contrast
            contr[l] = np.sum(np.sum((np.abs(i - j) ** 2) * Pij))
            # Dissimilarity
            dissi[l] = np.sum(np.sum(np.abs(i - j) * Pij))
            # Energy
            energ[l] = np.sum(np.sum(Pij ** 2))
            # Entropy
            entro[l] = -np.sum(np.sum(Pij * np.log(Pij + np.finfo(float).eps)))
            # Homogeneity Matlab
            homom[l] = np.sum(np.sum(Pij / (1 + np.abs(i - j))))
            # Sum of squares: Variance
            sosvh[l] = np.sum(np.sum(Pij * ((j - CM_mean) ** 2)))
            # Inverse difference normalized
            indnc[l] = np.sum(np.sum(Pij / (1 + ((np.abs(i - j) ** 2) / (size_CM_1 ** 2)))))
            # Inverse difference moment normalized
            idmnc[l] = np.sum(np.sum(Pij / (1 + (((i - j) ** 2) / (size_CM_1 ** 2)))))
            # Maximum probability
            maxpr[l] = np.max(Pij)
            # Sum average
            savgh[l] = np.sum((ii + 1) * p_xplusy)

            # Sum entropy 
            senth[l] = -np.sum(p_xplusy*np.log(p_xplusy+np.finfo(float).eps))
            # Sum variance
            svarh[l] = np.sum((((ii+1) - senth[l])**2)*p_xplusy)
            # Difference entropy
            denth[l] = -np.sum(p_xminusy*np.log(p_xminusy+np.finfo(float).eps))
            # Difference variance
            dvarh[l] = sum((jj**2)*p_xminusy)
            # Computes correlation
            hxy1 = -np.sum(Pij*np.log((p_x @ p_y.T) + np.finfo(float).eps))
            hxy2 = -np.sum((p_x @ p_y.T)*np.log(p_x@p_y.T + np.finfo(float).eps))
            hx   = -sum(p_x*np.log(p_x+np.finfo(float).eps))
            hy   = -sum(p_y*np.log(p_y+np.finfo(float).eps))
            hxy  = entro[l]
            # Information measure of correlation 1 
            inf1h[l] = (hxy-hxy1)/(max([hx,hy]))
            # Information measure of correlation 2
            inf2h[l] = (1-np.exp(-2*(hxy2-hxy)))**0.5
            # Cluster Prominence
            cprom[l] = np.sum(Pij*((i+j-u_x-u_y)**4))
            # Cluster Shade
            cshad[l] = np.sum(Pij*((i+j-u_x-u_y)**3))
            #
            s_x = np.sum(Pij*((i-u_x)**2))**0.5
            s_y = np.sum(Pij*((j-u_y)**2))**0.5
            autoc[l] = np.sum(Pij*(i*j))
            # Correlation Matlab;
            corm = np.sum(Pij*(i-u_x)*(j-u_y))
            corrm[l] = corm/((s_x * s_y)+0.0001)
            # Correlation Haralick
            corrh[l] = ((np.sum(Pij*(i*j)))-u_x*u_y)/(s_x*s_y)
        
        out['autoc'][k] = fun(autoc)
        out['contr'][k] = fun(contr)
        out['corrm'][k] = fun(corrm)
        out['corrh'][k] = fun(corrh)
        out['cprom'][k] = fun(cprom)
        out['cshad'][k] = fun(cshad)
        out['dissi'][k] = fun(dissi)
        out['energ'][k] = fun(energ)
        out['entro'][k] = fun(entro)
        out['homom'][k] = fun(homom)
        out['maxpr'][k] = fun(maxpr)
        out['sosvh'][k] = fun(sosvh)
        out['savgh'][k] = fun(savgh)
        out['svarh'][k] = fun(svarh)
        out['senth'][k] = fun(senth)
        out['dvarh'][k] = fun(dvarh)
        out['denth'][k] = fun(denth)
        out['inf1h'][k] = fun(inf1h)
        out['inf2h'][k] = fun(inf2h)
        out['indnc'][k] = fun(indnc)
        out['idmnc'][k] = fun(idmnc)

    # 获取字典的键
    nfeats = list(out.keys())
    numfea = len(nfeats)

    # 初始化数组和单元格
    x = np.zeros(numfea * size_CM_3)
    feats = []

    a = 0
    for i in range(numfea):
        fea = []
        for j in range(size_CM_3):
            fea.append(f'glcm_{nfeats[i]}_D{pixd[j]}_{opt2}')
        x[a:a+size_CM_3] = out[nfeats[i]]
        feats.extend(fea)
        a += size_CM_3

    # 筛选出特定的统计信息
    feats2 = []
    x2 = []

    for i in range(len(idx_stats)):
        stat = official_stats[idx_stats[i]]
        idx = [stat in feat for feat in feats]
        feats2.extend(np.array(feats)[idx])
        x2.extend(x[idx])

    return x2, feats2

    