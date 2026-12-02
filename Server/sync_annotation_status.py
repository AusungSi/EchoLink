"""
手动更新已标注患者的数据库状态
用于同步文件系统中已有mask文件对应的患者标注状态
"""
import requests
import os
import sys

# 配置
BASE_URL = "http://localhost:8080"
API_KEY = os.environ["ECHOLINK_API_KEY"]
DATABASE_DATASET_ID = "1965941012568965121"
FILESYSTEM_DATASET_ID = "1B486CEF578B8001"
DATASET_PATH = r"E:\data\medical-image-platform\data\image\1B486CEF578B8001"

def find_annotated_cases():
    """
    扫描文件系统，找出所有已标注的案例（包含mask文件的）
    """
    annotated_cases = []

    if not os.path.exists(DATASET_PATH):
        print(f"错误: 数据集路径不存在: {DATASET_PATH}")
        return annotated_cases

    # 遍历 class/case/mode 结构
    for class_name in os.listdir(DATASET_PATH):
        class_path = os.path.join(DATASET_PATH, class_name)
        if not os.path.isdir(class_path):
            continue

        for case_name in os.listdir(class_path):
            case_path = os.path.join(class_path, case_name)
            if not os.path.isdir(case_path):
                continue

            for mode_name in os.listdir(case_path):
                mode_path = os.path.join(case_path, mode_name)
                if not os.path.isdir(mode_path):
                    continue

                # 检查是否有mask文件
                has_mask = False
                for filename in os.listdir(mode_path):
                    if 'mask' in filename.lower() and filename.endswith(('.png', '.jpg', '.jpeg')):
                        has_mask = True
                        break

                if has_mask:
                    annotated_cases.append({
                        'category': class_name,
                        'case': case_name,
                        'modality': mode_name,
                        'path': mode_path
                    })

    return annotated_cases

def update_patient_status(category, case, modality):
    """
    更新指定患者的标注状态
    """
    try:
        # 查询患者
        query_url = f"{BASE_URL}/patient/patient/api/listSelected"
        query_params = {'apiKey': API_KEY, 'pageSize': 100, 'pageNum': 1}
        query_data = {
            'pageSize': 100,
            'pageNum': 0,
            'data': [{
                'selected': True,
                'anaPatient': {
                    'dataSet': int(DATABASE_DATASET_ID)
                }
            }]
        }

        response = requests.post(query_url, params=query_params, json=query_data, timeout=10)
        if response.status_code != 200:
            return {'success': False, 'message': f'HTTP {response.status_code}'}

        result = response.json()
        if result.get('code') != 200:
            return {'success': False, 'message': result.get('msg')}

        patients = result.get('rows', [])

        # 查找匹配的患者
        target_suffix = f"_C{category}_P{case}"
        matched_patient = None

        for patient in patients:
            pathology_number = patient.get('pathologyNumber', '')
            if pathology_number.endswith(target_suffix):
                matched_patient = patient
                break

        if not matched_patient:
            return {'success': False, 'message': f'未找到患者 C{category}_P{case}'}

        # 检查是否已经是已标注状态
        if matched_patient.get('annotationState') == '1':
            return {'success': True, 'message': '已经是已标注状态', 'skipped': True}

        # 与 annotation_save_api 一致：需走 apiKey 专用接口，普通 PUT /patient/patient 需登录
        patient_id = matched_patient['id']
        update_url = f"{BASE_URL}/patient/patient/api/annotationState"
        update_params = {'apiKey': API_KEY}
        update_data = {'id': patient_id, 'annotationState': '1'}

        update_response = requests.put(update_url, params=update_params, json=update_data, timeout=10)

        if update_response.status_code == 200:
            update_result = update_response.json()
            if update_result.get('code') == 200:
                return {
                    'success': True,
                    'message': f"已更新: {matched_patient['pathologyNumber']}",
                    'patient': matched_patient['pathologyNumber']
                }
            else:
                return {'success': False, 'message': update_result.get('msg')}
        else:
            return {'success': False, 'message': f'HTTP {update_response.status_code}'}

    except Exception as e:
        return {'success': False, 'message': str(e)}

def main():
    print("=" * 70)
    print("手动更新已标注患者的数据库状态")
    print("=" * 70)
    print(f"\n数据集路径: {DATASET_PATH}")
    print(f"数据库数据集ID: {DATABASE_DATASET_ID}\n")

    # 扫描已标注案例
    print("正在扫描文件系统中的已标注案例...")
    annotated_cases = find_annotated_cases()

    if not annotated_cases:
        print("未找到任何已标注的案例")
        return

    print(f"找到 {len(annotated_cases)} 个已标注的案例:\n")

    for case in annotated_cases:
        print(f"  - 类别{case['category']}/案例{case['case']}/{case['modality']}")

    print(f"\n开始更新数据库...")
    print("-" * 70)

    updated_count = 0
    skipped_count = 0
    failed_count = 0

    for case in annotated_cases:
        category = case['category']
        case_num = case['case']
        modality = case['modality']

        result = update_patient_status(category, case_num, modality)

        if result['success']:
            if result.get('skipped'):
                print(f"[跳过] C{category}_P{case_num}: {result['message']}")
                skipped_count += 1
            else:
                print(f"[成功] {result['patient']}: 标注状态已更新")
                updated_count += 1
        else:
            print(f"[失败] C{category}_P{case_num}: {result['message']}")
            failed_count += 1

    print("-" * 70)
    print(f"\n更新完成:")
    print(f"  - 成功更新: {updated_count} 个")
    print(f"  - 已是已标注状态: {skipped_count} 个")
    print(f"  - 失败: {failed_count} 个")

    if updated_count > 0 or skipped_count > 0:
        print("\n提示:")
        print("  1. 刷新Vue前端页面")
        print("  2. 在数据筛选中现在应该能看到这些患者的标注状态为'已标注'")

if __name__ == "__main__":
    main()
