<template>
    <div style="height: 100%;overflow-y: scroll;width: 100%;overflow-x:hidden">
      <el-form size="mini" label-position="left" label-width="100px">
        <el-form-item label="导出信息">
          <el-switch v-model="config.exportInfo">

          </el-switch>
        </el-form-item>
        <el-row style="width: 100%" :gutter="24">
          <el-col :span="4">
            <el-form-item label="导出标注">
              <el-switch v-model="config.exportMarked">

              </el-switch>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="导出标签">
             <ClassSelector/>
            </el-form-item>
          </el-col>
        </el-row>


        <el-form-item label="选择数据">
      <el-row :gutter="24">
        <el-col   :span="11" >
          <el-card shadow="hover"  >
            <div slot="header" class="clearfix">
              <el-tag type="info">未选数据</el-tag>
            </div>
            <el-form  :model="queryParams" ref="queryForm" size="small" :inline="true" v-show="showSearch"
                        label-width="68px">
                <el-form-item label="影像类型" prop="imageType">
                  <el-select v-model="queryParams.imageType" placeholder="请选择影像类型" clearable>
                    <el-option
                      label="全部"
                      value=""
                    />
                    <el-option
                      label="病理图像"
                      value="0"
                    />
                    <el-option
                      label="超声图像"
                      value="1"
                    />
                  </el-select>
                </el-form-item>

                <el-form-item label="标注状态" prop="stateList">
                  <el-select v-model="queryParams.stateList" placeholder="请选择标签" >
                    <el-option
                      label="全部"
                      :value="[0,1,2,3]"
                    />
                    <el-option
                      label="未标注"
                      :value="[0,2]"
                    />
                    <el-option
                      label="已标注"
                      :value="[1]"
                    />
                    <!-- <el-option
                      label="已标注"
                      value="2"
                    /> -->
                    <el-option
                      label="已审核"
                      :value="[3]"
                    />
                  </el-select>
                </el-form-item>
                <el-form-item label="标签" prop="stateList">
                  <el-select v-model="queryParams.dataTagList" multiple placeholder="请选择标注状态" clearable>
                    <el-option
                      v-for="item in tagList"
                      :key="item.id"
                      :label="item.name"
                      :value="item.id">
                    </el-option>
                  </el-select>
                </el-form-item>

                <el-form-item>
                  <el-button type="primary" icon="el-icon-search" size="mini" @click="handleQuery">搜索</el-button>
                  <el-button icon="el-icon-refresh" size="mini" @click="resetQuery">重置</el-button>
                </el-form-item>

              </el-form>
              <div style="height: 30vh">
                <el-table :row-key="(row)=>{return row.id}" ref="multipleTable" v-loading="loading" :data="postList"
                          height="100%" @select="selectItem" @selection-change="handleSelectionChange"
                          @select-all="selectModeChange">
                  <el-table-column fixed align="left" width="25" :reserve-selection="true">
                    <template slot="header" slot-scope="scope">
                      <el-checkbox
                        v-model="allSelectedState"
                        :indeterminate="$refs.multipleTable.selection.length>0&&(noSelectedDataInAllSection.length>0||selectedDataInNoSection.length>0)"
                        size="mini"
                        @change="allSelectedClick"
                        placeholder="输入关键字搜索"/>
                    </template>
                  </el-table-column>
                  <el-table-column fixed type="selection"/>
                  <el-table-column label="患者姓名" align="center" prop="patientName"/>
                  <el-table-column label="报告编号" align="center" prop="pathologyNumber"/>
                  <el-table-column label="登记日期" align="center" prop="createTime" width="180">
                    <template slot-scope="scope">
                      <span>{{ parseTime(scope.row.createTime) }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column label="检查项目" align="center" prop="checkItem"/>
                  <el-table-column label="标签" align="center" width="250">
                    <template slot scope="scope">
                      <div style="display: flex; flex-wrap: wrap;">
                        <div style="display: inline-block;" :key="index" v-for="(tag,index) in scope.row.dataTagObjects"
                             v-if="tag!==undefined">
                          <el-tag style="display: inline-block;margin-left: 2px;" closable :disable-transitions="false"
                                  @close="selectTag(tag,true,scope)">
                            {{ tag.name }}
                          </el-tag>
                        </div>
                        <el-popover
                          placement="bottom"
                          width="200"
                          trigger="click"
                        >
                          <TagEditor @update="getTagList" @selected="(tag,del)=>{selectTag(tag,del,scope)}"
                                     :dataTagObjects="tagList" :selectedData="scope.row.dataTagObjects" ref="tagEditor"/>
                          <el-button slot="reference" @click="handleAddTag(scope)"
                                     style="display: inline-block;margin-left: 2px;height: 28px;width: 47px;line-height: 30px;padding-top: 0;padding-bottom: 0;"
                                     size="small" icon="el-icon-plus"></el-button>
                        </el-popover>
                      </div>
                    </template>
                  </el-table-column>
                  <el-table-column label="标注状态" align="center" prop="annotationState">
                    <template slot-scope="scope">
                      <div id="judge">
                        <div v-if="scope.row.annotationState==0||scope.row.annotationState==2" style="color:red">
                          未标注
                        </div>
                        <div v-if="scope.row.annotationState==1" style="color:blue">
                          已标注
                        </div>
                        <div v-if="scope.row.annotationState==3" style="color:green">
                          已审核
                        </div>
                      </div>
                      <!-- <dict-tag :value="scope.row.annotationState"/> -->
                    </template>
                  </el-table-column>
                  <!--      <el-table-column label="操作者" align="center" prop="userName" />-->
                  <el-table-column label="操作" align="center" width="250" class-name="small-padding fixed-width">
                    <template slot-scope="scope">
                      <div id="judge">
                        <el-button
                          v-if="scope.row.annotationState!=0"
                          size="mini"
                          type="text"
                          icon="el-icon-view"
                          @click="handleView(scope.row)"
                        >查看
                        </el-button>
                        <el-divider v-if="scope.row.annotationState!=3 && scope.row.annotationState!=0" direction="vertical">
                        </el-divider>

                        <el-button
                          v-if="scope.row.annotationState!=3"
                          size="mini"
                          type="text"
                          icon="el-icon-edit"
                          @click="handleUpdate(scope.row)"
                        >编辑
                        </el-button>


                        <el-divider
                          v-if="scope.row.annotationState!=3 && $store.getters.registrationType == 1 && ['1','2'].includes(scope.row.annotationState)"
                          direction="vertical">
                        </el-divider>
                        <el-button
                          v-if="$store.getters.registrationType == 1 && ['1','2'].includes(scope.row.annotationState)"
                          size="mini"
                          type="text"
                          icon="el-icon-delete"
                          @click="handleDelete(scope.row)"
                        >清除
                        </el-button>

                        <el-divider
                          v-if="scope.row.annotationState!=3 && $store.getters.registrationType == 1 && ['1','2'].includes(scope.row.annotationState)"
                          direction="vertical">
                        </el-divider>
                        <el-button
                          v-if="scope.row.delFlag == 0"
                          size="mini"
                          type="text"
                          icon="el-icon-delete"
                          @click="handleDeletePatient(scope.row)"
                        >删除
                        </el-button>
                      </div>
                    </template>
                  </el-table-column>
                </el-table>
              </div>

              <pagination
                :page-count="Math.ceil(total/queryParams.pageSize)"
                :page.sync="queryParams.pageNum"
                :limit.sync="queryParams.pageSize"
                @pagination="()=>getList()"
              />
          </el-card>


        </el-col>
        <el-col :span="2" >
          <el-row>
            <el-button
              @click="dataSelected"
              type="primary"
              icon="el-icon-arrow-right"
              circle
            ></el-button>
          </el-row>
          <el-row>
            <el-button
              @click="dataRemove"
              type="primary"
              icon="el-icon-arrow-left"
              circle
              style="margin-left: 0;margin-top: 10px;"
            ></el-button>
          </el-row>


        </el-col>
        <el-col :span="11" >
          <el-card shadow="hover" >
            <div slot="header" class="clearfix">
              <el-tag type="success">已选数据</el-tag>
            </div>
            <el-form :model="selectedQueryParams" ref="queryForm" size="small" :inline="true" v-show="showSearch"
                     label-width="68px">
              <el-form-item label="影像类型" prop="imageType">
                <el-select v-model="selectedQueryParams.imageType" placeholder="请选择影像类型" clearable>
                  <el-option
                    label="全部"
                    value=""
                  />
                  <el-option
                    label="病理图像"
                    value="0"
                  />
                  <el-option
                    label="超声图像"
                    value="1"
                  />
                </el-select>
              </el-form-item>
              <!--       <el-form-item label="病理号" prop="pathologyNumber">-->
              <!--         <el-input-->
              <!--           v-model="queryParams.pathologyNumber"-->
              <!--           placeholder="请输入病理号"-->
              <!--           clearable-->
              <!--           @keyup.enter.native="handleQuery"-->
              <!--         />-->
              <!--       </el-form-item>-->
              <!--       <el-form-item label="患者姓名" prop="patientName">-->
              <!--        <el-input-->
              <!--          v-model="queryParams.patientName"-->
              <!--          placeholder="请输入患者姓名"-->
              <!--          clearable-->
              <!--          @keyup.enter.native="handleQuery"-->
              <!--        />-->
              <!--      </el-form-item>-->
              <el-form-item label="标注状态" prop="stateList">
                <el-select v-model="selectedQueryParams.stateList" placeholder="请选择标注状态" >
                  <el-option
                    label="全部"
                    :value="[0,1,2,3]"
                  />
                  <el-option
                    label="未标注"
                    :value="[0,2]"
                  />
                  <el-option
                    label="已标注"
                    :value="[1]"
                  />
                  <!-- <el-option
                    label="已标注"
                    value="2"
                  /> -->
                  <el-option
                    label="已审核"
                    :value="[3]"
                  />
                </el-select>
              </el-form-item>
              <el-form-item label="标注状态" prop="stateList">
                <el-select v-model="selectedQueryParams.dataTagList" multiple placeholder="请选择标签" clearable>
                  <el-option
                    v-for="item in tagList"
                    :key="item.id"
                    :label="item.name"
                    :value="item.id">
                  </el-option>
                </el-select>
              </el-form-item>

              <el-form-item>
                <el-button type="primary" icon="el-icon-search" size="mini" @click="handleQuerySelectTable">搜索</el-button>
                <el-button icon="el-icon-refresh" size="mini" @click="resetQuery">重置</el-button>
              </el-form-item>
            </el-form>
            <div style="height: 30vh">
              <el-table :row-key="(row)=>{return row.id}"  ref="multipleTableSelectedTable" v-loading="selectedLoading" :data="postListSelectedTable"
                        height="100%" @select="selectItemSelectedTable" @selection-change="handleSelectionChangeSelectedTable"
                        @select-all="selectModeChangeSelectedTable">
                <el-table-column fixed align="left" width="25" :reserve-selection="true">
                  <template slot="header" slot-scope="scope">
                    <el-checkbox
                      v-model="allSelectedStateSelectedTable"
                      :indeterminate="$refs.multipleTableSelectedTable.selection.length>0&&(noSelectedDataInAllSectionSelectedTable.length>0||selectedDataInNoSectionSelectedTable.length>0)"
                      size="mini"
                      @change="allSelectedClickSelectedTable"
                      placeholder="输入关键字搜索"/>
                  </template>
                </el-table-column>
                <el-table-column fixed type="selection" width="55" align="center" :reserve-selection="true"/>
                <el-table-column label="患者姓名" align="center" prop="patientName"/>
                <el-table-column label="报告编号" align="center" prop="pathologyNumber"/>
                <el-table-column label="登记日期" align="center" prop="createTime" width="180">
                  <template slot-scope="scope">
                    <span>{{ parseTime(scope.row.createTime) }}</span>
                  </template>
                </el-table-column>
                <el-table-column label="检查项目" align="center" prop="checkItem"/>
                <el-table-column label="标签" align="center" width="250">
                  <template slot scope="scope">
                    <div style="display: flex; flex-wrap: wrap;">
                      <div style="display: inline-block;" :key="index" v-for="(tag,index) in scope.row.dataTagObjects"
                           v-if="tag!==undefined">
                        <el-tag style="display: inline-block;margin-left: 2px;" closable :disable-transitions="false"
                                @close="selectTag(tag,true,scope)">
                          {{ tag.name }}
                        </el-tag>
                      </div>
                      <el-popover
                        placement="bottom"
                        width="200"
                        trigger="click"
                      >
                        <TagEditor @update="getTagList" @selected="(tag,del)=>{selectTag(tag,del,scope)}"
                                   :dataTagObjects="tagList" :selectedData="scope.row.dataTagObjects" ref="tagEditor"/>
                        <el-button slot="reference" @click="handleAddTag(scope)"
                                   style="display: inline-block;margin-left: 2px;height: 28px;width: 47px;line-height: 30px;padding-top: 0;padding-bottom: 0;"
                                   size="small" icon="el-icon-plus"></el-button>
                      </el-popover>
                    </div>
                  </template>
                </el-table-column>
                <el-table-column label="标注状态" align="center" prop="annotationState">
                  <template slot-scope="scope">
                    <div id="judge">
                      <div v-if="scope.row.annotationState==0||scope.row.annotationState==2" style="color:red">
                        未标注
                      </div>
                      <div v-if="scope.row.annotationState==1" style="color:blue">
                        已标注
                      </div>
                      <div v-if="scope.row.annotationState==3" style="color:green">
                        已审核
                      </div>
                    </div>
                    <!-- <dict-tag :value="scope.row.annotationState"/> -->
                  </template>
                </el-table-column>
                <!--      <el-table-column label="操作者" align="center" prop="userName" />-->
                <el-table-column label="操作" align="center" width="250" class-name="small-padding fixed-width">
                  <template slot-scope="scope">
                    <div id="judge">
                      <el-button
                        v-if="scope.row.annotationState!=0"
                        size="mini"
                        type="text"
                        icon="el-icon-view"
                        @click="handleView(scope.row)"
                      >查看
                      </el-button>
                      <el-divider v-if="scope.row.annotationState!=3 && scope.row.annotationState!=0" direction="vertical">
                      </el-divider>

                      <el-button
                        v-if="scope.row.annotationState!=3"
                        size="mini"
                        type="text"
                        icon="el-icon-edit"
                        @click="handleUpdate(scope.row)"
                      >编辑
                      </el-button>


                      <el-divider
                        v-if="scope.row.annotationState!=3 && $store.getters.registrationType == 1 && ['1','2'].includes(scope.row.annotationState)"
                        direction="vertical">
                      </el-divider>
                      <el-button
                        v-if="$store.getters.registrationType == 1 && ['1','2'].includes(scope.row.annotationState)"
                        size="mini"
                        type="text"
                        icon="el-icon-delete"
                        @click="handleDelete(scope.row)"
                      >清除
                      </el-button>
                      el-c
                      <el-divider
                        v-if="scope.row.annotationState!=3 && $store.getters.registrationType == 1 && ['1','2'].includes(scope.row.annotationState)"
                        direction="vertical">
                      </el-divider>
                      <el-button
                        v-if="scope.row.delFlag == 0"
                        size="mini"
                        type="text"
                        icon="el-icon-delete"
                        @click="handleDeletePatient(scope.row)"
                      >删除
                      </el-button>
                    </div>
                  </template>
                </el-table-column>
              </el-table>

            </div>

            <pagination
              :page-count="Math.ceil(selectedTal/selectedQueryParams.pageSize)"
              :page.sync="selectedQueryParams.pageNum"
              :limit.sync="selectedQueryParams.pageSize"
              @pagination="()=>getListSelected()"
            />


          </el-card>
        </el-col>
      </el-row>
      <el-row style="height: 20px;"/>
      <el-row  type="flex" justify="center" :gutte="24">
        <el-col :span="2">
          <el-button type="primary" icon="el-icon-success" size="mini" @click="saveConfig">保存</el-button>
        </el-col>
        <el-col :span="2">
          <el-button icon="el-icon-refresh" size="mini" @click="resetQuery">重置</el-button>
        </el-col>
      </el-row>
  </el-form-item>
      </el-form>
    </div>

</template>
<script>
import {

  deleteAnanotation,
  addPatient,
  updatePatient,
  delPatient, listPatientSelected, listSelectedContrary
} from "@/api/patient/patient";

import router from '@/router';
import Patient from "@/views/patient/patient";
import AddPatient from "@/views/patient/patient/AddPatient";
import {listTags} from "@/api/tag/tag";
import TagEditor from "@/views/connection/TagEditor";
import ConfigPage from "@/views/feature/ConfigPage";
import {getTaskById, updateTask} from "@/api/task/task";
import {isNotNull} from "@/api/tool/data";
import ClassSelector from "@/components/DataSet/ClassSelector.vue";

export default {
  name: "DataExportPage",
  components: {ClassSelector, ConfigPage, TagEditor, AddPatient, Patient},
  dicts: ['sys_normal_disable'],
  props:{
    defaultTaskID:Object
  },
  data() {
    return {
      itemdata: [],
      peopledata: [],
      isShow: true,
      items: [],
      input: '', // 在上面的html里面用到了input，就需要定义，不然会报错
      // 遮罩层
      loading: true,
      selectedLoading: true,
      allSelectedState: false,
      allSelectedStateSelectedTable: false,
      tableHeight:500,
      // 选中数组
      ids: [],
      // 非单个禁用
      single: true,
      // 非多个禁用
      multiple: true,
      // 显示搜索条件
      showSearch: true,
      // 总条数
      total: 0,
      selectedTal: 0,
      // 岗位表格数据
      postList: [],
      postListSelectedTable: [],
      taskId:undefined,
      // 弹出层标题
      title: "",
      // 是否显示弹出层
      open: false,
      selectedParams: {
        pageSize: 3,
        pageNum: 0,
        data: []
      },
      config:{
        selectedParams: this.selectedParams,

      },
      // 查询参数
      queryParams: {
        pageNum: 1,
        pageSize: 3,
        stateList: undefined,
        imageType: undefined,
        dataTagList: []
      },
      selectedQueryParams: {
        pageNum: 1,
        pageSize: 3,
      },
      noSelectedDataInAllSection: [],
      noSelectedDataInAllSectionSelectedTable: [],

      selectedDataInNoSection: [],
      selectedDataInNoSectionSelectedTable: [],

      dataQueryParams: {
        pageSize: 3,
        pageNum: 1,
        data: []
      },



      // 表单参数
      form: {},
      tagList: [],
      taskInfo:{},
      // 表单校验
      rules: {
        checkItem: [
          {required: true, message: "检查项目不能为空", trigger: "blur"}
        ],
        pathologyNumber: [
          {required: true, message: "病理号不能为空", trigger: "blur"}
        ],
        createBy: [
          {required: true, message: "操作者不能为空", trigger: "blur"}
        ]
      }
    };
  },

  watch:{
    defaultTaskID:{
      handler:function (){
        if(this.defaultTaskID===undefined)
          return
        this.taskId = this.defaultTaskID.id
        this.config.selectedParams=this.selectedParams
        this.getTaskInfo(()=>{
          if(this.taskInfo.config!==undefined){
            let config = JSON.parse(this.taskInfo.config)
            Object.assign(this.config,config)
            if(isNotNull(config)&&isNotNull(config.selectedParams) ){
              Object.assign(this.selectedParams,config.selectedParams)
            }
          }
          this.getList();
          this.getListSelected();
        })
      },
      deep:true,
      immediate:true
    },
    queryParams:{
      handler:function (){
        this.getList()
      },
      deep:true
    },
    selectedQueryParams:{
      handler:function (){
        this.getListSelected()
      },
      deep:true
    }
  },

  mounted() {
    if(this.defaultTaskID===undefined)
      return
    this.taskId = this.defaultTaskID.id
    this.config.selectedParams=this.selectedParams
    this.getTaskInfo(()=>{
      if(this.taskInfo.config!==undefined){
        let config = JSON.parse(this.taskInfo.config)
        Object.assign(this.config,config)
        if(isNotNull(config)&&isNotNull(config.selectedParams) ){
          Object.assign(this.selectedParams,config.selectedParams)
        }
      }
      this.getList();
      this.getListSelected();
    })
    let rate = 0.2
    this.tableHeight = Math.max(100, window.innerHeight*rate)
    window.onresize=()=>{
      this.tableHeight = Math.max(100, window.innerHeight*rate)
    }
    // 接下来把下面的代码，放到回调里执行

  },


  methods: {
    saveConfig(){
      updateTask({id:this.defaultTaskID.id,config:JSON.stringify(this.config)}).then(response=>{
        if(response.code===200){
          this.$message.success("保存成功")
          this.$emit("confirm")
        }
      })
    },
    getTaskInfo(callback){
      getTaskById({"id":this.taskId}).then(response=>{
        if(response.code===200){
          if(response.data===undefined){
            this.$router.push({path:'/404'})
            return
          }
          this.taskInfo = response.data
          callback()
        }
      })
    },
    close() {
      this.open = false;
    },
    getTagList(callback) {
      listTags().then(response => {
        if (response.code === 200) {
          this.tagList = response.data
        }
        callback()
      })
    },
    handleAddTag(scope) {
      console.log(scope)
      //this.$refs.tagEditor.openTagEditor()
    },
    refresh() {//暂时无需实现
      this.handleQuery();
      /* //window.location.reload()

       // reload方法首先将isShow设置为false，将router-view通过if判断取消
       this.isShow = false
       // Vue.nextTick用于延迟执行一段代码，它接受2个参数（回调函数和执行回调函数的上下文环境），如果没有提供回调函数，那么将返回promise对象。
       this.$nextTick(function() {
         // 在页面更新后再将isShow设置为true
         this.isShow = true
         console.log(333)
       })*/
    },


    getList() {
      this.getTagList(() => {
        this.loading = true;
        let params = this.addSearchParams(this.selectedParams,this.queryParams)
        listSelectedContrary(this.queryParams.pageSize, this.queryParams.pageNum, params===undefined?this.selectedParams:params).then(response => {
          this.postList = response.rows;
          for (let i = 0; i < this.postList.length; i++) {
            let dataTags = this.postList[i].dataTagList
            let tempTagObjects = []
            for (let j = 0; j < dataTags.length; j++) {
              let tag = this.tagList.find(e => {
                if (e.id === dataTags[j])
                  return e
              })
              if (tag !== undefined)
                tempTagObjects.push(tag)
            }
            this.postList[i].dataTagObjects = tempTagObjects

          }
          this.$nextTick(() => {
            for (let i = 0; i < this.postList.length&&this.allSelectedState; i++) {
              let index = this.noSelectedDataInAllSection.findIndex((e) => e.id === this.postList[i].id)
              if (index === -1 && this.allSelectedState) {
                this.$refs.multipleTable.toggleRowSelection(this.postList[i], true)
              } else if (index !== -1) {
                this.$refs.multipleTable.toggleRowSelection(this.postList[i], false)
              }
            }
            for (let i = 0; i < this.postList.length&&!this.allSelectedState; i++) {
              let index = this.selectedDataInNoSection.findIndex((e) => e.id === this.postList[i].id)
              if (index === -1) {
                this.$refs.multipleTable.toggleRowSelection(this.postList[i], false)
              }else{
                this.$refs.multipleTable.toggleRowSelection(this.postList[i], true)
              }
            }
          })


          // if(this.$refs.multipleTable.store.states.isAllSelected){
          //
          //   if(this.$refs.multipleTable.selection.length===0)
          //     this.$refs.multipleTable.toggleAllSelection()
          // }
          this.total = response.total;
          this.loading = false;


        });
      })

    },


    getListSelected() {
      this.getTagList(() => {
        this.selectedLoading = true;
        let params = this.addSearchParams(this.selectedParams,this.selectedQueryParams)
        listPatientSelected(this.selectedQueryParams.pageSize, this.selectedQueryParams.pageNum, params===undefined?this.selectedParams:params).then(response => {
          this.postListSelectedTable = response.rows;
          for (let i = 0; i < this.postListSelectedTable.length; i++) {
            let dataTags = this.postListSelectedTable[i].dataTagList
            let tempTagObjects = []
            for (let j = 0; j < dataTags.length; j++) {
              let tag = this.tagList.find(e => {
                if (e.id === dataTags[j])
                  return e
              })
              if (tag !== undefined)
                tempTagObjects.push(tag)
            }
            this.postListSelectedTable[i].dataTagObjects = tempTagObjects

          }

          this.$nextTick(() => {
            for (let i = 0; i < this.postListSelectedTable.length&&this.allSelectedStateSelectedTable; i++) {
              let index = this.noSelectedDataInAllSectionSelectedTable.findIndex((e) => e.id === this.postListSelectedTable[i].id)
              if (index === -1 && this.allSelectedStateSelectedTable) {
                this.$refs.multipleTableSelectedTable.toggleRowSelection(this.postListSelectedTable[i], true)
              } else if (index !== -1) {
                this.$refs.multipleTableSelectedTable.toggleRowSelection(this.postListSelectedTable[i], false)
              }
            }
            for (let i = 0; i < this.postListSelectedTable.length&&!this.allSelectedStateSelectedTable; i++) {
              let index = this.selectedDataInNoSectionSelectedTable.findIndex((e) => e.id === this.postListSelectedTable[i].id)
              if (index === -1) {
                this.$refs.multipleTableSelectedTable.toggleRowSelection(this.postListSelectedTable[i], false)
              }else{
                this.$refs.multipleTableSelectedTable.toggleRowSelection(this.postListSelectedTable[i], true)
              }
            }
          })

          this.selectedTal = parseInt(response.total);
          this.selectedLoading = false;
        });
      })

    },
    dataSelected() {
      if (this.allSelectedState) {
        this.selectedParams.data.push({selected: true, anaPatient: JSON.parse(JSON.stringify(this.queryParams))})
        for (let i = 0; i < this.noSelectedDataInAllSection.length; i++) {
          this.selectedParams.data.push({selected: false, anaPatient: JSON.parse(JSON.stringify(this.noSelectedDataInAllSection[i])) })
        }
      } else {
        for (let i = 0; i < this.selectedDataInNoSection.length; i++) {
          this.selectedParams.data.push({selected: true, anaPatient: JSON.parse(JSON.stringify(this.selectedDataInNoSection[i]))})
        }
      }
      this.selectedDataInNoSection = []
      this.noSelectedDataInAllSection = []
      this.getList()
      this.getListSelected()
    },
    dataRemove(){
      if (this.allSelectedStateSelectedTable) {
        this.selectedParams.data.push({selected: false, anaPatient: JSON.parse(JSON.stringify(this.queryParams))})
        for (let i = 0; i < this.noSelectedDataInAllSectionSelectedTable.length; i++) {
          this.selectedParams.data.push({selected: true, anaPatient: JSON.parse(JSON.stringify((this.noSelectedDataInAllSectionSelectedTable[i])))})
        }
      } else {
        for (let i = 0; i < this.selectedDataInNoSectionSelectedTable.length; i++) {
          this.selectedParams.data.push({selected: false, anaPatient: JSON.parse(JSON.stringify(this.selectedDataInNoSectionSelectedTable[i]))})
        }
      }
      this.selectedDataInNoSectionSelectedTable = []
      this.noSelectedDataInAllSectionSelectedTable = []
      this.getList()
      this.getListSelected()
    },
    allSelectedClick() {
      //数据全选时取消勾选
      if (!this.allSelectedState && this.noSelectedDataInAllSection.length === 0) {
        this.$refs.multipleTable.clearSelection()

      }
      //数据未全选时全选
      else if (this.allSelectedState) {
        this.selectAll()
      }

    },
    allSelectedClickSelectedTable() {
      //数据全选时取消勾选
      if (!this.allSelectedStateSelectedTable && this.noSelectedDataInAllSectionSelectedTable.length === 0) {
        this.$refs.multipleTableSelectedTable.clearSelection()

      }
      //数据未全选时全选
      else if (this.allSelectedStateSelectedTable) {
        this.selectAllSelectedTable()
      }

    },
    // 取消按钮
    cancel() {
      this.open = false;
      this.reset();
    },
    // 表单重置
    reset() {
      this.form = {
        patientName: undefined,
        pathologyNumber: 0,
        checkItem: undefined,
        createBy: undefined,
        stateList: "0,1,2,3",
        remark: undefined
      };
      this.resetForm("form");
    },
    /** 搜索按钮操作 */
    handleQuery() {
      this.queryParams.pageNum = 1;
      this.selectedDataInNoSection = []
      this.noSelectedDataInAllSection = []
      let params = JSON.parse(JSON.stringify(this.selectedParams))
      params.data.push({selected: undefined, anaPatient: this.queryParams})
      this.getList(params);
    },
    handleQuerySelectTable(){
      this.selectedParams.pageNum = 1;
      this.selectedDataInNoSectionSelectedTable = []
      this.noSelectedDataInAllSectionSelectedTable = []
      let params = JSON.parse(JSON.stringify(this.selectedParams))
      params.data.push({selected: undefined, anaPatient: this.selectedParams})
      this.getListSelected(params);
    },
    addSearchParams(data,params){
      let paramsCopy = JSON.parse(JSON.stringify(data))
      paramsCopy.data.push({selected: undefined, anaPatient: JSON.parse(JSON.stringify(params))})
      return paramsCopy
    },
    /** 重置按钮操作 */
    resetQuery() {
      this.resetForm("queryForm");
      this.handleQuery();
    },
    selectAll() {
      this.noSelectedDataInAllSection = []
      this.selectedDataInNoSection = []
      this.$nextTick(() => {
        for (let i = 0; i < this.postList.length; i++) {
          let index = this.noSelectedDataInAllSection.findIndex((e) => e.id === this.postList[i].id)
          if (index === -1 && this.allSelectedState) {
            this.$refs.multipleTable.toggleRowSelection(this.postList[i], true)
          } else if (index !== -1) {
            this.$refs.multipleTable.toggleRowSelection(this.postList[i], false)
          }
        }
      })
    },
    selectAllSelectedTable() {
      this.noSelectedDataInAllSectionSelectedTable = []
      this.selectedDataInNoSectionSelectedTable = []
      this.$nextTick(() => {
        for (let i = 0; i < this.postListSelectedTable.length; i++) {
          let index = this.noSelectedDataInAllSectionSelectedTable.findIndex((e) => e.id === this.postListSelectedTable[i].id)
          if (index === -1 && this.allSelectedStateSelectedTable) {
            this.$refs.multipleTableSelectedTable.toggleRowSelection(this.postListSelectedTable[i], true)
          } else if (index !== -1) {
            this.$refs.multipleTableSelectedTable.toggleRowSelection(this.postListSelectedTable[i], false)
          }
        }
      })
    },

    selectModeChange(selection) {
      if (this.allSelectedState) {
        for (let i = 0; i < this.postList.length; i++) {
          let row = this.postList[i]
          let index = this.noSelectedDataInAllSection.findIndex((e) => e.id === row.id)
          if (this.$refs.multipleTable.store.states.isAllSelected) {
            if (index !== -1)
              this.noSelectedDataInAllSection.splice(index, 1)
          } else {
            if (index === -1)
              this.noSelectedDataInAllSection.push(row)
          }
        }
      } else {
        for (let i = 0; i < this.postList.length; i++) {
          let row = this.postList[i]
          let index = this.selectedDataInNoSection.findIndex((e) => e.id === row.id)
          if (this.$refs.multipleTable.store.states.isAllSelected) {
            if (index === -1)
              this.selectedDataInNoSection.push(row)
          }else{
            if (index !== -1)
              this.selectedDataInNoSection.splice(index, 1)
          }
        }
      }

      this.$nextTick(() => {
        for (let i = 0; i < this.postList.length&&this.allSelectedState; i++) {
          let index = this.noSelectedDataInAllSection.findIndex((e) => e.id === this.postList[i].id)
          if (index === -1 && this.allSelectedState) {
            this.$refs.multipleTable.toggleRowSelection(this.postList[i], true)
          } else if (index !== -1) {
            this.$refs.multipleTable.toggleRowSelection(this.postList[i], false)
          }
        }
        for (let i = 0; i < this.postList.length&&!this.allSelectedState; i++) {
          let index = this.selectedDataInNoSection.findIndex((e) => e.id === this.postList[i].id)
          if (index === -1) {
            this.$refs.multipleTable.toggleRowSelection(this.postList[i], false)
          }else{
            this.$refs.multipleTable.toggleRowSelection(this.postList[i], true)
          }
        }
      })

    },
    selectModeChangeSelectedTable(selection) {
      if (this.allSelectedStateSelectedTable) {
        for (let i = 0; i < this.postListSelectedTable.length; i++) {
          let row = this.postListSelectedTable[i]
          let index = this.noSelectedDataInAllSectionSelectedTable.findIndex((e) => e.id === row.id)
          if (this.$refs.multipleTableSelectedTable.store.states.isAllSelected) {
            if (index !== -1)
              this.noSelectedDataInAllSectionSelectedTable.splice(index, 1)
          } else {
            if (index === -1)
              this.noSelectedDataInAllSectionSelectedTable.push(row)
          }
        }
      } else {
        for (let i = 0; i < this.postListSelectedTable.length; i++) {
          let row = this.postListSelectedTable[i]
          let index = this.selectedDataInNoSectionSelectedTable.findIndex((e) => e.id === row.id)
          if (this.$refs.multipleTableSelectedTable.store.states.isAllSelected) {
            if (index === -1)
              this.selectedDataInNoSectionSelectedTable.push(row)
          }else{
            if (index !== -1)
              this.selectedDataInNoSectionSelectedTable.splice(index, 1)
          }
        }
      }

      this.$nextTick(() => {
        for (let i = 0; i < this.postListSelectedTable.length&&this.allSelectedStateSelectedTable; i++) {
          let index = this.noSelectedDataInAllSectionSelectedTable.findIndex((e) => e.id === this.postListSelectedTable[i].id)
          if (index === -1 && this.allSelectedStateSelectedTable) {
            this.$refs.multipleTableSelectedTable.toggleRowSelection(this.postListSelectedTable[i], true)
          } else if (index !== -1) {
            this.$refs.multipleTableSelectedTable.toggleRowSelection(this.postListSelectedTable[i], false)
          }
        }
        for (let i = 0; i < this.postListSelectedTable.length&&!this.allSelectedStateSelectedTable; i++) {
          let index = this.selectedDataInNoSectionSelectedTable.findIndex((e) => e.id === this.postListSelectedTable[i].id)
          if (index === -1) {
            this.$refs.multipleTableSelectedTable.toggleRowSelection(this.postListSelectedTable[i], false)
          }else{
            this.$refs.multipleTableSelectedTable.toggleRowSelection(this.postListSelectedTable[i], true)
          }
        }
      })

    },

    selectItem(selection, row) {
      //跨页全选状态下
      if (this.allSelectedState) {
        //当前项被取消勾选
        let index = this.noSelectedDataInAllSection.findIndex((e) => e.id === row.id)
        if (!selection.includes(row)) {
          //添加至未选中列表
          if (index === -1)
            this.noSelectedDataInAllSection.push(row)
        } else {
          //当前项被勾选，从未选中列表中删除
          if (index !== -1)
            this.noSelectedDataInAllSection.splice(index, 1)

        }
      } else {
        //非跨页全选状态下
        let index = this.selectedDataInNoSection.findIndex((e) => e.id === row.id)
        if (selection.includes(row)) {
          if (index === -1)
            this.selectedDataInNoSection.push(row)
        }else{
          if (index !== -1)
            this.selectedDataInNoSection.splice(index, 1)
        }
      }
    },
    selectItemSelectedTable(selection, row) {
      //跨页全选状态下
      if (this.allSelectedStateSelectedTable) {
        //当前项被取消勾选
        let index = this.noSelectedDataInAllSectionSelectedTable.findIndex((e) => e.id === row.id)
        if (!selection.includes(row)) {
          //添加至未选中列表
          if (index === -1)
            this.noSelectedDataInAllSectionSelectedTable.push(row)
        } else {
          //当前项被勾选，从未选中列表中删除
          if (index !== -1)
            this.noSelectedDataInAllSectionSelectedTable.splice(index, 1)

        }
      } else {
        //非跨页全选状态下
        let index = this.selectedDataInNoSectionSelectedTable.findIndex((e) => e.id === row.id)
        if (selection.includes(row)) {
          if (index === -1)
            this.selectedDataInNoSectionSelectedTable.push(row)
        }else{
          if (index !== -1)
            this.selectedDataInNoSectionSelectedTable.splice(index, 1)
        }
      }
    },

    // 多选框选中数据
    handleSelectionChange(selection) {

      this.ids = selection.map(item => item.patientName)
      this.single = selection.length != 1
      this.multiple = !selection.length
    },
    handleSelectionChangeSelectedTable(selection) {

      this.ids = selection.map(item => item.patientName)
      this.single = selection.length != 1
      this.multiple = !selection.length
    },

    /** 新增按钮操作 */
    handleAdd() {
      this.reset();
      this.open = true;
      this.title = "添加患者病理信息";
    },
    /** 修改按钮操作 */
    handleUpdate(row) {
      // 通过路由跳转到 annotation/:ids
      if (row.imageType === 1)
        router.push({name: 'UltrasonicAI', params: {id: row.id}})
      else
        router.push({name: 'AI', params: {id: row.id}})
    },
    /** 提交按钮 */
    submitForm: function () {
      this.$refs["form"].validate(valid => {
        if (valid) {
          if (this.form.patientName != undefined) {
            updatePatient(this.form).then(response => {
              this.$modal.msgSuccess("修改成功");
              this.open = false;
              this.getList();
            });
          } else {
            addPatient(this.form).then(response => {
              this.$modal.msgSuccess("新增成功");
              this.open = false;
              this.getList();
            });
          }
        }
      });
    },
    /* 删除按钮操作 */
    handleDelete(row) {
      this.$confirm('确认清除患者' + row.patientName + '的标注信息？')
        .then(_ => {
          deleteAnanotation({
            id: row.id
          }).then(response => {
            this.$modal.msgSuccess("删除成功");
            this.getList()

          });
        })
        .catch(_ => {
        });
    },
    handleView() {
      this.open = true;
    },
    /** 导出按钮操作 */
    handleExport() {
      this.download('system/post/export', {
        ...this.queryParams
      }, `post_${new Date().getTime()}.xlsx`)
    },
    addPatient() {
      this.$refs.addPatientDialog.openDialog()
    },
    handleDeletePatient(row) {
      this.$confirm('确认删除患者' + row.patientName)
        .then(_ => {
          delPatient(
            row.id
          ).then(response => {
            this.$modal.msgSuccess("删除成功");
            this.getList()
          });
        })
        .catch(_ => {
        });
    },
    selectTag(tag, del, data) {
      if (del) {
        let index = data.row.dataTagList.findIndex((e) => e === tag.id)
        if (index !== -1) {
          data.row.dataTagList.splice(index, 1)
        }
      } else {
        if (!data.row.dataTagList.includes(tag.id)) {
          data.row.dataTagList.push(tag.id)
        }
      }
      let tempList = []
      for (let i = 0; i < data.row.dataTagList.length; i++) {
        if (this.tagList.findIndex((e) => e.id === data.row.dataTagList[i]) !== -1) {
          tempList.push(data.row.dataTagList[i])
        }
      }
      data.row.dataTagList = tempList
      updatePatient(data.row).then(response => {
        this.$modal.msgSuccess("修改成功");
        this.getList();
      });
    }
  },
};


</script>

<style>


.connection-container {
  display: flex;
  flex-direction: row;
}

.left-table {
  width: 100%;
  height: 100%;
}

.right-table {
}
</style>




<style scoped lang="scss">
.home {
}
.el-row{
  display: flex;
  flex-wrap: wrap
}

.el-table__body-wrapper::-webkit-scrollbar {
  width: 8px; /*滚动条宽度*/
  height: 8px; /*滚动条高度*/
}

.el-table__body-wrapper::-webkit-scrollbar-track {
  border-radius: 10px; /*滚动条的背景区域的圆角*/
  -webkit-box-shadow: inset 0 0 6px rgba(238, 238, 238, 0.3);
  background-color: #eeeeee; /*滚动条的背景颜色*/
}

.el-table__body-wrapper::-webkit-scrollbar-thumb {
  border-radius: 10px; /*滚动条的圆角*/
  -webkit-box-shadow: inset 0 0 6px rgba(145, 143, 0143, 0.3);
  background-color: rgb(145, 143, 143); /*滚动条的背景颜色*/
}

</style>


