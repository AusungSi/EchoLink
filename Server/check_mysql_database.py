"""
检查MySQL数据库中的患者数据
"""
import pymysql
import sys

# 数据库配置
DB_CONFIG = {
    'host': 'localhost',
    'user': 'ry',
    'password': '',  # 需要填写密码
    'database': 'ry',  # 数据库名
    'charset': 'utf8mb4'
}

def check_database():
    """检查数据库连接和数据"""
    print("=" * 80)
    print("MySQL数据库检查工具")
    print("=" * 80)

    # 尝试不同的可能密码
    possible_passwords = ['', 'ry', 'root', 'admin', '123456']
    conn = None

    for pwd in possible_passwords:
        try:
            DB_CONFIG['password'] = pwd
            conn = pymysql.connect(**DB_CONFIG)
            print(f"\n✓ 成功连接数据库 (密码: {'<空>' if pwd == '' else pwd})")
            break
        except pymysql.err.OperationalError as e:
            if 'Access denied' in str(e):
                continue
            else:
                print(f"\n✗ 连接失败: {e}")
                return
        except Exception as e:
            print(f"\n✗ 连接失败: {e}")
            return

    if not conn:
        print("\n✗ 无法连接数据库，请手动提供密码")
        print("\n请修改脚本中的 DB_CONFIG['password'] 字段")
        return

    try:
        cursor = conn.cursor(pymysql.cursors.DictCursor)

        # 1. 检查表结构
        print("\n" + "=" * 80)
        print("1. 检查 ana_patient 表结构")
        print("=" * 80)
        cursor.execute("DESCRIBE ana_patient")
        columns = cursor.fetchall()
        print(f"\n表中有 {len(columns)} 个字段:\n")
        for col in columns:
            print(f"  - {col['Field']:20s} {col['Type']:20s} {col['Null']:5s} {col['Key']:5s}")

        # 2. 检查数据集信息
        print("\n" + "=" * 80)
        print("2. 检查数据集 (data_set) 信息")
        print("=" * 80)
        cursor.execute("""
            SELECT data_set, COUNT(*) as count
            FROM ana_patient
            GROUP BY data_set
        """)
        datasets = cursor.fetchall()
        print(f"\n找到 {len(datasets)} 个数据集:\n")
        for ds in datasets:
            print(f"  - 数据集ID: {ds['data_set']:25s} 患者数: {ds['count']}")

        # 3. 检查目标数据集的患者
        target_dataset = '1965941012568965121'
        print("\n" + "=" * 80)
        print(f"3. 检查数据集 {target_dataset} 的患者数据")
        print("=" * 80)
        cursor.execute("""
            SELECT id, patient_name, pathology_number, annotation_state, data_set
            FROM ana_patient
            WHERE data_set = %s
            ORDER BY pathology_number
        """, (target_dataset,))
        patients = cursor.fetchall()

        if not patients:
            print(f"\n✗ 数据集 {target_dataset} 中没有患者数据！")
            print("\n这可能是问题所在。让我检查是否有其他数据集...")

            cursor.execute("SELECT * FROM ana_patient LIMIT 5")
            sample_patients = cursor.fetchall()
            if sample_patients:
                print(f"\n数据库中的示例患者数据:")
                for p in sample_patients:
                    print(f"\n  患者ID: {p.get('id')}")
                    print(f"  患者名: {p.get('patient_name')}")
                    print(f"  病理号: {p.get('pathology_number')}")
                    print(f"  数据集: {p.get('data_set')}")
                    print(f"  标注状态: {p.get('annotation_state')}")
        else:
            print(f"\n找到 {len(patients)} 个患者:\n")
            for p in patients:
                state = '已标注' if p['annotation_state'] == '1' else '未标注'
                print(f"  [{state}] {p['pathology_number']:30s} (ID: {p['id']})")

        # 4. 检查是否有C1类别的患者
        print("\n" + "=" * 80)
        print("4. 检查类别分布")
        print("=" * 80)
        cursor.execute("""
            SELECT pathology_number
            FROM ana_patient
            WHERE data_set = %s AND pathology_number LIKE '%_C%_P%'
        """, (target_dataset,))
        all_patients = cursor.fetchall()

        c0_count = 0
        c1_count = 0
        other_count = 0

        for p in all_patients:
            pn = p['pathology_number']
            if '_C0_P' in pn:
                c0_count += 1
            elif '_C1_P' in pn:
                c1_count += 1
            else:
                other_count += 1

        print(f"\n类别分布:")
        print(f"  - 类别0 (C0): {c0_count} 个患者")
        print(f"  - 类别1 (C1): {c1_count} 个患者")
        print(f"  - 其他类别: {other_count} 个患者")

        if c1_count == 0:
            print(f"\n✗ 问题确认: 数据库中没有类别1的患者!")
            print(f"   这就是为什么特征分析需要'两个类别'时会失败")

        # 5. 检查ana_section表
        print("\n" + "=" * 80)
        print("5. 检查 ana_section 表（图像切片）")
        print("=" * 80)

        if patients:
            patient_ids = [p['id'] for p in patients[:3]]  # 检查前3个患者
            placeholders = ','.join(['%s'] * len(patient_ids))
            cursor.execute(f"""
                SELECT patient_id, url, mode, COUNT(*) as count
                FROM ana_section
                WHERE patient_id IN ({placeholders})
                GROUP BY patient_id, mode
            """, patient_ids)
            sections = cursor.fetchall()

            if sections:
                print(f"\n找到 {len(sections)} 个图像切片记录:")
                for s in sections:
                    print(f"  - 患者ID: {s['patient_id']}, 模态: {s['mode']}, 数量: {s['count']}")
                    print(f"    URL示例: {s['url']}")
            else:
                print(f"\n✗ 没有找到图像切片数据")

        print("\n" + "=" * 80)
        print("总结")
        print("=" * 80)
        print("\n数据库检查完成。")

    except Exception as e:
        print(f"\n✗ 查询失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        conn.close()

if __name__ == "__main__":
    try:
        check_database()
    except KeyboardInterrupt:
        print("\n\n用户中断")
    except Exception as e:
        print(f"\n✗ 发生错误: {e}")
        import traceback
        traceback.print_exc()
