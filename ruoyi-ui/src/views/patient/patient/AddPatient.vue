<template>
<!--  <el-dialog :title="title" :visible.sync="open" width="500px" append-to-body>-->
  <div>
    <el-form ref="form" :model="form" :rules="rules" label-width="80px">
      <el-form-item label="患者姓名" prop="patientName">
        <el-input v-model="form.patientName" placeholder="请输入患者姓名" />
      </el-form-item>
      <el-form-item label="住院号" prop="admissionNumber">
        <el-input v-model="form.admissionNumber" placeholder="请输入住院号，唯一" />
      </el-form-item>
      <el-form-item label="报告编号" prop="pathologyNumber">
        <el-input v-model="form.pathologyNumber" placeholder="请输入报告编号" />
      </el-form-item>
      <el-form-item label="年龄" prop="age">
        <el-input v-model="form.age" placeholder="请输入年龄" />
      </el-form-item>
      <el-form-item label="科室" prop="department">
        <el-input v-model="form.department" placeholder="请输入科室" />
      </el-form-item>
      <el-form-item label="病区" prop="ward">
        <el-select v-model="form.ward" placeholder="请选择病区">
          <el-option value="普通病房" />
          <el-option value="危重病室" />
          <el-option value="抢救室" />
        </el-select>
      </el-form-item>
      <el-form-item label="检测项目" prop="ward">
        <el-input v-model="form.checkItem" placeholder="请输入项目" />
      </el-form-item>
      <el-form-item label="影像类型" prop="ward">
        <el-select v-model="form.imageType" placeholder="请选择类型">
          <el-option value="0" label="病理图像"/>
          <el-option value="1" label="超声图像"/>
        </el-select>
      </el-form-item>

      <el-form-item label="上传影像">
        <el-upload
          action="/python/upload"
          list-type="picture-card"
          :on-preview="handlePictureCardPreview"
          :on-remove="handleRemove"
          :on-success="onUpload"
          multiple
          :limit="3"
          :file-list="fileList"
        >
          <i class="el-icon-plus"></i>
        </el-upload>
        <el-dialog :visible.sync="dialogVisible">
          <img width="100%" :src="dialogImageUrl" alt="">
        </el-dialog>
        <div slot="tip" class="el-upload__tip">只能上传jpg/png文件，且不超过500kb</div>
      </el-form-item>


      <el-form-item label="备注" prop="remark">
        <el-input v-model="form.remark" placeholder="请输入备注" />
      </el-form-item>
    </el-form>
    <div slot="footer" class="dialog-footer" size="small" type="primary" style=" display: flex;
  align-items: center;
  justify-content: center;">
      <el-button type="primary" @click="submitForm">确 定</el-button>
      <el-button @click="cancel">取 消</el-button>
    </div>
  </div>

<!--  </el-dialog>-->
</template>

<script>
import {
  listPatient,
  getPatient,
  delPatient,
  addPatient,
  updatePatient,
  uploadAnnotationImage
} from "@/api/patient/patient";

export default {
  name: "AddPatient",
  data() {
    return {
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
      // 患者信息表格数据
      patientList: [],
      // 弹出层标题
      title: "",
      // 是否显示弹出层
      open: false,
      dialogImageUrl: '',
      dialogVisible: false,
      fileList:[],
      // 查询参数
      queryParams: {
        pageNum: 1,
        pageSize: 10,
        patientName: null,
        admissionNumber: null,
        pathologyNumber: null,
        age: null,
        annotationState: 0,
        verifyState: 0,
        department: null,
        ward: null,
        createBy: null,
        createTime: null,
        updateBy: null,
        updateTime: null,
        checkItem:null,
        remark: null,
        delFlag: 0
      },
      // 表单参数
      form: {},
      uploadImages:[],
      // 表单校验
      rules: {
        admissionNumber: [
          { required: true, message: "病理号不能为空", trigger: "blur" }
        ],
        updateTime: [
          { required: true, message: "更新时间不能为空", trigger: "blur" }
        ],
        delFlag: [
          { required: true, message: "删除标志不能为空", trigger: "blur" }
        ],
        pathologyNumber:[
          { required: true, message: "报告编号不能为空", trigger: "blur" }
        ],
        imageType:[
          { required: true, message: "请选择影像类型", trigger: "blur" }
        ]
      }
    };
  },
  created() {
    this.getList();
  },
  methods: {
    openDialog(){
      this.open = true
    },
    /** 查询患者信息列表 */
    getList() {
      this.loading = true;
      listPatient(this.queryParams).then(response => {
        this.patientList = response.rows;
        this.total = response.total;
        this.loading = false;
      });
    },
    // 取消按钮
    cancel() {
      this.open = false;
      this.reset();
    },
    // 表单重置
    reset() {
      this.form = {
        id: null,
        patientName: null,
        admissionNumber: null,
        pathologyNumber: null,
        age: null,
        annotationState: 0,
        verifyState: 0,
        department: null,
        ward: null,
        createBy: null,
        createTime: null,
        updateBy: null,
        updateTime: null,
        checkItem:null,
        remark: null,
        delFlag: 0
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
      this.ids = selection.map(item => item.id)
      this.single = selection.length!==1
      this.multiple = !selection.length
    },
    /** 新增按钮操作 */
    handleAdd() {
      this.reset();
      this.open = true;
      this.title = "添加患者信息";
    },
    /** 修改按钮操作 */
    handleUpdate(row) {
      this.reset();
      const id = row.id || this.ids
      getPatient(id).then(response => {
        this.form = response.data;
        this.open = true;
        this.title = "修改患者信息";
      });
    },

    /** 提交按钮 */
    submitForm() {
      this.$refs["form"].validate(valid => {
        if (valid) {
          if (this.form.id != null) {
            updatePatient(this.form).then(response => {

              this.$modal.msgSuccess("修改成功");
              this.open = false;
              this.$emit("confirm")
            });
          } else {
            addPatient(this.form).then(response => {
              let i=0
              let patientId = response.data.id
              uploadAnnotationImage(patientId,this.uploadImages[i].response.data+".dzi",this.uploadImages[i].response.data).then(response=>{
                i++
                if(i>=this.uploadImages.length)
                  return
                uploadAnnotationImage(patientId,this.uploadImages[i].response.data+".dzi",this.uploadImages[i].response.data)
              })
              this.$modal.msgSuccess("新增成功");
              this.open = false;
              this.$emit("confirm")
            });
          }
        }
      });
    },
    handleRemove(file, fileList) {
      this.uploadImages.splice(this.uploadImages.indexOf(file),1)

    },
    handlePictureCardPreview(file) {
      this.dialogImageUrl = file.url;
      this.dialogVisible = true;
    },
    onUpload(response,file){
      this.uploadImages.push(file)
    },
    /** 删除按钮操作 */
    handleDelete(row) {
      const ids = row.id || this.ids;
      this.$modal.confirm('是否确认删除患者信息编号为"' + ids + '"的数据项？').then(function() {
        return delPatient(ids);
      }).then(() => {
        this.getList();
        this.$modal.msgSuccess("删除成功");
      }).catch(() => {});
    },
    /** 导出按钮操作 */
    handleExport() {
      this.download('patient/patient/export', {
        ...this.queryParams
      }, `patient_${new Date().getTime()}.xlsx`)
    }
  }
};
</script>

<style scoped>

</style>
