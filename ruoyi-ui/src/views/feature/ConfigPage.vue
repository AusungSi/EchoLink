<template>
  <el-form ref="queryForm" size="mini" :rules="rules" :model="configForm"
           label-width="68px">
    <el-form-item label="任务名" prop="labelId">
      <el-input v-model="taskInfo.name"></el-input>
    </el-form-item>
    <el-row :gutter="24" :justify="'left'">
      <el-col :span="10">
        <el-form-item label="处理标签" prop="labelId">
          <ClassSelector :selectClass="configForm.classList[0]"/>
          <ClassSelector :selectClass="configForm.classList[1]"/>
        </el-form-item>
      </el-col>
      <el-col :span="10">
        <el-form-item label="标签别名" prop="labelName">
          <el-input :disabled="configForm.classList[0].id===undefined"
                    v-model="configForm.classList[0].name"></el-input>
          <el-input :disabled="configForm.classList[1].id===undefined"
                    v-model="configForm.classList[1].name"></el-input>
        </el-form-item>
      </el-col>
    </el-row>
    <el-row :gutter="24" justify="left">
      <el-col :span="10">
        <el-form-item label="处理模态" prop="mode">
          <el-row>
            <el-select style="width: 100%" clearable v-model="configForm.modeList[0].mode">
              <el-option value="US" label="US"/>
              <el-option value="PARA" label="PARA"/>
              <el-option value="CEUS" label="CEUS"/>
            </el-select>
          </el-row>
          <el-row>
            <el-select v-if="isNotNull(configForm.modeList[0].mode)" style="width: 100%" clearable
                       v-model="configForm.modeList[1].mode">
              <el-option v-if="configForm.modeList[0].mode!=='US'" value="US" label="US"/>
              <el-option v-if="configForm.modeList[0].mode!=='PARA'" value="PARA" label="PARA"/>
              <el-option v-if="configForm.modeList[0].mode!=='CEUS'" value="CEUS" label="CEUS"/>
            </el-select>
          </el-row>
          <el-row>
            <el-select v-if="isNotNull(configForm.modeList[1].mode)" style="width: 100%" clearable
                       v-model="configForm.modeList[2].mode">
              <el-option v-if="configForm.modeList[0].mode!=='US'&&configForm.modeList[1].mode!=='US'" value="US"
                         label="US"/>
              <el-option v-if="configForm.modeList[0].mode!=='PARA'&&configForm.modeList[1].mode!=='PARA'" value="PARA"
                         label="PARA"/>
              <el-option v-if="configForm.modeList[0].mode!=='CEUS'&&configForm.modeList[1].mode!=='CEUS'" value="CEUS"
                         label="CEUS"/>
            </el-select>

          </el-row>

        </el-form-item>
      </el-col>
      <el-col :span="10">
        <el-form-item label="处理方法" prop="labelName">
          <el-select v-model="configForm.modeList[0].method" style="width: 100%">
            <el-option
              v-for="label in taskTypeOption"
              :label="label.label"
              :value="label.id"
            >
            </el-option>
          </el-select>
          <el-select v-if="isNotNull(configForm.modeList[0].mode)" v-model="configForm.modeList[1].method"
                     style="width: 100%">
            <el-option
              v-for="label in taskTypeOption"
              :label="label.label"
              :value="label.id"
            >
            </el-option>
          </el-select>
          <el-select v-if="isNotNull(configForm.modeList[1].mode)" v-model="configForm.modeList[2].method"
                     style="width: 100%">
            <el-option
              v-for="label in taskTypeOption"
              :label="label.label"
              :value="label.id"
            >
            </el-option>
          </el-select>
        </el-form-item>
      </el-col>
    </el-row>

    <!--    <el-form-item label="图像处理" prop="imageType">-->
    <!--      <el-checkbox v-model="configForm.normalize" label="1">图像归一化</el-checkbox>-->
    <!--      <br/>-->
    <!--      <el-checkbox v-model="configForm.resample.select" label="1">重采样-->
    <!--        x-->
    <!--        <el-input-number :disabled="!configForm.resample.select" v-model="configForm.resample.x" :precision="2"-->
    <!--                         :min="0" :max="99" size="mini" controls-position="right"/>-->
    <!--        y-->
    <!--        <el-input-number :disabled="!configForm.resample.select" v-model="configForm.resample.y" :precision="2"-->
    <!--                         :min="0" :max="99" size="mini" controls-position="right"/>-->
    <!--        z-->
    <!--        <el-input-number :disabled="!configForm.resample.select" v-model="configForm.resample.z" :precision="2"-->
    <!--                         :min="0" :max="99" size="mini" controls-position="right"/>-->

    <!--      </el-checkbox>-->
    <!--    </el-form-item>-->

    <el-form-item label="图像类型" prop="inputTypeList">
      <el-checkbox-group @change="selectImageType" v-model="imageTypeList">
        <el-checkbox v-for="(key,index) in Object.keys(imageTypeOptions)" :key="index" :label="key"/>
      </el-checkbox-group>
    </el-form-item>
<!--    <el-form-item label="特征提取" prop="stateList">-->
<!--      <div style="width: 80vh;height: 1px">-->
<!--        <el-checkbox-group @change="selectImageType" v-model="configForm.featureList">-->
<!--          <el-checkbox v-for="(key,index) in featureTypeOptions" :key="index" :label="key"/>-->
<!--        </el-checkbox-group>-->
<!--      </div>-->
<!--    </el-form-item>-->
    <el-form-item style="width: 100%" label="数据选择" prop="selectData">

    </el-form-item>
  </el-form>


</template>

<script>
import {submitFeatureExtractionTask} from "@/api/feature/feature";
import {updateTask} from "@/api/task/task";
import {isNotNull} from "@/api/tool/data";
import ClassSelector from "@/components/DataSet/ClassSelector.vue";
import {ref} from "@vue/composition-api";

export default {
  name: "ConfigPage",
  components: {ClassSelector},
  props: {
    taskInfo: Object,
    config: Object,
    selectTotal: Number

  },
  watch: {
    configForm: {
      handler: function () {
        if (this.configForm === undefined) return
        if (this.configForm.classList === undefined) {
          this.$set(this.configForm, 'classList', [{}, {}])

        }
        if (this.configForm.inputType === undefined) {
          this.$set(this.configForm, 'inputType', {})
        }
        if (this.configForm.featureList === undefined) {
          this.$set(this.configForm, 'featureList', [])
        }
        if (this.configForm.modeList === undefined) {
          this.$set(this.configForm, 'modeList', [{}, {}, {}])
        }
        console.log(this.configForm.inputType)
        if (this.configForm.inputType.length !== this.imageTypeList.length) {
          this.imageTypeList = Object.keys(this.configForm.inputType)
        }
      },
      immediate: true,
      deep: true
    }
  },
  data() {
    return {
      labelOperation: [{
        label: "病变区域",
        value: 0
      }],
      taskTypeOption: [{
        label: 'Radiomics特征提取',
        id: 0
      },
        {
          label: '影像组学特征提取',
          id: 1
        }],
      configForm: this.config,
      imageTypeList: [],
      imageTypeOptions: {
        "Original": "Original",
        "Wavelet": "Wavelet",
        "LoG": "LoG",
        "Square": "Square",
        "SquareRoot": "SquareRoot",
        "Logarithm": "Logarithm",
        "Exponential": "Exponential",
        "Gradient": "Gradient",
        "LocalBinaryPattern2D": "LocalBinaryPattern2D",
        "LocalBinaryPattern3D": "LocalBinaryPattern3D"
      },
      featureTypeOptions: [
        "First Order",
        "Shape-based",
        "GLCM",
        "GLRLM",
        "GLSZM",
        "GLDM",
        "NGTDM",
        "LBPV"
      ],
      rules: {
        labelId: [
          {
            validator: (rule, value, callback) => {
              if (!isNotNull(this.configForm.classList[0].id)) {
                callback(new Error("请选择标签"));
              } else {
                callback();
              }
            }, trigger: 'blur'
          }
        ],
        selectData: [
          {
            validator: (rule, value, callback) => {
              if (!isNotNull(this.selectTotal) || this.selectTotal <= 0) {
                callback(new Error("请选择数据"));
              } else {
                callback();
              }
            }, trigger: 'blur'
          }
        ],
        labelName: [
          {
            validator: (rule, value, callback) => {
              if (!isNotNull(this.configForm.classList[0].name) || this.configForm.classList[0].name === '') {
                callback(new Error("请输入标签名称"));
              } else {
                callback();
              }
            }, trigger: 'blur'
          }
        ]
      }
    }
  },
  methods: {
    isNotNull,
    selectImageType() {
      this.configForm.inputType = {}
      for (let i = 0; i < this.imageTypeList.length; i++) {
        this.configForm.inputType[this.imageTypeList[i]] = {}
      }

    },
    start() {
      this.$refs.queryForm.validate((valida) => {
        if (valida) {
          this.taskInfo.config = JSON.stringify(this.configForm)
          updateTask(this.taskInfo).then(response => {
            if (response.code === 200) {
              this.$modal.msgSuccess("提交成功");
              this.$router.push({path: "/feature/extraction"})

            }
          })
        }
      })

    }
  }
}
</script>

<style scoped>

</style>
