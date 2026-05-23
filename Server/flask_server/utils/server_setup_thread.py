# -*- coding:utf-8 -*-
# Create with PyCharm.
# @Project Name: ImageManagePlatform
# @Author      : Shukang Zhang  
# @Owner       : fusheng
# @Data        : 2024/5/23
# @Time        : 下午6:40
# @Description :
import os
import sys
import time

from flask_server.utils import init_config
import qt

print(os.path.join(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__))))


class FlaskProgress(qt.QWidget):
    update_state = qt.Signal(bool)

    def __init__(self,logMessage):
        super().__init__()
        self.server = None
        self.flask_process = None
        self.started = False
        self.logMessage = logMessage

    def stop(self):
        if self.flask_process is None:
            return
        self.logMessage(f"<h3>Flask Server will shutdown.</<h3>")
        self.flask_process.terminate()
        self.flask_process.close()
        self.flask_process.waitForFinished()
        self.started = False
        self.update_state.emit(False)

    def start(self):
        self.run()

    def read_flask_output(self):
        try:
            out = self.flask_process.readAllStandardOutput().data().decode()
            print(out)
            self.logMessage(f"<span>{out}</<span>")
        except Exception as e:
            print(self.flask_process.readAllStandardOutput().data())
        if not self.started:
            self.started = True
            self.update_state.emit(True)

    def read_flask_error(self):
        try:
            out = self.flask_process.readAllStandardError().data().decode()
            print(out)
            self.logMessage(f"<span style='color: red;'>{out}</<span>")
        except Exception as e:
            print(self.flask_process.readAllStandardError().data())
        if not self.started:
            self.started = True
            self.update_state.emit(True)

    def run(self):
        from flask_server.utils import global_config
        print(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        run_message = f"Flask Server Will Start On {global_config['server']['host']}:{global_config['server']['port']}."
        self.logMessage(f"<h3>{run_message}</<h3>")

        os.environ['FLASK_APP'] = 'app.py'
        os.environ['FLASK_ENV'] = 'development'
        os.environ['FLASK_DEBUG'] = '0'
        self.flask_process = qt.QProcess()
        self.flask_process.setWorkingDirectory(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        self.flask_process.readyReadStandardOutput.connect(self.read_flask_output)
        self.flask_process.readyReadStandardError.connect(self.read_flask_error)
        self.flask_process.start('python', ['utils/app.py',
                                            '--listen', str(global_config['server']['host']),
                                            '--port', int(global_config['server']['port']),
                                            '--config-data', str(global_config)
                                            ])


if __name__ == '__main__':
    init_config('Resources/Config/config.yml')

    f = FlaskThread()
    f.start()
    while True:
        print(1)
        time.sleep(1)
