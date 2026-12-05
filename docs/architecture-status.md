# 架构优化状态

截至 2026-12-05：

- 阶段 0：安全配置第一轮完成
- 阶段 1：Workflow contracts、catalog service 第一轮完成
- 阶段 2：FileJobStore、取消、恢复、Executor 第一轮完成
- 阶段 3：Java client、Executor、Catalog 服务边界第一轮完成
- 阶段 4：Slicer listener、annotation protocol、掩膜 IO、引擎目录和原生 WebWidget 生命周期适配第一轮完成
- 阶段 5：Workflow 成为正式入口；旧 Feature 配置、结果和历史 URL 显示迁移提示，不再提交旧任务
- 阶段 6：`ana_image` 实体、Mapper、Service、数据库脚本和工作流登记/重建索引接口完成第一轮
- 阶段 7：部署文档、WebWidget 清理、索引幂等性、Dify 说明和 Workflow 请求/任务可观测性第一轮完成；仍需补充模型推理级耗时、任务清理策略和生产 WSGI 部署

本轮验证：

- Java Maven 构建：通过，`ruoyi-admin.jar` 已生成
- Python 桥接测试：4 项通过
- 可观测性测试：2 项通过
- Python readiness 探针：已加入 `/server/control/ready`
- Workflow 测试：8 项通过
- Vue 生产构建：通过，存在原项目已有 CSS 顺序和 bundle 体积警告
- 完整 Slicer E2E：通过。由于 Windows 当前将 `23306` 处于端口排除范围，本轮使用隔离端口 `24001/25001/28001/28081` 完成同等验收；原生 qSlicerWebWidget 成功加载，7 张图像标注回写、基础特征、PyRadiomics、R 统计、报告、ZIP 导出和浏览器结果预览均通过。

每次架构重构必须重新执行 `run-workflow-smoke.ps1`，并保留验收目录。
