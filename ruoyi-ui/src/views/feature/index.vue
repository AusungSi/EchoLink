<template>
  <el-container style="height: 100%;position: relative;padding: 0">


    <el-main style="margin-left: 20px;padding: 0">
      <router-view/>
    </el-main>
  </el-container>

</template>

<script>
export default {
  name: "index",
  data() {
    return {
      sideWidth: 150,
      collapse: false,
      activeIndex: '/feature/extraction'
    }
  },
  mounted() {
    this.activeIndex = this.$route.path
  },
  methods: {
    handleSelect(index) {
      this.activeIndex = index
    },
    collapseSide(_collapse) {
      this.collapse = _collapse
      if (this.collapse) {
        this.sideWidth = 70
      } else {
        this.sideWidth = 150
      }
    }
  }
}
</script>

<style scoped>

</style>
