# 架构优化状态

截至 2026-12-05：

- 阶段 0：安全配置第一轮完成
- 阶段 1：Workflow contracts、catalog service 第一轮完成
- 阶段 2：FileJobStore、取消、恢复、Executor 第一轮完成
- 阶段 3：Java client、Executor、Catalog 服务边界第一轮完成
- 阶段 4：Slicer listener、annotation protocol、掩膜 IO、引擎目录、统一推理适配层、ROI/图像采集边界、重复方法清理和原生 WebWidget 生命周期适配第一轮完成
- 阶段 5：Workflow 成为正式入口；旧 Feature 配置、结果和历史 URL 显示迁移提示，不再提交旧任务
- 阶段 6：`ana_image` 实体、Mapper、Service、数据库脚本和工作流登记/重建索引接口完成第一轮
- 阶段 7：部署文档、WebWidget 清理、登录态同步、索引幂等性、Dify 说明、Workflow 请求/任务可观测性、readiness、推理耗时、任务清理和 WSGI 入口第一轮完成；Waitress 生产启动已验收

本轮验证：

- Java Maven 构建：通过，`ruoyi-admin.jar` 已生成
- Python 桥接测试：4 项通过
- 可观测性测试：2 项通过
- Python readiness 探针：已加入 `/server/control/ready`
- 大数据集/并发回归测试：1000 张图像目录、64 个并发任务存储测试通过
- MedSAMLite 推理接口契约测试：2 项通过
- ROI/图像采集测试：3 项通过
- 原子文件写入和任务清理测试：2 项通过
- Python 测试总计：25 项通过
- 完整 Slicer E2E：再次通过；验收脚本已兼容 Slicer 业务成功但进程退出延迟的情况
- Slicer 登录态同步：短期 `embedToken` 注入、Cookie 写入和 URL 清理已实现；同一 WebWidget 内登录 Cookie 持久化已保留
- WSGI 入口导入检查：通过；Waitress 生产进程启动和 `/server/control/ready` 验证通过
- Workflow 任务清理策略测试：1 项通过
- Workflow 测试：8 项通过
- Vue 生产构建：通过，存在原项目已有 CSS 顺序和 bundle 体积警告

每次架构重构必须重新执行 `run-workflow-smoke.ps1`，并保留验收目录。
