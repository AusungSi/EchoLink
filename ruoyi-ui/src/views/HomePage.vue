<template>
  <el-card shadow="hover">
    <div slot="header" class="clearfix">
      <span>数据预览</span>
    </div>
    <div style="display: flex; align-items: center">
      <el-card  @click.native="clickDataset()" shadow="hover" style="cursor: pointer;width: 100%" class="data-statistic">
        <div style="width: 100%; display: inline-block;">
          <span></span>
          <el-statistic :value="statistic.caseNum">
            <template slot="title">
              <div class="data-statistic-title">
                 <span class="iconfont icon-shujujiguanli">
                    数据集
                </span>
                <span style="font-size: 14px">
                  {{ statistic.datasetNum }}  个
                </span>
              </div>
            </template>
            <template slot="prefix">
            </template>
            <template slot="formatter">
              {{statistic.caseNum}}
            </template>
            <template slot="suffix">
              条
            </template>
          </el-statistic>
        </div>
      </el-card>
      <el-card shadow="hover" style="width: 100%" class="data-statistic">
        <div style="width: 100%; display: inline-block;">
          <span></span>
          <el-statistic :value="statistic.labeledNum">
            <template slot="title">
              <div class="data-statistic-title">
                 <span class="iconfont icon-shujujiguanli">
                    已标注
                </span>

              </div>
            </template>
            <template slot="prefix">
              <i class="el-icon-s-flag" style="color: red"></i>
            </template>
            <template slot="formatter">
              {{statistic.labeledNum}}
            </template>
            <template slot="suffix">
              <span style="font-size: 14px">/{{statistic.caseNum}}条</span>
              <i class="el-icon-s-flag" style="color: blue"></i>
            </template>


          </el-statistic>
        </div>
      </el-card>
      <el-card shadow="hover" style="width: 100%" class="data-statistic">
        <div style="width: 100%; display: inline-block;">
          <span></span>
          <el-statistic :value="statistic.taskFinishedNum">
            <template slot="title">
              <div class="data-statistic-title">
                 <span class="iconfont icon-shujujiguanli">
                    代办任务
                </span>

              </div>
            </template>
            <template slot="prefix">
              <i class="el-icon-s-flag" style="color: red"></i>
            </template>
            <template slot="suffix">
              <span style="font-size: 14px">/{{statistic.taskNum}}条</span>
              <i class="el-icon-s-flag" style="color: blue"></i>
            </template>


          </el-statistic>
        </div>
      </el-card>

    </div>

  </el-card>
</template>
<script>
import {getDataViewStatistic} from "@/api/statistic/statistic";

export default {
  name: "HomePage",
  data() {
    return {
      statistic:{
        datasetNum: 0,
        caseNum:0,
        labeledNum:0,
        taskFinishedNum:0,
        taskNum:0
      }

    }
  },
  mounted() {
    getDataViewStatistic().then(response=>{
      this.statistic = response.data
    })
  },
  methods:{
    clickDataset(){
      this.$router.push({path:'/data/view'})
    }
  }
}
</script>


<style scoped lang="scss">
.data-statistic {
  margin: 10px;
}
.data-statistic-title{
  justify-content: space-between;display: flex;padding-bottom: 20px
}
</style>
