"""
触发数据集重新索引的脚本
用于将文件系统中的图像和mask同步到数据库
"""
import requests
import time

# 配置
FLASK_SERVER_URL = "http://localhost:5000"  # 根据实际情况修改端口
DATASET_ID = "1965941012568965121"  # Liver_HCC_ICC数据集ID

def trigger_reindex():
    """触发数据集重新索引"""
    print(f"正在触发数据集重新索引...")
    print(f"数据集ID: {DATASET_ID}")
    print(f"服务器地址: {FLASK_SERVER_URL}")

    # 调用重新索引API
    url = f"{FLASK_SERVER_URL}/dataset/manage/reIndexes"
    params = {"datasetId": DATASET_ID}

    try:
        response = requests.get(url, params=params, timeout=10)
        print(f"\n请求URL: {response.url}")
        print(f"响应状态码: {response.status_code}")
        print(f"响应内容: {response.text}")

        if response.status_code == 200:
            result = response.json()
            if result.get('code') == 200:
                task_id = result.get('data')
                print(f"\n✓ 重新索引任务已提交!")
                print(f"  任务ID: {task_id}")

                # 监控任务进度
                print("\n正在监控任务进度...")
                check_progress(task_id)
            else:
                print(f"\n✗ 提交失败: {result.get('msg')}")
        else:
            print(f"\n✗ HTTP请求失败，状态码: {response.status_code}")

    except requests.exceptions.ConnectionError:
        print("\n✗ 连接失败！请检查：")
        print("  1. Flask服务器是否正在运行?")
        print("  2. 服务器地址和端口是否正确?")
        print(f"  当前配置: {FLASK_SERVER_URL}")
    except Exception as e:
        print(f"\n✗ 发生错误: {str(e)}")

def check_progress(task_id):
    """检查任务进度"""
    url = f"{FLASK_SERVER_URL}/dataset/manage/reIndexes/state"
    params = {"taskId": task_id}

    max_attempts = 60  # 最多检查60次
    attempt = 0

    while attempt < max_attempts:
        try:
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                result = response.json()
                if result.get('code') == 200:
                    progress = result.get('data', 0)
                    print(f"  进度: {progress}%", end='\r')

                    if progress >= 100:
                        print(f"\n\n✓ 重新索引完成!")
                        print("\n现在你可以:")
                        print("  1. 刷新Vue前端页面")
                        print("  2. 在数据筛选中应该能看到 'Liver_HCC_ICC_C1_P0' 患者")
                        print("  3. 选择包含C0和C1两个类别的患者来运行特征分析")
                        break

            time.sleep(2)
            attempt += 1

        except Exception as e:
            print(f"\n检查进度时出错: {str(e)}")
            break

    if attempt >= max_attempts:
        print(f"\n警告: 任务可能仍在运行，请稍后在UI中检查")

if __name__ == "__main__":
    print("=" * 60)
    print("数据集重新索引工具")
    print("=" * 60)

    # 提示用户确认配置
    print("\n配置信息:")
    print(f"  Flask服务器地址: {FLASK_SERVER_URL}")
    print(f"  数据集ID: {DATASET_ID}")
    print("\n开始执行重新索引...\n")

    trigger_reindex()
