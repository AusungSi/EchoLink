<script>
export default {
  name: "ClassDataHandleConfig",
  props: {
    taskInfo: Object
  },
  data() {
    return {

      preprocessMethods:
        [{
          label: 'Original',
          id: "Original"
        },
          {
            label: 'Wavelet',
            id: "Wavelet"
          },
          {
            label: 'LoG',
            id: "LoG"
          },
          {
            label: 'Square',
            id: "Square"
          },
          {
            label: 'SquareRoot',
            id: "SquareRoot"
          }, {
          label: 'Logarithm',
          id: "Logarithm"
        }, {
          label: 'Exponential',
          id: "Exponential"
        }, {
          label: 'Gradient',
          id: "Gradient"
        },
          {
            label: 'LocalBinaryPattern2D',
            id: "LocalBinaryPattern2D"
          }, {
          label: 'LocalBinaryPattern3D',
          id: "LocalBinaryPattern3D"
        }
        ],

      taskTypeOption: [{
        label: '放射组学特征提取',
        id: '放射组学特征提取'
      },
        {
          label: '影像组学特征提取',
          id: '影像组学特征提取'
        }],
      clasMethodOption: [{
        label: 'SVM',
        id: 'SVM'
      }, {
          label: 'RF',
          id: 'RF'
        },
        {
          label: 'LR',
          id: 'LR'
        },
        {
          label: 'NB',
          id: 'NB'
        },
        {
          label: 'XGB',
          id: 'XGB'
        },
      ],
      visualizations: [{
        label: 'R语言预设',
        id: 'R语言预设'
      }],
      processRules: {
        process: [
          {
            required: true,
            validator: (rule, value, callback) => {
              if (this.taskInfo.preprocess.length === 0) {
                callback(new Error('请至少选择一种输入类型'));
                return
              }
              callback()
            },
            trigger: 'blur'
          }
        ],
        featureMethod:[
          { required: true,
            validator: (rule, value, callback) => {
              for(let i=0;i<this.taskInfo.markedFormConfigs.length;i++){
                if(this.taskInfo.markedFormConfigs[i].featureMethod===undefined){
                    callback(new Error('请为所有模态选择一种特征提取方法'))
                  return
                }
              }
              callback()

            },
            trigger: 'blur'

          }
        ],
        classMethods:[
          { required: true,
            validator: (rule, value, callback) => {
              if (this.taskInfo.methods.length === 0) {
                callback(new Error('请至少选择一种分类方法'));
                return
              }
              callback()

            },
            trigger: 'blur'

          }
        ],
        visualizations:[
          { required: true,
            validator: (rule, value, callback) => {
              if (this.taskInfo.visualizations.length === 0) {
                callback(new Error('请至少选择一种可视化方法'));
                return
              }
              callback()

            },
            trigger: 'blur'

          }
        ],
      },
      validaForm(callback) {

        this.$refs['processForm'].validate((valid) => {
          if (valid) {
            callback()
          }
        })
      }

  }
}
}
</script>

<template>
  <el-form :rules="processRules" ref="processForm" size="mini" label-width="120px" :model="taskInfo">
    <el-form-item prop="process" label="预处理方法">
      <el-select multiple v-model="taskInfo.preprocess" style="width: 100%">
        <el-option
          v-for="label in preprocessMethods"
          :label="label.label"
          :value="label.id"
        >
        </el-option>
      </el-select>
    </el-form-item>
    <el-form-item prop="featureMethod" label="特征提取方法">
      <el-form size="mini" :inline="true" label-width="80px">
        <div v-for="(markedConfig,key) in taskInfo.markedFormConfigs" :key="key">
          <el-form-item>
            <template slot="label">
              <span>{{ markedConfig.modeName }}模态</span>
            </template>
          </el-form-item>
          <el-form-item>
            <el-select v-model="markedConfig.featureMethod" style="width: 100%">
              <el-option
                v-for="label in taskTypeOption"
                :label="label.label"
                :value="label.id"
              >
              </el-option>
            </el-select>
          </el-form-item>

        </div>

      </el-form>
    </el-form-item>
    <el-form-item prop="classMethods" label="分类算法">
      <el-select multiple v-model="taskInfo.methods" style="width: 100%">
        <el-option
          v-for="label in clasMethodOption"
          :label="label.label"
          :value="label.id"
        >
        </el-option>
      </el-select>
    </el-form-item>
    <el-form-item prop="visualizations" label="可视化方法">
      <el-select multiple v-model="taskInfo.visualizations" style="width: 100%">
        <el-option
          v-for="label in visualizations"
          :label="label.label"
          :value="label.id"
        >
        </el-option>
      </el-select>
    </el-form-item>
  </el-form>
</template>

<style scoped lang="scss">

</style>
