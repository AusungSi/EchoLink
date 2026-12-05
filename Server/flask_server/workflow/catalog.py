"""Dataset image identities and the per-image mask storage contract."""
import hashlib
import io
import os
import re
import tempfile
import time
from pathlib import Path

from PIL import Image

CASE_KEY = re.compile(r'[A-Za-z0-9_-]{1,64}\Z')
IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg'}


def decimal_id(value):
    if isinstance(value, bool) or not re.fullmatch(r'[1-9][0-9]{0,18}', str(value or '')) or int(value) > 2**63 - 1:
        raise ValueError('ID 无效')
    return str(value)


def under(root, candidate):
    root = Path(root).resolve()
    result = Path(candidate).resolve()
    if not result.is_relative_to(root):
        raise ValueError('路径不属于当前数据集')
    return result


def dataset_folder(upload_root, dataset_id):
    root = Path(upload_root).resolve()
    folder = root / format(int(decimal_id(dataset_id)), 'X')
    if folder.resolve() != folder:
        raise ValueError('数据集目录不能是链接')
    return folder


def mask_for(image):
    suffix = image.stem[6:] if image.stem.startswith('image_') else image.stem
    return image.parent / 'mask' / f'mask_{suffix}.png'


def image_catalog(folder, dataset_id, class_names=None):
    folder = Path(folder)
    rows = {}
    for directory in sorted(folder.iterdir()) if folder.is_dir() else []:
        if not directory.is_dir() or directory.resolve() != directory or not re.fullmatch('[0-9A-Fa-f]+', directory.name):
            continue
        for case in sorted(directory.iterdir()):
            if not case.is_dir() or case.resolve() != case:
                continue
            for mode in sorted(case.iterdir()):
                if not mode.is_dir() or mode.resolve() != mode:
                    continue
                for image in sorted(mode.iterdir()):
                    if not image.is_file() or image.resolve() != image or image.suffix.lower() not in IMAGE_EXTENSIONS or image.stem.lower().startswith('mask'):
                        continue
                    relative = image.relative_to(folder).as_posix()
                    image_id = hashlib.sha256(f'{dataset_id}/{relative}'.encode()).hexdigest()[:32]
                    candidates = [mask_for(image), mode / mask_for(image).name]
                    mask = next((path for path in candidates if path.is_file() and path.resolve() == path), None)
                    rows[image_id] = {'image_id': image_id, 'case_index': case.name, 'case_id': f'{directory.name}/{case.name}',
                                      'class_id': directory.name, 'group': (class_names or {}).get(directory.name, directory.name),
                                      'modality': mode.name, 'filename': image.name, 'relative_path': relative,
                                      'has_mask': mask is not None, '_image': image, '_mask': mask}
    return rows


def public_row(row):
    return {k: v for k, v in row.items() if not k.startswith('_')}


def validate_image(file, max_bytes):
    blob = file.stream.read(max_bytes + 1)
    if not blob or len(blob) > max_bytes:
        raise ValueError('单个图像为空或超过上限')
    ext = {'.png': 'PNG', '.jpg': 'JPEG', '.jpeg': 'JPEG'}.get(Path(file.filename).suffix.lower())
    try:
        with Image.open(io.BytesIO(blob)) as img:
            if img.format != ext or img.width * img.height > 20_000_000:
                raise ValueError('仅支持扩展名匹配的 PNG 或 JPEG（最多 2000 万像素）')
            img.verify()
    except (OSError, Image.DecompressionBombError, SyntaxError) as exc:
        raise ValueError('图像文件损坏或不可读取') from exc
    return ('.png' if ext == 'PNG' else '.jpg'), blob


def write_atomic(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix='.writing-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(payload)
        last_error = None
        for attempt in range(5):
            try:
                os.replace(temp, path)
                last_error = None
                break
            except PermissionError as exc:
                # Windows file scanners and thumbnail/index readers can briefly
                # hold the destination. Retry the atomic swap before failing the
                # workflow task; never fall back to a partial write.
                last_error = exc
                if attempt == 4:
                    raise
                time.sleep(0.02 * (attempt + 1))
        if last_error is not None:
            raise last_error
    finally:
        Path(temp).unlink(missing_ok=True)
