# 本地开发环境（方案 A）

本方案尽量不污染本机现有环境，运行时端口、上传目录、Python 虚拟环境均与项目隔离。

## 已固定的开发端口

- 前端：`18000`
- Java 后端：`18080`
- Python 服务：`15000`

## Java 后端数据库配置

`annotation-xxr/ruoyi-admin/src/main/resources/application-druid.yml` 已改为优先读取环境变量：

- `MYSQL_URL`
- `MYSQL_USERNAME`
- `MYSQL_PASSWORD`

默认值为：

- 库名：`ry_dev`
- 用户名：`kelin_dev`
- 密码：通过本地环境变量 `MYSQL_PASSWORD` 配置

## 初始化步骤

1. 在项目根目录执行：

```powershell
.\start-dev-env.ps1
```

2. 用一个有权限的 MySQL 管理账号执行初始化脚本：

```powershell
.\init-dev-db.ps1 -AdminUser root -AdminPassword 你的密码
```

3. 如果你想手动执行，顺序如下：

```sql
source annotation-xxr/sql/init-dev-db.sql;
use ry_dev;
source annotation-xxr/sql/ry.sql;
```

## 说明

- 当前机器上 `root` 账号无法直接登录，因此建库建用户这一步需要你提供一个可用的 MySQL 管理账号，或由你本机手动执行。
- 项目默认不再依赖 `root/123456`。
- `ry.sql` 自带的表顺序对 MySQL 8 不够稳定，初始化脚本会用 `--force` 连续导入三轮，补齐前面因外键顺序失败的表。
