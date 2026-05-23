<template>


    <div id="table">
      <el-row :gutter="15">
        <el-form ref="elForm" :model="formData" :rules="rules" size="default" label-width="100px" label-position="top">
          <div  class="tablehead" style="font-weight: bolder;color: white;font-size: x-large" >
            诊断信息表
          </div>
          <el-col :span="24">
            <el-form-item label="切片数量" prop="InputProp">
              <el-input v-model.number="formData.SliceNum" placeholder="请输入切片数量"
                        :style="{width: '100%'}" clearable></el-input>
            </el-form-item>
            <el-form-item label="类型" prop="SelectProp">
              <el-radio-group v-model="formData.SliceType" size="medium">
                <el-radio v-for="(item, index) in Options.TypeOptions" :key="index" :label="item.value"
                          :disabled="item.disabled">{{item.label}}</el-radio>
              </el-radio-group>
            </el-form-item>
            <el-form-item label="有无癌变" prop="SelectProp">
              <el-radio-group v-model="formData.IfCancer" size="medium">
                <el-radio v-for="(item, index) in Options.Option3" :key="index"
                          :label="item.value" :disabled="item.disabled">{{item.label}}</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
        </el-form>
      </el-row>
    </div>


</template>

<script >

const DEFAULT_SLIDE_BASE_URL = (process.env.VUE_APP_WSI_BASE_URL || '/python').replace(/\/+$/, '');

export default {
  name: "Annotation",
  props: [],
  computed: {},
  watch: {},



  data() {
    return {
      viewer:null,
      activeIndex1:null,
      activeIndex2:null,
      activeIndex3:null,
      options:{
        id:"contentDiv",
      },
      slideurl : `${DEFAULT_SLIDE_BASE_URL}/TCGA-A1-A0SP-01Z-00-DX1.20D689C6-EFA5-4694-BE76-24475A89ACC0.svs`,
      previw_url1 : "/preview-image/1.png",
      previw_url2 : "/preview-image/2.png",
      previw_url3 : "/preview-image/3.png",
      formData:{
        SliceNum:undefined,
        SliceType:undefined,
        IfCancer:undefined,
        morphology1:undefined,
        morphology1Percent:undefined,
        morphology2:undefined,
        morphology2Percent:undefined,
        morphology3:undefined,
        morphology3Percent:undefined,
        morphology4:undefined,
        morphology4Percent:undefined,
        relapse:undefined,
        ultrasonic:undefined,
        surgery:undefined,
        CompleteExcision:undefined,
        IFLesionsNum:undefined,
        LesionsNum:undefined,
        LesionsLoc:undefined,
        TumorSize:undefined,
        TumorDiameter:undefined,
        IfEnvelope:undefined,
        IfExtraglandular:undefined,
        IfVascular:undefined,
        IfLymphMove:undefined,
        LymphMove:undefined,
        AllLymph:undefined,
        CentralDistrict:undefined,
        LateralNeck:undefined,
        IfDistantTransfer:undefined,
        DistantTransfer:undefined,
        IfPathologyHashimoto:undefined,
        PathologyHashimoto:undefined,
        Eosinophilic:undefined,
        TNM:undefined,
        BRAF:undefined,
        Organization:undefined,
      },
      rules:{
        SelectProp: [{
          required: true,
          message: '单选框组不能为空',
          trigger: 'change'
        }],
        InputProp: [{
          required: true,
          message: '请输入文本',
          trigger: 'blur'
        }],
        IfInput:[{
          default:undefined,
        }]
      },
      Options:{
        TypeOptions: [{
          "label": "冰冻",
          "value": 1
        }, {
          "label": "冰剩",
          "value": 2
        }],
        Option3: [{
          "label": "有",
          "value": 1
        }, {
          "label": "无",
          "value": 2
        },{
          "label": "不确定",
          "value": 3
        },
        ],
        Option2:[{
          "label":"有",
          "value":"1",
        },{
          "label":"无",
          "value":"2",
        },
        ],
        focusOptions:[{
          "label":"单灶",
          "value":"1",
        },{
          "label":"多灶",
          "value":"2",
        },
        ],
      },
    };
  },

  methods: {
    goTarget(href="/diagnostic/port") {
      window.open(href, "_blank");
    },
    submitForm() {
      this.$refs['elForm'].validate(valid => {
        if (!valid) return
        // TODO 提交表单
      })
    },
    resetForm() {
      this.$refs['elForm'].resetFields()
    },
    Slidechange1() {
      this.slideurl=`${DEFAULT_SLIDE_BASE_URL}/TCGA-A1-A0SP-01Z-00-DX1.20D689C6-EFA5-4694-BE76-24475A89ACC0.svs`
    },
    Slidechange2(){
      this.slideurl=`${DEFAULT_SLIDE_BASE_URL}/TCGA-A2-A04X-01Z-00-DX1.E01A4522-67B3-4FEF-BD6B-99DFED9E7C85.svs`
    },
    Slidechange3(){
      this.slideurl=`${DEFAULT_SLIDE_BASE_URL}/TCGA-AR-A0TR-01Z-00-DX1.BBCE653F-7DD0-4830-BAD3-C06207A93853.svs`
    },
    setActiveIndex1(index) {
      this.activeIndex1 = index;
    },
    resetActiveIndex1() {
      this.activeIndex1 = null;
    },
    setActiveIndex2(index) {
      this.activeIndex2 = index;
    },
    resetActiveIndex2() {
      this.activeIndex2 = null;
    },
    setActiveIndex3(index) {
      this.activeIndex3 = index;
    },
    resetActiveIndex3() {
      this.activeIndex3 = null;
    },
  },
  created() {
  },


};

</script>

<style scoped lang="scss">
.home {
}
.el-row {
  margin-bottom: 20px;
}
.el-row:last-child {
  margin-bottom: 0;
}
.el-col {
  border-radius: 4px;
}
.grid-content {
  border-radius: 4px;
  min-height: 36px;
}
.report{
  position: absolute;
  bottom: 100px;
  right: 200px;
}

div#table{
  position: absolute;
  width: 25%;
  top:0;
  bottom: 10px;
  margin-right: 10px;
  right: 0;
  padding: 10px;
  overflow: hidden;
  border: 2px solid #5a41d2; /* 设置边框样式 */
  //background-color: #1b1e21;
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
  align-content: center;
  overflow-y: scroll;
}

.tablehead{
  padding: 8px 16px;
  margin: -10px;
  background-color: #5a41d2;
  border-radius: 4px;
  border-left: 5px solid var(--el-color-primary);
}

div#contentDiv {
  position: absolute;
  left: 40px;
  width: 60%;
  height: 70%;
  background-color: black;
  color: white;
}


div#preview-image{
  position: absolute;
  bottom: 10px;
  width: 60%;
  height: 28%;
}
div#preview-image.box-card{
  position: absolute;
  width: 35%;
  height: 100%;
}
.el-image{
  margin-right: 13px;
}

.image-item {
  transition: box-shadow 0.3s;
  cursor: pointer; /* 设置鼠标样式为手型 */
}

.image-hover {
  box-shadow: 0 0 5px rgba(0, 0, 0, 0.5); /* 设置阴影样式 */
}

//el-image#image1{
//  position: absolute;
//  bottom: 30px;
//}
//
//el-image#image2{
//  position: absolute;
//  bottom: 30px;
//}
//el-image#image3{
//  position: absolute;
//  bottom: 30px;
//}

div#url{
  position: relative;
  bottom: 10px;
}

</style>

