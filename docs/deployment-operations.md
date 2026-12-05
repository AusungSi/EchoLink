# EchoLink 部署与运行检查

## 启动前

设置本地环境变量：

```powershell
$env:MYSQL_PASSWORD = "..."
$env:ECHOLINK_API_KEY = "..."
$env:TOKEN_SECRET = "..."
$env:DRUID_LOGIN_PASSWORD = "..."
```

## Web 工作流

```powershell
.\start-workflow-dev.ps1
.\run-workflow-smoke.ps1
```

检查端口：

```text
24001 MySQL (可通过 `-MySqlPort` 覆盖)
26379 Redis
28080 Java
25000 Python
28000 Vue
```

## Slicer 客户端

```powershell
.\start-slicer-dev.ps1 -WorkflowRuntime D:\project\kelin\runtime\workflow-dev
```

默认使用 Slicer 原生 `qSlicerWebWidget`。外部浏览器是稳定回退。

## 监控

部署时必须采集：

- Java/Python/Slicer 日志
- `request_id`
- `job_id`
- `dataset_id`
- 图像导入、推理、回写和分析耗时
- 任务失败原因

## 备份

备份：

- MySQL 数据库
- 图像和掩膜目录
- Workflow artifacts
- 配置密钥（通过密钥管理系统，不提交到 Git）

## 生产检查

- 不使用 Flask development server
- 不使用默认密码
- Python 只监听内网或本机
- Slicer 桌面 Token 唯一且可轮换
- 上传大小和图像格式限制已启用
- 任务目录有清理策略
- 真实病例不写入调试日志
