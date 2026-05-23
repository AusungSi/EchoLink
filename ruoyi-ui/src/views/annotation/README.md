# DeepDiagnosis

[TOC]

### Installation

#### Windows（win10，win11）：

环境要求：**Python3.7环境**（很重要，3.8及以后的会失败），Anoconda环境

参考：[(5条消息) 手把手教你在win10装openslide_openslide教程_江南马杀鸡的博客-CSDN博客](https://blog.csdn.net/fujikoo/article/details/108835637)

1. 安装flask框架，可以使用命令pip install flask或者conda install flask
2. 在openslide官网下载二进制包并解压
3. 将解压后的bin，lib文件夹路径加入到系统变量
4. 按命令安装openslide，pip install openslide-python
5. 然后在目录下使用命令，python DeepDiagnosis.py运行服务器即可
5. 可能在lowlevel.py上会出错，解决方法：注释掉无法引用的函数

#### Linux(Ubuntu):

环境要求：Python环境，Anncoda环境

1. 使用命令conda install -c conda-forge openslide或者conda install -c "conda-forge/label/cf202003" openslide安装openslide

2. 安装flask框架，conda install flask

3. 运行服务程序，python DeepDiagnosis.py

### Supported Browsers

该web应用适用于Chrome，Firefox，Opera和Safari。还支持Internet Explorer 9及更高版本和Microsoft Edge。
