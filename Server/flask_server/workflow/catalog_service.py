"""Application service facade for dataset image catalogs."""
from .catalog import image_catalog, public_row


def list_public_images(folder, dataset_id, class_names):
    return [public_row(row) for row in image_catalog(folder, dataset_id, class_names).values()]
