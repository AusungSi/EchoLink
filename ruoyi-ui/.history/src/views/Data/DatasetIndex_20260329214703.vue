

<template>
    <div class="dataset-container">
      <el-card class="dataIndexCard">
        <template slot="header">
          <el-page-header style="font-size: 14px" v-if="!$showSize&&optionMode===''" @back="$router.push({path:'/home'})" content="数据集">
            <template slot="title">
              <i class="iconfont icon-shouye"></i>
            </template>
          </el-page-header>
        </template>
      <div  v-if="optionMode==='create'" >
        <CreatDataset :dataset="editDataset" @back="optionMode='';getList();editDataset={}"/>
      </div>
      <div  v-if="optionMode==='view'" >
<!--        <FileManage />-->
        <DatasetView @back="optionMode='';editDataset={}" :dataset="editDataset"/>
      </div>

      <div v-show="optionMode===''">

        <div style="width: 100%;; font-size: 14px; margin-bottom: 10px; display: flex; justify-content: space-between;">
          <div style="display: flex; align-items: center;">

            <el-input placeholder="请输入查询关键字" v-model="queryParams.keyword" class="input-with-select">

              <el-select style="min-width: 120px" v-model="datasetShareType" slot="prepend" placeholder="请选择">
                <el-option label="我的数据集" value='1'></el-option>
                <el-option label="共享数据集" value="2"></el-option>
              </el-select>
              <el-button  style="right: 0" slot="append" icon="el-icon-search"></el-button>
            </el-input>
          </div>

          <el-button @click="optionMode='create'" style="right: 0" icon="el-icon-plus">创建数据集</el-button>
        </div>
        <div class="dataset-list">
          <el-card v-for="(row,index) in postList" :key="row.id" class="dataset-card">

            <el-descriptions size="small" :column="1" border class="dataset-descriptions">
              <template slot="title">
                <div style="display: flex; align-items: center;">
                  <div v-if="row.taskConfig!==undefined">
                    <el-avatar v-if="row.taskConfig.type==='分类'" style="padding: 0;width: 25px;height: 25px;text-align: center;font-size: 20px" size="small" class="iconfont icon-fenleisuanfa"></el-avatar>
                    <el-avatar v-if="row.taskConfig.type==='分割'" style="padding: 0;width: 25px;height: 25px;text-align: center;font-size: 18px" size="small" class="iconfont icon-tuxiangfenge"></el-avatar>
                    <el-avatar v-if="row.taskConfig.type==='检测'" style="padding: 0;width: 25px;height: 25px;text-align: center;font-size: 18px" size="small" class="iconfont icon-mubiaojiance"></el-avatar>
                    <el-avatar v-if="row.taskConfig.type==='追踪'" style="padding: 0;width: 25px;height: 25px;text-align: center;font-size: 20px" size="small" class="iconfont icon-shishimubiaozhuizong"></el-avatar>
                  </div>

                  <span style="margin-left: 10px">{{row.name}}</span>
                  <el-tag v-if="row.taskConfig!==undefined" type="info" style="margin-left: 10px" size="small">{{row.taskConfig.type}}</el-tag>

                </div>
              </template>
              <template slot="extra">
                <div class="dataset-actions-wrapper">
                  <div class="dataset-actions">
                    <el-button
                      size="small"
                      type="text"
                      icon="el-icon-view"
                      @click="handleView(row)"
                      class="action-btn"
                    >浏览
                    </el-button>
                    <el-divider direction="vertical" class="action-divider"></el-divider>
                    <el-button
                      size="small"
                      type="text"
                      icon="el-icon-edit"
                      @click="handleEdit(row)"
                      class="action-btn"
                    >编辑
                    </el-button>
                    <el-divider direction="vertical" class="action-divider"></el-divider>
                    <el-button
                      size="small"
                      type="text"
                      icon="el-icon-position"
                      @click="handleStartAnnotation(row)"
                      :disabled="false"
                      title="在3D Slicer中开始标注（测试模式）"
                      class="action-btn"
                    >删除
                    </el-button>
                  </div>
                </div>
              </template>
              <el-descriptions-item  label="数据集编号">
                <template slot="label">
                  <i class="iconfont icon-bianhao"></i>
                  数据集编号
                </template>
                {{formatId(row)}}
              </el-descriptions-item>


              <el-descriptions-item>
                <template slot="label">
                  <i class="iconfont icon-renwu"></i>
                  任务模板
                </template>
                <span v-if="row.taskConfig!==undefined">{{row.taskConfig.name}}</span>
              </el-descriptions-item>


              <el-descriptions-item>
                <template slot="label">
                  <i class="iconfont icon-24gf-calendar"></i>
                  创建日期
                </template>
                <span>{{ parseTime(row.createTime) }}</span>

              </el-descriptions-item>
              <el-descriptions-item span="2">
                <template slot="label">
                  <i class="iconfont icon-zongshujuliang"></i>
                  数据量
                  <el-button :disabled="row.loading" style="border: none;margin-left: 5px;width: 22px;text-align: center;height: 22px;font-size: 14px;padding: 0" @click="updateDataSize(row)" size="small" circle class="el-icon-refresh"></el-button>
                </template>
                <div v-loading="row.loading===true">
                  <el-tag size="small" v-if="row.dataSize===undefined||row.dataSize===''||row.dataSize===null">未统计</el-tag>
                  <div v-else>
                    <el-tag size="small" type="">{{row.dataSize.case}}个案例</el-tag>
                    <el-tag size="small" type="success"> {{row.dataSize.image}}张图像</el-tag>
                    <el-tag size="small" type="warning">{{row.dataSize.mask}}张掩膜</el-tag>
                  </div>

                </div>

              </el-descriptions-item>
              <el-descriptions-item span="2">
                <template slot="label">
                  <i class="iconfont icon-24gf-calendar"></i>
                  数据集描述
                </template>
                <span>{{ row.description }}</span>

              </el-descriptions-item>

            </el-descriptions>


          </el-card>


          <pagination
            v-show="total>0"
            :page-count="Math.ceil(total/queryParams.pageSize)"
            :page.sync="queryParams.pageNum"
            :limit.sync="queryParams.pageSize"
            @pagination="getList"
            style="bottom: 10px"
          />
        </div>

        <!-- 添加或修改岗位对话框 -->
        <el-dialog title="确认验证" :visible.sync="openValidCode" width="30%"
                   center style="top: 30%;">
          <el-input
            v-model="validCode"
            auto-complete="off"
            placeholder="验证码"
            style="width: 63%"
          >
            <svg-icon slot="prefix" icon-class="validCode" class="el-input__icon input-icon" />
          </el-input>
          <div class="login-code">
            <img :src="codeUrl" @click="getCode" class="login-code-img"/>
          </div>
          <div style="display: flex;justify-content: center;margin-top: 20px"  >
            <el-button @click="handleConfirmDelete" size="small" type="danger">确定删除</el-button>
            <el-button @click="openValidCode = false" size="small">取消</el-button>
          </div>
        </el-dialog>
      </div>
      </el-card>
    </div>
</template>
<script>
import {
  deleteAnanotation,
  addPatient,
  updatePatient,
  delPatient
} from "@/api/patient/patient";

import router from '@/router';
import Patient from "@/views/patient/patient";
import AddPatient from "@/views/patient/patient/AddPatient";
import TagEditor from "@/views/connection/TagEditor";
import AddPatientBatch from "@/views/patient/patient/AddPatientBatch";
import AddImageBatch from "@/views/patient/image/AddImageBatch.vue";
import {deleteDataSet, queryDataSet} from "@/api/dataSet/dataSet";
import CreatDataset from "@/views/Data/CreatDataset.vue";
import {listTaskConfig} from "@/api/task/taskConfig";
import ImportDataFormat from "@/components/Form/ImportDataFormat.vue";
import {getPathFileNum} from "@/api/dataSet/fileManage";
import {getCodeImg, getCodeImgWithResult} from "@/api/login";
import FileManage from "@/views/connection/FileManage.vue";
import DatasetView from "@/views/Data/DatasetView.vue";
import Vue from "vue";

export default {
  name: "DatasetIndex",
  components: {
    DatasetView,
    FileManage,
    ImportDataFormat, CreatDataset, AddImageBatch, AddPatientBatch, TagEditor, AddPatient, Patient},
  dicts: ['sys_normal_disable'],
  data() {
    return {
      editDataset:{
        saveType: '本地存储',
        taskConfigId: undefined
      },
      isShow: true,
      items: [],
      input: '',
      loading: true,
      ids: [],
      single: true,
      multiple: true,
      showSearch: true,
      total: 0,
      postList: [],
      title: "",
      open: false,
      datasetShareType:'1',
      openValidCode:false,
      codeUrl:"",
      validCode:"",
      codeResult:undefined,
      selectDeleteRow:undefined,
      // Slicer集成相关
      slicerConnected: false,
      annotationInProgress: false,
      statusCheckInterval: null,
      queryParams: {
        keyword:undefined,
        pageNum: 1,
        pageSize: 3,
        stateList: undefined,
        imageType: undefined,
        dataTagList: [],
        owner:undefined
      },
      optionMode:'',
      viewDatasetModel:false,
      form: {},
      rules: {
        checkItem: [
          {required: true, message: "检查项目不能为空", trigger: "blur"}
        ],
        pathologyNumber: [
          {required: true, message: "病理号不能为空", trigger: "blur"}
        ],
        createBy: [
          {required: true, message: "操作者不能为空", trigger: "blur"}
        ]
      }
    };
  },
  created() {
    this.getList();
  },
  mounted() {
    // 监听Slicer连接状态
    this.initSlicerIntegration();

    // 调试：检查按钮元素是否正常渲染
    this.$nextTick(() => {
      this.setupSlicerAdaptation();
      this.debugButtonVisibility();
    });
  },


  methods: {
    // === Slicer集成相关方法 ===

    /**
     * 初始化Slicer集成
     */
    initSlicerIntegration() {
      // 监听Slicer连接状态
      this.slicerConnected = this.$slicerConnected.value;

      // 监听连接状态变化
      this.$slicer.on('onConnected', () => {
        this.slicerConnected = true;
        this.$message.success('已连接到3D Slicer');
        console.log('[DatasetIndex] Slicer连接成功');
      });

      this.$slicer.on('onDisconnected', () => {
        this.slicerConnected = false;
        this.$message.warning('与3D Slicer的连接已断开');
        console.log('[DatasetIndex] Slicer连接断开');
      });

      this.$slicer.on('onError', (error) => {
        this.$message.error('Slicer操作失败: ' + error);
        console.error('[DatasetIndex] Slicer错误:', error);
      });

      this.$slicer.on('onComplete', (result) => {
        this.$message.success('标注操作完成');
        console.log('[DatasetIndex] Slicer操作完成:', result);
        // 刷新数据集列表状态
        this.refreshAnnotationStatus();
      });

      // 启动状态检查定时器
      this.startStatusCheck();
    },

    /**
     * 开始标注工作流
     */
    async handleStartAnnotation(row) {
      try {
        this.$message.info('正在启动标注工作流...');
        console.log('[DatasetIndex] 开始标注数据集:', row);

        // 使用更新后的slicer-integration.js的startAnnotation方法
        const datasetId = this.formatId(row);
        console.log('[DatasetIndex] 使用集成的startAnnotation方法');

        const result = await this.$startAnnotation(datasetId, 'case_1');

        console.log('[DatasetIndex] startAnnotation返回结果:', result);

        if (result.success) {
          let serverInfo = '';
          if (result.bridge === 'python_service') {
            serverInfo = ' (Python桥接服务)';
          } else if (result.bridge === 'direct_api') {
            serverInfo = ' (直接API)';
          } else if (result.bridge === 'webchannel') {
            serverInfo = ' (WebChannel)';
          }

          this.$message.success(`标注工作流已启动${serverInfo}，请在3D Slicer中进行标注`);
          console.log('[DatasetIndex] 标注请求成功');

          // 更新数据集状态
          this.$set(row, 'annotationStatus', 'in_progress');

        } else {
          console.error('[DatasetIndex] 标注请求失败:', result.message);
          throw new Error(result.message || '标注请求失败');
        }

      } catch (error) {
        console.error('[DatasetIndex] 启动标注失败:', error);

        // 提供更具体的错误信息
        let errorMessage = '';
        if (error.message.includes('Failed to fetch') || error.message.includes('CONNECTION_REFUSED')) {
          errorMessage = '无法连接到Slicer，请确保:\n1. 3D Slicer已启动\n2. 已运行标注服务器脚本\n3. 服务器正在监听端口';
        } else {
          errorMessage = '启动标注失败: ' + error.message;
        }

        this.$message.error(errorMessage);

        // 如果是连接错误，重置连接状态
        if (error.message.includes('Failed to fetch') || error.message.includes('CONNECTION_REFUSED')) {
          this.$message.info('请确保3D Slicer已启动并运行了HTTP API服务');
        }
      }
    },

    /**
     * 检查标注状态
     */
    async checkAnnotationStatus(row) {
      if (!this.slicerConnected) {
        return;
      }

      try {
        const status = await this.$getAnnotationStatus();

        if (status.connected) {
          // 根据返回的状态更新UI
          if (status.datasetId === this.formatId(row)) {
            this.$set(row, 'annotationStatus', status.inProgress ? 'in_progress' : 'completed');

            // 显示状态信息
            if (status.status) {
              this.$message.info('状态: ' + status.status);
            }
          }
        }

      } catch (error) {
        console.error('[DatasetIndex] 状态检查失败:', error);
      }
    },

    /**
     * 启动状态检查定时器
     */
    startStatusCheck() {
      // 每5秒检查一次状态
      this.statusCheckInterval = setInterval(async () => {
        if (this.slicerConnected && this.annotationInProgress) {
          try {
            const status = await this.$getAnnotationStatus();

            // 更新相关数据集的状态
            this.postList.forEach(row => {
              if (status.datasetId === this.formatId(row)) {
                this.$set(row, 'annotationStatus', status.inProgress ? 'in_progress' : 'completed');
              }
            });

          } catch (error) {
            console.error('[DatasetIndex] 自动状态检查失败:', error);
          }
        }
      }, 5000);
    },

    /**
     * 刷新所有数据集的标注状态
     */
    async refreshAnnotationStatus() {
      if (!this.slicerConnected) {
        return;
      }

      try {
        const status = await this.$getAnnotationStatus();

        // 更新相关数据集状态
        this.postList.forEach(row => {
          if (status.datasetId === this.formatId(row)) {
            this.$set(row, 'annotationStatus', status.inProgress ? 'in_progress' : 'completed');
          }
        });

      } catch (error) {
        console.error('[DatasetIndex] 刷新状态失败:', error);
      }
    },

    // === 原有方法 ===

    close() {
      this.open = false;
    },

    getCode() {
      getCodeImgWithResult().then(res => {
        this.captchaEnabled = res.captchaEnabled === undefined ? true : res.captchaEnabled;
        if (this.captchaEnabled) {
          this.codeUrl = "data:image/gif;base64," + res.img;
          this.codeResult = res.result
        }
      });
    },
    handleConfirmDelete(){
      if(this.codeResult!==undefined){
        if(this.codeResult===this.validCode){
          deleteDataSet({id: this.selectDeleteRow.id}).then(response => {
            this.selectDeleteRow = undefined
            this.validCode = undefined
            this.$modal.msgSuccess("删除成功");
            this.getList()
          })
        }else{            this.selectDeleteRow = undefined
          this.validCode = undefined

          this.$modal.msgWarning("验证码错误，已取消操作。");
        }
      }else{
        this.selectDeleteRow = undefined
        this.validCode = undefined

        this.$modal.msgWarning("验证码错误，已取消操作。");

      }
      this.openValidCode=false

    },
    getList() {
      this.loading = true
      queryDataSet(this.queryParams).then(response=>{
        this.total = response.total
        this.postList = response.rows
        this.loading = false

        // 数据加载后再次检查按钮显示
        this.$nextTick(() => {
          this.setupSlicerAdaptation();  // 重新应用Slicer适配
          this.ensureButtonsVisible();

          // 等待DOM渲染完成后再次检查
          setTimeout(() => {
            this.debugButtonVisibility();
          }, 500);
        });
      })
    },

    /**
     * 设置Slicer环境适配
     */
    setupSlicerAdaptation() {
      // 检测是否在Slicer环境中
      const isInSlicer = this.detectSlicerEnvironment();

      if (isInSlicer) {
        console.log('[环境检测] 检测到Slicer环境，应用专用适配');

        // 为容器添加Slicer标记
        const container = document.querySelector('.dataset-container');
        if (container) {
          container.setAttribute('data-slicer', 'true');

          // 设置尺寸信息
          const updateSizeInfo = () => {
            const size = `${window.innerWidth}x${window.innerHeight}`;
            container.setAttribute('data-size', size);
          };

          updateSizeInfo();
          window.addEventListener('resize', updateSizeInfo);

          // 强制设置最小尺寸
          container.style.minWidth = '1450px';
          container.style.width = '1450px';

          console.log(`[环境检测] 已设置容器最小宽度: 1450px`);
        }
      }
    },

    /**
     * 检测是否在Slicer环境中
     */
    detectSlicerEnvironment() {
      const ua = navigator.userAgent;
      return ua.includes('QtWebEngine') ||
             ua.includes('Qt/') ||
             typeof window.qt !== 'undefined' ||
             window.location.href.includes('127.0.0.1') ||
             window.location.href.includes('localhost:80');
    },





    // 取消按钮
    cancel() {
      this.open = false;
      this.reset();
    },
    // 表单重置
    reset() {
      this.form = {
        patientName: undefined,
        pathologyNumber: 0,
        checkItem: undefined,
        createBy: undefined,
        stateList: "0,1,2,3",
        remark: undefined
      };
      this.resetForm("form");
    },
    /** 搜索按钮操作 */
    handleQuery() {
      this.queryParams.pageNum = 1;
      this.getList();
    },
    formatId(row){
      return BigInt(row.id).toString(16).toUpperCase()
    },
    updateDataSize(row){
     this.$set(row,"loading",true)
      getPathFileNum({path:BigInt(row.id).toString(16).toUpperCase()}).then(response=>{
          row.dataSize = response.data
        row.loading = false
      }).catch(()=>{
        row.loading = false

      })
    },
    /** 重置按钮操作 */
    resetQuery() {
      this.resetForm("queryForm");
      this.handleQuery();
    },
    // 多选框选中数据
    handleSelectionChange(selection) {
      this.ids = selection.map(item => item.patientName)
      this.single = selection.length != 1
      this.multiple = !selection.length
    },
    /** 新增按钮操作 */
    handleAdd() {
      this.reset();
      this.open = true;
      this.title = "添加患者病理信息";
    },
    /** 修改按钮操作 */
    handleEdit(row) {
      this.optionMode = 'create'
      this.editDataset = row
    },
    /** 提交按钮 */
    submitForm: function () {
      this.$refs["form"].validate(valid => {
        if (valid) {
          if (this.form.patientName != undefined) {
            updatePatient(this.form).then(response => {
              this.$modal.msgSuccess("修改成功");
              this.open = false;
              this.getList();
            });
          } else {
            addPatient(this.form).then(response => {
              this.$modal.msgSuccess("新增成功");
              this.open = false;
              this.getList();
            });
          }
        }
      });
    },
    /* 删除按钮操作 */
    handleDelete(row) {
      this.$confirm('您将丢失所有上传的图像、标注的数据、实验的结果。确认删除该数据集？' ,'警告',{type: 'error'}).then(()=>{
        this.selectDeleteRow = row
        this.getCode()
        this.openValidCode = true
      })

    },
    handleView(row) {
      // this.open = true;
      this.optionMode = 'view'
      this.editDataset = row
    },
    /** 导出按钮操作 */
    handleExport() {
      this.download('system/post/export', {
        ...this.queryParams
      }, `post_${new Date().getTime()}.xlsx`)
    },
    addPatient() {
      this.$refs.addPatientDialog.openDialog()
    },
    addPatientBatch() {
      this.openBatchAdd = true
    },

    selectTag(tag, del, data) {
      if (del) {
        let index = data.row.dataTagList.findIndex((e) => e === tag.id)
        if (index !== -1) {
          data.row.dataTagList.splice(index, 1)
        }
      } else {
        if (!data.row.dataTagList.includes(tag.id)) {
          data.row.dataTagList.push(tag.id)
        }
      }
      let tempList = []
      for (let i = 0; i < data.row.dataTagList.length; i++) {
        if (this.tagList.findIndex((e) => e.id === data.row.dataTagList[i]) !== -1) {
          tempList.push(data.row.dataTagList[i])
        }
      }
      data.row.dataTagList = tempList
      updatePatient(data.row).then(response => {
        this.$modal.msgSuccess("修改成功");
        this.getList();
      });
    }
  },

  beforeDestroy() {
    // 清理状态检查定时器
    if (this.statusCheckInterval) {
      clearInterval(this.statusCheckInterval);
      this.statusCheckInterval = null;
      console.log('[DatasetIndex] 状态检查定时器已清理');
    }
  }
};


</script>

<style scoped lang="scss">
@import "~@/assets/styles/variables.scss";

/* 容器适配Slicer显示 */
.dataset-container {
  width: 100%;
  height: 100vh;
  overflow-x: auto;
  overflow-y: auto;
  padding: 5px;  /* 进一步减少内边距 */
  box-sizing: border-box;
  /* 透出最底层墨色画布；外框界定主操作区 */
  background: transparent;
  border: 1px solid $shell-container-border;
  border-radius: 10px;

  /* 响应式设计 - 完全适应容器宽度 */
  min-width: 100%;  /* 完全适应父容器 */
  max-width: 100%;  /* 限制最大宽度为容器宽度 */
  min-height: 300px;  /* 进一步降低最小高度要求 */

  /* Slicer中的特殊适配 */
  position: relative;
}

.dataIndexCard {
  width: 100%;
  max-width: none;
  margin: 0;
  border-color: $shell-card-border !important;

  ::v-deep &.el-card {
    background-color: $shell-bg-card !important;
  }

  ::v-deep .el-card__body {
    padding: 15px;
    background-color: $shell-bg-card !important;
  }

  ::v-deep .el-card__header {
    background-color: $shell-bg-card !important;
    border-bottom-color: $shell-line-muted !important;
  }
}

/* 数据集列表布局优化 */
.dataset-list {
  width: 100%;

  .dataset-card {
    margin-bottom: 15px;
    margin-top: 10px;
    width: 100%;

    /* 确保卡片不会超出容器 */
    max-width: 100%;
    box-sizing: border-box;
    border-color: $shell-card-border !important;

    ::v-deep &.el-card {
      background-color: $shell-bg-card !important;
    }

    ::v-deep .el-card__body {
      background-color: $shell-bg-card !important;
    }
  }
}

/* 数据集描述布局优化 - 响应式设计 */
.dataset-descriptions {
  width: 100%;
  min-width: 100%;  /* 适应容器宽度 */

  ::v-deep .el-descriptions__header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;  /* 允许换行以适应小屏幕 */
    min-width: 100%;
    background-color: $shell-bg-elevated !important;
    padding: 4px 0 10px;
    margin-bottom: 0;

    .el-descriptions__title {
      flex: 1 1 auto;
      min-width: 200px;  /* 降低最小宽度 */
      max-width: calc(100% - 200px);  /* 给按钮区域留出空间 */
      color: $shell-text-primary;
    }

    .el-descriptions__extra {
      flex-shrink: 0;
      margin-left: 10px;
      min-width: 180px;  /* 降低按钮区域最小宽度 */
    }
  }

  /* 表格格线与壳子同色阶，略浅于卡片底即可辨认 */
  ::v-deep .el-descriptions-item__label.is-bordered-label {
    background-color: $shell-bg-elevated !important;
    color: $shell-text-secondary !important;
    border-color: $shell-line-muted !important;
  }

  ::v-deep .el-descriptions-item__content {
    background-color: $shell-bg-card !important;
    color: $shell-text-primary !important;
    border-color: $shell-line-muted !important;
  }
}

/* 按钮区域样式优化 - 响应式设计 */
.dataset-actions-wrapper {
  display: flex !important;
  justify-content: flex-end;
  align-items: center;
  min-width: 180px !important;  /* 降低最小宽度 */
  width: auto;
  flex-shrink: 0 !important;  /* 防止被压缩 */
  position: relative;
  z-index: 10;
}

.dataset-actions {
  display: flex !important;
  align-items: center !important;
  gap: 2px !important;  /* 减小按钮间距 */
  flex-wrap: nowrap !important;
  white-space: nowrap !important;
  min-width: 160px !important;  /* 降低最小宽度 */
  justify-content: flex-end !important;

  .action-btn {
    display: inline-flex !important;
    align-items: center !important;
    visibility: visible !important;
    opacity: 1 !important;
    padding: 4px 8px !important;
    margin: 0 1px !important;
    font-size: 14px !important;
    height: auto !important;
    min-height: 28px !important;

    &.el-button--text {
      color: $shell-accent-bright !important;
      background: transparent !important;
      border: none !important;

      &:hover {
        color: #ffffff !important;
        background-color: rgba(0, 255, 194, 0.12) !important;
      }
    }

    &.delete-btn {
      color: #f56c6c !important;

      &:hover {
        color: #ff9a9a !important;
        background-color: rgba(245, 108, 108, 0.15) !important;
      }
    }
  }

  .action-divider {
    display: inline-block !important;
    visibility: visible !important;
    margin: 0 2px !important;
    height: 16px !important;
  }
}

/* 确保在不同环境下的兼容性 */
::v-deep .el-descriptions__extra {
  .dataset-actions-wrapper,
  .dataset-actions {
    display: flex !important;
    visibility: visible !important;

    * {
      visibility: visible !important;
      opacity: 1 !important;
    }
  }
}

/* Slicer环境特殊适配 - 恢复垂直布局 */
.dataset-container[data-slicer="true"] {
  min-width: 100% !important;  /* 适应Slicer窗口宽度 */
  width: 100% !important;
  max-width: 100% !important;  /* 强制限制最大宽度 */
  padding: 5px !important;  /* 减少所有边距 */
  box-sizing: border-box;

  /* 在Slicer环境中强制使用垂直布局（这样按钮能显示） */
  .dataset-descriptions {
    ::v-deep .el-descriptions__header {
      flex-direction: column !important;  /* 垂直排列 */
      align-items: stretch !important;

      .el-descriptions__title {
        margin-bottom: 8px !important;
        max-width: 100% !important;
      }

      .el-descriptions__extra {
        margin-left: 0 !important;
        min-width: auto !important;

        .dataset-actions-wrapper {
          justify-content: center !important;  /* 居中显示按钮 */
          min-width: auto !important;
        }
      }
    }
  }

  .dataset-actions {
    min-width: auto !important;
    gap: 1px !important;
    justify-content: center !important;

    .action-btn {
      padding: 2px 4px !important;
      font-size: 10px !important;
      margin: 0 1px !important;
    }
  }
}

/* 强制显示按钮（针对Slicer环境） */
.dataset-actions,
.dataset-actions-wrapper,
.dataset-actions .el-button,
.dataset-actions .el-divider {
  visibility: visible !important;
  opacity: 1 !important;
  display: flex !important;
}

/* 响应式设计 - 针对不同屏幕尺寸优化 */
@media (max-width: 1200px) {
  .dataset-container {
    min-width: 600px;  /* 进一步降低最小宽度 */
    padding: 5px;  /* 减少内边距 */
  }

  .dataset-descriptions {
    ::v-deep .el-descriptions__header {
      flex-direction: column;  /* 垂直排列 */
      align-items: stretch;

      .el-descriptions__title {
        margin-bottom: 10px;
        max-width: 100%;
      }

      .el-descriptions__extra {
        margin-left: 0;
        min-width: auto;

        .dataset-actions-wrapper {
          justify-content: center;  /* 居中显示按钮 */
        }
      }
    }
  }

  .dataset-actions {
    min-width: auto !important;
    gap: 1px !important;

    .action-btn {
      padding: 2px 4px !important;
      font-size: 10px !important;
      margin: 0 !important;
    }
  }
}

@media (max-width: 900px) {
  .dataset-actions {
    flex-wrap: wrap !important;  /* 允许按钮换行 */
    justify-content: center !important;

    .action-btn {
      margin: 1px !important;
    }
  }
}

/* 滚动条样式优化 */
.dataset-container::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}

.dataset-container::-webkit-scrollbar-track {
  background: $shell-bg-elevated;
  border-radius: 4px;
}

.dataset-container::-webkit-scrollbar-thumb {
  background: $shell-scrollbar-thumb;
  border-radius: 4px;

  &:hover {
    background: $shell-accent;
  }
}

/* 原有样式保持 */
.login-code-img {
  height: 38px;
}
.input-icon {
  height: 39px;
  width: 14px;
  margin-left: 2px;
}
.login-code {
  width: 33%;
  height: 38px;
  float: right;
  img {
    cursor: pointer;
    vertical-align: middle;
  }
}

/* 调试模式：取消下面的注释以高亮显示按钮区域进行调试 */
/*
.dataset-actions {
  border: 2px solid red !important;
  background-color: rgba(255, 255, 0, 0.3) !important;
}
.dataset-actions-wrapper {
  border: 2px solid blue !important;
  background-color: rgba(0, 255, 0, 0.2) !important;
}
.dataset-descriptions {
  border: 1px solid green !important;
}
*/


</style>
