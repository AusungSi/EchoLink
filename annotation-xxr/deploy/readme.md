# 部署

[TOC]

### 注意事项：

   1. 因为`win`不支持`hos`t模式，所以请在`linux`下安装`docker`、`docker compose`进行部署

   2. 确保已经编译出 `ruoyi-admin/target/ruoyi-admin.jar`文件

   3. 确保已经编译出 `ruoyi-ui/dist`
   
   4. 确保 `ruoyi-ui/src/views/annotation`下包含python服务的所有文件

      （访问 `ruoyi-ui/src/views/annotation`之外的文件是不被允许的）

      以绝对路径访问资源是不允许的，但是以相对路径获取路径，再转为绝对路径是可以的。

      相对路径是相对于`ruoyi-ui/src/views/annotation`

   5. 确保`sql`文件夹里只存放初始脚本，最好按照执行顺序在前面加上数字序号

   6. `mysql`root密码为`123456`

      数据库存放路径映射`此目录`的`database`目录

### 部署步骤：

   0. 前置

      开两个命令行，都进入当前目录，一个执行步骤1，一个执行步骤2

   1. 数据库

      ```bash
         sudo docker compose -f docker-compose.env.yml up --build
      ```
      在看到log里，mysql执行完`2.sql`后再进行下一步
   
   2. 服务

      ```bash
         sudo docker compose -f docker-compose.api.yml up --build
      ```
      等待log中，三个服务都启动完，方可访问前端端口

   3. 退出

      依次在命令行执行`CTRL C`

### 其他

目前把数据库和服务分开部署，如有极端性能需求，考虑把数据库直接部署在物理机