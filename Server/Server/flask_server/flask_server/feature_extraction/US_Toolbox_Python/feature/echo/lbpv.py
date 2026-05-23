import numpy as np
from scipy import ndimage

def lbpv(I, Smanual, ns=6, no=8):
    # Crop ROI
    J = cropROI(I, Smanual)
    
    # Phase congruency
    PC = phasecong(J, ns, no)
    
    # Compute LBPV for each orientation
    x = []
    f = []
    for i in range(no):
        aux1, aux2 = PC_LBPV(PC[i], i)
        x.extend(aux1)
        f.extend(aux2)
    
    return x, f

def cropROI(I, BW, opt=0):
    y, x = np.where(BW)
    xmin, xmax = np.min(x), np.max(x)
    ymin, ymax = np.min(y), np.max(y)
    J = I[ymin:ymax + 1, xmin:xmax + 1]
    B = BW[ymin:ymax + 1, xmin:xmax + 1]

    if opt:
        M, N = J.shape
        c = abs(M - N) // 2

        if N > M:
            if ((M % 2 > 0) and (N % 2 > 0)) or ((M % 2 == 0) and (N % 2 == 0)):
                J = J[:, c:N - c]
                B = B[:, c:N - c]
            elif ((M % 2 > 0) and (N % 2 == 0)) or ((M % 2 == 0) and (N % 2 > 0)):
                J = J[:, c:N - c + 1]
                B = B[:, c:N - c + 1]
        elif M > N:
            if ((M % 2 > 0) and (N % 2 > 0)) or ((M % 2 == 0) and (N % 2 == 0)):
                J = J[c:M - c, :]
                B = B[c:M - c, :]
            elif ((M % 2 == 0) and (N % 2 > 0)) or ((M % 2 > 0) and (N % 2 == 0)):
                J = J[c:M - c + 1, :]
                B = B[c:M - c + 1, :]

    return J

def phasecong(im, nscale=6, norient=8):
    min_wave_length = 3
    mult = 2
    sigma_onf = 0.55
    cut_off = 0.4
    k = 2.0
    g = 10
    epsilon = 0.0001

    im = im.astype(float)
    imagefft = np.fft.fft2(im)

    rows, cols = im.shape
    zero = np.zeros((rows, cols))
    EO = np.empty((nscale, norient), dtype=object)
    PC = np.empty(norient, dtype=object)
    EnergyV = np.zeros((rows, cols, 3))
    pc_sum = np.zeros((rows, cols))

    x_range = np.arange(-(cols-1)/2, (cols+1)/2) / (cols-1)
    y_range = np.arange(-(rows-1)/2, (rows+1)/2) / (rows-1)
    x, y = np.meshgrid(x_range, y_range)

    radius = np.sqrt(x**2 + y**2)
    theta = np.arctan2(-y, x)

    radius = np.fft.ifftshift(radius)
    theta = np.fft.ifftshift(theta)
    radius[0, 0] = 1
    sintheta = np.sin(theta)
    costheta = np.cos(theta)

    lprad = np.sqrt(x**2 + y**2)
    lp = np.fft.ifftshift(1.0 / (1.0 + (lprad / 0.45)**(2 * 15)))
    # log_gabor = [np.exp((-(np.log(radius / (1.0 / min_wave_length * mult**(s - 1))))**2) / (2 * np.log(sigma_onf)**2)) * lp for s in range(1, nscale + 1)]
    log_gabor = []
    for s in range(1, nscale + 1):
        wavelength = min_wave_length * mult**(s - 1)
        fo = 1.0 / wavelength
        # 计算logGabor
        logGabor_s = np.exp(-((np.log(radius / fo))**2) / (2 * (np.log(sigma_onf)**2)))
        logGabor_s = logGabor_s * lp  # 应用低通滤波器
        logGabor_s[0, 0] = 0      
        log_gabor.append(logGabor_s)


    for o in range(norient):
        angl = o * np.pi / norient
        ds = sintheta * np.cos(angl) - costheta * np.sin(angl)
        dc = costheta * np.cos(angl) + sintheta * np.sin(angl)
        dtheta = np.abs(np.arctan2(ds, dc))
        dtheta = np.minimum(dtheta * norient / 2, np.pi)
        spread = (np.cos(dtheta) + 1) / 2

        sum_e_this_orient = np.zeros((rows, cols))
        sum_o_this_orient = np.zeros((rows, cols))
        sum_an_this_orient = np.zeros((rows, cols))
        energy = np.zeros((rows, cols))
        max_an = np.zeros((rows, cols))

        for s in range(nscale):
            lfilter = log_gabor[s] * spread
            EO[s, o] = np.fft.ifft2(imagefft * lfilter)
            an = np.abs(EO[s, o])
            sum_an_this_orient += an
            sum_e_this_orient += np.real(EO[s, o])
            sum_o_this_orient += np.imag(EO[s, o])

            if s == 0:
                tau = np.median(sum_an_this_orient.flatten()) / np.sqrt(np.log(4))
                max_an = an 
            else:
                max_an = np.maximum(max_an, an)

        EnergyV[:, :, 0] += sum_e_this_orient  # EnergyV contribution
        EnergyV[:, :, 1] += np.cos(angl) * sum_o_this_orient
        EnergyV[:, :, 2] += np.sin(angl) * sum_o_this_orient

        XEnergy = np.sqrt(sum_e_this_orient**2 + sum_o_this_orient**2) + epsilon
        MeanE = sum_e_this_orient / XEnergy
        MeanO = sum_o_this_orient / XEnergy
        
        for s in range(nscale):
            E = np.real(EO[s,o])  # Extract even convolution results
            O = np.imag(EO[s,o])  # Extract odd convolution results
            energy += E * MeanE + O * MeanO - np.abs(E * MeanO - O * MeanE)

        total_tau = tau * (1 - (1/mult)**nscale) / (1 - (1/mult))
        est_noise_energy_mean = total_tau * np.sqrt(np.pi / 2)
        est_noise_energy_sigma = total_tau * np.sqrt((4 - np.pi) / 2)
        T = est_noise_energy_mean + k * est_noise_energy_sigma
        energy = np.maximum(energy - T, 0)

        width = (sum_an_this_orient / (max_an + epsilon)) / nscale
        weight = 1.0 / (1 + np.exp(g * (cut_off - width)))

        PC[o] = weight * energy / (sum_an_this_orient + epsilon)
        pc_sum += PC[o]

    return PC


def rot45(A):
    idx = np.array([[4,1,2],
                    [7,5,3],
                    [8,9,6]]) - 1
    return A[tuple(np.unravel_index(idx, A.shape))]

# [4,1,2]
# [7,5,3]
# [8,9,6]

# [2,1,4]
# [3,5,7]
# [6,9,8]
def PC_LBPV(gc, o):
    Mi, Ni = gc.shape
    P = 8

    # P-neighbors
    K = np.array([[0, 0, 0],
                  [0, 0, 1],
                  [0, 0, 0]])

    # Gray-Scale Invariance
    s = np.zeros((Mi, Ni, P))
    gp = np.zeros((Mi, Ni, P))

    for p in range(P):
        gp[:, :, p] = ndimage.convolve(gc, K, mode='constant', cval=0.0)
        s[:, :, p] = (gp[:, :, p] - gc) >= 0
        K = rot45(K)

    # Uniform patterns
    term1 = np.abs(s[:, :, P - 1] - s[:, :, 0])
    term2 = np.zeros((Mi, Ni))

    for p in range(1, P):
        term2 += np.abs(s[:, :, p] - s[:, :, p - 1])

    U = term1 + term2

    # Rotation Invariance
    aux = np.sum(s, axis=2)
    LBP_ = (P + 1) * np.ones((Mi, Ni))
    LBP_[U <= 2] = aux[U <= 2]

    # Rotation Invariant Variance Measures
    mu_ = np.mean(gp, axis=2)
    VAR_ = np.mean((gp - mu_[:, :, np.newaxis]) ** 2, axis=2)

    # LBP variance (LBPV)
    _, _, ks = np.meshgrid(np.arange(1, Ni+1), np.arange(1, Mi+1), np.arange(0, P+2), indexing='ij')
    ks = ks.transpose(1,0,2)

    idx = np.tile(LBP_[:, :, np.newaxis], (P+2)) == ks
    
    xx = np.zeros(P + 2)
    ff = []

    for k in range(1, P + 3):
        aux = np.zeros((Mi, Ni))
        aux[idx[:, :, k - 1]] = VAR_[idx[:, :, k - 1]]
        xx[k - 1] = np.sum(aux)
        ff.append(f'lbpv{k}_o{o}')

    return xx, ff
