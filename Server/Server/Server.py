import datetime
import logging
import os
import time
from typing import Annotated, Optional

import ctk
import qt
import vtk

import slicer
from slicer import cli
from slicer.i18n import tr as _
from slicer.i18n import translate
from slicer.ScriptedLoadableModule import *
from slicer.util import VTKObservationMixin
from slicer.parameterNodeWrapper import (
    parameterNodeWrapper,
    WithinRange,
)
from slicer import vtkMRMLScalarVolumeNode


def print_format(*args):
    current_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f'{current_time} ', *args)  # 打印时间和响应数据


class Server(ScriptedLoadableModule):
    """Uses ScriptedLoadableModule base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def __init__(self, parent):
        ScriptedLoadableModule.__init__(self, parent)
        self.parent.title = _("Server")  # TODO: make this more human readable by adding spaces
        # TODO: set categories (folders where the module shows up in the module selector)
        self.parent.categories = [translate("qSlicerAbstractCoreModule", "iBrainImagePlatform")]
        self.parent.dependencies = []  # TODO: add here list of module names that this module requires
        self.parent.contributors = [
            "Shukang Zhang (NUAA.)"]  # TODO: replace with "Firstname Lastname (Organization)"
        # TODO: update with short description of the module and a link to online module documentation
        # _() function marks text as translatable to other languages
        self.parent.helpText = _("""
        This is an example of scripted loadable module bundled in an extension.
        See more information in <a href="https://github.com/organization/projectname#Server">module documentation</a>.
        """)
        # TODO: replace with organization, grant and thanks
        self.parent.acknowledgementText = _("""
        This file was originally developed by Jean-Christophe Fillion-Robin, Kitware Inc., Andras Lasso, PerkLab,
        and Steve Pieper, Isomics, Inc. and was partially funded by NIH grant 3P41RR013218-12S1.
        """)

        # Additional initialization step after application startup is complete
        slicer.app.connect("startupCompleted()", registerSampleData)


#
# Register sample data sets in Sample Data module
#


def registerSampleData():
    """Add data sets to Sample Data module."""
    # It is always recommended to provide sample data for users to make it easy to try the module,
    # but if no sample data is available then this method (and associated startupCompeted signal connection) can be removed.

    import SampleData

    iconsPath = os.path.join(os.path.dirname(__file__), "Resources/Icons")

    # To ensure that the source code repository remains small (can be downloaded and installed quickly)
    # it is recommended to store data sets that are larger than a few MB in a Github release.

    # Server1
    SampleData.SampleDataLogic.registerCustomSampleDataSource(
        # Category and sample name displayed in Sample Data module
        category="Server",
        sampleName="Server1",
        # Thumbnail should have size of approximately 260x280 pixels and stored in Resources/Icons folder.
        # It can be created by Screen Capture module, "Capture all views" option enabled, "Number of images" set to "Single".
        thumbnailFileName=os.path.join(iconsPath, "Server1.png"),
        # Download URL and target file name
        uris="https://github.com/Slicer/SlicerTestingData/releases/download/SHA256/998cb522173839c78657f4bc0ea907cea09fd04e44601f17c82ea27927937b95",
        fileNames="Server1.nrrd",
        # Checksum to ensure file integrity. Can be computed by this command:
        #  import hashlib; print(hashlib.sha256(open(filename, "rb").read()).hexdigest())
        checksums="SHA256:998cb522173839c78657f4bc0ea907cea09fd04e44601f17c82ea27927937b95",
        # This node name will be used when the data set is loaded
        nodeNames="Server1",
    )

    # Server2
    SampleData.SampleDataLogic.registerCustomSampleDataSource(
        # Category and sample name displayed in Sample Data module
        category="Server",
        sampleName="Server2",
        thumbnailFileName=os.path.join(iconsPath, "Server2.png"),
        # Download URL and target file name
        uris="https://github.com/Slicer/SlicerTestingData/releases/download/SHA256/1a64f3f422eb3d1c9b093d1a18da354b13bcf307907c66317e2463ee530b7a97",
        fileNames="Server2.nrrd",
        checksums="SHA256:1a64f3f422eb3d1c9b093d1a18da354b13bcf307907c66317e2463ee530b7a97",
        # This node name will be used when the data set is loaded
        nodeNames="Server2",
    )


#
# ServerParameterNode
#
def printClass(my_instance, self):
    attributes = [attr for attr in dir(my_instance) if
                  not attr.startswith('_') and not callable(getattr(my_instance, attr))]
    methods = [method for method in dir(my_instance) if
               not method.startswith('_') and callable(getattr(my_instance, method))]
    _methods = [method for method in dir(my_instance) if
                method.startswith('_') and callable(getattr(my_instance, method))]
    with open(self.resourcePath("instance.py"), 'w') as f:
        f.write('Instance attributes:\n')
        for attr in attributes:
            f.write(f"\t{attr}: {getattr(my_instance, attr)}\n")

        f.write('\nInstance methods:')
        for method in methods:
            f.write(f"\t{method}: {getattr(my_instance, method)}()\n")
        f.write('\nPrivate methods:')
        for method in _methods:
            f.write(f"\t{method}: {getattr(my_instance, method)}()\n")




@parameterNodeWrapper
class ServerParameterNode:
    """
    The parameters needed by module.

    inputVolume - The volume to threshold.
    imageThreshold - The value at which to threshold the input volume.
    invertThreshold - If true, will invert the threshold.
    thresholdedVolume - The output volume that will contain the thresholded volume.
    invertedVolume - The output volume that will contain the inverted thresholded volume.
    """

    inputVolume: vtkMRMLScalarVolumeNode
    imageThreshold: Annotated[float, WithinRange(-100, 500)] = 100
    invertThreshold: bool = False
    thresholdedVolume: vtkMRMLScalarVolumeNode
    invertedVolume: vtkMRMLScalarVolumeNode
    imageServerUrl: str = 'http://localhost:5000'
    connected: bool = False
    port: str
    listenHost: str


#
# ServerWidget
#


class ServerWidget(ScriptedLoadableModuleWidget, VTKObservationMixin):
    """Uses ScriptedLoadableModuleWidget base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def __init__(self, parent=None) -> None:
        """Called when the user opens the module the first time and the widget is initialized."""
        ScriptedLoadableModuleWidget.__init__(self, parent)
        VTKObservationMixin.__init__(self)  # needed for parameter node observation
        self.httpNetworkManger = None
        self.logic = None
        self._parameterNode = None
        self._parameterNodeGuiTag = None
        self.flask_thread = None
        self.parent = parent

        self.starting = False

    def start_server(self):
        from server_setup_thread import FlaskProgress
        if self.flask_thread is not None:
            self.flask_thread.stop()
            self.flask_thread = None
        print("Flask thread will setup.")
        self.flask_thread = FlaskProgress(self.logMessage)
        self.flask_thread.start()
        self.flask_thread.update_state.connect(self.get_server_info)
        self.starting = False

    def init_server(self):
        self.logMessage(f"<h3>Query the running server.</<h3>")
        self.starting = True
        self.get_stop_server()


    def close_server(self):
        self.starting = False
        self.get_stop_server()
        if self.flask_thread is not None:
            logging.info("Flask thread will be closed.")
            self.flask_thread.stop()
        self.flask_thread = None
        self.get_server_info()

    def test(self):

        while True:
            print(1)
            time.sleep(100)

    def setup(self) -> None:

        # t= threading.Thread(target=self.test)
        # qt.QObject().moveToThread(t)
        from config import init_config, init_env
        init_env(self.resourcePath('Config/requirements.txt'),self.resourcePath('wheels'))
        init_config(self.resourcePath('Config/config.yml'))

        # printClass(qt.Signal(),self)
        """Called when the user opens the module the first time and the widget is initialized."""
        ScriptedLoadableModuleWidget.setup(self)
        # self.init_server()
        # app = Flask(__name__)
        # app.run('127.0.0.1', 5000)
        # thread = threading.Thread(target=self.run  )
        # thread.start()
        # Load widget from .ui file (created by Qt Designer).
        # Additional widgets can be instantiated manually and added to self.layout.
        uiWidget = slicer.util.loadUI(self.resourcePath("UI/Server.ui"))
        self.layout.addWidget(uiWidget)
        self.ui = slicer.util.childWidgetVariables(uiWidget)
        # slicer.util.findChild(self.ui.dataPathEdit,'QCompleter')
        # print(self.ui.dataPathEdit.children()[1].setCurrentRow(['.']))
        # printClass(self.ui.dataPathEdit.children()[1],self)
        self.ui.imageServerStateToolButton.setIcon(qt.QIcon(self.resourcePath("Icons/disconnect.svg")))
        self.ui.imageServerStateToolButton.setIconSize(qt.QSize(15, 15))
        self.ui.clearToolButton.setIcon(qt.QIcon(self.resourcePath("Icons/clear.svg")))
        self.ui.clearToolButton.setIconSize(qt.QSize(15, 15))

        # Set scene in MRML widgets. Make sure that in Qt designer the top-level qMRMLWidget's
        # "mrmlSceneChanged(vtkMRMLScene*)" signal in is connected to each MRML widget's.
        # "setMRMLScene(vtkMRMLScene*)" slot.
        uiWidget.setMRMLScene(slicer.mrmlScene)
        self.uiWidget = uiWidget

        # Create logic class. Logic implements all computations that should be possible to run
        # in batch mode, without a graphical  user interface.
        self.logic = ServerLogic()

        # Connections

        # These connections ensure that we update parameter node when scene is closed
        self.addObserver(slicer.mrmlScene, slicer.mrmlScene.StartCloseEvent, self.onSceneStartClose)
        self.addObserver(slicer.mrmlScene, slicer.mrmlScene.EndCloseEvent, self.onSceneEndClose)
        # Buttons
        self.httpNetworkManger = qt.QNetworkAccessManager(uiWidget)
        self.stop_httpNetworkManger = qt.QNetworkAccessManager(uiWidget)

        self.httpTimer = qt.QTimer()
        self.httpTimer.setInterval(5000)
        self.httpTimer.setSingleShot(True)

        self.httpStopTimer = qt.QTimer()
        self.httpStopTimer.setInterval(5000)
        self.httpStopTimer.setSingleShot(True)
        self.ui.stopButton.clicked.connect(self.close_server)
        self.ui.startButton.clicked.connect(self.init_server)
        self.ui.clearToolButton.clicked.connect(lambda: self.ui.logMessageEdit.clear())
        self.ui.applyButton.clicked.connect(self.onApplyButton)
        # printClass(self.ui.startButton.clicked,self)

        # Make sure parameter node is initialized (needed for module reload)
        self.initializeParameterNode()
        self.init_server()


    def cleanup(self) -> None:
        """Called when the application closes and the module widget is destroyed."""
        self.close_server()
        self.removeObservers()

    def logMessage(self, message):
        self.ui.logMessageEdit.insertHtml(f'{message}')
        self.ui.logMessageEdit.insertPlainText("\n")
        self.ui.logMessageEdit.ensureCursorVisible()
        self.ui.logMessageEdit.repaint()
    def handle_response(self, reply=None):
        self.httpTimer.stop()
        if reply is not None and reply.error() == qt.QNetworkReply.NoError:
            self.set_connect_state(True)

        else:
            self.set_connect_state(False)
            print_format("[Error]: Error in connecting data server.")

    def get_server_info(self, state=None):
        self.ui.startButton.setEnabled(False)
        self.ui.stopButton.setEnabled(False)
        self.httpTimer.timeout.connect(self.handle_response)
        self.httpTimer.stop()
        self.httpTimer.start()
        url = f'{self._parameterNode.imageServerUrl}/server/control/info'
        self.httpNetworkManger.finished.connect(self.handle_response)
        request = qt.QNetworkRequest(qt.QUrl(url))
        self.httpNetworkManger.get(request)

    def get_stop_server(self):
        self.ui.startButton.setEnabled(False)
        self.ui.stopButton.setEnabled(False)
        url = f'{self._parameterNode.imageServerUrl}/server/control/stop'
        request = qt.QNetworkRequest(qt.QUrl(url))
        self.httpStopTimer.stop()
        self.httpStopTimer.timeout.connect(lambda: self.start_server() if self.starting else print("Server stop."))
        self.httpStopTimer.start()
        self.stop_httpNetworkManger.get(request)
        self.stop_httpNetworkManger.finished.connect(lambda: self.start_server() if self.starting else print("Server stop."))


    def enter(self) -> None:
        """Called each time the user opens this module."""
        # Make sure parameter node exists and observed

        self.initializeParameterNode()

    def exit(self) -> None:
        """Called each time the user opens a different module."""
        # Do not react to parameter node changes (GUI will be updated when the user enters into the module)

        if self._parameterNode:
            self._parameterNode.disconnectGui(self._parameterNodeGuiTag)
            self._parameterNodeGuiTag = None
            self.removeObserver(self._parameterNode, vtk.vtkCommand.ModifiedEvent, self._checkCanApply)

    def onSceneStartClose(self, caller, event) -> None:
        """Called just before the scene is closed."""
        # Parameter node will be reset, do not use it anymore
        self.setParameterNode(None)

    def onSceneEndClose(self, caller, event) -> None:
        """Called just after the scene is closed."""
        # If this module is shown while the scene is closed then recreate a new parameter node immediately
        if self.parent.isEntered:
            self.initializeParameterNode()

    def initializeParameterNode(self) -> None:
        """Ensure parameter node exists and observed."""
        # Parameter node stores all user choices in parameter values, node selections, etc.
        # so that when the scene is saved and reloaded, these settings are restored.
        from config import get_config

        self.setParameterNode(self.logic.getParameterNode())
        port = get_config()['server']['port']
        self._parameterNode.imageServerUrl = f'http://localhost:{port}'
        self.ui.dataPathEdit.currentPath = get_config()['server']['upload_path']
        self.ui.dataPathEdit.currentPathChanged.connect(self._checkCanApply)
        self.ui.dataPathEdit.filters = ctk.ctkPathLineEdit.Dirs

        self.ui.outpathPathEdit.currentPath = get_config()['server']['output_path']
        self.ui.outpathPathEdit.currentPathChanged.connect(self._checkCanApply)
        self.ui.outpathPathEdit.filters = ctk.ctkPathLineEdit.Dirs

        self.ui.cachePathEdit.currentPath = get_config()['server']['cache_path']
        self.ui.cachePathEdit.currentPathChanged.connect(self._checkCanApply)
        self.ui.cachePathEdit.filters = ctk.ctkPathLineEdit.Dirs

        self.ui.rPathEdit.currentPath = get_config()['env']['r_path']
        self.ui.rPathEdit.currentPathChanged.connect(self._checkCanApply)
        self.ui.rPathEdit.filters = ctk.ctkPathLineEdit.Dirs


        self._parameterNode.listenHost = get_config()['server']['host']
        self._parameterNode.port = str(get_config()['server']['port'])
        # Select default input nodes if nothing is selected yet to save a few clicks for the user
        if not self._parameterNode.inputVolume:
            firstVolumeNode = slicer.mrmlScene.GetFirstNodeByClass("vtkMRMLScalarVolumeNode")
            if firstVolumeNode:
                self._parameterNode.inputVolume = firstVolumeNode
        self._checkCanApply()

    def setParameterNode(self, inputParameterNode: Optional[ServerParameterNode]) -> None:
        """
        Set and observe parameter node.
        Observation is needed because when the parameter node is changed then the GUI must be updated immediately.
        """

        if self._parameterNode:
            self._parameterNode.disconnectGui(self._parameterNodeGuiTag)
            self.removeObserver(self._parameterNode, vtk.vtkCommand.ModifiedEvent, self._checkCanApply)
        self._parameterNode = inputParameterNode
        if self._parameterNode:
            # Note: in the .ui file, a Qt dynamic property called "SlicerParameterName" is set on each
            # ui element that needs connection.
            self._parameterNodeGuiTag = self._parameterNode.connectGui(self.ui)
            self.addObserver(self._parameterNode, vtk.vtkCommand.ModifiedEvent, self._checkCanApply)
            self._checkCanApply()

    def _checkCanApply(self, caller=None, event=None) -> None:
        print(self.ui.dataPathEdit.currentPath)
        if self.ui.dataPathEdit.currentPath == "":
            self.ui.applyButton.toolTip = _("Compute Data path")
            self.ui.applyButton.enabled = False
        elif self.ui.outpathPathEdit.currentPath == "":
            self.ui.applyButton.toolTip = _("Compute Output path")
            self.ui.applyButton.enabled = False
        elif self.ui.cachePathEdit.currentPath == "":
            self.ui.applyButton.toolTip = _("Compute Cache path")
            self.ui.applyButton.enabled = False
        elif self.ui.rPathEdit.currentPath == "":
            self.ui.applyButton.toolTip = _("Compute R path")
            self.ui.applyButton.enabled = False
        elif self._parameterNode.listenHost == "":
            self.ui.applyButton.toolTip = _("Compute Host")
            self.ui.applyButton.enabled = False
        elif self._parameterNode.port == "":
            self.ui.applyButton.toolTip = _("Compute Port")
            self.ui.applyButton.enabled = False
        else:
            self.ui.applyButton.toolTip = _("Apply")
            self.ui.applyButton.enabled = True

    def onApplyButton(self) -> None:
        from config import get_config, save_config
        reply = qt.QMessageBox.warning( self.uiWidget,'Warnning', 'Applying these changes will restart the server, do you want to continue?', qt.QMessageBox.Yes | qt.QMessageBox.No, qt.QMessageBox.No)
        if reply == qt.QMessageBox.Yes:
            get_config()['server']['upload_path'] = self.ui.dataPathEdit.currentPath
            get_config()['server']['output_path'] = self.ui.outpathPathEdit.currentPath
            get_config()['server']['cache_path'] = self.ui.cachePathEdit.currentPath
            get_config()['env']['r_path'] = self.ui.rPathEdit.currentPath
            get_config()['server']['host'] = self._parameterNode.listenHost
            get_config()['server']['port'] = int(self._parameterNode.port)
            save_config(self.resourcePath("Config/config.yml"))
            port = get_config()['server']['port']
            self._parameterNode.imageServerUrl = f'http://localhost:{port}'
            self.init_server()


    def set_connect_state(self, connected):
        if connected:
            self.ui.startButton.setEnabled(False)
            self.ui.stopButton.setEnabled(True)
            self.ui.imageServerStateToolButton.setIcon(qt.QIcon(self.resourcePath("Icons/connect.svg")))
            self.ui.imageServerStateToolButton.setIconSize(qt.QSize(15, 15))
        else:
            self.ui.startButton.setEnabled(True)
            self.ui.stopButton.setEnabled(False)
            self.ui.imageServerStateToolButton.setIcon(qt.QIcon(self.resourcePath("Icons/disconnect.svg")))
            self.ui.imageServerStateToolButton.setIconSize(qt.QSize(15, 15))


#
# ServerLogic
#


class ServerLogic(ScriptedLoadableModuleLogic):
    """This class should implement all the actual
    computation done by your module.  The interface
    should be such that other python code can import
    this class and make use of the functionality without
    requiring an instance of the Widget.
    Uses ScriptedLoadableModuleLogic base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def __init__(self) -> None:
        """Called when the logic class is instantiated. Can be used for initializing member variables."""
        ScriptedLoadableModuleLogic.__init__(self)

    def getParameterNode(self):
        return ServerParameterNode(super().getParameterNode())

    def process(self,
                inputVolume: vtkMRMLScalarVolumeNode,
                outputVolume: vtkMRMLScalarVolumeNode,
                imageThreshold: float,
                invert: bool = False,
                showResult: bool = True) -> None:
        """
        Run the processing algorithm.
        Can be used without GUI widget.
        :param inputVolume: volume to be thresholded
        :param outputVolume: thresholding result
        :param imageThreshold: values above/below this threshold will be set to 0
        :param invert: if True then values above the threshold will be set to 0, otherwise values below are set to 0
        :param showResult: show output volume in slice viewers
        """

        if not inputVolume or not outputVolume:
            raise ValueError("Input or output volume is invalid")

        import time

        startTime = time.time()
        logging.info("Processing started")

        # Compute the thresholded output volume using the "Threshold Scalar Volume" CLI module
        cliParams = {
            "InputVolume": inputVolume.GetID(),
            "OutputVolume": outputVolume.GetID(),
            "ThresholdValue": imageThreshold,
            "ThresholdType": "Above" if invert else "Below",
        }
        cliNode = slicer.cli.run(slicer.modules.thresholdscalarvolume, None, cliParams, wait_for_completion=True,
                                 update_display=showResult)
        # We don't need the CLI module node anymore, remove it to not clutter the scene with it
        slicer.mrmlScene.RemoveNode(cliNode)

        stopTime = time.time()
        logging.info(f"Processing completed in {stopTime - startTime:.2f} seconds")


#
# ServerTest
#


class ServerTest(ScriptedLoadableModuleTest):
    """
    This is the test case for your scripted module.
    Uses ScriptedLoadableModuleTest base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def setUp(self):
        """Do whatever is needed to reset the state - typically a scene clear will be enough."""
        slicer.mrmlScene.Clear()

    def runTest(self):
        """Run as few or as many tests as needed here."""
        self.setUp()
        self.test_Server1()

    def test_Server1(self):
        """Ideally you should have several levels of tests.  At the lowest level
        tests should exercise the functionality of the logic with different inputs
        (both valid and invalid).  At higher levels your tests should emulate the
        way the user would interact with your code and confirm that it still works
        the way you intended.
        One of the most important features of the tests is that it should alert other
        developers when their changes will have an impact on the behavior of your
        module.  For example, if a developer removes a feature that you depend on,
        your test should break so they know that the feature is needed.
        """

        self.delayDisplay("Starting the test")

        # Get/create input data

        import SampleData

        registerSampleData()
        inputVolume = SampleData.downloadSample("Server1")
        self.delayDisplay("Loaded test data set")

        inputScalarRange = inputVolume.GetImageData().GetScalarRange()
        self.assertEqual(inputScalarRange[0], 0)
        self.assertEqual(inputScalarRange[1], 695)

        outputVolume = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLScalarVolumeNode")
        threshold = 100

        # Test the module logic

        logic = ServerLogic()

        # Test algorithm with non-inverted threshold
        logic.process(inputVolume, outputVolume, threshold, True)
        outputScalarRange = outputVolume.GetImageData().GetScalarRange()
        self.assertEqual(outputScalarRange[0], inputScalarRange[0])
        self.assertEqual(outputScalarRange[1], threshold)

        # Test algorithm with inverted threshold
        logic.process(inputVolume, outputVolume, threshold, False)
        outputScalarRange = outputVolume.GetImageData().GetScalarRange()
        self.assertEqual(outputScalarRange[0], inputScalarRange[0])
        self.assertEqual(outputScalarRange[1], inputScalarRange[1])

        self.delayDisplay("Test passed")
