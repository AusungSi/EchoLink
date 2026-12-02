"""Subprocess entry point; keep PyRadiomics dependencies out of Flask and Slicer."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import SimpleITK as sitk
from radiomics import featureextractor


def run(inputs, output):
    jobs = json.loads(Path(inputs).read_text(encoding='utf-8'))
    extractor = featureextractor.RadiomicsFeatureExtractor(binWidth=16, force2D=True)
    extractor.disableAllFeatures()
    for group in ('firstorder', 'glcm', 'glrlm'):
        extractor.enableFeatureClassByName(group)
    rows = []
    for job in jobs:
        image = sitk.ReadImage(job['image'])
        if image.GetNumberOfComponentsPerPixel() != 1:
            image = sitk.VectorIndexSelectionCast(image, 0)
        source_mask = sitk.ReadImage(job['mask'])
        binary = (sitk.GetArrayFromImage(source_mask) > 0).astype(np.uint8)
        if image.GetSize() != source_mask.GetSize() or not binary.any():
            raise ValueError('Image and mask geometry does not match, or the mask is empty')
        mask = sitk.GetImageFromArray(binary)
        mask.CopyInformation(image)
        result = extractor.execute(image, mask)
        features = {}
        for key, value in result.items():
            if key.startswith('original_') and np.asarray(value).ndim == 0:
                number = float(value)
                features[key] = number if math.isfinite(number) else None
        rows.append(features)
    Path(output).write_text(json.dumps(rows, allow_nan=False), encoding='utf-8')


if __name__ == '__main__':
    run(*sys.argv[1:])
