<script>
import CreatDataset from "@/views/Data/CreatDataset.vue";
import CreateTaskConfig from "@/views/Task/CreateTaskConfig.vue";
import {deleteTaskConfig, listTaskConfig} from "@/api/task/taskConfig";

export default {
  name: "TaskConfigManage",
  components: {CreateTaskConfig, CreatDataset},
  data(){
    return {
      allTaskConfigs:[],
      createTaskConfigModel:false,
      total: 0,
      loading:false,
      editTaskInfo:{
        type:'分类',
        name:undefined,
        infoFormConfig:{
          id:undefined,
        },
        methods:[],
        visualizations:[],
        preprocess:[],
        markedFormConfigs:[{
          modeName:undefined,
          markedFormConfig:{},
        }],
        selectClass:[]
      },

      queryParams:{

      }
    }
  },
  mounted() {
   this.getList();
  },
  methods:{
    getList(){
      this.loading = true
      listTaskConfig(this.queryParams).then(response=>{
        this.loading = false
        this.total = response.total
        this.allTaskConfigs = []
        for(let i=0;i<response.rows.length;i++){
          this.allTaskConfigs.push(response.rows[i]);
          if(response.rows[i].visualizations!==undefined)
            this.allTaskConfigs[i].visualizations = JSON.parse(response.rows[i].visualizations)
          if(response.rows[i].preprocess!==undefined)
            this.allTaskConfigs[i].preprocess = JSON.parse(response.rows[i].preprocess)
          if(response.rows[i].methods!==undefined)
            this.allTaskConfigs[i].methods = JSON.parse(response.rows[i].methods)
          if(response.rows[i].markedFormConfigs!==undefined)
          {
            this.allTaskConfigs[i].selectClass = []
            for(let j=0;j<response.rows[i].markedFormConfigs.length;j++){
              // this.allTaskConfigs[i].selectClass.push(response.rows[i].markedFormConfigs[j].selectClass)
            }
          }
        }
      })
    },
    handleView(row){
      this.editTaskInfo=row
      this.createTaskConfigModel = true
    },
    handleDelete(row){
      deleteTaskConfig({id:row.id}).then(response => {
        this.$message.success("删除成功")
        this.getList();
      })
    },
    handleCreate(){
      this.editTaskInfo={
        type:'分类',
        name:undefined,
        infoFormConfig:{
          id:undefined,
        },
        methods:[],
        visualizations:[],
        preprocess:[],
        markedFormConfigs:[{
          modeName:undefined,
          markedFormConfig:{},
        }]
      }
      this.createTaskConfigModel=true
    }
  }
}
</script>

<template>
  <el-card style="height: 100%">
    <div style="height: 100%" v-if="createTaskConfigModel" >
      <CreateTaskConfig :task-info="editTaskInfo"  @back="createTaskConfigModel=false;getList()"/>
    </div>
    <div v-else>
      <div style="width: 100%;; font-size: 12px; margin-bottom: 10px; display: flex; justify-content: space-between;">
        <el-button @click="handleCreate" style="right: 0" size="small" icon="el-icon-plus">创建任务配置</el-button>
      </div>
      <div>
        <el-table :row-key="(row)=>{return row.id}" v-loading="loading" :data="allTaskConfigs" height="80vh" style="width: 100%;"
                  >
          <el-table-column label="任务名称" align="center" prop="name"/>
          <el-table-column label="任务类型" align="center" prop="type"/>
          <el-table-column label="信息配置" align="center">
            <template slot-scope="scope">
              <span v-if="scope.row.infoFormConfig">{{scope.row.infoFormConfig.configName}}</span>
            </template>
          </el-table-column>
          <el-table-column label="标注配置" align="center">
            <template slot-scope="scope">
              <span v-if="scope.row.markedFormConfigs.length>1">{{scope.row.markedFormConfigs.length}}个</span>
              <span v-if="scope.row.markedFormConfigs.length===1">{{ scope.row.markedFormConfigs[0].markedFormConfig.configName }}</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" align="center" width="150" class-name="small-padding fixed-width">
            <template slot-scope="scope">
              <div id="judge">
                <el-button
                  size="mini"
                  type="text"
                  icon="el-icon-view"
                  @click="handleView(scope.row)"
                >查看
                </el-button>
                <el-divider direction="vertical"/>
                <el-button
                  size="mini"
                  type="text"
                  icon="el-icon-delete"
                  @click="handleDelete(scope.row)"
                >删除
                </el-button>
              </div>
            </template>
          </el-table-column>

        </el-table>

        <pagination
          v-show="total>0"
          :page-count="Math.ceil(total/queryParams.pageSize)"
          :page.sync="queryParams.pageNum"
          :limit.sync="queryParams.pageSize"
          @pagination="getList"
          style="bottom: 10px"
        />
      </div>

    </div>
  </el-card>

</template>

<style scoped lang="scss">

</style>
