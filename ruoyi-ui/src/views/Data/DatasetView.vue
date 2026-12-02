<script>
import WorkflowPanel from '@/components/Workflow/WorkflowPanel.vue';
import { getToken } from "@/utils/auth";
import {getDataSetFileIndexes, getReIndexes, getReIndexesState} from "@/api/dataSet/fileManage";
import * as echarts from 'echarts';
import {nextTick} from "@vue/composition-api";
require('@/assets/echarts/dark.js');

const SLICER_BRIDGE_URL = (process.env.VUE_APP_SLICER_BRIDGE_URL || '/python').replace(/\/+$/, '');

function createEmptyDatasetIndexes() {
  return {
    case: 0,
    image: 0,
    mask: 0,
    fileTypes: [],
    fileModes: [],
    fileClass: [],
    fileTree: []
  };
}

export default {
  name: "DatasetView",
  components: { WorkflowPanel },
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
      showWorkflow: false,
      datasetIndexes:createEmptyDatasetIndexes(),
      reIndexProgress:0,
      showProgress:false,
      filterText:undefined,
      defaultProps: {
        children: 'children',
        label: data => data.displayName || data.name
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
    async submitAnnotation(endpoint, body) {
      const response = await fetch(`${SLICER_BRIDGE_URL}/api/annotation/${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${getToken()}` },
        body: JSON.stringify({ dataset_id: this.dataset.id, ...body })
      });
      const result = await response.json();
      if (!response.ok || result.success !== true) {
        throw new Error(result.message || `HTTP ${response.status}`);
      }
      this.$message.success(result.message);
    },
    async batchAnnotateSelected() {
      const paths = [];
      const visit = (nodes, parts) => {
        for (const node of nodes || []) {
          const path = [...parts, node.name];
          if (node.type === 'image' && checked.has(node)) {
            paths.push({ relative_path: path.join('/') });
          }
          visit(node.children, path);
        }
      };
      const checked = new Set(this.$refs.tree.getCheckedNodes(true));
      visit(this.datasetIndexes.fileTree, []);
      if (!paths.length) {
        this.$message.warning('请先在文件树中勾选要标注的图像');
        return;
      }
      try {
        await this.submitAnnotation('batch', { items: paths });
      } catch (error) {
        this.$message.error(`批量标注失败: ${error.message}`);
      }
    },
    updateIndexes(){
      getDataSetFileIndexes({datasetId:this.dataset.id}).then(response=>{
        const nextIndexes = Object.assign(createEmptyDatasetIndexes(), response.data || {})
        this.datasetIndexes = nextIndexes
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
              this.datasetIndexes.fileTree[i].displayName = this.dataset.taskConfig.classes[j].name
            }
          }
        }
        this.updateCharts()

      }).catch((error) => {
        console.error('dataset indexes load failed:', error)
        this.datasetIndexes = createEmptyDatasetIndexes()
        this.$message.warning('当前数据集索引为空，可能是本地数据目录不存在或尚未建索引')
      })
    },
    filterNode(value, data) {
      console.log(value)
      if (!value) return true;
      return (data.displayName || data.name).indexOf(value) !== -1;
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
            data: this.datasetIndexes.fileTree.map(node => ({ ...node, name: node.displayName || node.name })),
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
            data: this.datasetIndexes.fileTree.map(node => ({ ...node, name: node.displayName || node.name })),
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
      const isInSlicer = this.detectSlicerEnvironment()
      if (!isInSlicer || !this.$el) {
        return
      }
      console.log('[DatasetView] 检测到Slicer环境，应用专用适配')
      this.$el.setAttribute('data-slicer', 'true')
      const updateSizeInfo = () => {
        this.$el.setAttribute('data-size', `${window.innerWidth}x${window.innerHeight}`)
      }
      updateSizeInfo()
      window.addEventListener('resize', updateSizeInfo)
    },

    /**
     * 检测是否在Slicer环境中
     */
    detectSlicerEnvironment() {
      const ua = navigator.userAgent
      return ua.includes('QtWebEngine') ||
             ua.includes('Qt/') ||
             typeof window.qt !== 'undefined' ||
             window.location.href.includes('localhost:80')
    },

    // 用索引中的存储名称构建相对路径，显示名称不参与文件定位。
    async openAnnotationInSlicer(node) {
      const parts = [];
      for (let current = node; current && current.level > 0; current = current.parent) {
        parts.unshift(current.data.name);
      }
      try {
        await this.submitAnnotation('start', { relative_path: parts.join('/') });
      } catch (error) {
        this.$message.error(`启动标注失败: ${error.message}`);
      }
    }
  }
}
</script>

<template>
  <div class="dataset-view-page">
    <el-page-header  @back="$emit('back')" content="">
      <template slot="content">
        <div style="display: flex;justify-content: center">
          {{dataset.name}}<el-tag style="margin-left: 10px">{{dataset.taskConfig.type}}</el-tag></div>
      </template>
    </el-page-header>
    <div style="margin-top: 12px">
      <el-button size="small" @click="showWorkflow = !showWorkflow">{{ showWorkflow ? '收起数据工作流' : '打开数据工作流' }}</el-button>
    </div>
    <workflow-panel v-if="showWorkflow" :key="String(dataset.id)" :dataset="dataset" />
    <el-card title="数据总览" v-loading="loading"
      style="margin-top: 10px;overflow-y: auto;display: flex; flex-direction: column; justify-content: space-between"
      hadow="never">
      <div slot="header" class="clearfix">
        <span>数据总览</span>
        <el-button @click="reIndex" v-if="!showProgress" class="el-icon-refresh" size="mini" style="float: right; padding: 3px 0" type="text">重新编制索引</el-button>
        <el-progress :width="25" v-else  type="circle" :stroke-width="3" style="float: right;  padding: 3px 0" :percentage="reIndexProgress" status="success">正在编制索引</el-progress>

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
    <el-card title="文件结构" v-loading="loading"
             style="margin-top: 10px;overflow-y: auto;display: flex; flex-direction: column; justify-content: space-between; position: relative;"
             hadow="never">
      <div slot="header" class="clearfix">
        <span>文件结构</span>
        <el-button
          type="primary"
          size="small"
          class="echolink-batch-annotate-btn"
          style="float: right;"
          @click="batchAnnotateSelected"
        >批量智能标注</el-button>
      </div>
      <el-input
        placeholder="输入关键字进行过滤"
        v-model="filterText"
        style="margin-bottom: 10px"
      size="mini"
      >
      </el-input>


      <el-tree
        class="filter-tree"
        :data="datasetIndexes.fileTree"
        :props="defaultProps"
        :height="100"
        show-checkbox
        :filter-node-method="filterNode"
        ref="tree"
        style="position: relative; width: 100%; min-width: 800px; overflow: visible;">
        <div class="file-tree-node-row custom-tree-node" slot-scope="{ node, data }">
          <div style="display: flex; align-items: center; flex: 1; min-width: 0;">
            <i v-if="data.type==='class'" class="iconfont icon-leimupinleifenleileibie2"></i>
            <i v-if="data.type==='case'" class="iconfont icon-id"></i>
            <i v-if="data.type==='mode'" class="iconfont icon-duomotai"></i>
            <i v-if="data.type==='image'" class="iconfont icon-tupian"></i>
            <i v-if="data.type==='mask'" class="iconfont icon-mask"></i>
            <i v-if="data.type==='folder'" class="iconfont icon-wenjianjia"></i>
            <span style="margin-left: 8px; word-break: break-all;">{{ data.displayName || data.name }}</span>
          </div>

          <!-- 标注按钮：只为image类型的文件显示 - 强制显示 -->
          <div v-if="data.type === 'image'" style="flex-shrink: 0; margin-left: 10px;">
            <el-button
              type="primary"
              size="mini"
              icon="el-icon-edit"
              @click.stop="openAnnotationInSlicer(node)"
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

<style scoped>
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

/* 浏览器默认行高字号（Slicer 下由 .dataset-view-page[data-slicer] 再放大） */
.file-tree-node-row {
  font-size: 13px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding-right: 10px;
}

/* 文件树节点样式 - 响应式优化 */
.custom-tree-node {
  width: 100% !important;
  max-width: 100% !important;
  overflow: hidden;

  .el-button {
    opacity: 0;
    transition: opacity 0.3s;
    flex-shrink: 0 !important;
    min-width: auto !important;
  }

  &:hover .el-button {
    opacity: 1;
  }

  /* 确保标注按钮不会太大 */
  .el-button--mini {
    padding: 3px 6px !important;
    font-size: 10px !important;
    height: auto !important;
    line-height: 1.2 !important;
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
  min-width: 40px !important;
}

/* 确保文件树节点有足够空间显示按钮 */
.el-tree-node__content {
  width: 100% !important;
  min-width: 100% !important;
  overflow: visible !important;
  padding-right: 60px !important;  /* 给按钮留出空间 */
}

/* 文件树节点布局强制优化 */
.custom-tree-node {
  width: 100% !important;
  min-width: 100% !important;
  display: flex !important;
  justify-content: space-between !important;
  align-items: center !important;
  padding-right: 10px !important;
  overflow: visible !important;
}

/* Slicer 内嵌：整页根节点带 data-slicer，文件树与批量标注放大 */
.dataset-view-page[data-slicer="true"] ::v-deep .echolink-batch-annotate-btn.el-button--primary {
  color: #ffffff !important;
  font-size: 16px !important;
  font-weight: 600 !important;
  padding: 10px 22px !important;
  min-height: 42px !important;
  border-radius: 8px !important;
  box-shadow: 0 2px 10px rgba(64, 158, 255, 0.5) !important;
}

.dataset-view-page[data-slicer="true"] .file-tree-node-row {
  font-size: 17px !important;
  line-height: 1.45 !important;
  display: flex !important;
  align-items: center !important;
  justify-content: space-between !important;
  width: 100% !important;
  padding-right: 10px !important;
}

.dataset-view-page[data-slicer="true"] .file-tree-node-row span {
  font-size: 17px !important;
}

.dataset-view-page[data-slicer="true"] .file-tree-node-row .iconfont {
  font-size: 20px !important;
}

.dataset-view-page[data-slicer="true"] ::v-deep .el-tree-node__content {
  min-height: 44px !important;
  font-size: 17px !important;
  line-height: 44px !important;
  padding-right: 8px !important;
}

.dataset-view-page[data-slicer="true"] ::v-deep .filter-tree .el-checkbox {
  transform: scale(1.08);
  margin-right: 8px;
}

.dataset-view-page[data-slicer="true"] ::v-deep .el-card__header {
  font-size: 16px !important;
}

.dataset-view-page[data-slicer="true"] ::v-deep .el-input__inner {
  font-size: 15px !important;
  height: 38px !important;
  line-height: 38px !important;
}

.dataset-view-page[data-slicer="true"] .custom-tree-node .el-button--mini {
  font-size: 14px !important;
  padding: 6px 14px !important;
  min-height: 34px !important;
}

.dataset-view-page[data-slicer="true"] .custom-tree-node .el-button {
  opacity: 1 !important;
  visibility: visible !important;
  display: inline-flex !important;
}

</style>
