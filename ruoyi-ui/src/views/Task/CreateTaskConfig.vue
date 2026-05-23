<script>
import TaskConfigManage from "@/views/Task/TaskConfigManage.vue";
import MarkedFormConfig from "@/views/ai/ultrasonic/MarkedFormConfig.vue";
import InfoFormConfigSelect from "@/components/Form/InfoFormConfigSelect.vue";
import {task} from "@vue/cli-plugin-eslint/ui/taskDescriptor";
import {nextTick} from "@vue/composition-api";
import ClassDataHandleConfig from "@/components/Form/ClassDataHandleConfig.vue";
import {createTaskConfig, listTaskConfig} from "@/api/task/taskConfig";
import {addDataSet} from "@/api/dataSet/dataSet";

export default {
  name: "CreateTaskConfig",
  props:{
    taskInfo:Object,

  },
  computed: {
    task() {
      return task
    }
  },
  components: {ClassDataHandleConfig, InfoFormConfigSelect, MarkedFormConfig, TaskConfigManage},
  data(){
    return {
      showNotice:true,
      currentStep:0,
      createNewInfoConfigMode:false,
      taskConfigDialogVisible:false,
      newMarkedConfig:{

      },
      taskInfoRules:{
        name: [
          { required: true, message: '请输入任务名称', trigger: 'blur' },
          { min: 1, max: 64, message: '长度在 1 到 64 个字符', trigger: 'blur' }
        ],
        type: [
          { required: true, message: '请选择任务类型', trigger: 'blur' },
        ],
      },
      taskInfoConfigRules: {
        infoConfig: [
          {
            required: true,
            validator: (rule, value, callback) => {
              console.log(this.taskInfo)
              if(this.taskInfo.infoFormConfig===undefined){
                callback(new Error('请选择一个信息表单'));
                return
              }
              callback()
            },
            trigger: 'blur'
          }
        ],
        modeName:[
          {
            required: true,
            validator: (rule, value, callback) => {
              for(let i=0;i<this.taskInfo.markedFormConfigs.length;i++){
                if(this.taskInfo.markedFormConfigs[i].modeName===undefined){
                  this.$refs['carousel'].setActiveItem(i)
                  this.$nextTick(()=>{
                    callback(new Error('请输入模态名称'))
                  })
                  return
                }
              }
              callback()
            },
            trigger: 'blur'
          }
        ],
        markedForm:[
          {
            required: true,
            validator: (rule, value, callback) => {
              for(let i=0;i<this.taskInfo.markedFormConfigs.length;i++){
                if(this.taskInfo.markedFormConfigs[i].markedFormConfig===undefined||this.taskInfo.markedFormConfigs[i].markedFormConfig.id===undefined){
                  this.$refs['carousel'].setActiveItem(i)
                  this.$nextTick(()=>{
                    callback(new Error('请选择标注表单配置'))
                  })
                  return
                }
              }
              callback()

            },
            trigger: 'blur'
          }
        ],
      },
      carousel:undefined,
      classes:[]
    }
  },
  mounted() {

  },
  methods:{

    goBack(){
      this.$emit("back")
    },
    confirmTaskInfo(){
      this.$refs['taskInfo'].validate((valid) => {
        if(valid){
          this.currentStep = 1
        }
      })
    },
    confirmTaskConfig(){
      this.$refs['taskInfoConfigForm'].validate((valid) => {
        if(valid){
          this.currentStep = 2
        }
      })
    },
    confirmDataHandleForm(){

      this.$refs['classDataHandle'].validaForm(()=>{
        let uploadTaskInfo = {
          id:this.taskInfo.id,
          name: this.taskInfo.name,
          type: this.taskInfo.type,
          preprocess: JSON.stringify(this.taskInfo.preprocess),
          visualizations:JSON.stringify( this.taskInfo.visualizations),
          infoFormConfigId:this.taskInfo.infoFormConfig.id,
          methods: JSON.stringify(this.taskInfo.methods),
          markedFormConfigsJSON:{
            data:[]
          },
        }
        for (let i=0;i<this.taskInfo.markedFormConfigs.length;i++){
          this.taskInfo.markedFormConfigs[i].markedFormConfigId = this.taskInfo.markedFormConfigs[i].markedFormConfig.id
          let o = {
            modeName:this.taskInfo.markedFormConfigs[i].modeName,
            featureMethod:this.taskInfo.markedFormConfigs[i].featureMethod,
            markedFormConfigId:this.taskInfo.markedFormConfigs[i].markedFormConfigId,
          }
          uploadTaskInfo.markedFormConfigsJSON.data.push(o)
        }
        uploadTaskInfo.markedFormConfigsJSON = JSON.stringify(uploadTaskInfo.markedFormConfigsJSON)
        console.log(uploadTaskInfo)

        createTaskConfig(uploadTaskInfo).then(response=>{
          this.$message.success("创建成功")
        })
      })
    },
    addMode(index){
      this.taskInfo.markedFormConfigs.splice(index+1,0,{modeName:undefined,markedFormConfig:{}})
      let carousel = this.$refs['carousel']
      this.$nextTick(()=>{
        carousel.setActiveItem(index+1)
      })
    },
    changeMarkedForm(){
      this.taskInfo.classes = []
      for(let i=0;i<this.taskInfo.markedFormConfigs.length;i++){
        if(this.taskInfo.markedFormConfigs[i].markedFormConfig.selectClass!==undefined){
          if(this.taskInfo.markedFormConfigs[i].markedFormConfig.selectClass!==undefined&&this.taskInfo.markedFormConfigs[i].markedFormConfig.selectClass!==null)
          this.taskInfo.classes = [...this.taskInfo.classes,...this.taskInfo.markedFormConfigs[i].markedFormConfig.selectClass]
        }
      }
      console.log(this.taskInfo.classes)

      this.taskInfo.classes = Array.from(new Set(this.taskInfo.classes.map(item => item.id)))
        .map(id => this.taskInfo.classes.find(item => item.id === id));
      console.log(this.taskInfo.classes)
      console.log(this.taskInfo.classes.length)
      this.classes = this.taskInfo.classes

    },
    deleteMode(index){
      this.taskInfo.markedFormConfigs.splice(index,1)
    }
  }
}
</script>

<template>
  <div style="height: 100%">
    <el-page-header @back="goBack" content="任务配置创建">

    </el-page-header>
    <el-steps :active="currentStep" finish-status="success"  simple style="margin-top: 20px;">
      <el-step icon="el-icon-coin" title="创建任务配置">
        <template slot="title">
          <span style="font-size: 14px">创建任务配置</span>
        </template>
      </el-step>
      <el-step icon="el-icon-s-order" title="设置标注配置" >
        <template slot="title">
          <span style="font-size: 14px">设置标注配置</span>
        </template>
      </el-step>
      <el-step icon="el-icon-folder-opened" title="设置处理配置" >
        <template slot="title">
          <span style="font-size: 14px">设置处理配置</span>
        </template>
      </el-step>
    </el-steps>

    <el-card v-show="currentStep===0" style="margin-top: 10px;min-height: 50%;display: flex; flex-direction: column; justify-content: space-between" hadow="never">

      <el-form size="small" :rules="taskInfoRules" label-width="150px" ref="taskInfo" :model="taskInfo">
        <el-form-item label="任务名称" prop="name">
          <el-input v-model="taskInfo.name" placeholder="请输入任务名称"/>
        </el-form-item>
        <el-form-item label="任务类型" prop="type">
          <el-radio v-model="taskInfo.type" label="分类">分类</el-radio>
          <el-radio v-model="taskInfo.type" label="分割">分割</el-radio>
          <el-radio v-model="taskInfo.type" label="目标检测">目标检测</el-radio>
          <el-radio v-model="taskInfo.type" label="目标跟踪">目标跟踪</el-radio>
        </el-form-item>
      </el-form>
      <div style="width: 100%;display: flex; justify-content: center; align-items: center;">
        <el-button type="primary" @click="confirmTaskInfo()">确定</el-button>
      </div>
    </el-card>
    <el-card v-show="currentStep===1" style="margin-top: 10px;min-height: 50%;display: flex; flex-direction: column; justify-content: space-between" hadow="never">

      <el-form size="small" :rules="taskInfoConfigRules" label-width="150px" ref="taskInfoConfigForm" :model="taskInfo">
        <el-form-item  prop="infoConfig" label="信息表单">
          <InfoFormConfigSelect :select-config="taskInfo.infoFormConfig"  @change="(config)=>{taskInfo.infoFormConfig=config}"/>

        </el-form-item>
        <el-form-item v-if="classes!==undefined&&classes.length>0" prop="class" label="类别">
          <el-tag   style="cursor: pointer;margin-right: 5px" v-for="(item,key) in classes"  :key="key" size="mini">
            <span v-if="item.name!==undefined&&item.name!==''">{{item.name}}</span>
          </el-tag>
        </el-form-item>
        <el-form-item prop="markedConfig" label="标注表单">
          <el-tag  style="cursor: pointer;margin-right: 5px" @click="$refs.carousel.setActiveItem(key)" v-for="(item,key) in taskInfo.markedFormConfigs"  :key="key" size="mini">
           <span v-if="item.modeName!==undefined&&item.modeName!==''">{{item.modeName}}</span>
            <span v-else>未输入模态名称</span>
          </el-tag>

        </el-form-item>

        <el-carousel ref="carousel" style="margin-left: 80px;margin-top:-15px;align-items: center;justify-content: center"
                     trigger="click" height="150px"  arrow="always" :autoplay="false" indicator-position="none">
            <el-carousel-item style="align-items: center;justify-content: center" v-for="(item,key) in taskInfo.markedFormConfigs" :key="key"  >
<!--              <el-form style="padding-top: 2px;width: 80%" size="mini" label-width="80px" >-->
              <div style="margin-right: 50px">
                <el-form-item prop="modeName"  label="标注模态">
                  <el-input v-model="item.modeName" placeholder="请输入模态名"></el-input>
                </el-form-item>
                <el-form-item prop="markedForm" label="标注表单">
                  <MarkedFormConfig @change="changeMarkedForm" style="width: 100%" :show-confirm="false" :current-config="item.markedFormConfig"/>
                </el-form-item>

                <div style="right: 0;display: flex;justify-content: right">

                  <el-button class="el-icon-delete" type="danger" plain size="mini" @click="deleteMode(key)" style="right: 0"></el-button>
                  <el-button class="el-icon-plus" size="mini" @click="addMode(key)" style="right: 0"></el-button>
                </div>
              </div>
<!--              </el-form>-->
            </el-carousel-item>
          </el-carousel>

      </el-form>
      <el-alert
        title="提示"
        type="info"
        show-icon
        center
        v-if="showNotice"
        @close="showNotice=false"
      >
        信息表单：对<el-tag type="danger" size="mini">单个案例</el-tag>的信息标注表单，如患者的信息、病史等。
        <br/>
        类别：根据标注表单自动生成。
        <br/>
        标注表单：对<el-tag type="danger" size="mini">单张影像</el-tag>的标注，如所属类别、ROI区域。
      </el-alert>
      <div style="width: 100%;display: flex; justify-content: right; align-items: center;margin-top: 10px">

        <el-button @click="showNotice=true" v-if="!showNotice" plain type="warning" size="mini" circle class="el-icon-question"></el-button>
      </div>
      <div style="width: 100%;display: flex; justify-content: center; align-items: center;">
        <el-button  @click="currentStep=0">上一步</el-button>
        <el-button type="primary" @click="confirmTaskConfig()">确定</el-button>
      </div>
    </el-card>
    <el-card v-show="currentStep===2" style="margin-top: 10px;min-height: 50%;display: flex; flex-direction: column; justify-content: space-between" hadow="never">
      <ClassDataHandleConfig ref="classDataHandle" :task-info="taskInfo"/>
      <div style="width: 100%;display: flex; justify-content: center; align-items: center;">
        <el-button  @click="currentStep=1">上一步</el-button>
        <el-button type="primary" @click="confirmDataHandleForm()">确定</el-button>
      </div>
    </el-card>
  </div>

</template>

<style scoped lang="scss">

</style>
