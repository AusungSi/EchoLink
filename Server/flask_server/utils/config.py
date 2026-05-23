import os
import os.path

# 尝试导入qt模块，如果失败则设置为None（用于非Slicer环境）
try:
    import qt
except ImportError:
    qt = None

global_config = None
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


def _apply_env_overrides(result):
    env_map = {
        'API_KEY': 'ECHOLINK_API_KEY',
        'BASE_URL': 'ECHOLINK_BASE_URL',
        'EXPORT_FOLDER': 'ECHOLINK_EXPORT_FOLDER',
        'HOST': 'ECHOLINK_HOST_URL',
        'IMAGE_MAX_SIZE': 'ECHOLINK_IMAGE_MAX_SIZE',
        'R_EXE_PATH': 'ECHOLINK_R_EXE_PATH',
        'R_HOME': 'ECHOLINK_R_HOME',
        'R_SCRIPT_PATH': 'ECHOLINK_R_SCRIPT_PATH',
        'TEMP_FOLDER': 'ECHOLINK_TEMP_FOLDER',
        'UPLOAD_FOLDER': 'ECHOLINK_UPLOAD_FOLDER',
    }
    for config_key, env_key in env_map.items():
        env_value = os.environ.get(env_key)
        if env_value:
            if config_key == 'IMAGE_MAX_SIZE':
                try:
                    result[config_key] = int(env_value)
                except ValueError:
                    pass
            else:
                result[config_key] = env_value

    server_cfg = result.setdefault('server', {})
    if os.environ.get('ECHOLINK_SERVER_HOST'):
        server_cfg['host'] = os.environ['ECHOLINK_SERVER_HOST']
    if os.environ.get('ECHOLINK_SERVER_PORT'):
        try:
            server_cfg['port'] = int(os.environ['ECHOLINK_SERVER_PORT'])
        except ValueError:
            pass
    if os.environ.get('ECHOLINK_DATA_SERVER_URL'):
        server_cfg['data-server-url'] = os.environ['ECHOLINK_DATA_SERVER_URL']
    if os.environ.get('ECHOLINK_SERVER_APIKEY'):
        server_cfg['apikey'] = os.environ['ECHOLINK_SERVER_APIKEY']
    return result


def init_config(config_path):
    import yaml
    with open(config_path, 'r', encoding='utf-8') as f:
        result = yaml.load(f.read(), Loader=yaml.FullLoader)
    result = _apply_env_overrides(result)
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

    # 只在qt模块可用时使用QSettings
    if qt is not None:
        qt.QSettings().setValue("iBrainImagePlatform/config",global_config)

    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    if TEMP_FOLDER and not os.path.exists(TEMP_FOLDER):
        os.makedirs(TEMP_FOLDER, exist_ok=True)
    if EXPORT_FOLDER and not os.path.exists(EXPORT_FOLDER):
        os.makedirs(EXPORT_FOLDER, exist_ok=True)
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
