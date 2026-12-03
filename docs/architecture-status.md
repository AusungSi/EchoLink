# 架构优化状态

截至 2026-12-03：

- 阶段 0：安全配置第一轮完成
- 阶段 1：Workflow contracts、catalog service 第一轮完成
- 阶段 2：FileJobStore、取消、恢复、Executor 第一轮完成
- 阶段 3：Java client、Executor、Catalog 服务边界第一轮完成
- 阶段 4：引擎目录、掩膜 IO、Slicer listener、annotation protocol 第一轮完成
- 阶段 5：旧 Feature 路由已迁移到 Workflow，仍需清理历史组件
- 阶段 6：Image 数据库实体和迁移待完成
- 阶段 7：部署文档、环境检查和可观测性第一轮待补

每次架构重构必须重新执行 `run-workflow-smoke.ps1`，并保留验收目录。
