<script>
import {getFormConfig} from "@/api/form/formConfig";

export default {
  name: "PatientFormInput",
  props: {
    visibleArr: Array,
    currentProblem: String,
    defaultFormConfigInfo: Object,

    formData: {
      type: Object,
      validator: function (value) {
        return true
      }
    }
  },
  data() {
    return {
      formConfigInfo: undefined,
      data:{}
    }
  },
  watch: {
    formData: {
      handler: function () {
        if (this.formData === undefined || this.formData.configId === undefined) return
        if (this.formConfigInfo === undefined || this.formConfigInfo.id !== this.formData.configId) {
          this.formConfigInfo = {id: this.formData.configId}
          getFormConfig({id: this.formData.configId}).then(response => {
            if (response.code === 200) {
              this.formConfigInfo = response.data
              this.formConfigInfo.formConfig = JSON.parse(response.data.formConfig).data
            }

          })
        }
      },
      deep: true,
      immediate: true

    },
    defaultFormConfigInfo: {
      handler: function () {

        if (this.defaultFormConfigInfo === undefined) return
        if (this.formConfigInfo !== undefined && this.formConfigInfo.id === this.defaultFormConfigInfo.id) return;
        this.formConfigInfo = this.defaultFormConfigInfo
        if(this.defaultFormConfigInfo.formConfig instanceof String)
        this.formConfigInfo.formConfig = JSON.parse(this.defaultFormConfigInfo.formConfig).data
      },
      immediate: true,
      deep: true
    },

  },
  methods: {
    setProblem: function (formConfig) {
      this.$emit("setProblem",formConfig)
    },
    setVisibile: function (index) {
      this.$emit("setVisibile", index)

    },
    handleChange: function (event) {
      this.$emit("handleChange", event)
    },
  }


}
</script>

<template>

  <div v-if="formData!==undefined&&formConfigInfo!==undefined">
    <div v-for="(formConfig,index) in formConfigInfo.formConfig" :key="index"
         @click="()=>{if(formConfig.marked){setProblem(formConfig)}}"
         :class="{'clickable-div': true, 'clicked': formConfig.marked && currentProblem===formConfig.selectClass }"
         @change="handleChange">
      <el-form-item :label="formConfig.name">
        <template slot="label">
          <div class="label-slot">
            <span>{{ formConfig.name }}</span>
            <i v-if="formConfig.marked"
               :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(0) }"
               @click="setVisibile(0)" @click.stop></i>
          </div>
        </template>
        <div v-if="formConfig.type==='input'&&formData.formData!==undefined">
          <el-input  v-model="formData.formData[formConfig.name]"/>

        </div>
        <div  v-if="formConfig.type==='input'&&formData.formData===undefined">
          <el-input   v-model="formData[formConfig.name]"/>

        </div>
        <div v-if="formConfig.type==='select'&&formData.formData!==undefined">
          <el-radio v-model="formData.formData[formConfig.name]" v-for="(option,optionIndex) in formConfig.options"
                    :key="optionIndex"
                    style="white-space: pre-wrap;display: inline-block" :label="option"/>

        </div>
        <div v-if="formConfig.type==='select'&&formData.formData===undefined">
          <el-radio  v-model="formData[formConfig.name]" v-for="(option,optionIndex) in formConfig.options"
                     :key="optionIndex"
                     style="white-space: pre-wrap;display: inline-block" :label="option"/>
        </div>
      </el-form-item>


    </div>
  </div>
</template>

<style scoped lang="scss">
.clickable-div {
  position: relative;
  cursor: pointer;
  padding: 4px;
  transition: background-color 0.2s, color 0.2s;
  margin-bottom: 4px;
  border: 1px solid transparent;

  &::after {
    content: ' ';
    display: inline-block;
    position: absolute;
    right: 0;
    top: 0;
    width: 4px;
    height: 100%;
    background-color: transparent;
  }
}

.clickable-div:hover {
  // border: 0 solid transparent;
}

.visible.clickable-eye {
  color: #1890ff;
}

.clickable-eye {
  display: inline-block;
  font-size: 18px;
  z-index: 1;
  color: #333;
  cursor: pointer;
}

.clickable-div {
  position: relative;
  cursor: pointer;
  padding: 4px;
  transition: background-color 0.2s, color 0.2s;
  margin-bottom: 4px;
  border: 1px solid transparent;

  &::after {
    content: ' ';
    display: inline-block;
    position: absolute;
    right: 0;
    top: 0;
    width: 4px;
    height: 100%;
    background-color: transparent;
  }
}

.clickable-div:hover {
  // border: 0 solid transparent;
}

.label-slot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 260px;
}

.clicked {
  border: 1px solid #1890ff;

  &::after {
    background-color: #1890ff;
  }
}
</style>
