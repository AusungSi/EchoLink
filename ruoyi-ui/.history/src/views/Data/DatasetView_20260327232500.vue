<script>
import {getDataSetFileIndexes, getReIndexes, getReIndexesState} from "@/api/dataSet/fileManage";
import * as echarts from 'echarts';
import {nextTick} from "@vue/composition-api";
require('@/assets/echarts/dark.js');
export default {
  name: "DatasetView",
  props:{
    dataset:Object,
  },
  watch: {
    filterText(val) {
      this.$refs.tree.filter(val);
    }
  },
  data(){
    return {
      loading:false,
      datasetIndexes:{},
      reIndexProgress:0,
      showProgress:false,
      filterText:undefined,
      defaultProps: {
        children: 'children',
        label: 'name'
      },
      changeTableFun:()=>{}
    }
  },
  mounted() {
    this.updateIndexes()
    this.getReindexState()

    // 检测Slicer环境并应用适配
    this.$nextTick(() => {
      this.setupSlicerAdaptation()
    })
  },
  methods:{
    // 批量一键智能标注
    async batchAnnotateSelected() {
      try {
        const checked = this.$refs.tree.getCheckedNodes(true);
        const imageItems = [];
        for (const data of checked) {
          if (data && data.type === 'image') {
            const info = this.getPathInfoForData(data);
            if (info && info.serverPath && info.caseId) {
              imageItems.push({
                image_path: info.serverPath,
                case_id: info.caseId,
                timestamp: Date.now()
              });
            }
          }
        }

        if (imageItems.length === 0) {
          this.$message.warning('请先在文件树中勾选要标注的图像');
          return;
        }

        this.$message.info(`已选择 ${imageItems.length} 张图像，正在发送到Slicer...`);

        const resp = await fetch('http://localhost:5555/api/annotation/batch', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            dataset_id: this.dataset.id,
            auto_segment: true,
            items: imageItems,
            timestamp: Date.now()
          })
        });

        if (resp.ok) {
          const result = await resp.json();
          this.$message.success(result.message || `已发送 ${imageItems.length} 张图像到Slicer`);
        } else {
          throw new Error(`HTTP ${resp.status}`);
        }
      } catch (e) {
        console.error('批量标注失败:', e);
        this.$message.error(`批量标注失败: ${e.message}`);
      }
    },

    // 从数据对象反推完整路径与caseId
    getPathInfoForData(targetData) {
      const state = { found: false, pathParts: [], caseId: null, classId: null, modeId: null };
      const dfs = (node, acc) => {
        if (!node) return false;
        const nextAcc = acc.concat([node]);
        if (node === targetData) {
          state.found = true;
          state.pathParts = nextAcc.map(n => n.name);
          return true;
        }
        if (Array.isArray(node.children)) {
          for (const child of node.children) {
            if (dfs(child, nextAcc)) return true;
          }
        }
        return false;
      };

      for (const root of (this.datasetIndexes.fileTree || [])) {
        if (dfs(root, [])) break;
      }

      if (!state.found || state.pathParts.length === 0) return null;

      // 推断case/class/mode
      const pathNodes = [];
      // 再次沿路径收集类型信息
      const collect = (node, acc, idx) => {
        if (!node) return;
        const name = state.pathParts[idx];
        // 在兄弟节点中匹配该name拿到完整对象
        let match = null;
        if (acc.length === 0) {
          match = (this.datasetIndexes.fileTree || []).find(n => n.name === name);
        } else {
          const parent = acc[acc.length - 1];
          match = (parent.children || []).find(n => n.name === name);
        }
        if (match) {
          pathNodes.push(match);
          if (match.type === 'case' && !state.caseId) state.caseId = match.name;
          if (match.type === 'class' && !state.classId) state.classId = match.name;
          if (match.type === 'mode' && !state.modeId) state.modeId = match.name;
          if (idx + 1 < state.pathParts.length) collect(match, acc.concat([match]), idx + 1);
        }
      };
      collect(null, [], 0);

      // 去掉根为数据集名
      const parts = state.pathParts.slice();
      if (parts.length > 0 && parts[0] === this.dataset.name) parts.shift();
      const datasetHexId = BigInt(this.dataset.id).toString(16).toUpperCase();
      const relativePath = parts.join('/');
      const serverPath = `E:/data/medical-image-platform/data/image/${datasetHexId}/${relativePath}`;

      return {
        serverPath,
        caseId: state.caseId || 'unknown',
        classId: state.classId || 'unknown',
        modeId: state.modeId || 'unknown'
      };
    },
    updateIndexes(){
      getDataSetFileIndexes({datasetId:this.dataset.id}).then(response=>{

        this.datasetIndexes = response.data
        for(let i=0;i<this.datasetIndexes.fileClass.length;i++){
          for(let j=0;j<this.dataset.taskConfig.classes.length;j++){
            if(BigInt(this.dataset.taskConfig.classes[j].id).toString(16).toUpperCase()===this.datasetIndexes.fileClass[i].name){
              this.datasetIndexes.fileClass[i].name = this.dataset.taskConfig.classes[j].name
            }
          }
        }
        for(let i=0;i<this.datasetIndexes.fileTree.length;i++){
          for(let j=0;j<this.dataset.taskConfig.classes.length;j++){
            if(BigInt(this.dataset.taskConfig.classes[j].id).toString(16).toUpperCase()===this.datasetIndexes.fileTree[i].name){
              this.datasetIndexes.fileTree[i].name = this.dataset.taskConfig.classes[j].name
            }
          }
        }
        this.updateCharts()

      })
    },
    filterNode(value, data) {
      console.log(value)
      if (!value) return true;
      return data.name.indexOf(value) !== -1;
    },
    updateCharts(){
      let chartDom = document.getElementById('fileTree');
      let changeChart = echarts.init(chartDom,'dark');
      const treemapOption = {
        series: [
          {
            type: 'treemap',
            id: 'echarts-package-size',
            animationDurationUpdate: 1000,
            data: this.datasetIndexes.fileTree,
            universalTransition: true,
            label: {
              show: true
            },
            breadcrumb: {
              show: false
            }
          }
        ]
      };
      const sunburstOption = {
        tooltip: {
          trigger: 'item',
          axisPointer: {
            type: 'shadow'
          },
          valueFormatter: (value) => {
            value = (value / 1024 / 1024)
            if (value >1024)
              return  (Math.round(value/1024*100)/100).toFixed(2) + ' GB'
           return (Math.round(value*100)/100).toFixed(2) + ' MB'
          },
          backgroundColor: '#fff', // 悬浮框背景色
          borderWidth: 1, // 悬浮框边框宽度
          textStyle: { // 悬浮框文字样式
            color: '#000',
            fontSize: 12,
          },
          confine: true
        },
        series: [
          {

            type: 'sunburst',
            id: 'echarts-package-size',
            radius: ['20%', '90%'],
            animationDurationUpdate: 1000,
            data: this.datasetIndexes.fileTree,
            universalTransition: true,
            itemStyle: {
              borderWidth: 1,
              borderColor: 'rgba(255,255,255,.5)'
            },
            label:{
              show: false
            }

          }
        ]
      };
      let currentOption = treemapOption;
      changeChart.setOption(currentOption);
      this.changeTableFun = function () {
        currentOption =
          currentOption === treemapOption ? sunburstOption : treemapOption;
        changeChart.setOption(currentOption);
      }



      chartDom = document.getElementById('classTable');
      let myChart = echarts.init(chartDom,'dark');
      let option = {
        title: {
          text: '类别数量',
          subtext: '各类别数量统计'
        },
        tooltip: {
          trigger: 'item',
          axisPointer: {
            type: 'shadow'
          },
          formatter: '{a} <br/>{b} : {c} ({d}%)',

          backgroundColor: '#fff', // 悬浮框背景色
          borderWidth: 1, // 悬浮框边框宽度
          textStyle: { // 悬浮框文字样式
            color: '#000',
            fontSize: 12,
          },
          confine: true
        },

        legend: {
          top: 'bottom'
        },
        series: [
          {
            name:"类别",
            type: 'pie',
            roseType: 'radius',
            emphasis: {
              label: {
                show: true
              }
            },
            data:this.datasetIndexes.fileClass,
            label: {
              show: false
            },
          }
        ]
      };

      option && myChart.setOption(option);


      chartDom = document.getElementById('modeTable');
      myChart = echarts.init(chartDom,'dark');
      option = {
        tooltip: {
          trigger: 'item',
          axisPointer: {
            type: 'shadow'
          },
          formatter: '{a} <br/>{b} : {c} ({d}%)',

          backgroundColor: '#fff', // 悬浮框背景色
          borderWidth: 1, // 悬浮框边框宽度
          textStyle: { // 悬浮框文字样式
            color: '#000',
            fontSize: 12,
          },
          confine: true
        },

        legend: {
          top: 'bottom'
        },
        series: [
          {
            name:"模态",
            type: 'pie',
            roseType: 'radius',
            emphasis: {
              label: {
                show: true
              }
            },
            data:this.datasetIndexes.fileModes,
            label: {
              show: true
            },
          }
        ]
      };

      option && myChart.setOption(option);

      chartDom = document.getElementById('fixTable');
      myChart = echarts.init(chartDom,'dark');
      option = {
        tooltip: {
          trigger: 'item',
          axisPointer: {
            type: 'shadow'
          },
          formatter: '{a} <br/>{b} : {c} ({d}%)',

          backgroundColor: '#fff', // 悬浮框背景色
          borderWidth: 1, // 悬浮框边框宽度
          textStyle: { // 悬浮框文字样式
            color: '#000',
            fontSize: 12,
          },
          confine: true
        },

        legend: {
          top: 'bottom'
        },
        series: [
          {
            name:"文件类型",
            type: 'pie',
            roseType: 'radius',
            emphasis: {
              label: {
                show: true
              }
            },
            data:this.datasetIndexes.fileTypes,
            label: {
              show: true
            },
          }
        ]
      };

      option && myChart.setOption(option);
    },
    getReindexState(){
      this.showProgress = true
        getReIndexesState({taskId:this.dataset.id}).then(response=>{
          if(response.data!==100){
            this.reIndexProgress = response.data
            setTimeout(()=>{
              this.getReindexState()
            },500)

          }else{
            this.reIndexProgress = 100
            setTimeout(()=>{
              this.$nextTick(()=>{
                this.showProgress = false
                this.reIndexProgress = 0
              })
            },1000)

          }
        })

    },
    reIndex(){
      getReIndexes({datasetId:this.dataset.id}).then(response=>{
        this.$message("开始重建索引")
        this.getReindexState()


      })
    },

    /**
     * 设置Slicer环境适配
     */
    setupSlicerAdaptation() {
      // 检测是否在Slicer环境中
      const isInSlicer = this.detectSlicerEnvironment()

      if (isInSlicer) {
        console.log('[DatasetView] 检测到Slicer环境，应用专用适配')

        // 为容器添加Slicer标记
        const container = document.querySelector('.el-card')
        if (container) {
          container.setAttribute('data-slicer', 'true')

          // 设置尺寸信息
          const updateSizeInfo = () => {
            const size = `${window.innerWidth}x${window.innerHeight}`
            container.setAttribute('data-size', size)
          }

          updateSizeInfo()
          window.addEventListener('resize', updateSizeInfo)

          console.log(`[DatasetView] 已设置Slicer环境标记`)
        }
      }
    },

    /**
     * 检测是否在Slicer环境中
     */
    detectSlicerEnvironment() {
      const ua = navigator.userAgent
      return ua.includes('QtWebEngine') ||
             ua.includes('Qt/') ||
             typeof window.qt !== 'undefined' ||
             window.location.href.includes('127.0.0.1') ||
             window.location.href.includes('localhost:80')
    },

    // 在3D Slicer中打开图像进行标注
    async openAnnotationInSlicer(node, data) {
      console.log('🎯 [DEBUG] 开始标注流程');
      console.log('🎯 [DEBUG] 节点信息:', node);
      console.log('🎯 [DEBUG] 数据信息:', data);
      console.log('🎯 [DEBUG] 数据集信息:', this.dataset);

      try {
        // 构建图像文件的完整路径
        console.log('📁 [DEBUG] 开始构建图像路径...');
        const imageInfo = this.getFullImagePath(node, data);
        console.log('📁 [DEBUG] 图像信息构建完成:', imageInfo);

        // 验证必要信息
        if (!imageInfo.serverPath) {
          throw new Error('图像服务器路径为空');
        }
        if (!imageInfo.caseId) {
          throw new Error('案例ID为空');
        }

        // 首先尝试向Slicer发送智能界面切换请求
        console.log('🔄 向Slicer发送智能界面切换请求...');
        try {
          const switchResponse = await fetch('http://localhost:5555/api/annotation/start', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify({
              dataset_id: this.dataset.id,
              case_id: imageInfo.caseId,
              image_path: imageInfo.serverPath,
              action: 'start_annotation',
              timestamp: Date.now()
            })
          });

          if (switchResponse.ok) {
            const switchResult = await switchResponse.json();
            console.log('✅ 智能界面切换请求成功:', switchResult);
            this.$message.success('已切换到Slicer标注界面，图像正在加载...');

            // 添加延迟确认界面切换完成
            setTimeout(() => {
              console.log('🔍 检查界面切换状态...');
              // 可以添加额外的状态检查逻辑
            }, 1000);

            return; // 如果智能切换成功，直接返回
          } else {
            console.warn('⚠️ 智能界面切换请求失败，回退到原有方案');
          }
        } catch (switchError) {
          console.warn('⚠️ 智能界面切换失败，回退到原有方案:', switchError);
        }

        // 如果智能切换失败，继续使用原有的标注逻辑
        console.log('🔍 检查Slicer连接状态...');
        const envInfo = this.$getSlicerEnvironmentInfo();
        console.log('🔍 Slicer环境信息:', envInfo);

        const annotationStatus = await this.$getAnnotationStatus();
        console.log('📊 标注状态:', annotationStatus);

        // 如果未连接，尝试直接调用我们的简单HTTP服务器
        if (!this.$slicer.isConnected()) {
          console.log('⚠️ Slicer集成未连接，使用简单HTTP服务器...');
          this.$message.info('正在加载图像到Slicer...');

          try {
            console.log('📁 使用文件通信系统与Slicer通信...');
            console.log('📦 请求数据:', {
              image_path: imageInfo.serverPath,
              dataset_id: this.dataset.id,
              case_id: imageInfo.caseId
            });

            // 使用文件系统通信
            const requestData = {
              action: 'load_image_and_annotate',  // 添加动作类型
              image_path: imageInfo.serverPath,
              dataset_id: this.dataset.id,
              case_id: imageInfo.caseId,
              switch_to_annotation_mode: true,  // 明确指示需要切换界面
              timestamp: Date.now()
            };

            // 创建请求文件
            const response = await fetch('/api/file-comm/send-request', {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json',
              },
              body: JSON.stringify(requestData)
            });

            if (response.ok) {
              console.log('✅ 文件通信请求已发送');
              this.$message.success('图像加载请求已发送到Slicer');
            } else {
              throw new Error('文件通信请求失败');
            }

            return;
          } catch (directError) {
            console.error('❌ 文件通信失败，尝试备用方案:', directError);

            // 备用方案：尝试通过Flask后端代理请求
            try {
              console.log('🔄 尝试通过Flask后端代理...');
              const proxyResponse = await fetch('http://localhost:5000/api/slicer/load-image', {
                method: 'POST',
                headers: {
                  'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                  action: 'load_image_and_annotate',  // 添加动作类型
                  image_path: imageInfo.serverPath,
                  dataset_id: this.dataset.id,
                  case_id: imageInfo.caseId,
                  switch_to_annotation_mode: true  // 添加界面切换标识
                })

              });

              if (proxyResponse.ok) {
                const result = await proxyResponse.json();
                if (result.success) {
                  this.$message.success('图像已通过代理加载到Slicer');
                } else {
                  this.$message.error('代理加载失败: ' + result.message);
                }
              } else {
                throw new Error('Flask代理请求失败');
              }
              return;

            } catch (proxyError) {
              console.error('❌ Flask代理也失败了:', proxyError);
              this.$message.error('无法连接Slicer，请检查Slicer是否运行');
              return;
            }
          }
        }

        // 使用已有的Slicer集成系统启动超声标注
        const result = await this.$startUltrasoundAnnotation(
          this.dataset.id,
          imageInfo.caseId,
          imageInfo.serverPath
        );

        if (result.success) {
          this.$message.success(result.message || '已在3D Slicer中启动图像标注');
          console.log('✅ 标注启动成功:', result);
        } else {
          this.$message.warning(result.message || '标注启动失败');
          console.warn('⚠️ 标注启动失败:', result);
        }

      } catch (error) {
        console.error('❌ 启动标注时出错:', error);
        this.$message.error('启动标注失败: ' + error.message);

        // 显示详细的环境信息用于调试
        const envInfo = this.$getSlicerEnvironmentInfo();
        console.log('🔍 详细环境信息:', envInfo);

        // 显示WebChannel和HTTP API的详细状态
        console.log('🔍 Window对象中的Qt相关属性:', Object.keys(window).filter(key => key.toLowerCase().includes('qt')));
        console.log('🔍 是否有QWebChannel:', typeof QWebChannel !== 'undefined');
        console.log('🔍 是否有qt对象:', typeof qt !== 'undefined');
        console.log('🔍 UserAgent:', navigator.userAgent);
      }
    },

    // 构建图像文件的完整路径信息
    getFullImagePath(node, data) {
      // 递归向上获取完整路径
      const pathParts = [];
      let currentNode = node;
      let caseId = null;
      let classId = null;
      let modeId = null;

      while (currentNode && currentNode.data && currentNode.data.name) {
        pathParts.unshift(currentNode.data.name);

        // 记录各层级ID
        if (currentNode.data.type === 'case') {
          caseId = currentNode.data.name;
        } else if (currentNode.data.type === 'class') {
          classId = currentNode.data.name;
        } else if (currentNode.data.type === 'mode') {
          modeId = currentNode.data.name;
        }

        currentNode = currentNode.parent;
      }

      // 去掉数据集根节点（如果存在）
      if (pathParts.length > 0 && pathParts[0] === this.dataset.name) {
        pathParts.shift();
      }

      // 构建服务器文件路径
      const datasetHexId = BigInt(this.dataset.id).toString(16).toUpperCase();
      const relativePath = pathParts.join('/');

      const serverPath = `E:/data/medical-image-platform/data/image/${datasetHexId}/${relativePath}`;

      return {
        relativePath: relativePath,
        serverPath: serverPath,
        fileName: data.name,
        caseId: caseId || 'unknown',
        classId: classId || 'unknown',
        modeId: modeId || 'unknown',
        datasetId: this.dataset.id,
        datasetName: this.dataset.name,
        datasetHexId: datasetHexId,
        fullServerPath: serverPath  // 修复：使用正确的变量名
      };
    },

    // 新增：直接文件通信方法
    async sendDirectFileComm(imageInfo) {
      try {
        console.log('📁 尝试直接文件通信...');

        // 构建请求数据
        const requestData = {
          action: 'load_image_and_annotate',
          image_path: imageInfo.serverPath,
          dataset_id: this.dataset.id,
          case_id: imageInfo.caseId,
          timestamp: Date.now()
        };

        // 使用fetch直接访问文件系统（如果支持）
        // 这里尝试直接操作文件系统
        const response = await fetch('/api/file-comm/send-request', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(requestData)
        });

        if (response.ok) {
          const result = await response.json();
          return { success: true, message: '直接文件通信成功', data: result };
        } else {
          throw new Error(`HTTP ${response.status}`);
        }

      } catch (error) {
        console.log('📁 直接文件通信失败:', error);
        return { success: false, message: error.message };
      }
    },

    // 新增：通过Flask代理的文件通信
    async sendFileCommViaFlask(imageInfo) {
      try {
        console.log('🔄 尝试通过Flask代理文件通信...');

        // 使用你现有的Flask接口
        const response = await fetch('http://localhost:5000/api/slicer/load-image', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            action: 'load_image_and_annotate',  // 移到前面
            image_path: imageInfo.serverPath,
            dataset_id: this.dataset.id,
            case_id: imageInfo.caseId,
            switch_to_annotation_mode: true  // 添加界面切换标识
          })
        });

        if (response.ok) {
          const result = await response.json();
          if (result.success) {
            return { success: true, message: 'Flask代理通信成功', data: result.data };
          } else {
            throw new Error(result.message || '未知错误');
          }
        } else {
          throw new Error(`HTTP ${response.status}`);
        }

      } catch (error) {
        console.log('🔄 Flask代理文件通信失败:', error);
        return { success: false, message: error.message };
      }
    }
  }
}
</script>

<template>
  <div>
    <el-page-header  @back="$emit('back')" content="">
      <template slot="content">
        <div style="display: flex;justify-content: center">
          {{dataset.name}}<el-tag style="margin-left: 10px">{{dataset.taskConfig.type}}</el-tag></div>
      </template>
    </el-page-header>
    <el-card title="数据总览" v-loading="loading"
      style="margin-top: 10px;overflow-y: auto;display: flex; flex-direction: column; justify-content: space-between"
      hadow="never">
      <div slot="header" class="clearfix">
        <span>数据总览</span>
        <el-button @click="reIndex" v-if="!showProgress" class="el-icon-refresh" size="mini" style="float: right; padding: 3px 0" type="text">重新编制索引</el-button>
        <el-progress :width="25" v-else  type="circle" stroke-width="3" style="float: right;  padding: 3px 0" :percentage="reIndexProgress" status="success">正在编制索引</el-progress>

      </div>
      <div style="display: flex;flex-wrap: wrap;justify-content: space-around"
      >
        <el-card class="tableViewCard"
        >
          <div slot="header" style="padding: 0;margin: 0" class="clearfix">
            <el-tag size="mini">类别数量</el-tag>
          </div>
          <div  class="tableDiv" id="classTable"></div>
        </el-card>
        <el-card class="tableViewCard"
        >
          <div slot="header" style="padding: 0;margin: 0" class="clearfix">
            <el-tag size="mini">模态数量</el-tag>
          </div>
          <div class="tableDiv" id="modeTable"></div>
        </el-card>
        <el-card class="tableViewCard"
        >
          <div slot="header" style="padding: 0;margin: 0" class="clearfix">
            <el-tag size="mini">文件格式</el-tag>
          </div>
          <div class="tableDiv" id="fixTable"></div>
        </el-card>
        <el-card class="tableViewCard"
        >
          <div slot="header" style="padding: 0;margin: 0" class="clearfix">
            <el-tag size="mini">文件大小</el-tag>
            <el-button size="mini" circle @click="changeTableFun" class="el-icon-video-play" style="float: right; padding: 3px 0" type="text"></el-button>
          </div>
          <div class="tableDiv" id="fileTree"></div>
        </el-card>


      </div>

      </el-card>
    <el-card title="文件结构" v-loading="loading" class="file-structure-card"
             style="margin-top: 10px;overflow-y: auto;display: flex; flex-direction: column; justify-content: space-between; position: relative;"
             hadow="never">
      <div slot="header" class="clearfix file-structure-card__header">
        <span class="file-structure-card__title">文件结构</span>
        <el-button type="primary" class="batch-annotate-btn" @click="batchAnnotateSelected">批量智能标注</el-button>
      </div>
      <el-input
        placeholder="输入关键字进行过滤"
        v-model="filterText"
        class="file-structure-filter"
        style="margin-bottom: 10px"
        size="small"
      >
      </el-input>


      <el-tree
        class="filter-tree dataset-file-tree"
        :data="datasetIndexes.fileTree"
        :props="defaultProps"
        :height="100"
        show-checkbox
        :filter-node-method="filterNode"
        ref="tree"
        style="position: relative; width: 100%; min-width: 800px; overflow: visible;">
        <div class="custom-tree-node" slot-scope="{ node, data }">
          <div class="custom-tree-node__main">
            <i v-if="data.type==='class'" class="iconfont icon-leimupinleifenleileibie2"></i>
            <i v-if="data.type==='case'" class="iconfont icon-id"></i>
            <i v-if="data.type==='mode'" class="iconfont icon-duomotai"></i>
            <i v-if="data.type==='image'" class="iconfont icon-tupian"></i>
            <i v-if="data.type==='mask'" class="iconfont icon-mask"></i>
            <i v-if="data.type==='folder'" class="iconfont icon-wenjianjia"></i>
            <span class="custom-tree-node__label">{{ data.name }}</span>
          </div>

          <!-- 标注按钮：只为image类型的文件显示 - 强制显示 -->
          <div v-if="data.type === 'image'" class="custom-tree-node__actions">
            <el-button
              type="primary"
              size="small"
              icon="el-icon-edit"
              @click.stop="openAnnotationInSlicer(node, data)"
              style="background-color: #409EFF !important; color: white !important; border: 1px solid #409EFF !important; z-index: 1000; position: relative;"
            >
              标注
            </el-button>
          </div>

        </div>
      </el-tree>
    </el-card>
    <el-card v-loading="loading"
             style="margin-top: 10px;overflow-y: auto;display: flex; flex-direction: column; justify-content: space-between"
             hadow="never">


    </el-card>
  </div>
</template>

<style scoped lang="scss">
/* 占满 Card 标题栏宽度，否则 flex 在空间不足时会把按钮挤到视觉「中间」 */
.file-structure-card ::v-deep .el-card__header {
  width: 100%;
  box-sizing: border-box;
}

.file-structure-card__header {
  display: flex;
  align-items: center;
  justify-content: flex-start;
  flex-wrap: nowrap;
  gap: 12px;
  width: 100%;
  box-sizing: border-box;
}

.file-structure-card__title {
  font-size: 17px;
  font-weight: 600;
  flex: 0 1 auto;
  min-width: 0;
}

/* 与全局 .el-main .el-button--primary（深色字）区分：蓝底白字、靠最右；三层类名提高优先级 */
.file-structure-card .batch-annotate-btn.el-button--primary {
  float: none !important;
  margin-left: auto !important;
  flex-shrink: 0 !important;
  font-size: 16px !important;
  font-weight: 600;
  padding: 11px 22px !important;
  min-height: 42px !important;
  color: #ffffff !important;
  background: linear-gradient(135deg, #2b7fd4 0%, #409eff 55%, #66b1ff 100%) !important;
  border: 1px solid rgba(255, 255, 255, 0.35) !important;
  box-shadow: 0 2px 10px rgba(64, 158, 255, 0.45) !important;
}

.file-structure-card .batch-annotate-btn.el-button--primary:hover,
.file-structure-card .batch-annotate-btn.el-button--primary:focus {
  color: #ffffff !important;
  background: linear-gradient(135deg, #409eff 0%, #5cadff 100%) !important;
  border-color: rgba(255, 255, 255, 0.55) !important;
}

.file-structure-card .batch-annotate-btn.el-button--primary:active {
  color: #ffffff !important;
}

.file-structure-card .batch-annotate-btn.el-button--primary span {
  color: #ffffff !important;
}

.file-structure-filter {
  font-size: 15px;
}

.file-structure-filter ::v-deep .el-input__inner {
  height: 38px;
  line-height: 38px;
  font-size: 15px;
}

/* 文件树：节点文字、图标、展开箭头整体放大，便于 Slicer 内嵌查看与点击 */
.dataset-file-tree {
  font-size: 15px;

  ::v-deep .el-tree-node__content {
    min-height: 42px !important;
    height: auto !important;
    padding-top: 6px !important;
    padding-bottom: 6px !important;
    font-size: 15px !important;
    line-height: 1.45 !important;
  }

  ::v-deep .el-checkbox__inner {
    width: 16px;
    height: 16px;
  }

  ::v-deep .el-checkbox__inner::after {
    height: 8px;
    left: 5px;
    top: 2px;
  }

  ::v-deep .el-tree-node__expand-icon {
    font-size: 18px !important;
    padding: 6px !important;
  }
}

.custom-tree-node {
  display: flex !important;
  align-items: center !important;
  justify-content: space-between !important;
  width: 100% !important;
  min-height: 32px;
  padding-right: 10px !important;
  font-size: 15px !important;
  line-height: 1.45 !important;
}

.custom-tree-node__main {
  display: flex;
  align-items: center;
  flex: 1;
  min-width: 0;
}

.custom-tree-node__main .iconfont {
  font-size: 20px !important;
  flex-shrink: 0;
}

.custom-tree-node__label {
  margin-left: 10px;
  word-break: break-all;
}

.custom-tree-node__actions {
  flex-shrink: 0;
  margin-left: 12px;
}

.tableViewCard ::v-deep .el-card__header {
  padding: 10px;
  margin: 0;
}
.tableViewCard ::v-deep .el-card__body {
  padding: 5px;
  margin: 0;
}
.tableViewCard{
  margin: 5px;
}
.tableDiv{
  height: 250px;
  width: 250px;padding: 0;margin: 0;z-index: 1;
}

/* 文件树节点内「标注」按钮 */
.custom-tree-node {
  width: 100% !important;
  max-width: 100% !important;
  overflow: hidden;

  .el-button {
    opacity: 0;
    transition: opacity 0.3s;
    flex-shrink: 0 !important;
    min-width: 52px !important;
    font-size: 14px !important;
    padding: 7px 14px !important;
  }

  &:hover .el-button {
    opacity: 1;
  }
}

/* 文件树容器响应式优化 - 强制宽度 */
.el-tree {
  width: 100% !important;
  max-width: none !important;  /* 移除最大宽度限制 */
  overflow-x: auto !important;
  overflow-y: auto !important;

  .el-tree-node {
    width: 100% !important;
    min-width: 600px !important;  /* 确保最小宽度能容纳按钮 */
  }

  .el-tree-node__content {
    width: 100% !important;
    min-width: 600px !important;  /* 确保最小宽度能容纳按钮 */
    max-width: none !important;
    overflow: visible !important;
    padding-right: 100px !important;  /* 增加右侧padding给按钮留空间 */
    position: relative !important;
  }
}

/* Slicer环境特殊适配 */
@media (max-width: 1200px) {
  .custom-tree-node {
    flex-direction: column !important;
    align-items: flex-start !important;

    .el-button {
      margin-top: 5px !important;
      margin-left: 0 !important;
      opacity: 1 !important;  /* 在小屏幕下始终显示 */
    }
  }
}

/* 强制显示标注按钮（全局强制） */
.custom-tree-node .el-button {
  visibility: visible !important;
  opacity: 1 !important;
  display: inline-flex !important;
  position: relative !important;
  z-index: 1000 !important;
  background-color: #409EFF !important;
  color: white !important;
  border: 1px solid #409EFF !important;
  min-width: 52px !important;
  font-size: 14px !important;
  padding: 7px 14px !important;
}

/* 确保文件树节点有足够空间显示按钮 */
.el-tree-node__content {
  width: 100% !important;
  min-width: 100% !important;
  overflow: visible !important;
  padding-right: 60px !important;  /* 给按钮留出空间 */
}

/* 与上方 .custom-tree-node 合并布局；此处仅保证溢出可见 */
.custom-tree-node {
  min-width: 100% !important;
  overflow: visible !important;
}

/* Slicer环境特殊适配 */
.el-card[data-slicer="true"] {
  /* 在Slicer环境中优化文件树显示 */
  .el-tree {
    .el-tree-node__content {
      min-height: 44px !important;
      padding-right: 0 !important;
    }

    .custom-tree-node {
      width: 100% !important;
      max-width: 100% !important;
      padding-right: 5px !important;
      font-size: 15px !important;

      .custom-tree-node__main .iconfont {
        font-size: 20px !important;
      }

      /* 强制显示标注按钮 */
      .el-button {
        opacity: 1 !important;
        visibility: visible !important;
        display: inline-flex !important;
        margin-left: 5px !important;
        flex-shrink: 0 !important;
        font-size: 14px !important;
        padding: 8px 14px !important;
      }
    }
  }
}


</style>
