import os
"""
创建类别1案例0的患者记录
"""
import requests
import sys

BASE_URL = "http://localhost:8080"
API_KEY = os.environ["ECHOLINK_API_KEY"]
DATABASE_DATASET_ID = "1965941012568965121"

def create_patient_c1_p0():
    """
    创建患者: Liver_HCC_ICC_C1_P0
    """
    print("=" * 70)
    print("创建患者记录: Liver_HCC_ICC_C1_P0")
    print("=" * 70)

    # 首先查询一个现有患者作为模板
    query_url = f"{BASE_URL}/patient/patient/api/listSelected"
    query_params = {'apiKey': API_KEY, 'pageSize': 1, 'pageNum': 1}
    query_data = {
        'pageSize': 1,
        'pageNum': 0,
        'data': [{
            'selected': True,
            'anaPatient': {
                'dataSet': int(DATABASE_DATASET_ID)
            }
        }]
    }

    print("\n步骤1: 查询现有患者作为模板...")
    try:
        response = requests.post(query_url, params=query_params, json=query_data, timeout=10)
        if response.status_code != 200:
            print(f"查询失败: HTTP {response.status_code}")
            return

        result = response.json()
        if result.get('code') != 200 or not result.get('rows'):
            print(f"查询失败: {result.get('msg', '无患者数据')}")
            return

        template_patient = result['rows'][0]
        print(f"✓ 找到模板患者: {template_patient['pathologyNumber']}")

    except Exception as e:
        print(f"查询失败: {e}")
        return

    # 创建新患者数据
    print("\n步骤2: 创建新患者数据...")
    new_patient = {
        "pathologyNumber": "Liver_HCC_ICC_C1_P0",
        "dataSet": str(DATABASE_DATASET_ID),
        "patientName": "Patient_C1_0",
        "age": 0,
        "annotationState": "1",  # 已标注
        "imageType": 0,
        "verifyState": "0",
        "delFlag": "0",
        "userId": "1",
        "sections": [
            {
                "url": "http://localhost:5000/images/1B486CEF578B8001/1/0/US/image_0.png",
                "mode": "US",
                "delFlag": "0",
                "patientId": None,  # 会由后端自动填充
                "anaAnnotations": []
            }
        ]
    }

    # 尝试添加
    print("\n步骤3: 提交到数据库...")
    add_url = f"{BASE_URL}/patient/patient"
    add_params = {'apiKey': API_KEY}

    try:
        add_response = requests.post(add_url, params=add_params, json=new_patient, timeout=10)
        print(f"响应状态: {add_response.status_code}")
        print(f"响应内容: {add_response.text}")

        if add_response.status_code == 200:
            add_result = add_response.json()
            if add_result.get('code') == 200:
                print(f"\n✓ 成功创建患者: Liver_HCC_ICC_C1_P0")
                print("\n现在你可以:")
                print("  1. 刷新Vue前端页面")
                print("  2. 在数据筛选中应该能看到 'Liver_HCC_ICC_C1_P0' 患者")
                print("  3. 标注状态应该显示为'已标注'")
                print("  4. 选择C0和C1两个类别的患者来运行特征分析")
                return True
            else:
                print(f"\n✗ 创建失败: {add_result.get('msg')}")
        else:
            print(f"\n✗ HTTP请求失败")

    except Exception as e:
        print(f"\n✗ 创建失败: {e}")

    return False

if __name__ == "__main__":
    if not create_patient_c1_p0():
        print("\n提示: 如果创建失败，可能需要:")
        print("  1. 检查Java后端服务是否正常运行")
        print("  2. 检查API密钥是否正确")
        print("  3. 检查数据库权限")
