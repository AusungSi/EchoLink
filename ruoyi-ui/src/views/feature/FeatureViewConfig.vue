<script>
import TaskManager from "@/views/feature/TaskManager.vue";
import {getTaskById, updateTask} from "@/api/task/task";
import {getOrDefault, isNotNull} from "@/api/tool/data";
import {listPatientSelected, listSelectedContrary} from "@/api/patient/patient";
import {listTags} from "@/api/tag/tag";
import {listDataSet} from "@/api/dataSet/dataSet";

export default {
  name: "FeatureViewConfig",
  components: {TaskManager},
  data() {
    return {
      filter1: {},
      filter2: {},
      task: {
        config: {
          processingMethod: 'radiomics',
          modeList: [],
          selectedData: {
            pageSize: 10,
            pageNum: 1,
            data: []
          }
        }
      },
      // 处理方法选项
      processingMethodOptions: [
        { label: 'Radiomics特征提取', value: 'radiomics' },
        { label: 'Deep Learning特征', value: 'deep_learning' },
        { label: '纹理特征分析', value: 'texture_analysis' },
        { label: '形状特征分析', value: 'shape_analysis' },
        { label: '统计特征分析', value: 'statistical_analysis' }
      ],
      // 模态选项
      modalityOptions: [
        { label: 'US (超声)', value: 'US' },
        { label: 'PARA (参数)', value: 'PARA' },
        { label: 'CEUS (造影超声)', value: 'CEUS' }
      ],
      // 数据选择相关
      loading: false,
      selectedLoading: false,
      showSearch: true,
      total: 0,
      selectedTotal: 0,
      postList: [],
      postListSelected: [],
      tagList: [],
      dataSetList: [], // 数据集列表
      allSelectedState: false,
      allSelectedStateSelected: false,
      noSelectedDataInAllSection: [],
      selectedDataInNoSection: [],
      noSelectedDataInAllSectionSelected: [],
      selectedDataInNoSectionSelected: [],
      // 查询参数
      queryParams: {
        pageNum: 1,
        pageSize: 10,
        stateList: [0,1,2,3],
        imageType: null,
        dataTagList: [],
        dataSet: null // 修改：使用dataSet而不是dataSetId
      },
      selectedQueryParams: {
        pageNum: 1,
        pageSize: 10,
        stateList: [0,1,2,3],
        imageType: null,
        dataTagList: [],
        dataSet: null // 修改：使用dataSet而不是dataSetId
      },
      rule: {
        name: [
          { required: true, message: "任务名不能为空", trigger: "blur" }
        ],
        processingMethod: [
          { required: true, message: "请选择处理方法", trigger: "change" }
        ],
        modeList: [
          { required: true, message: "请选择处理模态", trigger: "change" }
        ]
      }
    }
  },
  mounted() {
    this.loadTask();
    this.loadTagList();
    this.loadDataSetList();
    this.loadDataList();
    this.loadSelectedDataList();
    if (this.detectSlicerEnvironment()) {
      document.documentElement.setAttribute('data-slicer-ui', 'true')
    }
  },
  destroyed() {
    document.documentElement.removeAttribute('data-slicer-ui')
  },
  methods: {
    detectSlicerEnvironment() {
      const ua = navigator.userAgent
      return (
        ua.includes('QtWebEngine') ||
        ua.includes('Qt/') ||
        typeof window.qt !== 'undefined' ||
        window.location.href.includes('127.0.0.1') ||
        window.location.href.includes('localhost:80')
      )
    },
    loadTask() {
      if (this.$route.params.id) {
        getTaskById({id: this.$route.params.id}).then(response => {
          this.task = response.data
          this.task.config = getOrDefault(JSON.parse(response.data.config), {
            processingMethod: 'radiomics',
            modeList: [],
            selectedData: {
              pageSize: 10,
              pageNum: 1,
              data: []
            }
          })

          // 确保selectedData中的每个anaPatient都有正确的数据格式
          if (this.task.config.selectedData && this.task.config.selectedData.data) {
            this.task.config.selectedData.data = this.task.config.selectedData.data.map(item => {
              if (item.anaPatient) {
                item.anaPatient = this.cleanQueryParams(item.anaPatient)
              }
              return item
            })
          }
        }).catch(err => {
          console.error('加载任务失败:', err)
          this.$message.error('加载任务失败')
        })
      }
    },

    loadTagList() {
      listTags().then(response => {
        if (response.code === 200) {
          this.tagList = response.data
        }
      })
    },

    loadDataSetList() {
      listDataSet().then(response => {
        if (response.code === 200) {
          this.dataSetList = response.data || []
        }
      }).catch(err => {
        console.error('加载数据集列表失败:', err)
      })
    },

    loadDataList() {
      this.loading = true;
      try {
        let params = this.addSearchParams(this.task.config.selectedData, this.queryParams)
        listSelectedContrary(this.queryParams.pageSize, this.queryParams.pageNum, params || this.task.config.selectedData).then(response => {
          this.postList = response.rows || [];
          this.processTagsForList(this.postList);
          this.total = response.total || 0;
          this.loading = false;
          this.$nextTick(() => {
            this.updateSelectionState();
          });
        }).catch(err => {
          console.error('加载数据列表失败:', err);
          this.$message.error('加载数据列表失败');
          this.loading = false;
        });
      } catch (err) {
        console.error('构建查询参数失败:', err);
        this.$message.error('构建查询参数失败');
        this.loading = false;
      }
    },

    loadSelectedDataList() {
      this.selectedLoading = true;
      try {
        let params = this.addSearchParams(this.task.config.selectedData, this.selectedQueryParams)
        listPatientSelected(this.selectedQueryParams.pageSize, this.selectedQueryParams.pageNum, params || this.task.config.selectedData).then(response => {
          this.postListSelected = response.rows || [];
          this.processTagsForList(this.postListSelected);
          this.selectedTotal = response.total || 0;
          this.selectedLoading = false;
          this.$nextTick(() => {
            this.updateSelectedSelectionState();
          });
        }).catch(err => {
          console.error('加载已选数据列表失败:', err);
          this.$message.error('加载已选数据列表失败');
          this.selectedLoading = false;
        });
      } catch (err) {
        console.error('构建查询参数失败:', err);
        this.$message.error('构建查询参数失败');
        this.selectedLoading = false;
      }
    },

    processTagsForList(list) {
      for (let i = 0; i < list.length; i++) {
        let dataTags = list[i].dataTagList || []
        let tempTagObjects = []
        for (let j = 0; j < dataTags.length; j++) {
          let tag = this.tagList.find(e => e.id === dataTags[j])
          if (tag !== undefined)
            tempTagObjects.push(tag)
        }
        list[i].dataTagObjects = tempTagObjects
      }
    },

    addSearchParams(data, params) {
      let paramsCopy = JSON.parse(JSON.stringify(data))
      // 清理参数，确保数据格式正确
      let cleanParams = this.cleanQueryParams(params)
      paramsCopy.data.push({selected: undefined, anaPatient: cleanParams})
      return paramsCopy
    },

    cleanQueryParams(params) {
      let cleaned = JSON.parse(JSON.stringify(params))

      // 确保stateList始终是数组
      if (!Array.isArray(cleaned.stateList)) {
        cleaned.stateList = [0,1,2,3]
      }

      // 确保dataTagList始终是数组
      if (!Array.isArray(cleaned.dataTagList)) {
        cleaned.dataTagList = []
      }

      // 处理imageType，空字符串转为null
      if (cleaned.imageType === "") {
        cleaned.imageType = null
      }

      // 处理dataSet，空字符串转为null
      if (cleaned.dataSet === "") {
        cleaned.dataSet = null
      }

      return cleaned
    },

    updateSelectionState() {
      if (!this.$refs.multipleTable) return;
      for (let i = 0; i < this.postList.length && this.allSelectedState; i++) {
        let index = this.noSelectedDataInAllSection.findIndex((e) => e.id === this.postList[i].id)
        if (index === -1 && this.allSelectedState) {
          this.$refs.multipleTable.toggleRowSelection(this.postList[i], true)
        } else if (index !== -1) {
          this.$refs.multipleTable.toggleRowSelection(this.postList[i], false)
        }
      }
      for (let i = 0; i < this.postList.length && !this.allSelectedState; i++) {
        let index = this.selectedDataInNoSection.findIndex((e) => e.id === this.postList[i].id)
        if (index === -1) {
          this.$refs.multipleTable.toggleRowSelection(this.postList[i], false)
        } else {
          this.$refs.multipleTable.toggleRowSelection(this.postList[i], true)
        }
      }
    },

    updateSelectedSelectionState() {
      if (!this.$refs.multipleTableSelected) return;
      for (let i = 0; i < this.postListSelected.length && this.allSelectedStateSelected; i++) {
        let index = this.noSelectedDataInAllSectionSelected.findIndex((e) => e.id === this.postListSelected[i].id)
        if (index === -1 && this.allSelectedStateSelected) {
          this.$refs.multipleTableSelected.toggleRowSelection(this.postListSelected[i], true)
        } else if (index !== -1) {
          this.$refs.multipleTableSelected.toggleRowSelection(this.postListSelected[i], false)
        }
      }
      for (let i = 0; i < this.postListSelected.length && !this.allSelectedStateSelected; i++) {
        let index = this.selectedDataInNoSectionSelected.findIndex((e) => e.id === this.postListSelected[i].id)
        if (index === -1) {
          this.$refs.multipleTableSelected.toggleRowSelection(this.postListSelected[i], false)
        } else {
          this.$refs.multipleTableSelected.toggleRowSelection(this.postListSelected[i], true)
        }
      }
    },

    dataSelected() {
      if (this.allSelectedState) {
        this.task.config.selectedData.data.push({selected: true, anaPatient: this.cleanQueryParams(this.queryParams)})
        for (let i = 0; i < this.noSelectedDataInAllSection.length; i++) {
          this.task.config.selectedData.data.push({selected: false, anaPatient: this.cleanQueryParams(this.noSelectedDataInAllSection[i])})
        }
      } else {
        for (let i = 0; i < this.selectedDataInNoSection.length; i++) {
          this.task.config.selectedData.data.push({selected: true, anaPatient: this.cleanQueryParams(this.selectedDataInNoSection[i])})
        }
      }
      this.selectedDataInNoSection = []
      this.noSelectedDataInAllSection = []
      this.loadDataList()
      this.loadSelectedDataList()
    },

    dataRemove() {
      if (this.allSelectedStateSelected) {
        this.task.config.selectedData.data.push({selected: false, anaPatient: this.cleanQueryParams(this.selectedQueryParams)})
        for (let i = 0; i < this.noSelectedDataInAllSectionSelected.length; i++) {
          this.task.config.selectedData.data.push({selected: true, anaPatient: this.cleanQueryParams(this.noSelectedDataInAllSectionSelected[i])})
        }
      } else {
        for (let i = 0; i < this.selectedDataInNoSectionSelected.length; i++) {
          this.task.config.selectedData.data.push({selected: false, anaPatient: this.cleanQueryParams(this.selectedDataInNoSectionSelected[i])})
        }
      }
      this.selectedDataInNoSectionSelected = []
      this.noSelectedDataInAllSectionSelected = []
      this.loadDataList()
      this.loadSelectedDataList()
    },

    handleQuery() {
      this.queryParams.pageNum = 1;
      this.selectedDataInNoSection = []
      this.noSelectedDataInAllSection = []
      this.loadDataList();
    },

    handleQuerySelected() {
      this.selectedQueryParams.pageNum = 1;
      this.selectedDataInNoSectionSelected = []
      this.noSelectedDataInAllSectionSelected = []
      this.loadSelectedDataList();
    },

    resetQuery() {
      this.queryParams = {
        pageNum: 1,
        pageSize: 10,
        stateList: [0,1,2,3],
        imageType: null,
        dataTagList: [],
        dataSet: null
      }
      this.handleQuery();
    },

    selectItem(selection, row) {
      if (this.allSelectedState) {
        let index = this.noSelectedDataInAllSection.findIndex((e) => e.id === row.id)
        if (!selection.includes(row)) {
          if (index === -1)
            this.noSelectedDataInAllSection.push(row)
        } else {
          if (index !== -1)
            this.noSelectedDataInAllSection.splice(index, 1)
        }
      } else {
        let index = this.selectedDataInNoSection.findIndex((e) => e.id === row.id)
        if (selection.includes(row)) {
          if (index === -1)
            this.selectedDataInNoSection.push(row)
        } else {
          if (index !== -1)
            this.selectedDataInNoSection.splice(index, 1)
        }
      }
    },

    selectItemSelected(selection, row) {
      if (this.allSelectedStateSelected) {
        let index = this.noSelectedDataInAllSectionSelected.findIndex((e) => e.id === row.id)
        if (!selection.includes(row)) {
          if (index === -1)
            this.noSelectedDataInAllSectionSelected.push(row)
        } else {
          if (index !== -1)
            this.noSelectedDataInAllSectionSelected.splice(index, 1)
        }
      } else {
        let index = this.selectedDataInNoSectionSelected.findIndex((e) => e.id === row.id)
        if (selection.includes(row)) {
          if (index === -1)
            this.selectedDataInNoSectionSelected.push(row)
        } else {
          if (index !== -1)
            this.selectedDataInNoSectionSelected.splice(index, 1)
        }
      }
    },

    allSelectedClick() {
      if (!this.allSelectedState && this.noSelectedDataInAllSection.length === 0) {
        this.$refs.multipleTable.clearSelection()
      } else if (this.allSelectedState) {
        this.selectAll()
      }
    },

    allSelectedClickSelected() {
      if (!this.allSelectedStateSelected && this.noSelectedDataInAllSectionSelected.length === 0) {
        this.$refs.multipleTableSelected.clearSelection()
      } else if (this.allSelectedStateSelected) {
        this.selectAllSelected()
      }
    },

    selectAll() {
      this.noSelectedDataInAllSection = []
      this.selectedDataInNoSection = []
      this.updateSelectionState()
    },

    selectAllSelected() {
      this.noSelectedDataInAllSectionSelected = []
      this.selectedDataInNoSectionSelected = []
      this.updateSelectedSelectionState()
    },

    saveTaskConfig() {
      this.$refs.ruleForm.validate((valid) => {
        if (!valid) return

        // 构建配置对象
        let config = {
          processingMethod: this.task.config.processingMethod,
          modeList: this.task.config.modeList,
          selectedData: this.task.config.selectedData
        }

        let obj = {
          id: this.task.id,
          name: this.task.name,
          config: JSON.stringify(config)
        }

        updateTask(obj).then(response => {
          if (response.code === 200) {
            this.$message.success("保存成功")
            this.$router.push({path: '/feature/view'})
          }
        })
      })
    }
  }
}
</script>

<template>
  <div class="feature-config-shell">
    <el-form size="mini" label-position="left" label-width="120px" ref="ruleForm" :model="task" :rules="rule"
             id="featureViewForm" class="feature-config-form">

      <!-- 基础配置区域 -->
      <el-card shadow="hover" class="feature-config-card">
        <div slot="header" class="clearfix">
          <span>基础配置</span>
        </div>

        <el-form-item label="任务名" prop="name">
          <el-input v-model="task.name" placeholder="请输入任务名称"></el-input>
        </el-form-item>

        <el-form-item label="处理方法" prop="config.processingMethod">
          <el-select v-model="task.config.processingMethod" placeholder="请选择处理方法" style="width: 100%;">
            <el-option
              v-for="method in processingMethodOptions"
              :key="method.value"
              :label="method.label"
              :value="method.value">
            </el-option>
          </el-select>
        </el-form-item>

        <el-form-item label="处理模态" prop="config.modeList">
          <el-select v-model="task.config.modeList" multiple placeholder="请选择处理模态" style="width: 100%;" clearable>
            <el-option
              v-for="modality in modalityOptions"
              :key="modality.value"
              :label="modality.label"
              :value="modality.value">
            </el-option>
          </el-select>
        </el-form-item>
      </el-card>

      <!-- 数据选择区域 -->
      <el-card shadow="hover" class="feature-config-card">
        <div slot="header" class="clearfix">
          <span>数据选择</span>
        </div>

        <el-row :gutter="16" class="feature-config-transfer-row">
          <!-- 左侧：未选数据 -->
          <el-col :span="11">
            <el-card shadow="never" class="feature-config-inner-card">
              <div slot="header" class="clearfix">
                <el-tag type="info">未选数据</el-tag>
              </div>

              <!-- 搜索表单 -->
              <el-form :model="queryParams" ref="queryForm" size="small" :inline="true" v-show="showSearch">
                <el-form-item label="数据集" prop="dataSet">
                  <el-select v-model="queryParams.dataSet" placeholder="请选择数据集" clearable style="width: 140px;">
                    <el-option label="全部" :value="null"/>
                    <el-option
                      v-for="dataSet in dataSetList"
                      :key="dataSet.id"
                      :label="dataSet.name"
                      :value="dataSet.id">
                    </el-option>
                  </el-select>
                </el-form-item>

                <el-form-item label="影像类型" prop="imageType">
                  <el-select v-model="queryParams.imageType" placeholder="请选择影像类型" clearable style="width: 140px;">
                    <el-option label="全部" :value="null"/>
                    <el-option label="病理图像" value="0"/>
                    <el-option label="超声图像" value="1"/>
                  </el-select>
                </el-form-item>

                <el-form-item label="标注状态" prop="stateList">
                  <el-select v-model="queryParams.stateList" placeholder="请选择标注状态" style="width: 120px;">
                    <el-option label="全部" :value="[0,1,2,3]"/>
                    <el-option label="未标注" :value="[0,2]"/>
                    <el-option label="已标注" :value="[1]"/>
                    <el-option label="已审核" :value="[3]"/>
                  </el-select>
                </el-form-item>

                <el-form-item label="标签" prop="dataTagList">
                  <el-select v-model="queryParams.dataTagList" multiple placeholder="请选择标签" clearable style="width: 140px;">
                    <el-option
                      v-for="item in tagList"
                      :key="item.id"
                      :label="item.name"
                      :value="item.id">
                    </el-option>
                  </el-select>
                </el-form-item>

                <el-form-item>
                  <el-button type="primary" icon="el-icon-search" size="mini" @click="handleQuery">搜索</el-button>
                  <el-button icon="el-icon-refresh" size="mini" @click="resetQuery">重置</el-button>
                </el-form-item>
              </el-form>

              <!-- 数据表格：width 100% + 一列不固定宽度，避免表体右侧大块留白 -->
              <div class="feature-config-table-body">
                <el-table
                  class="feature-config-data-table"
                  style="width: 100%"
                  :row-key="(row) => row.id"
                  ref="multipleTable"
                  v-loading="loading"
                  :data="postList"
                  height="100%"
                  @select="selectItem"
                  @select-all="selectAll">

                  <el-table-column fixed align="left" width="25">
                    <template slot="header">
                      <el-checkbox
                        v-model="allSelectedState"
                        size="mini"
                        @change="allSelectedClick"/>
                    </template>
                  </el-table-column>

                  <el-table-column fixed type="selection" width="55"/>
                  <el-table-column label="患者姓名" align="center" prop="patientName" min-width="96"/>
                  <el-table-column label="报告编号" align="center" prop="pathologyNumber" min-width="120"/>
                  <el-table-column label="检查项目" align="center" prop="checkItem"/>

                  <el-table-column label="标注状态" align="center" prop="annotationState" min-width="96">
                    <template slot-scope="scope">
                      <div v-if="scope.row.annotationState==0||scope.row.annotationState==2" style="color:red">未标注</div>
                      <div v-if="scope.row.annotationState==1" style="color:blue">已标注</div>
                      <div v-if="scope.row.annotationState==3" style="color:green">已审核</div>
                    </template>
                  </el-table-column>
                </el-table>
              </div>

              <pagination
                :page-count="Math.ceil(total/queryParams.pageSize)"
                :page.sync="queryParams.pageNum"
                :limit.sync="queryParams.pageSize"
                @pagination="loadDataList"
              />
            </el-card>
          </el-col>

          <!-- 中间：操作按钮 -->
          <el-col :span="2" style="text-align: center; padding-top: 150px;">
            <el-row>
              <el-button
                @click="dataSelected"
                type="primary"
                icon="el-icon-arrow-right"
                circle
                title="添加到已选数据">
              </el-button>
            </el-row>
            <el-row style="margin-top: 10px;">
              <el-button
                @click="dataRemove"
                type="primary"
                icon="el-icon-arrow-left"
                circle
                title="从已选数据移除">
              </el-button>
            </el-row>
          </el-col>

          <!-- 右侧：已选数据 -->
          <el-col :span="11">
            <el-card shadow="never" class="feature-config-inner-card">
              <div slot="header" class="clearfix">
                <el-tag type="success">已选数据</el-tag>
              </div>

              <!-- 搜索表单 -->
              <el-form :model="selectedQueryParams" ref="selectedQueryForm" size="small" :inline="true" v-show="showSearch">
                <el-form-item label="数据集" prop="dataSet">
                  <el-select v-model="selectedQueryParams.dataSet" placeholder="请选择数据集" clearable style="width: 140px;">
                    <el-option label="全部" :value="null"/>
                    <el-option
                      v-for="dataSet in dataSetList"
                      :key="dataSet.id"
                      :label="dataSet.name"
                      :value="dataSet.id">
                    </el-option>
                  </el-select>
                </el-form-item>

                <el-form-item label="影像类型" prop="imageType">
                  <el-select v-model="selectedQueryParams.imageType" placeholder="请选择影像类型" clearable style="width: 140px;">
                    <el-option label="全部" :value="null"/>
                    <el-option label="病理图像" value="0"/>
                    <el-option label="超声图像" value="1"/>
                  </el-select>
                </el-form-item>

                <el-form-item label="标注状态" prop="stateList">
                  <el-select v-model="selectedQueryParams.stateList" placeholder="请选择标注状态" style="width: 120px;">
                    <el-option label="全部" :value="[0,1,2,3]"/>
                    <el-option label="未标注" :value="[0,2]"/>
                    <el-option label="已标注" :value="[1]"/>
                    <el-option label="已审核" :value="[3]"/>
                  </el-select>
                </el-form-item>

                <el-form-item>
                  <el-button type="primary" icon="el-icon-search" size="mini" @click="handleQuerySelected">搜索</el-button>
                  <el-button icon="el-icon-refresh" size="mini" @click="handleQuerySelected">重置</el-button>
                </el-form-item>
              </el-form>

              <!-- 已选数据表格 -->
              <div class="feature-config-table-body">
                <el-table
                  class="feature-config-data-table"
                  style="width: 100%"
                  :row-key="(row) => row.id"
                  ref="multipleTableSelected"
                  v-loading="selectedLoading"
                  :data="postListSelected"
                  height="100%"
                  @select="selectItemSelected"
                  @select-all="selectAllSelected">

                  <el-table-column fixed align="left" width="25">
                    <template slot="header">
                      <el-checkbox
                        v-model="allSelectedStateSelected"
                        size="mini"
                        @change="allSelectedClickSelected"/>
                    </template>
                  </el-table-column>

                  <el-table-column fixed type="selection" width="55"/>
                  <el-table-column label="患者姓名" align="center" prop="patientName" min-width="96"/>
                  <el-table-column label="报告编号" align="center" prop="pathologyNumber" min-width="120"/>
                  <el-table-column label="检查项目" align="center" prop="checkItem"/>

                  <el-table-column label="标注状态" align="center" prop="annotationState" min-width="96">
                    <template slot-scope="scope">
                      <div v-if="scope.row.annotationState==0||scope.row.annotationState==2" style="color:red">未标注</div>
                      <div v-if="scope.row.annotationState==1" style="color:blue">已标注</div>
                      <div v-if="scope.row.annotationState==3" style="color:green">已审核</div>
                    </template>
                  </el-table-column>
                </el-table>
              </div>

              <pagination
                :page-count="Math.ceil(selectedTotal/selectedQueryParams.pageSize)"
                :page.sync="selectedQueryParams.pageNum"
                :limit.sync="selectedQueryParams.pageSize"
                @pagination="loadSelectedDataList"
              />
            </el-card>
          </el-col>
        </el-row>
      </el-card>
    </el-form>

    <!-- 底部操作按钮 -->
    <el-row type="flex" justify="center" class="feature-config-footer">
      <el-col :span="3">
        <el-button type="primary" icon="el-icon-success" size="small" @click="saveTaskConfig">提交</el-button>
      </el-col>
      <el-col :span="3">
        <el-button icon="el-icon-refresh" size="small" @click="resetQuery">重置</el-button>
      </el-col>
    </el-row>
  </div>
</template>

<style lang="scss" scoped>
@import "~@/assets/styles/variables.scss";

.feature-config-shell {
  box-sizing: border-box;
  min-height: 100%;
  height: 100%;
  overflow-y: auto;
  padding: 16px 18px 24px;
  background-color: $shell-bg-card;
  border: 1px solid $shell-container-border;
  border-radius: 10px;
  color: $shell-text-primary;
}

.feature-config-form {
  width: 100%;
}

.feature-config-card {
  margin-bottom: 18px;
  background-color: $shell-bg-elevated !important;
  border: 1px solid $shell-cyan-glow-border !important;
  color: $shell-text-primary;
}

.feature-config-card ::v-deep .el-card__header {
  border-bottom: 1px solid $shell-line-muted;
  color: $shell-text-title;
  font-weight: 600;
}

.feature-config-inner-card {
  width: 100%;
  background-color: $shell-bg-card !important;
  border: 1px solid $shell-line-muted !important;
}

.feature-config-inner-card ::v-deep .el-card__header {
  border-bottom: 1px solid $shell-line-muted;
}

.feature-config-form ::v-deep .el-form-item__label {
  color: $shell-text-secondary;
}

.feature-config-form ::v-deep .el-input__inner,
.feature-config-form ::v-deep .el-select .el-input__inner {
  background-color: $shell-bg-elevated;
  border-color: $shell-input-border;
  color: $shell-text-primary;
}

.feature-config-transfer-row {
  width: 100%;
}

.feature-config-table-body {
  width: 100%;
  height: 350px;
  min-width: 0;
  border: 1px solid $shell-cyan-glow-border;
  border-radius: 8px;
  overflow: hidden;
}

.feature-config-table-body ::v-deep .el-table {
  border: none;
  box-shadow: none;
}

.feature-config-footer {
  margin-top: 20px;
}

.feature-config-footer ::v-deep .el-button--primary {
  background-color: $shell-accent;
  border-color: $shell-accent;
  color: #061018;
}
</style>

<style lang="scss">
@import "~@/assets/styles/variables.scss";

html[data-slicer-ui="true"] .feature-config-shell {
  font-size: 16px;
}

html[data-slicer-ui="true"] .feature-config-shell .el-table {
  font-size: 15px;
}

html[data-slicer-ui="true"] .feature-config-shell .el-table th > .cell,
html[data-slicer-ui="true"] .feature-config-shell .el-table td > .cell {
  font-size: 15px !important;
  line-height: 1.5 !important;
}

html[data-slicer-ui="true"] .feature-config-shell .el-button {
  font-size: 15px !important;
}

html[data-slicer-ui="true"] .feature-config-shell .el-pagination {
  font-size: 15px !important;
}
</style>
