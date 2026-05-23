<template>
  <div>

  <div id="batchDiv"  v-loading="loading">
    <el-form :rules="rules" ref="mainForm" size="mini" :model="{}" :label-position="'left'" label-width="100px">
      <el-form-item label="导入文件" prop="file">
        <el-upload
          action=""
          :on-remove="handleRemove"
          :on-success="onUpload"
          :limit="1"
          :file-list="fileList"
          accept=".csv,.xlsx"
          :auto-upload="false"
          :on-change="handleChange"
        >
          <el-button size="small" plain type="primary">点击上传</el-button>

          <i class="el-icon-upload"></i>
          <div class="el-upload__tip" slot="tip">只能上传csv/xlsx文件</div>
        </el-upload>
        <el-button @click="flushForm" v-if="selectFile!==undefined" size="small" type="primary">生成配置</el-button>

      </el-form-item>

      <el-form-item label="标签">
        <TagSelector :selectTagObjects="selectTagObjects"/>
      </el-form-item>
      <el-alert
        title="注意"
        type="warning"
        center
        show-icon>
        同一个数据集将以任务预设的索引来区分案例，可通过任务配置设置表单索引字段。
        <br/>
        <span v-if="configForm.formConfig.mapper!==undefined&&configForm.formConfig.mapper.pathologyNumber!==undefined">您当前所选的任务索引字段为
                <el-tag size="mini" >{{configForm.formConfig.mapper.pathologyNumber}}</el-tag>
          请保证上传的数据具有该字段。
          <br/>
          <el-tag size="mini" type="danger">相同字段的数据会自动覆盖。</el-tag>
        </span>
        <span v-else>您当前选择的任务预设未配置索引，请进入任务管理页面进行配置。</span>
        <br/>
        您可以分多次上传数据，只要保证不同案例索引项不同。
      </el-alert>
<!--      <el-form-item align="center">-->
<!--        <el-button size="small" type="primary" style=" display: flex;align-items: center;justify-content: center;" @click="confirmUpload">开始上传-->
<!--        </el-button>-->
<!--      </el-form-item>-->
    </el-form>
  </div>
    <el-progress v-show="loading" :text-inside="true" :stroke-width="15" :percentage="uploadProgress"></el-progress>

  </div>
</template>

<script>
import * as XLSX from "xlsx";
import Vue from "vue";
import {addFormConfig, deleteFormConfig, listFormConfig, updateFormConfig} from "@/api/form/formConfig";
import TagSelector from "@/views/connection/TagSelector";
import DataSetSelector from "@/components/DataSet/DataSetSelector";
import {addPatientBatch} from "@/api/patient/patient";
import {isNotNull} from "@/api/tool/data";
import ClassSelector from "@/components/DataSet/ClassSelector.vue";
import draggable from 'vuedraggable'
import PatientForm from "@/views/patient/PatientForm.vue";

export default {
  name: "AddDataInfoBatch",
  components: {PatientForm, draggable, ClassSelector, DataSetSelector, TagSelector},
  props:{
    tableFormMapper:Object,
    dataset:Object,
    configForm:Object,
  },
  data() {
    return {
      uploadProgress:0,
      selectClass:{id:undefined},
      loading: false,
      addingOption:false,
      editConfigIndex: undefined,
      selectConfig: undefined,
      configOptions: [],
      openTypeDialog: false,
      select: false,
      optionName: undefined,
      editOptions: {},
      addOption: false,
      selectFile: undefined,
      editIndex: undefined,
      creatingItem: undefined,
      fileList: [],
      formConfigLoading: true,
      checkItem: undefined,
      selectTagObjects: [],
      formConfigInfo: {
        type: 'select',
        name: undefined,
        options: []
      },
      sheetData: undefined,
      uploadForm: {
        id: undefined,
        configName: undefined,
        formConfig: [],
      },
      imageType: undefined,
      selectDataSet: {},
      tableFormOptions: [
        {
          value: "name",
          label: "编号"
        },
        {
          value: "pathologyNumber",
          label: "姓名"
        }
      ],

      editing: false,
      rules: {
        file: [
          {
            required:true,
            validator: (rule, value, callback) => {
              if (!isNotNull(this.selectFile)) {
                callback(new Error("请选择文件"));
              } else {
                callback();
              }
            }, trigger: 'blur'
          }
        ],
        config: [
          {
            validator: (rule, value, callback) => {
              if (!isNotNull(this.selectConfig)) {
                callback(new Error("请选择配置"));
              } else {
                callback();
              }
            }, trigger: 'blur'
          }
        ],
        checkItem: [
          {
            validator: (rule, value, callback) => {
              if (!isNotNull(this.checkItem)) {
                callback(new Error("请输入检查项目"));
              } else {
                callback();
              }
            }, trigger: 'blur'
          }
        ]
      }

    }
  },
  mounted() {
    this.getFormConfigs()
  },
  methods: {
    handleRemove(file, fileList) {

    },
    onUpload(response, file) {

    },
    handleChange(file, fileList) {
      this.selectFile = file

    },
    flushForm() {
      this.readFile(this.selectFile.raw, (sheetData) => {
        this.sheetData = sheetData
        this.analysisDataToFrom(sheetData)
      })
    },
    analysisDataToFrom(sheetData) {
      if (sheetData.length === 0) return
      let headers = Object.keys(sheetData[0])

      let typeCount = {}
      for (let i = 0; i < headers.length; i++) {
        typeCount[headers[i]] = new Set()
      }
      for (let i = 0; i < sheetData.length && i < 10000; i++) {
        for (let j = 0; j < headers.length; j++) {
          if (sheetData[i][headers[j]]) {
            typeCount[headers[j]].add(sheetData[i][headers[j]])
          }
        }
      }
      const typeThreshold = 15
      let formConfig = []
      for (let i = 0; i < headers.length; i++) {
        let formConfigInfo = {
          type: 'input',
          name: headers[i],
          options: []
        }
        if (typeCount[headers[i]].size < typeThreshold) {
          formConfigInfo.type = 'select'
          let options = []
          for (let value of typeCount[headers[i]].values()) {
            options.push(value)
          }
          formConfigInfo.options = options
        }
        formConfig.push(formConfigInfo)
      }
      this.uploadForm.formConfig = formConfig
      if (headers.includes("姓名"))
        this.tableFormMapper.name = "姓名"
      if (headers.includes("文件夹序号"))
        this.tableFormMapper.pathologyNumber = "文件夹序号"
      if (headers.includes("住院号"))
        this.tableFormMapper.admissionNumber = "住院号"
      if (headers.includes("性别"))
        this.tableFormMapper.sex = "性别"
      if (headers.includes("年龄"))
        this.tableFormMapper.age = "年龄"
    },
    readFile(file, handleFunction) {

      let reader = new FileReader();
      reader.onload = function (e) {
        let data = e.target.result;
        let wb = XLSX.read(data, {type: 'binary'});
        let worksheet = XLSX.utils.sheet_to_json(wb.Sheets[wb.SheetNames[0]])
        if (handleFunction !== undefined) {
          handleFunction(worksheet)
        }
      };
      reader.readAsBinaryString(file);
    },

    handleDelete(editIndex, index) {
      this.uploadForm.formConfig[editIndex].options.splice(index, 1)
    },

    getFormConfigs() {
      this.formConfigLoading = true
      listFormConfig({}).then(response => {
        if (response.code === 200) {
          this.configOptions = response.data
          this.formConfigLoading = false
        }
      })
    },



    confirmUpload() {
      let valida = false
      this.$refs.mainForm.validate((_valida) => {
        valida = _valida
      })
      if (!valida)
        return
      this.loading = true
      window.onbeforeunload = function (e) {
        e.preventDefault()
        window.onbeforeunload = null
      }

      this.readFile(this.selectFile.raw, (sheetData) => {
        this.sheetData = sheetData
        let uploadList = []
        for (let i = 0; i < sheetData.length; i++) {
          let dataCase = {
            patientName: sheetData[i][this.configForm.formConfig.mapper.name],
            pathologyNumber: sheetData[i][this.configForm.formConfig.mapper.pathologyNumber],
            // checkItem: this.checkItem,
            dataTagList: this.selectTagObjects.map(e => e.id),
            age: parseInt(sheetData[i][this.configForm.formConfig.mapper.age]),
            admissionNumber: sheetData[i][this.configForm.formConfig.mapper.admissionNumber],
            sex: sheetData[i][this.configForm.formConfig.mapper.sex],
            // imageType: this.imageType,
            dataSet: this.dataset.id,
            jsonData: {
              configId: this.configForm.id,
              formData: undefined
            }
          }
          let form = {}
          for (let j = 0; j < this.configForm.formConfig.length; j++) {
            let key = this.uploadForm.formConfig[j].name
            form[key] = sheetData[i][key]
          }
          dataCase.jsonData.formData = form
          dataCase.jsonData = JSON.stringify(dataCase.jsonData)
          uploadList.push(dataCase)

        }
        let maxSize = 30
        this.uploadProgress = 0
        this.$nextTick(()=>{
          this.uploadBatch(uploadList, 0, maxSize, () => {
            if(this.loading){
              this.uploadProgress = 0
              window.onbeforeunload = null
              this.loading = false
              this.$message.success("上传完成")
              this.$emit("confirm")
            }
        })


        })
      })
    },
    uploadBatch(data, beg, maxSize, callback) {
      let batchList = []
      let i = beg
      for (; i < data.length && i - beg < maxSize; i++) {
        batchList.push(data[i])
        if (i - beg === maxSize - 1 || i === data.length - 1) {
          addPatientBatch(batchList).then(response => {
            if (response.code === 200) {
              this.uploadProgress = Math.round((i / data.length)*100)
              console.log(this.uploadProgress)
              setTimeout(()=>{
                this.uploadBatch(data, i + 1, maxSize, callback)
              },500)
            }
          })
          break
        }
      }
      if (i>=data.length-1){
        callback()
      }
    }
  }
}
</script>

<style scoped>

.option {
  max-width: 50vw;
}
</style>
