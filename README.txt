可聆EchoLink：超声影像智能辅助标注与分析平台 — 参赛源代码包说明

一、概述

本压缩包主要包含：3D Slicer插件与分割服务侧代码、Web 前端、Java 数据与
标注服务、Python 影像/特征分析服务等。未包含编译中间产物、第三方公共类库源码
及体积过大的预训练权重目录。

二、目录结构（顶层）

EcholinkPlatform/     3D Slicer 扩展模块

MedSAMLite/           3D Slicer 模块 MedSAMLite，内含 Python 推理服务相关资源
                               MedSAMLite\Resources\server_essentials\ 为嵌入式服务端代码
                               medsam_interface\ 为分割模型接口与引擎源码

ruoyi-ui/                   Vue 前端，与后台联调影像标注与业务页面

annotation-xxr/        Java 后端，提供数据与标注 API 等

Server/                    Python Flask等服务端（影像处理、特征、与 R 统计等）

三、模型文件（未随本包附带，请从网盘下载）

考虑到大赛有要求源代码不超过200MB，以下目录未打包进本源码包，需单独
下载后解压到本地工程中的对应位置：

目标路径（解压后应存在这）：
MedSAMLite\Resources\server_essentials\medsam_interface\models\

下载方式：
夸克网盘：https://pan.quark.cn/s/47fcb1c8dd78





