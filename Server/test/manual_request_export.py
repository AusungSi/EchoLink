from pathlib import Path`nimport csv
import json

# 提供的JSON数据
json_data ='''
{
    "configId": "21",
    "formData": {
        "分级": 4,
        "年龄": "55岁",
        "序列": 942,
        "性别": "女",
        "住院号": 5126167,
        "图片大小": "1260x910",
        "患者姓名": "杨萍",
        "病理诊断": "（甲状腺右叶+峡部）：甲状腺乳头状癌，病变最大径0.2cm。癌组织位于甲状腺内。未见明确脉管内癌栓，未见癌组织侵犯神经。标本切缘未见癌组织残留。周围甲状腺组织未见特殊。注：1.本例同S202209640。2.送检甲状腺组织全部取材制片观察。",
        "肉眼所见": "（甲状腺右叶+峡部）：甲状腺组织1枚，大小4cm*3.5cm*1cm，紧靠被膜见一灰白结节，最大径0.2cm，切面灰白、实性、质硬。周围甲状腺暗红、实性、质软。",
        "结节最大径": 0.2,
        "ACRTI-RADS评分": 4,
        "空间分辨力mm": 1,
        "中央区淋巴结": "-",
        "颈侧区淋巴结": "-",
        "纵横比（横径大于纵径0分，纵径大于横径3分）": "＜1",
        "边缘（光滑、模糊0分，分叶或不规则2分，向甲状腺外延伸3分）": "模糊",
        "回声（无回声0分，高回声或等回声1分，低回声2分，极低回声3分": "低回声",
        "成分（囊性或几乎完全囊性，海绵样0分，囊实混合性1分，实性或几乎完全实性2分": "实性",
        "钙化（无强回声或大慧尾0分，粗钙化1分，周围型钙化2分，点状强回声3分，可叠加）": "无",
        "bethesda分类（I级：无法根据标本的特征进行诊断或者诊断结果不满意；1I级：可诊断为良性病变；111级：可诊断出细胞非典型病变或滤泡型病变，但无法定性；1V级：可诊断出滤泡性肿瘤或可疑滤泡性肿瘤；V级：可诊断为恶性肿瘤。）": "V"
    }
}'''


# 将JSON数据解析为Python字典
data_dict = json.loads(json_data)

# 提取formData中的字段名
fields = list(data_dict['formData'].keys())

# CSV文件路径
csv_file_path = 'D:\export\output.csv'

# 将数据写入CSV文件
Path(csv_file_path).parent.mkdir(parents=True, exist_ok=True)\nwith open(csv_file_path, 'w', newline='', encoding='utf-8') as csvfile:
    writer = csv.DictWriter(csvfile, fieldnames=fields)

    # 写入字段名
    writer.writeheader()

    # 写入数据
    writer.writerow(data_dict['formData'])

print("CSV文件导出成功！")

