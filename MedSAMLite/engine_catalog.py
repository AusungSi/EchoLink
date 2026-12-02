import os

"""Declarative MedSAM engine catalog."""

def build_engine_catalog(server_dir, ui):
    return [
            {
                'name': 'Classic MedSAM',
                'description': 'Classic MedSAM engine uses PyTorch. It supports GPU and approximate segmentation calculation for faster results.',
                'default checkpoint': os.path.join(server_dir, 'medsam_interface/models/classic/medsam_lite.pth'),
                'controls to hide': [ui.lblSubModel, ui.cmbSubModel],
                'controls to show': [ui.lblSpeedQuality, ui.cmbSpeed],
                'url': 'https://drive.google.com/drive/folders/1cSLWY_kwiV3JXRNJktZSbhUwMxZ5eV-q?usp=sharing',
                'submodels': {}
            },
            {
                'name': 'OpenVino MedSAM',
                'description': 'OpenVino MedSAM is faster than Classic MedSAM on CPU as it uses OpenVINO. Approximate segmentation calculation for faster results are supported. No GPU support.',
                'default checkpoint': os.path.join(server_dir, 'medsam_interface/models/openvino/medsam_lite_image_encoder.xml'),
                'controls to hide': [ui.lblSubModel, ui.cmbSubModel],
                'controls to show': [ui.lblSpeedQuality, ui.cmbSpeed],
                'url': 'https://drive.google.com/drive/folders/1FTwy6uOUFIrWnrkBbTNufv8N9r34hmeG?usp=sharing',
                'submodels': {}
            },
            {
                'name': 'Medficient SAM',
                'description': 'Medficient SAM is an efficient and high accuracy alternative to classic MedSAMLite that can benefit from an existing NVIDIA GPU for faster segmentations. No approximate segmentation support.',
                'default checkpoint': os.path.join(server_dir, 'medsam_interface/models/medficient/model.pth'),
                'controls to hide': [ui.lblSpeedQuality, ui.cmbSpeed, ui.lblSubModel, ui.cmbSubModel],
                'controls to show': [],
                'url': 'https://drive.google.com/drive/folders/1gzNPIEe9NX444EaFEHw58Wt23q_5OyNJ?usp=sharing',
                'submodels': {}
            },
            {
                'name': 'DAFT MedSAM',
                'description': 'DAFT MedSAM is one of the fastest engines as it uses a relatively smaller data-specific model and OpenVINO backend. No approximate segmentation nor GPU support and need for user\'s mindful model selection are the cons.',
                'default checkpoint': '',
                'controls to hide': [ui.lblSpeedQuality, ui.cmbSpeed],
                'controls to show': [ui.lblSubModel, ui.cmbSubModel],
                'url': '',
                'submodels': {
                    '3D (CT, MR, PTE)': {'checkpoint': os.path.join(server_dir, 'medsam_interface/models/daft/3D/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1jR7Qz-RSm-uDaZzpOxFI4wBFeCxeSFEb?usp=drive_link'},
                    'Dermoscopy': {'checkpoint': os.path.join(server_dir, 'medsam_interface/models/daft/Dermoscopy/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1Zwwp0kScYJsLB1exs63B_HODT-9csj_g?usp=drive_link'},
                    'Endoscopy': {'checkpoint': os.path.join(server_dir, 'medsam_interface/models/daft/Endoscopy/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1-QrmdwEUYEZsrXlEilhrovP-299li1J-?usp=drive_link'},
                    'Fundus': {'checkpoint': os.path.join(server_dir, 'medsam_interface/models/daft/Fundus/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1I2QESz1VXcKDrKDg-Er44PqwS00vtSMc?usp=drive_link'},
                    'general': {'checkpoint': os.path.join(server_dir, 'medsam_interface/models/daft/general/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1ojqPtCYwh-bzPdgA7GS0Zt78AO3cjde5?usp=drive_link'},
                    'Mammography': {'checkpoint': os.path.join(server_dir, 'medsam_interface/models/daft/Mammography/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1kS0s7fcIlXE-hS0-sWDNWXWHQ9hxqHhh?usp=drive_link'},
                    'Microscopy': {'checkpoint': os.path.join(server_dir, 'medsam_interface/models/daft/Microscopy/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1p788QfFuLZW2XBKyjpbS9leoWOJhn5wg?usp=drive_link'},
                    'OCT': {'checkpoint': os.path.join(server_dir, 'medsam_interface/models/daft/OCT/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1RcX686vYU-jHWwi8NZ9JWKSc61vmF_XB?usp=drive_link'},
                    'US': {'checkpoint': os.path.join(server_dir, 'medsam_interface/models/daft/US/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1dWifPYpA168KbUoKF5XWBnCBaU4fzeMm?usp=drive_link'},
                    'XRay': {'checkpoint': os.path.join(server_dir, 'medsam_interface/models/daft/XRay/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/120gqhi-psC0c1W-D18iXiya9zuH2a9nX?usp=drive_link'},
                }
            },
        ]


