<script>
export default {
  name: "PatientForm",
  props:{
    formConfigInfo:Object
  },

  data(){
    return {}
  }
}
</script>

<template>
  <el-form v-if="formConfigInfo!==undefined" size="mini" style="overflow: scroll;overflow-y:auto;overflow-x: auto;height: 20vh"
           :label-position="'left'" label-width="200px">
      <div v-for="(formConfig,index) in formConfigInfo.formConfig" :key="index">
        <el-form-item :label="formConfig.name">

          <div v-if="formConfig.type==='input'">
            <el-input/>
          </div>
          <div v-if="formConfig.type==='select'">
            <el-radio v-for="(option,optionIndex) in formConfig.options" :key="optionIndex"
                      style="white-space: pre-wrap;display: inline-block" :label="option"/>
          </div>
        </el-form-item>
      </div>



  </el-form>

</template>

<style scoped lang="scss">

</style>
