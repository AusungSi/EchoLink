<template>
  <div class="connection-container">
    <!--    <AddPatient @confirm="getList" ref="addPatientDialog"/>-->
    <!--    <el-dialog style="padding: 0" class="dataDialog" :visible.sync="openBatchAdd">-->
    <!--      <el-tabs style="padding: 0" type="card" slot="title">-->
    <!--        <el-tab-pane label="信息录入">-->
    <!--          <AddPatientBatch @confirm="openBatchAdd=false;getList()"/>-->
    <!--        </el-tab-pane>-->
    <!--        <el-tab-pane label="影像上传">-->
    <!--          <AddImageBatch/>-->
    <!--        </el-tab-pane>-->
    <!--      </el-tabs>-->
    <!--    </el-dialog>-->
    <div class="left">
      <!-- <div>
       <el-button v-on:click="refresh" type="success" round><span>刷新</span></el-button>
      </div><br/> -->
      <el-form :model="queryParams" ref="queryForm" size="small" :inline="true" v-show="showSearch" label-width="68px">
        <el-form-item label="影像类型" prop="imageType">
          <el-select v-model="queryParams.imageType" placeholder="请选择图像类型" clearable>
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
          <el-select v-model="queryParams.stateList" placeholder="请选择标注状态" clearable>
            <el-option
              label="全部"
              value="0,1,2,3"
            />
            <el-option
              label="未标注"
              value="0,2"
            />
            <el-option
              label="已标注"
              value="1"
            />
            <!-- <el-option
              label="已标注"
              value="2"
            /> -->
            <el-option
              label="已审核"
              value="3"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="标签" prop="stateList">
          <el-select v-model="queryParams.dataTagList" multiple placeholder="请选择标签" clearable>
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
        <el-form-item style="right: 0">
          <!--          <el-button-group>-->
          <!--            <el-button type="primary" icon="el-icon-plus" size="mini" @click="addPatient">添加患者</el-button>-->
          <!--            <el-button type="primary" icon="el-icon-plus" size="mini" @click="addPatientBatch">批量导入</el-button>-->
          <!--          </el-button-group>-->

        </el-form-item>
      </el-form>
      <div>
        <el-table :row-key="(row)=>{return row.id}" v-loading="loading" :data="postList" height="80vh" style="width: 100%;"
                  @selection-change="handleSelectionChange" >
          <el-table-column fixed type="selection" width="55" :reserve-selection="true" align="center"/>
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

        <pagination
          v-show="total>0"
          :page-count="Math.ceil(total/queryParams.pageSize)"
          :page.sync="queryParams.pageNum"
          :limit.sync="queryParams.pageSize"
          @pagination="getList"
          style="bottom: 10px"
        />
      </div>

      <!-- 添加或修改岗位对话框 -->
      <el-dialog title="诊断报告详情" :visible.sync="open" width="800px" append-to-body>
        <div slot="footer" class="dialog-footer">
          <el-button type="primary" @click="close">确 定</el-button>
        </div>
      </el-dialog>

    </div>


  </div>
</template>

<style scoped>
.connection-container {
  display: flex;
  flex-direction: row;
}

.left {
  width: 100%;
}

.right {
}
</style>


<script>

import {
  listPatient,
  getPatient,
  deleteAnanotation,
  addPatient,
  updatePatient,
  getPatientStatistics,
  getlistcheckitem,
  delPatient
} from "@/api/patient/patient";

import * as echarts from 'echarts';
import router from '@/router';
import Patient from "@/views/patient/patient";
import AddPatient from "@/views/patient/patient/AddPatient";
import {listTags} from "@/api/tag/tag";
import TagEditor from "@/views/connection/TagEditor";
import AddPatientBatch from "@/views/patient/patient/AddPatientBatch";
import AddImageBatch from "@/views/patient/image/AddImageBatch.vue";

export default {
  name: "DataInfoIndex",
  components: {AddImageBatch, AddPatientBatch, TagEditor, AddPatient, Patient},
  dicts: ['sys_normal_disable'],
  data() {
    return {
      openBatchAdd: false,
      itemdata: [],
      peopledata: [],
      isShow: true,
      items: [],
      input: '', // 在上面的html里面用到了input，就需要定义，不然会报错
      // 遮罩层
      loading: true,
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
      // 岗位表格数据
      postList: [],
      // 弹出层标题
      title: "",
      // 是否显示弹出层
      open: false,
      // 查询参数
      queryParams: {
        pageNum: 1,
        pageSize: 20,
        stateList: undefined,
        imageType: undefined,
        dataTagList: []
      },
      // 表单参数
      form: {},
      tagList: [],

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
  created() {
    this.getList();
  },
  mounted() {
    this.getlistcheckitem();
    this.getPatientStatistics();
    console.log(this.$store.getters)

    // 接下来把下面的代码，放到回调里执行

  },


  methods: {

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
    handleStatistics(data) {
      let _this = this
      // 一般的项目里都封装了对后台的请求，可以模仿着写一个，比如模仿请求列表的接口
      // 第一步先看看接口回调执行没有
      // Error in mounted hook: "ReferenceError: axios is not defined"
      // 这个是最主要的错误，典型的undefined错误

    },


    getPatientStatistics() {
      this.chartLoading = true; // echarts应该也可以设置loading状态，用这个记录
      getPatientStatistics().then(response => { // No parameters 这个接口没有参数，所以不需要传任何数据
        this.handleStatistics(response.data)
        // response.data里面的数据和接口文档返回的数据一致
        // 如果文档没有写，就看实际返回的response格式，按要求取数据就可以了
        this.loading = false;
      });
    },
    getlistcheckitem() {
      this.chartLoading = true;
      // 这里要改 listPatient
      getlistcheckitem().then(response => {
        //this.itemdata.length=0;o
        this.peopledata = [];
        this.itemdata = [];
        if (response.code == 200) {
          for (let i = 0; i < response.data.length; i++) {
            this.itemdata.push(response.data[i].checkItem);
            this.peopledata.push(response.data[i].count);
          }
        }
        // this.handlelist(response.data)
        this.loading = false;
      });
    },
    /** 查询岗位列表 */
    getList() {
      this.getTagList(() => {
        this.loading = true;
        listPatient(this.queryParams).then(response => {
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
          this.total = response.total;
          this.loading = false;
        });
      })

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
      this.getList();
    },
    /** 重置按钮操作 */
    resetQuery() {
      this.resetForm("queryForm");
      this.handleQuery();
    },
    // 多选框选中数据
    handleSelectionChange(selection) {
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
    addPatientBatch() {
      this.openBatchAdd = true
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


<style scoped lang="scss">
.home {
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


