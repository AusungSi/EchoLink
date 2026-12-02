"""Register the two project modules in an existing Slicer installation."""
import os
import site
from pathlib import Path

import qt
import slicer

root = Path(__file__).resolve().parents[1]
if os.environ.get('ECHOLINK_SLICER_DEPS'):
    site.addsitedir(os.environ['ECHOLINK_SLICER_DEPS'])

factory = slicer.app.moduleManager().factoryManager()
names = ['MedSAMLite', 'EcholinkPlatform']
for name in names:
    factory.registerModule(qt.QFileInfo(str(root / name / (name + '.py'))))
if not factory.loadModules(names):
    raise RuntimeError('Could not load MedSAMLite or EcholinkPlatform')
slicer.util.selectModule('EcholinkPlatform')
