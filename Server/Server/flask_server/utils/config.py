import os.path

# 尝试导入qt模块，如果失败则设置为None（用于非Slicer环境）
try:
    import qt
except ImportError:
    qt = None

global_config = None
UPLOAD_FOLDER = None
UPLOAD_FOLDER = None
TEMP_FOLDER = None
FILE_REQUEST_BASE_URL = None
API_KEY = None
BASE_URL = None
HOST = None
R_HOME = None
R_EXE_PATH = None
IMAGE_MAX_SIZE = None
R_SCRIPT_PATH = None
EXPORT_FOLDER = None
LAW =None

def get_config():
    return global_config


def get_server_url():
    host = get_config()['server']['host']
    if host=='0.0.0.0':
        host = '127.0.0.1'
    return f'{get_config()["server"]["protocol"]}{host}:{get_config()["server"]["port"]}{get_config()["server"]["endpoint"]}'
def init_config(config_path):
    import os

    import yaml
    with open(config_path, 'r', encoding='utf-8') as f:
        result = yaml.load(f.read(), Loader=yaml.FullLoader)
    print(result, type(result))
    global UPLOAD_FOLDER,TEMP_FOLDER,FILE_REQUEST_BASE_URL,API_KEY,BASE_URL,HOST,R_HOME,R_EXE_PATH,IMAGE_MAX_SIZE,R_SCRIPT_PATH,EXPORT_FOLDER,LAW,global_config
    UPLOAD_FOLDER = result['UPLOAD_FOLDER']
    TEMP_FOLDER = result['TEMP_FOLDER']
    FILE_REQUEST_BASE_URL = result['FILE_REQUEST_BASE_URL']
    API_KEY = result['API_KEY']
    BASE_URL = result['BASE_URL']
    HOST = result['HOST']
    R_HOME = result['R_HOME']
    R_EXE_PATH = result['R_EXE_PATH']
    IMAGE_MAX_SIZE = result['IMAGE_MAX_SIZE']
    R_SCRIPT_PATH = result['R_SCRIPT_PATH']
    EXPORT_FOLDER = result['EXPORT_FOLDER']
    LAW = result['LAW']

    global_config = result
    global_config['serverUrl'] = get_server_url()
    global_config['serverUrl'] = 'http://localhost'
    
    # 只在qt模块可用时使用QSettings
    if qt is not None:
        qt.QSettings().setValue("iBrainImagePlatform/config",global_config)
    
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)
def init_env(requirements,wheels_dir=""):
    # 这个函数需要Slicer环境，在独立Flask应用中跳过
    try:
        import qt
        import slicer.util
        from slicer.i18n import tr
        from slicer.util import createProgressDialog
    except ImportError:
        print("Warning: Slicer modules not available. Skipping environment initialization.")
        return

    progressbar = createProgressDialog(autoClose=False, windowTitle=tr("Initializing environment"))

    progressbar.setWindowModality(qt.Qt.WindowModal)
    progressbar.value = 1
    progressbar.show()
    # 读取requirements.txt文件
    with open(requirements, 'r') as file:
        packages = file.readlines()

    # 安装未安装的包
    for i, package in enumerate(packages):
        package_name = str(package).strip().split(":")
        print(package_name)
        name = package_name[0]
        package = package_name[1]
        progressbar.value = i / len(packages) * 100
        try:
            __import__(name)
            del name
        except ImportError:
            # install the package
            progressbar.labelText = tr("Installing dependency packages: ") + package
            try:
                print(os.path.normpath(wheels_dir).replace('\\','/'))
                slicer.util.pip_install(package+" --no-index --find-links "+os.path.normpath(wheels_dir).replace('\\','/'))
            except Exception as e:
                progressbar.labelText = tr(
                    f"An error occurred while installing the package '{package}. Please report the error from Python Console to the developers.")
                return
    progressbar.close()

def save_config(config_path):
    with open(config_path, 'w') as file:
        yaml.dump(global_config, file)
if __name__ == '__main__':
    init_config("./Resources/Config/config.yml")