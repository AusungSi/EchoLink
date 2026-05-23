<template>
  <div>
    <el-page-header @back="goBack" content="数据集创建">

    </el-page-header>

    <el-steps :active="currentStep" finish-status="success" simple style="margin-top: 20px;">
      <el-step icon="el-icon-coin" title="创建数据集">
        <template slot="title">
          <span style="font-size: 14px">创建数据集</span>
        </template>
      </el-step>
      <el-step icon="el-icon-s-order" title="导入案例信息">
        <template slot="title">
          <span style="font-size: 14px">导入案例信息</span>
        </template>
      </el-step>
      <el-step icon="el-icon-folder-opened" title="上传图像文件">
        <template slot="title">
          <span style="font-size: 14px">上传图像文件</span>
        </template>
      </el-step>
    </el-steps>
    <el-alert
      title="提醒"
      type="info"
      size="mini"
      center
      show-icon
      v-if="currentStep!==0"
    >
      数据集创建成功，你可以随时返回，后续可通过编辑数据集再次进入本页继续后续操作。
    </el-alert>
    <el-card
      v-show="currentStep===0"
      style="margin-top: 10px;min-height: 50vh;display: flex; flex-direction: column; justify-content: space-between"
      hadow="never">
      <el-form :rules="datasetFormRules" size="small" label-width="150px" ref="datasetForm" :model="dataset">
        <el-form-item prop="name" label="数据集名称">
          <el-input v-model="dataset.name" placeholder="请输入数据集名称"/>
        </el-form-item>
        <el-form-item  label="数据集介绍"  >
          <el-input :rows="2"  type="textarea" maxlength="256" v-model="dataset.description"/>
        </el-form-item>
        <el-form-item prop="taskConfigId" label="任务模板">
          <el-select @change="taskConfigSelectChange" v-model="dataset.taskConfigId">
            <el-option v-for="(config,index) in allTaskConfigs" :value="config.id"
                       :label="config.name+' ('+config.type+')'" :key="index">
            <span>{{ config.name }}
            <el-tag size="mini">{{ config.type }}</el-tag>
            </span>
            </el-option>
          </el-select>
          <el-button @click="taskConfigDialogVisible=true" size="small" style="margin-left: 10px">查看任务模板
          </el-button>
        </el-form-item>
        <el-form-item prop="saveType" label="存储方式">
          <el-radio v-model="dataset.saveType" label="本地存储">本地存储</el-radio>
          <el-radio v-model="dataset.saveType" disabled label="云存储">云存储</el-radio>
          <el-radio v-model="dataset.saveType" disabled label="本地和云同步">本地和云同步</el-radio>
        </el-form-item>
        <el-form-item label="共享">
            <el-switch v-model="dataset.share"></el-switch>
        </el-form-item>
        <el-form-item  v-if="dataset.share" label="共享用户">
          <el-select multiple clearable v-if="dataset.share" v-model="dataset.shareUsers">
            <el-option value="pubic" label="公开给所有用户"></el-option>
          </el-select>
        </el-form-item>
      </el-form>
      <div style="width: 100%;display: flex; justify-content: center; align-items: center;">
        <el-button @click="confirmCreate" type="primary">确定</el-button>

      </div>


      <el-dialog width="80%" style="" @close="updateTaskConfig()" :visible.sync="taskConfigDialogVisible">
        <TaskConfigManage style="max-height: 70vh;overflow-y: scroll"/>
      </el-dialog>
    </el-card>
    <el-card
      v-if="currentStep===1"
      style="margin-top: 10px;overflow-y: auto;min-height: 50vh;display: flex; flex-direction: column; justify-content: space-between"
      hadow="never">
      <AddDataInfoBatch ref="addDataInfoBatch" :config-form="_dataset.taskConfig.infoFormConfig" :dataset="_dataset" :table-form-mapper="_dataset.taskConfig.infoFormConfig.formConfig.mapper"/>
      <div style="width: 100%;display: flex; justify-content: center; align-items: center;">
        <el-button @click="currentStep=0" >上一步</el-button>
        <el-button @click="confirmImportInfo"  type="primary">确定</el-button>
      </div>
      <div style="width: 100%;display: flex; justify-content: right; align-items: center;">
        <el-link @click="currentStep=2" type="primary">已导入完成，先去下一步</el-link>
      </div>
    </el-card>
    <el-card
      v-if="currentStep===2"
      style="margin-top: 10px;overflow-y: auto;display: flex; flex-direction: column; justify-content: space-between;"
      hadow="never">
      <AddImageBatch :task-config="_dataset.taskConfig" :select-dataset="_dataset" :form-config="_dataset.taskConfig"/>
    </el-card>
  </div>
</template>
<script>
import TaskConfigManage from "@/views/Task/TaskConfigManage.vue";
import {listTaskConfig} from "@/api/task/taskConfig";
import AddPatientBatch from "@/views/patient/patient/AddPatientBatch.vue";
import AddDataInfoBatch from "@/views/Data/AddDataInfoBatch.vue";
import {addDataSet} from "@/api/dataSet/dataSet";
import DataImport from "@/views/Data/DataImport.vue";
import AddImageBatch from "@/views/patient/image/AddImageBatch.vue";
import {updateFormConfig} from "@/api/form/formConfig";

export default {
  name: "CreatDataset",
  components: {AddImageBatch, DataImport, AddDataInfoBatch, AddPatientBatch, TaskConfigManage},
  props:{
    dataset: Object
  },
  data() {
    return {
      tableFormMapper:{},
      selectTaskConfig:undefined,
      currentStep: 0,
      taskConfigDialogVisible: false,
      allTaskConfigs: [],
      uploadConfigForm:{},
      datasetFormRules: {
        name: [
          {required: true, message: '请输入任务名称', trigger: 'blur'},
          {min: 1, max: 64, message: '长度在 1 到 64 个字符', trigger: 'blur'}
        ],
        taskConfigId: [
          {required: true, message: '请选择一个任务模板', trigger: 'blur'},

        ],
        saveType: [
          {required: true, message: '请选择一种存储方式', trigger: 'blur'},
        ]
      },
      _dataset:{}

    }
  },
  mounted() {
    this.updateTaskConfig()
  },
  methods: {
    updateFormConfig,
    goBack() {
      this.$emit("back")
    },

    confirmCreate() {
      this.$refs['datasetForm'].validate((valid) => {
        if (valid) {
          let _dataset = JSON.parse(JSON.stringify(this.dataset))
          _dataset.taskConfig = undefined
          addDataSet(_dataset).then(response=>{
            if(this.dataset.id!==undefined){
              this.$modal.msgSuccess("修改成功");

            }else{
              this.$modal.msgSuccess("创建成功");

            }
            Object.assign(this.dataset,response.data)
            this.dataset.taskConfig.infoFormConfig.formConfig = JSON.parse(this.dataset.taskConfig.infoFormConfig.formConfig)
            this._dataset = Object.assign({},this.dataset)
            this.currentStep = 1
          })
        }
      })
    },
    updateTaskConfig() {
      listTaskConfig({}).then(response => {
        this.allTaskConfigs = response.rows
      })
    },
    taskConfigSelectChange(){
      for(let i=0;i<this.allTaskConfigs.length;i++){
        if(this.allTaskConfigs[i].id===this.dataset.taskConfigId){
          this.selectTaskConfig = this.allTaskConfigs[i]
          this.selectTaskConfig.infoFormConfig.formConfig = JSON.parse(this.selectTaskConfig.infoFormConfig.formConfig)
          this.dataset.taskConfig = this.allTaskConfigs[i]
          break
        }
      }
      this.tableFormMapper = this.selectTaskConfig.infoFormConfig.formConfig.mapper
      this.uploadConfigForm = this.selectTaskConfig.infoFormConfig
    },
    confirmImportInfo(){
      this.$refs.addDataInfoBatch.confirmUpload()
    }
  }
}
</script>
<style scoped lang="scss">

</style>
