"""
Slicer文件通信模块
通过文件系统与3D Slicer进行通信
"""
import os
import json
import time
from flask import Blueprint, request
from flask_cors import cross_origin
from flask_server.utils.response_utils import response_success, response_error

slicer_comm_bp = Blueprint('slicer-comm', __name__, url_prefix='/api/slicer')

# 通信目录和文件路径
COMM_DIR = "C:/temp/slicer_vue_comm"
REQUEST_FILE = os.path.join(COMM_DIR, "load_request.json")
RESPONSE_FILE = os.path.join(COMM_DIR, "load_response.json")
ANNOTATION_REQUEST_FILE = os.path.join(COMM_DIR, "annotation_request.json")
ANNOTATION_RESPONSE_FILE = os.path.join(COMM_DIR, "annotation_response.json")

def ensure_comm_dir():
    """确保通信目录存在"""
    os.makedirs(COMM_DIR, exist_ok=True)

@slicer_comm_bp.route('/load-image', methods=['POST'])
@cross_origin(supports_credentials=True)
def load_image_in_slicer():
    """通过文件通信在Slicer中加载图像"""
    try:
        ensure_comm_dir()
        
        # 获取请求数据
        data = request.get_json()
        image_path = data.get('image_path')
        dataset_id = data.get('dataset_id')
        case_id = data.get('case_id')
        
        print(f"[Flask] 收到Slicer图像加载请求: {image_path}")
        
        # 检查图像文件是否存在
        if not os.path.exists(image_path):
            return response_error(f"图像文件不存在: {image_path}")
        
        # 创建请求文件
        request_data = {
            'action': data.get('action', 'load_image'),  # 支持不同的动作类型
            'image_path': image_path,
            'dataset_id': dataset_id,
            'case_id': case_id,
            'timestamp': time.time()
        }
        
        # 清除之前的响应文件
        if os.path.exists(RESPONSE_FILE):
            os.remove(RESPONSE_FILE)
        
        # 写入请求文件
        with open(REQUEST_FILE, 'w', encoding='utf-8') as f:
            json.dump(request_data, f, ensure_ascii=False, indent=2)
        
        print(f"[Flask] 请求文件已创建: {REQUEST_FILE}")
        
        # 等待Slicer处理（最多等待10秒）
        max_wait_time = 10
        wait_interval = 0.1
        waited_time = 0
        
        while waited_time < max_wait_time:
            if os.path.exists(RESPONSE_FILE):
                # 读取响应
                try:
                    with open(RESPONSE_FILE, 'r', encoding='utf-8') as f:
                        response_data = json.load(f)
                    
                    # 清理响应文件
                    os.remove(RESPONSE_FILE)
                    
                    print(f"[Flask] Slicer响应: {response_data}")
                    
                    if response_data.get('success'):
                        return response_success(response_data)
                    else:
                        return response_error(response_data.get('message', '未知错误'))
                        
                except Exception as e:
                    print(f"[Flask] 读取响应文件出错: {e}")
                    break
            
            time.sleep(wait_interval)
            waited_time += wait_interval
        
        # 超时
        print(f"[Flask] 等待Slicer响应超时")
        return response_error("Slicer响应超时，请检查Slicer是否正在运行")
        
    except Exception as e:
        print(f"[Flask] Slicer通信异常: {e}")
        return response_error(f"Slicer通信失败: {str(e)}")

@slicer_comm_bp.route('/status', methods=['GET'])
@cross_origin(supports_credentials=True)
def get_slicer_status():
    """检查Slicer通信状态"""
    try:
        ensure_comm_dir()
        
        # 检查通信目录是否可写
        test_file = os.path.join(COMM_DIR, "test.tmp")
        try:
            with open(test_file, 'w') as f:
                f.write("test")
            os.remove(test_file)
            comm_available = True
        except:
            comm_available = False
        
        # 检查是否有活跃的Slicer监听
        slicer_listening = not os.path.exists(REQUEST_FILE)  # 如果没有未处理的请求文件，说明Slicer在监听
        
        status_data = {
            'comm_dir_available': comm_available,
            'slicer_listening': slicer_listening,
            'comm_dir': COMM_DIR,
            'request_file_exists': os.path.exists(REQUEST_FILE),
            'response_file_exists': os.path.exists(RESPONSE_FILE)
        }
        
        return response_success(status_data)
        
    except Exception as e:
        return response_error(f"状态检查失败: {str(e)}")

@slicer_comm_bp.route('/annotate', methods=['POST'])
@cross_origin(supports_credentials=True)
def start_annotation_in_slicer():
    """通过文件通信在Slicer中启动标注"""
    try:
        ensure_comm_dir()
        
        # 获取请求数据
        data = request.get_json()
        image_path = data.get('image_path')
        dataset_id = data.get('dataset_id')
        case_id = data.get('case_id')
        
        print(f"[Flask] 收到Slicer标注请求: {image_path}")
        
        # 检查图像文件是否存在
        if not os.path.exists(image_path):
            return response_error(f"图像文件不存在: {image_path}")
        
        # 创建标注请求文件
        request_data = {
            'action': 'load_image_and_annotate',  # 特定的标注动作
            'image_path': image_path,
            'dataset_id': dataset_id,
            'case_id': case_id,
            'switch_to_annotation_mode': True,  # 标记需要切换到标注模式
            'timestamp': time.time()
        }
        
        # 清除之前的响应文件
        if os.path.exists(RESPONSE_FILE):
            os.remove(RESPONSE_FILE)
        
        # 写入请求文件
        with open(REQUEST_FILE, 'w', encoding='utf-8') as f:
            json.dump(request_data, f, ensure_ascii=False, indent=2)
        
        print(f"[Flask] 标注请求文件已创建: {REQUEST_FILE}")
        
        # 等待Slicer处理（最多等待15秒，标注操作可能需要更多时间）
        max_wait_time = 15
        wait_interval = 0.2
        waited_time = 0
        
        while waited_time < max_wait_time:
            if os.path.exists(RESPONSE_FILE):
                # 读取响应
                try:
                    with open(RESPONSE_FILE, 'r', encoding='utf-8') as f:
                        response_data = json.load(f)
                    
                    # 清理响应文件
                    os.remove(RESPONSE_FILE)
                    
                    print(f"[Flask] Slicer标注响应: {response_data}")
                    
                    if response_data.get('success'):
                        return response_success({
                            'message': '标注模式已启动',
                            'image_loaded': response_data.get('image_loaded', False),
                            'annotation_mode_activated': response_data.get('annotation_mode_activated', False),
                            'slicer_module': response_data.get('slicer_module', 'SegmentEditor')
                        })
                    else:
                        return response_error(response_data.get('message', '标注启动失败'))
                        
                except Exception as e:
                    print(f"[Flask] 读取标注响应文件出错: {e}")
                    break
            
            time.sleep(wait_interval)
            waited_time += wait_interval
        
        # 超时
        print(f"[Flask] 等待Slicer标注响应超时")
        return response_error("标注请求超时，请检查Slicer是否正在运行并监听文件通信")
        
    except Exception as e:
        print(f"[Flask] Slicer标注通信异常: {e}")
        return response_error(f"Slicer标注通信失败: {str(e)}")