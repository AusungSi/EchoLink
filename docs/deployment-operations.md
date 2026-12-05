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

## 运行检查

Python 提供 `GET /server/control/ready`，用于确认服务已启动，并返回 R 与 PyRadiomics 是否已配置。该接口不返回本地路径、密钥或患者信息。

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
- 任务目录有清理策略（默认保留 7 天，可通过 `WORKFLOW_JOB_RETENTION_SECONDS` 调整，范围 1 小时至 90 天）
- 真实病例不写入调试日志

## 请求和任务追踪

Python 服务会为每个请求生成或接收一个 `request_id`，并通过响应头 `X-Request-ID` 返回。客户端可以传入符合安全字符集的 `X-Request-ID`，非法或过长的值会被替换为新的随机 ID。

Workflow 任务会在 `job.json` 中保存：

- `request_id`：创建任务的请求标识；
- `started_at` / `finished_at`：任务开始和结束时间；
- `duration_ms`：任务耗时；
- `image_count`：任务涉及的图像数量，不保存患者图像内容。

日志会记录请求完成、任务排队、进度、完成、取消、失败以及 Java 同步耗时。日志中不记录 Authorization、API Key、密码或 Token。
