<script>
import AddPatientBatch from "@/views/patient/patient/AddPatientBatch.vue";
import AddImageBatch from "@/views/patient/image/AddImageBatch.vue";
import AddPatient from "@/views/patient/patient/AddPatient.vue";

export default {
  name: "DataImport",
  components: {AddPatient, AddImageBatch, AddPatientBatch},
  data() {
    return {
      collapse: false,
    }
  },
  methods:{
    confirmUpload() {
      // this.$refs.dataInfoIndex.getList()
      // this.currentIndex = 1
    }
    ,
  }
}
</script>

<template>
  <el-tabs style="padding: 0;" type="card" slot="title">
    <el-tab-pane label="添加信息">
      <AddPatient @confirm="confirmUpload" ref="addPatientDialog"/>
    </el-tab-pane>
    <el-tab-pane label="批量信息录入">
      <AddPatientBatch @confirm="confirmUpload"/>
    </el-tab-pane>
    <el-tab-pane label="批量影像上传">
      <AddImageBatch/>
    </el-tab-pane>
  </el-tabs>
</template>

<style scoped lang="scss">

</style>
