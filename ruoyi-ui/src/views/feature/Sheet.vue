<template>
  <div style="height: 100%" class="overf">
    <div style="height: 100%;min-height: 0" id="table" class="sheet">
<!--      <hot-table ref="hot" :data="data" :settings="hotSettings" />-->
      <el-table height="100%" :data="showData">
        <el-table-column :fixed="index===0" show-overflow-tooltip v-for="(label,index) in data[0]" :key="index" :label="label" :prop="index.toString()"/>
      </el-table>
    </div>
  </div>
</template>
<script>
import { HotTable } from '@handsontable/vue'
// import Handsontable from 'handsontable'
import 'handsontable/dist/handsontable.full.css'
export default {
  components: { HotTable },
  props: {
    index:{
      type:Number,
      default:undefined
    },
    data: {
      type: Array,
      default() {
        return []
      }
    }
  },
  data() {
    return {
      showData:[],
      hot: null,
      hotSettings: {
        readOnly: true,
        licenseKey: 'non-commercial-and-evaluation',
        // manualColumnResize: true,
        // manualRowResize: true,
        // minSpareRows: 0
      }
    }
  },
  watch: {
    data:{

      handler:function (newValue) {
        // this.$refs.hot.hotInstance.loadData(newValue)
        this.showData = []
        for(let i=1;i<this.data.length;i++){
          this.showData.push(this.data[i])
        }
      },
      immediate:true

    }
  },
  created() {
  },
  methods: {
    clickDownload(){
      this.$emit('handleDownloadIndex',this.index)
    }
  }
}
</script>
<style lang="scss" scoped>
.overf{
  height: 300px;
  overflow: hidden;
}
.sheet{
  height: 100%;overflow: auto;
  &>>>#hot-display-license-info{
    display:none;
  }
}

</style>

