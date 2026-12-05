# Python 旧入口与兼容边界清单

截至 2026-12-05，Python 服务保留两类入口：

## 正式入口

| 模块 | 路径 | 说明 |
|---|---|---|
| Workflow | `/workflow/*` | 新数据导入、Image 登记、任务、结果和导出流程；新功能只应接入这里。 |
| Server readiness | `/server/control/ready` | 服务和 R/PyRadiomics 依赖检查。 |
| Annotation bridge | `/api/annotation/*` | Slicer 桌面端批量标注桥接，使用独立桌面 Token。 |
| Slicer communication | `/api/slicer/*` | Slicer 文件和状态通信。 |

## 历史兼容入口

| 模块 | 路径 | 当前策略 |
|---|---|---|
| Dataset manage | `/dataset/manage/*` | 为旧前端和已有部署保留；新 Workflow 不调用其重复导入逻辑。 |
| Feature extraction | `/feature/extraction/*` | 历史接口，旧页面已迁移到 Workflow。 |
| Feature analysis | `/feature/analysis/*` | 历史接口，Workflow 使用自己的任务边界。 |
| Task manage | `/tasks/*` | 历史任务接口，暂不删除，避免旧部署升级时出现 404。 |
| Slicer compatibility | `/api/file-comm/*`、兼容 `/api/slicer/*` | 旧 Slicer 客户端兼容层，不能直接删除。 |

## 重复实现处理

- `workflow` 是新流程的唯一正式业务入口；
- `feature_extraction`、`feature_analysis`、`dataset_manage` 和 `task_manage` 只作为兼容层维护；
- 新代码不得再向历史 Blueprint 增加业务逻辑；
- 兼容层删除前必须先确认前端和已发布 Slicer 客户端不再调用，并完成一次完整回归。

本轮没有直接删除旧模块，因为它们仍可能被历史部署和旧客户端使用；边界已经记录，后续可以按调用统计逐步下线。
