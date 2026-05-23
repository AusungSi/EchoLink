import pandas as pd
from flask import Flask, Blueprint, request
import json



task_manage_bp = Blueprint('task_manage', __name__, url_prefix='/tasks')


@task_manage_bp.route('/export', methods=["POST"])
def export_to_excel():
    # 从请求中获取参数数据
    task = request.json

    # 将参数数据写入 Excel 文件
    if task:
        # 创建 DataFrame
        df = pd.DataFrame(task)

        # 将 DataFrame 写入 Excel 文件
        df.to_excel('output.xlsx', index=False)

        return "Data exported to Excel successfully!"
    else:
        return "No data received in the request."




