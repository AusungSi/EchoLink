import os
"""
手动添加患者到数据库
"""
import requests
import json

# 配置
BASE_URL = "http://localhost:8080"
API_KEY = os.environ["ECHOLINK_API_KEY"]
DATASET_ID = "1965941012568965121"

# 要添加的患者信息
patients_to_add = [
    {
        "pathologyNumber": "Liver_HCC_ICC_C1_P0",
        "dataSet": str(DATASET_ID),
        "patientName": "Patient_C1_0",
        "age": 0,
        "annotationState": "1",  # 已标注
        "imageType": 0,
        "verifyState": "0",
        "delFlag": "0",
        "userId": "1",
        "sections": [
            {
                "url": "/data/image/1B486CEF578B8001/1/0/US/image_0.png",
                "mode": "US",
                "delFlag": "0",
                "anaAnnotations": []
            }
        ],
        "remark": "手动添加 - 类别1案例0"
    }
]

def add_patients():
    """添加患者到数据库"""
    url = f"{BASE_URL}/patient/patient/batch"
    params = {"apiKey": API_KEY}

    print("=" * 60)
    print("手动添加患者到数据库")
    print("=" * 60)
    print(f"\n数据集ID: {DATASET_ID}")
    print(f"要添加的患者数量: {len(patients_to_add)}\n")

    for patient in patients_to_add:
        print(f"患者信息:")
        print(f"  病理号: {patient['pathologyNumber']}")
        print(f"  患者名: {patient['patientName']}")
        print(f"  备注: {patient['remark']}")

    try:
        response = requests.post(url, params=params, json=patients_to_add, timeout=10)
        print(f"\n请求URL: {response.url}")
        print(f"响应状态码: {response.status_code}")
        print(f"响应内容: {response.text}\n")

        if response.status_code == 200:
            result = response.json()
            if result.get('code') == 200:
                print("✓ 患者添加成功!")
                print("\n现在你可以:")
                print("  1. 刷新Vue前端页面")
                print("  2. 在数据筛选中应该能看到 'Liver_HCC_ICC_C1_P0' 患者")
                print("  3. 选择包含C0和C1两个类别的患者来运行特征分析")
            else:
                print(f"✗ 添加失败: {result.get('msg')}")
        else:
            print(f"✗ HTTP请求失败")

    except requests.exceptions.ConnectionError:
        print("\n✗ 连接失败！请检查：")
        print("  1. Java后端服务器是否正在运行?")
        print(f"  2. 服务器地址是否正确? 当前配置: {BASE_URL}")
    except Exception as e:
        print(f"\n✗ 发生错误: {str(e)}")

if __name__ == "__main__":
    add_patients()
