"""Small, inspectable workers for the dataset workflow."""
import csv
import html
import json
import re
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image

from .catalog import public_row

ID_COLUMNS = ('dataset_id', 'image_id', 'case_id', 'case_index', 'group', 'modality')


def write_csv(path, rows):
    with Path(path).open('w', newline='', encoding='utf-8-sig') as f:
        fields = list(dict.fromkeys(k for row in rows for k in row))
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def basic_features(image_path, mask_path):
    with Image.open(image_path) as img, Image.open(mask_path) as mask:
        image = np.asarray(img.convert('L'), dtype=np.float64)
        roi = np.asarray(mask.convert('L')) > 0
    if roi.shape != image.shape:
        raise ValueError('原图与掩膜尺寸不一致')
    pixels = image[roi]
    if not len(pixels):
        raise ValueError('掩膜为空')
    return {'area_pixels': int(len(pixels)), 'mean_intensity': float(np.mean(pixels)),
            'std_intensity': float(np.std(pixels)), 'p10_intensity': float(np.percentile(pixels, 10)),
            'median_intensity': float(np.median(pixels)), 'p90_intensity': float(np.percentile(pixels, 90))}


def external(command, cwd, timeout):
    try:
        result = subprocess.run(command, cwd=cwd, capture_output=True, encoding='utf-8', errors='replace',
                                timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f'运行 {Path(command[0]).name} 失败: {exc}') from exc
    (cwd / 'worker.log').write_text(result.stdout + '\n' + result.stderr, encoding='utf-8')
    if result.returncode:
        lines = [line for line in (result.stderr or result.stdout).splitlines() if line.strip()]
        raise RuntimeError('；'.join(lines[-5:])[:1000] or f'外部程序退出码: {result.returncode}')


def extraction(out, dataset_id, rows, method, config, progress):
    result_rows = [{k: row[k] for k in ID_COLUMNS if k != 'dataset_id'} for row in rows]
    for row, source in zip(result_rows, rows):
        row['dataset_id'] = dataset_id
        # R is executed in a Windows C locale in the isolated runner; keep the
        # machine-readable group key ASCII and leave display labels to the UI.
        row['group'] = source.get('class_id') or source.get('group')
    if method == 'radiomics':
        python = config.get('RADIOMICS_PYTHON')
        if not python or not Path(python).is_file():
            raise RuntimeError('PyRadiomics 环境不可用；请设置 RADIOMICS_PYTHON')
        manifest = out / 'inputs.json'
        manifest.write_text(json.dumps([{'image': str(r['_image']), 'mask': str(r['_mask'])} for r in rows]), encoding='utf-8')
        raw = out / 'engine-results.json'
        external([python, str(Path(__file__).with_name('radiomics_worker.py')), str(manifest), str(raw)], out, 900)
        results = json.loads(raw.read_text(encoding='utf-8'))
        if len(results) != len(rows) or not all(results):
            raise RuntimeError('PyRadiomics 未返回全部图像的特征')
        for row, result in zip(result_rows, results):
            row.update(result)
    else:
        for index, (row, source) in enumerate(zip(result_rows, rows), 1):
            try:
                row.update(basic_features(source['_image'], source['_mask']))
            except (ValueError, OSError) as exc:
                raise ValueError(f"{source['relative_path']}: {exc}") from exc
            progress(5 + 85 * index // len(rows))
    write_csv(out / 'features.csv', result_rows)
    return ['features.csv'] + (['worker.log'] if method == 'radiomics' else [])


def analysis(out, features, config, progress):
    rscript = config.get('RSCRIPT') or shutil.which('Rscript')
    if not rscript or not Path(rscript).is_file():
        raise RuntimeError('没有配置 Rscript；请设置 RSCRIPT')
    progress(10)
    external([str(rscript), '--vanilla', str(Path(__file__).with_name('statistical_analysis.R')),
              str(features), str(out)], out, 240)
    artifacts = ['statistics.csv', 'case_features.csv', 'group_plot.png', 'worker.log']
    if any(not (out / item).is_file() or not (out / item).stat().st_size for item in artifacts):
        raise RuntimeError('R 没有生成完整的统计结果')
    return artifacts


def export_dataset(out, rows, progress):
    meta = out / 'images.csv'
    write_csv(meta, [public_row(row) for row in rows])
    with ZipFile(out / 'dataset.zip', 'w', compression=ZIP_DEFLATED) as archive:
        archive.write(meta, 'images.csv')
        for i, row in enumerate(rows, 1):
            archive.write(row['_image'], 'images/' + row['relative_path'])
            if row['_mask']:
                archive.write(row['_mask'], 'images/' + str(Path(row['relative_path']).parent / 'mask' / row['_mask'].name).replace('\\', '/'))
            progress(5 + i * 85 // len(rows))
    return ['dataset.zip', 'images.csv']


def report(out, source, title, notes):
    with Path(source).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = list(reader)
    cells = lambda items, tag: ''.join(f'<{tag}>{html.escape(str(value))}</{tag}>' for value in items)
    text = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>' + html.escape(title)
            + '</title><style>body{max-width:1100px;margin:40px auto;font-family:sans-serif}td,th{padding:6px;border:1px solid #aaa}table{border-collapse:collapse}pre{white-space:pre-wrap}</style><h1>'
            + html.escape(title) + '</h1><p>研究统计报告草稿，不用于临床诊断。</p><pre>' + html.escape(notes)
            + '</pre><table><thead><tr>' + cells(header, 'th') + '</tr></thead><tbody>'
            + ''.join('<tr>' + cells(row, 'td') + '</tr>' for row in rows) + '</tbody></table></html>')
    (out / 'analysis-report.html').write_text(text, encoding='utf-8')
    return ['analysis-report.html']
