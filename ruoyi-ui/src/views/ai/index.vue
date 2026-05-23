<template>
  <div class="ai-container">
    <div id="window" v-loading="isload1">
      <div id="target" class="block"></div>
    </div>
    <!--  有改无提示-->
    <el-dialog
      title="提示"
      :visible.sync="dialogVisible"
      width="30%"
      :before-close="handleClose">
      <span>如果选择无，该操作将会把当前问题所关联的标注删除，是否确定操作？</span>
      <span slot="footer" class="dialog-footer">
    <el-button @click="handleCancel">取 消</el-button>
    <el-button type="primary" @click="confirmDelete">确 定</el-button>
  </span>
    </el-dialog>

    <div class="float-tool-table" ref="table">
      <el-collapse v-model="activeNames">
        <el-collapse-item name="overview" class="tool-item-wrap">
          <template slot="title">
            <i class="el-icon-picture"></i><span class="tool-title">Overview</span>
          </template>
          <div id="overview-container" class="overview-warp"></div>
        </el-collapse-item>

        <el-collapse-item name="tool" class="tool-item-wrap">
          <template slot="title">
            <i class="el-icon-s-cooperation"></i><span class="tool-title">View Mode</span>
          </template>
          <div id="buttontable">
            <div id="mark_part">
              <!-- <div class="header" style="background-color:#5a41d2;">
                <span style="align-self: center;color: white;font-size: large;font-weight: bolder">数据标注模块</span>
              </div> -->
              <div id="mark_button">
                <div id="part1" class="part-wrap">
                  <el-row class="inner-title">选择模式</el-row>
                  <el-radio-group v-model="selectMode" class="mode-button-group" size="small" fill="#e6e6e6" @input="selectChange">
                    <el-radio-button label="OSD">查看</el-radio-button>
                    <el-radio-button label="addAnnotation" :disabled="isDisable1">标注</el-radio-button>
                    <el-radio-button label="editAnnotation" :disabled="isDisable2">编辑</el-radio-button>
                  </el-radio-group>
                </div>
                <div id="part2" class="part-wrap" v-show="isShow1">
                  <el-row class="inner-title">标记形状</el-row>
                  <div id="mark_color">
                    <el-select v-model="firgureValue" placeholder="选择标记" @change="handleFigureChange">
                      <el-option
                        label="矩形"
                        value="rectangle"
                      >
                      </el-option>
                      <el-option
                        label="椭圆"
                        value="ellipse"
                      >
                      </el-option>
                      <el-option
                        label="多边形"
                        value="polygon"
                      >
                      </el-option>
                      <el-option
                        label="自由曲线"
                        value="freedrawing"
                      >
                      </el-option>
                    </el-select>
                  </div>
                </div>
                <!-- <div id="part4" class="part-wrap" v-show="isShow1">
                  <el-row class="inner-title">标记颜色</el-row>
                  <div id="mark_color">
                    <el-select v-model="value" value-key="id" placeholder="Select">
                      <el-option
                        v-for="item in options"
                        :key="item.id"
                        :label="item.desc"
                        :value="item">
                        <i  style="padding-left: 10px;margin-right:5px " :style="{backgroundColor:item.label}"></i>
                        <span>
                      {{item.desc}}
                    </span>
                      </el-option>
                    </el-select>
                  </div>
                </div> -->
                <div id="part6" class="part-wrap" v-show="isShow2">
                  <!-- <el-row>改变编辑模式</el-row>
                  <el-button type="primary" @click="Edit">Edit Polygon</el-button> -->
                  <el-row class="inner-title">删除标注</el-row>
                  <el-button-group class="mode-button-group" size="small" fill="#e6e6e6">
                    <el-button @click="deleteActiveAnnotation" type="warning">删除选中</el-button>
                    <el-button @click="deleteAllAnnotations" type="danger">删除全部</el-button>
                  </el-button-group>
                </div>
                <div id="part5" class="part-wrap" v-show="!isShow1 && !isShow2">
                  <el-row class="inner-title">模型分割</el-row>
                  <el-button-group class="mode-button-group" size="small" fill="#e6e6e6">
                    <el-button @click="tissueSegmentation" >全景区域分割</el-button>
                    <el-button @click="cellSegmentation" >局部细胞分割</el-button>
                  </el-button-group>
                  <el-row class="inner-title">分析报告</el-row>
                  <el-button-group class="mode-button-group" size="small" fill="#e6e6e6">
                    <el-button @click="exportReport" >导出诊断分析报告</el-button>
                  </el-button-group>
                <el-row class="inner-title">放大倍数</el-row>
                <div id="mark_button" >
                  <el-select v-model="value1" value-key="id" placeholder="Select">
                    <el-option
                      v-for="item in options1"
                      :key="item.id"
                      :label="item.label"
                      :value="item"
                    />
                  </el-select>
                </div>
                  <div class="slider-demo-block">
                    <el-slider v-model="ZoomValue" :format-tooltip="formatTooltip"/>
                  </div>
                </div>

              </div>
            </div>

          </div>
        </el-collapse-item>

        <el-collapse-item name="form" class="tool-item-wrap">
          <template slot="title">
            <i class="el-icon-s-order"></i><span class="tool-title">Form</span>
          </template>
          <div id="table">
            <el-row :gutter="15" v-for="(formData,index) in forms" :key="index">
              <el-form v-show="formData.isShow" ref="formData" :model="formData" :rules="rules" size="default" label-width="100px" label-position="top">

                <el-col :span="24">

                  <div @click="SetProblem(0)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 0}" @change="handleChange">
                    <el-form-item prop="IfCancer">
                      <template slot="label">
                        <div class="label-slot">
                          <span>有无癌变</span>
                          <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(0) }" @click="setVisibile(0)" @click.stop></i>
                        </div>
                      </template>
                      <el-radio-group v-model="formData.IfCancer" size="medium" >
                        <el-radio v-for="(item, index) in Options.Option3" :key="index"
                                  :label="item.value" :disabled="item.disabled">{{item.label}}</el-radio>
                      </el-radio-group>
                    </el-form-item>
                  </div>

                  <div @click="SetProblem(1)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 1}" @change="handleChange">
                    <el-form-item prop="bootnailShape">
                      <template slot="label">
                        <div class="label-slot">
                          <span>靴钉样形态</span>
                          <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(1) }" @click="setVisibile(1)" @click.stop></i>
                        </div>
                      </template>
                      <el-radio-group v-model="formData.bootnailShape" size="medium">
                        <el-radio v-for="(item, index) in Options.TypeOptions" :key="index" :label="item.value"
                          :disabled="item.disabled">{{item.label}}</el-radio>
                      </el-radio-group>
                    </el-form-item>

                    <el-form-item prop="bootnailShapeInput" v-if="formData.bootnailShape == 1">
                      <el-input v-model="formData.bootnailShapeInput" placeholder="请输入具体内容" :style="{width: '70%'}"></el-input>
                    </el-form-item>
                  </div>

                  <div @click="SetProblem(2)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 2}" @change="handleChange">
                    <el-form-item prop="highCell">
                      <template slot="label">
                        <div class="label-slot">
                          <span>高细胞样形态</span>
                          <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(2) }" @click="setVisibile(2)" @click.stop></i>
                        </div>
                      </template>
                      <el-radio-group v-model="formData.highCell" size="medium">
                        <el-radio v-for="(item, index) in Options.TypeOptions" :key="index" :label="item.value"
                          :disabled="item.disabled">{{item.label}}</el-radio>
                      </el-radio-group>
                    </el-form-item>

                    <el-form-item prop="highCellInput" v-if="formData.highCell == 1">
                      <el-input v-model="formData.highCellInput" placeholder="请输入具体内容" :style="{width: '70%'}"></el-input>
                    </el-form-item>
                  </div>

                  <div @click="SetProblem(3)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 3}" @change="handleChange">
                    <el-form-item prop="columnarCell">
                      <template slot="label">
                        <div class="label-slot">
                          <span>柱状细胞形态</span>
                          <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(3) }" @click="setVisibile(3)" @click.stop></i>
                        </div>
                      </template>
                      <el-radio-group v-model="formData.columnarCell" size="medium">
                        <el-radio v-for="(item, index) in Options.TypeOptions" :key="index" :label="item.value"
                          :disabled="item.disabled">{{item.label}}</el-radio>
                      </el-radio-group>
                    </el-form-item>

                    <el-form-item prop="columnarCellInput" v-if="formData.columnarCell == 1">
                      <el-input v-model="formData.columnarCellInput" placeholder="请输入具体内容" :style="{width: '70%'}"></el-input>
                    </el-form-item>
                  </div>

                  <div @click="SetProblem(4)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 4}" @change="handleChange">
                    <el-form-item prop="solidCell">
                      <template slot="label">
                        <div class="label-slot">
                          <span>实体型形态</span>
                          <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(4) }" @click="setVisibile(4)" @click.stop></i>
                        </div>
                      </template>
                      <el-radio-group v-model="formData.solidCell" size="medium">
                        <el-radio v-for="(item, index) in Options.TypeOptions" :key="index" :label="item.value"
                          :disabled="item.disabled">{{item.label}}</el-radio>
                      </el-radio-group>
                    </el-form-item>

                    <el-form-item prop="solidCellInput" v-if="formData.solidCell == 1">
                      <el-input v-model="formData.solidCellInput" placeholder="请输入具体内容" :style="{width: '70%'}"></el-input>
                    </el-form-item>
                  </div>

                  <div @click="SetProblem(5)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 5}" @change="handleChange">

                    <el-form-item prop="risk">
                      <template slot="label">
                        <div class="label-slot">
                          <span>术后复发风险分层</span>
                          <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(5) }" @click="setVisibile(5)" @click.stop></i>
                        </div>
                      </template>
                      <el-input v-model="formData.risk" placeholder="请输入具体内容" :style="{width: '70%'}"></el-input>
                    </el-form-item>
                  </div>


                  <div @click="SetProblem(6)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 6}" @change="handleChange">
                    <el-form-item prop="diameter">
                      <template slot="label">
                        <div class="label-slot">
                          <span>超声最大直径</span>
                          <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(6) }" @click="setVisibile(6)" @click.stop></i>
                        </div>
                      </template>
                      <el-input v-model="formData.diameter" placeholder="请输入具体内容" :style="{width: '70%'}"></el-input>
                    </el-form-item>
                  </div>

                  <div @click="SetProblem(7)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 7}" @change="handleChange">
                    <el-form-item prop="subtype">
                      <template slot="label">
                        <div class="label-slot">
                          <span>病理亚型</span>
                          <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(7) }" @click="setVisibile(7)" @click.stop></i>
                        </div>
                      </template>
                      <el-autocomplete
                        v-model="formData.subtype"
                        :fetch-suggestions="querySearch"
                        placeholder="请输入具体内容"
                        :style="{width: '70%'}"
                      ></el-autocomplete>
                    </el-form-item>
                  </div>


                  <div @click="SetProblem(8)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 8}" @change="handleChange">
                    <el-form-item prop="cancerFoci">
                      <template slot="label">
                        <div class="label-slot">
                          <span>癌灶数</span>
                          <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(8) }" @click="setVisibile(8)" @click.stop></i>
                        </div>
                      </template>
                      <el-radio-group v-model="formData.cancerFoci" size="medium">
                        <el-radio v-for="(item, index) in Options.focusOptions" :key="index" :label="item.value"
                          :disabled="item.disabled">{{item.label}}</el-radio>
                      </el-radio-group>
                    </el-form-item>

                    <el-form-item prop="cancerFociInput" v-if="formData.cancerFoci == 1">
                      <el-input v-model="formData.cancerFociInput" placeholder="请输入具体内容" :style="{width: '70%'}"></el-input>
                    </el-form-item>
                  </div>


                  <div @click="SetProblem(9)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 9}" @change="handleChange">
                    <el-form-item prop="position">
                      <template slot="label">
                        <div class="label-slot">
                          <span>癌灶位置</span>
                          <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(9) }" @click="setVisibile(9)" @click.stop></i>
                        </div>
                      </template>
                      <el-input v-model="formData.position" placeholder="请输入具体内容" :style="{width: '70%'}"></el-input>
                    </el-form-item>
                  </div>

                  <div @click="SetProblem(10)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 10}" @change="handleChange">
                    <el-form-item prop="size">
                      <template slot="label">
                        <div class="label-slot">
                          <span>肿瘤病理大小</span>
                          <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(10) }" @click="setVisibile(10)" @click.stop></i>
                        </div>
                      </template>
                      <el-input v-model="formData.size" placeholder="请输入具体内容" :style="{width: '70%'}"></el-input>
                    </el-form-item>
                  </div>


                  <div @click="SetProblem(11)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 11}" @change="handleChange">
                    <el-form-item prop="maxDiameter">
                      <template slot="label">
                        <div class="label-slot">
                          <span>最大直径</span>
                          <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(11) }" @click="setVisibile(11)" @click.stop></i>
                        </div>
                      </template>
                      <el-input v-model="formData.maxDiameter" placeholder="请输入具体内容" :style="{width: '70%'}"></el-input>
                    </el-form-item>
                  </div>

                </el-col>


                <el-col :span="24" style="margin-top: 24px;">
                  <el-form-item size="large">
                    <el-button type="primary" @click="saveForm()" v-if="SaveisShow">保存</el-button>
                    <el-button type="primary" @click="submitForm(index)">提交</el-button>
                    <el-button @click="resetForm(index)" >重置</el-button>
                  </el-form-item>
                </el-col>
              </el-form>
            </el-row>
          </div>
        </el-collapse-item>




      </el-collapse>
    </div>

    <div class="float-tool-label" ref="label" v-show="pathologyNumber">
      {{ pathologyNumber }}
    </div>

    <div class="float-preview" ref="preview">
       <Swiper
        ref="swiperRef"
        :pagination='{
          "dynamicBullets": true,
        }'
        :options="swiperOption"
        class="mySwiper"
        @click-slide="handleClickSlide"
        @slideChange="handleClickSlide"
       >
           <Swiper-slide  v-for="url in this.PrewUrl"
           >
             <el-image :src="url" :class="{ 'image-item': true }" v-if="url"
             />
           </Swiper-slide>
         <div class="swiper-pagination" slot="pagination"></div>
         <div class="swiper-button-prev" slot="button-prev"></div>
         <div class="swiper-button-next" slot="button-next"></div>
       </Swiper>

     </div>
  </div>


</template>

<script>

import { Viewer } from 'openseadragon';
import { Openseadragon } from 'openseadragon'
import './lib/index.js';
import { ShapeNames } from './lib/index.js';
import SelectInput from '@/views/ai/SelectInputComponent'
import { ColorChange } from './drawer/draw-shape.js'
import axios from 'axios'
import {RectShape} from './lib/index.js'
import {PolygonShape} from './lib/index.js'
import ColorBlock from '@/views/ai/ColorBlock'
import 'fabric';
import '@/plugins/openseadragon-fabricjs-overlay.js';

import { Swiper, SwiperSlide } from 'vue-awesome-swiper'
import 'swiper/css/swiper.css'
import { getAnnotation, saveAnnotation,getSlice } from '@/api/annotation/annotation'
import $ from 'jquery'
import { getPatient } from '@/api/patient/patient'

var AnnotationDtoList=[];
var annotationDtoList=[];
var SlideUrl="";
var delAnnotationList=[];

const subtypeList = [
  {
    value: '经典型',
  },
  {
    value: '浸润性滤泡型',
  },
  {
    value: '弥漫硬化型',
  },
  {
    value: '高细胞变型',
  },
  {
    value: '柱状细胞变型',
  },
  {
    value: '实性/小梁状变型',
  },
  {
    value: 'Warthin瘤样变型',
  },
  {
    value: '嗜酸细胞型',
  },
  {
    value: '靴钉样细胞变型',
  },
  {
    value: '梭形细胞变型',
  },
  {
    value: '透明细胞变型',
  },
]

const STROKE_WIDTH = 5;

const COLOR = [
  {id:1,label:"red",desc:"Tumor"},
  {id:2,label:"green",desc:"Stroma"},
  {id:3,label:"purple",desc:"ImmuneCells"},
  {id:4,label:"black",desc:"Necrosis"},
  {id:5,label:"yellow",desc:"Other"},
  {id:6,label:"blue",desc:"Region"},
  {id:7,label:"grey",desc:"Ignore"},
  {id:8,label:"pink",desc:"Positive"},
  {id:9,label:"brown",desc:"Negative"},
  {id:10,label:"chartreuse ",desc:"Negative"},
  {id:11,label:"fuchsia",desc:"Negative"},
  {id:12,label:"khaki",desc:"Negative"},
];

export default {
  name: "AI",
  components: {
    Swiper,
    SwiperSlide,
    SelectInput,
    ColorBlock
  },
  data() {
    return {
      pathologyNumber: '',
      visibleArr: [0],
      oldValue:"",
      dialogVisible: false,
      isDisable1:true,
      isDisable2:true,
      SaveisShow:true,
      anaAnnotations:[],
      firgureValue: 'rectangle',
      selectMode: 'OSD',
      isload1:true,
      SlideUrl:[],
      PrewUrl:[],
      SlideNum:0,
      SectionId:0,    //这个变量用于表示当前是第几张切片，从0开始
      SectionIds:[],
      PatientId:0,
      activeNames: ['overview', 'tool', 'form'],
      isActive0:true,
      isActive1:false,
      CurrentProblem:0,

      ZoomValue:0,
      isShow1:false,
      isShow2:false,
      Control:"",
      curveflag:false,
      arrow: "",
      line: "",
      rectangle: "",
      circle: "",
      ellipse: "",
      curve:"",
      text: "",
      isDown: "",
      textboxPreview: "",
      origX: "",
      origY: "",

      currentAnnotationType: "rectangle", //stores the type of the current annotation being drawn so we know which variable (arrow/line/rectangle/ellipse/text etc) to serialize on mouse:up

      overlay: "",

      /* Store imageJson locally */
      imageJson: "",

      /*
      Stores annotation [primary key] to [annotation json] mappings for all annotations currently drawn on the canvas {pk: annotation json}
      Used to check if an annotation is on the canvas to prevent duplicate loadAnnotations() calls from the user
      */
      annotationsDict: {},

      /* the mouse can be in 3 modes:
       1.) OSD (for interaction w/ OSD viewer, drag/scroll/zoom around the map
       2.) addAnnotation (disable OSD mode and enable click/drag on fabricJS canvas to draw an annotation)
       3.) editAnnotation (disable OSD mode and allow editing of existing annotations (but do not draw onclicK)
       getters and setters are below
       */
      mouseMode: "OSD",

      /* Stores whether the image annotation toolbar is currently hidden or not. Can be visible/invisible*/
      imageAnnotationToolbarStatus: "invisible",

      /*
      Annotation type we draw on canvas on click (arrow on default), changed by #annotationType radio menu
      */
      annotationType: "rectangle",

      /*
      Default annotation color to draw annotations in
      */
      currentAnnotationColor: "red",

      /*
      Default annotation size
      */
      currentAnnotationSize: "medium",

      /*
      Dictionary of different annotation sizes. Stroke is the stroke size used for non-arrow shapes. Arrow size is controlled by headlen.
      TODO: add font sizes
      */
      annotationSizes: {
        "small": {
          "stroke": STROKE_WIDTH,
          "arrow": 50
        },
        "medium": {
          "stroke": STROKE_WIDTH,
          "arrow": 75
        },
        "large": {
          "stroke": STROKE_WIDTH,
          "arrow": 100
        },
      },

      /*
      Global setting to show/hide toolbar on default
      */
      showToolbar: "false",

      /*
      Global setting to show/hide annotations on default
      */
      showAnnotations: "true",
      polygonMode: true,
      pointArray: new Array(),
      lineArray: new Array(),
      activeLine: null,
      swiperOption: {
        slidesPerView: 3,
        centeredSlides: true,
        spaceBetween: 30,
        pagination: {
          el: '.swiper-pagination',
          type: 'fraction',
          clickable: true
        },
        navigation: {
          nextEl: '.swiper-button-next',
          prevEl: '.swiper-button-prev'
        },
        on: {
          // slideChangeTransitionEnd: function (idx) {
          //   console.log(idx); //切换结束时，告诉我现在是第几个slide
          // },
        },
      },
      isFullPage:false,
      index: 0,
      activeIndex1:null,
      activeIndex2:null,
      activeIndex3:null,
      value:{id:1,label:"red",desc:"Tumor"},
      value1:{id:1,label:"x1",desc:1},
      options:[
        {id:1,label:"red",desc:"Tumor"},
        {id:2,label:"green",desc:"Stroma"},
        {id:3,label:"purple",desc:"ImmuneCells"},
        {id:4,label:"black",desc:"Necrosis"},
        {id:5,label:"yellow",desc:"Other"},
        {id:6,label:"blue",desc:"Region"},
        {id:7,label:"grey",desc:"Ignore"},
        {id:8,label:"pink",desc:"Positive"},
        {id:9,label:"brown",desc:"Negative"},
      ],
      options1:[
        {id:1,label:"x1",desc:1},
        {id:2,label:"x2.5",desc:2.5},
        {id:3,label:"x5",desc:5},
        {id:4,label:"x10",desc:10},
        {id:5,label:"x20",desc:20},
        {id:6,label:"x40",desc:40},
        {id:7,label:"x80",desc:80},
      ],
      preImg1: require("../../assets/preview_image/1.png"),
      preImg2:require("@/assets/preview_image/2.png"),
      preImg3:require("@/assets/preview_image/3.png"),
      // SlideUrl: "https://openseadragon.github.io/example-images/highsmith/highsmith.dzi",
      forms:[
        {
          isShow:true,
          highCell: '',
        },
        {
          isShow:false,
          highCell: '',

        },{
          isShow: false,
          highCell: '',
        },
      ],
      rules:{
        IfCancer: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
        bootnailShape: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
        bootnailShapeInput: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
        highCell: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
        highCellInput: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
        columnarCell: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
        columnarCellInput: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
        solidCell: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
        solidCellInput: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
        risk: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
        diameter: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
        subtype: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
        cancerFoci: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
        cancerFociInput: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
        position: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
        size: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
        maxDiameter: [
          {
            required: true,
            message: '请填写必填项',
            trigger: 'change'
          },
        ],
      },
      Options:{
        TypeOptions: [{
          "label": "有",
          "value": 1
        }, {
          "label": "无",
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
        focusOptions:[{
          "label":"单灶",
          "value":2,
        },{
          "label":"多灶",
          "value":1,
        },
        ],
      },

    };
  },
  watch:{
    // oldValue(newval){
    //   console.log("new,",newval);
    // },
    value1(newvalue,oldvalue){
      if(newvalue!=oldvalue)
      {
        this.Zoom(newvalue.desc);
        this.ZoomValue=newvalue.desc*100/80;
      }
    },
    value(newvalue,oldvalue) {
      if (newvalue != oldvalue)
        this.ColorChange1(newvalue.label);
    },
    ZoomValue(newvalue,oldvalue){
      if(newvalue!=oldvalue)
      {
        let newvalue1=Number(newvalue);
        newvalue1=parseFloat(newvalue1);
        newvalue1=newvalue1*80/100+0.3;
        this.Zoom(newvalue1);
      }
    },
    // rectangle(newobj,oldobj){
    //   var pointerOnMouseUp = that.overlay.fabricCanvas().getPointer(event.e);
    //   // if(that.annotationType=="curve")
    //   //   that.StopCurve(that.overlay);
    //
    //   // save annotation to database
    //   // if(that.currentAnnotationType!=undefined)
    //   //   console.log(that.currentAnnotationType);
    //   this.createNewSerialization(newobj, pointerOnMouseUp.x, pointerOnMouseUp.y);
    //
    //   // Set fabric interactivity to false
    //   this.setFabricCanvasInteractivity(false);
    // }
  },

  mounted() {
    const viewer = new Viewer({
	    id: 'target',
      prefixUrl: "",
      tileSources: SlideUrl,
      showNavigator: true,
      navigatorId: "overview-container",
      showFullPageControl:true,
      gestureSettingsMouse: {
        clickToZoom: false,
      },
      navImages:{
        fullpage:{
          REST:require("@/assets/seadragon_images/fullpage_rest.png"),
          GROUP:require("@/assets/seadragon_images/fullpage_grouphover.png"),
          HOVER:require("@/assets/seadragon_images/fullpage_hover.png"),
          DOWN:require("@/assets/seadragon_images/fullpage_pressed.png"),
        },
        zoomIn:{
          REST:require("@/assets/seadragon_images/zoomin_rest.png"),
          GROUP:require("@/assets/seadragon_images/zoomin_grouphover.png"),
          HOVER:require("@/assets/seadragon_images/zoomin_hover.png"),
          DOWN:require("@/assets/seadragon_images/zoomin_pressed.png"),
        },
        zoomOut:{
          REST:require("@/assets/seadragon_images/zoomout_rest.png"),
          GROUP:require("@/assets/seadragon_images/zoomout_grouphover.png"),
          HOVER:require("@/assets/seadragon_images/zoomout_hover.png"),
          DOWN:require("@/assets/seadragon_images/zoomout_pressed.png"),
        },
        home:{
          REST:require("@/assets/seadragon_images/home_rest.png"),
          GROUP:require("@/assets/seadragon_images/home_grouphover.png"),
          HOVER:require("@/assets/seadragon_images/home_hover.png"),
          DOWN:require("@/assets/seadragon_images/home_pressed.png"),
        }
      },
    })
    //关闭单击，增加全屏
    viewer.addHandler('canvas-click', function(event) {
      // event.preventDefaultAction = true;
    });

    viewer.canvas.parentNode.appendChild(this.$refs.table)
    viewer.canvas.parentNode.appendChild(this.$refs.label)


    var options = {
      scale: 1000
    }
    this.viewer = viewer;
    // console.log("11"+options);
    var overlay = this.viewer.fabricjsOverlay(options);


    var that=this;
    function setMouseMode(mode) {
      switch (mode) {
        case "OSD":
          that.mouseMode = "OSD";
          that.deselectFabricObjects();
          that.setFabricCanvasInteractivity(false);
          that.viewer.setMouseNavEnabled(true);
          break;
        case "addAnnotation":
          that.mouseMode = "addAnnotation";
          that.deselectFabricObjects();
          that.setFabricCanvasInteractivity(false);
          that.viewer.setMouseNavEnabled(false);
          break;
        case "editAnnotation":
          that.mouseMode = "editAnnotation";
          that.setFabricCanvasInteractivity(true);
          that.viewer.setMouseNavEnabled(false);
          break;
        default:
          console.log(mode);
          throw "Tried to set invalid mouse mode";
      }
    }

    //绘制简单图形部分,W
    this.annotationsDict = {};
    overlay = this.viewer.fabricjsOverlay(options);
    // console.info(overlay.fabricCanvas());
    this.overlay=overlay;
    this.currentAnnotationType = "rectangle";
    this.annotationType = "rectangle";
    this.currentAnnotationColor = "red";
    this.imageAnnotationToolbarStatus = "invisible";
    this.mouseMode = "OSD";
    setMouseMode(this.mouseMode);

    if(this.showAnnotations == "false") { // This code is duplicated in the getAnnotations callback to deal with async
      console.log("activated almonds");
      $("#off").click();
      this.turnAnnotationsOnOff("off");
    }
    /* Update the currentAnnotationSize radio menubar to have the correct annotationSize selected */
    if(this.currentAnnotationSize == "small") {
      $("#small").click();
    }else if(this.currentAnnotationSize == "medium"){
      $("#medium").click();
    }else{
      $("#large").click();
    }

    that=this;
    overlay.fabricCanvas().on('mouse:move', function(o) {
      if (that.annotationType == 'polygon') {
        that.updatePolygon(o);
        return;
      }
      if (!that.isDown) return;
      var pointer = that.overlay.fabricCanvas().getPointer(o.e);
      switch (that.annotationType) {
        case "rectangle":
          that.updateRectangleWidth(pointer.x, pointer.y);
          break;
        case "ellipse":
          that.updateEllipse(pointer.x, pointer.y);
          break;
        case "freedrawing":
          that.updatePath(pointer);
          break;
        case "polygon":
          that.updatePolygon(o);
          break;
        default:
          console.log("That shouldn't have happened :( Undefined annotationType");
          console.log("The undefined type entered is: " + that.annotationType);
          throw new Error("Tried to switch to an undefined annotationType");
      }
      that.overlay.fabricCanvas().requestRenderAll();
    });

    that=this;

    overlay.fabricCanvas().on('mouse:down', function (o) {
      setMouseMode(that.mouseMode);
      if (that.mouseMode == "addAnnotation") {
        that.isDown = true;

        var pointer = that.overlay.fabricCanvas().getPointer(o.e);
        that.origX = pointer.x;
        that.origY = pointer.y;
        switch (that.annotationType) {
          case "rectangle":
            overlay.fabricCanvas().isDrawingMode = false;
            that.initializeRectangle(pointer.x, pointer.y);
            break;
          case "ellipse":
            overlay.fabricCanvas().isDrawingMode = false;
            that.initializeEllipse(pointer.x, pointer.y);
            break;
          case "freedrawing":
            overlay.fabricCanvas().isDrawingMode = true;
            that.initializePath(pointer);
            break;
          case "polygon":
            overlay.fabricCanvas().isDrawingMode = false;
            that.polygonMode=true;
            that.drawPolygon(o);
            break;
          default:
            console.log("That shouldn't have happened :( Undefined annotationType");
            console.log("The undefined type entered is: " + that.annotationType);
            throw new Error("Tried to switch to an undefined annotationType");
        }
      }
    });
    /*
       mouse:up event listener
       If we are in addAnnotation mode and the mouse is lifted, save the currentAnnotationShape to Django
       */
    overlay.fabricCanvas().on('mouse:up', function (o) {
      if(that.mouseMode == "addAnnotation" && that.currentAnnotationType!==undefined) {
        // console.log("current,",that.currentAnnotationType);
        let flag=false;
        $.each(annotationDtoList,function(index,item){
          // console.log("item,",item);

          if(item.id==that.currentAnnotationType.id) {
            flag=true;
            return;
          }
        })
        if(flag==true)
          return
        var pointerOnMouseUp = that.overlay.fabricCanvas().getPointer(event.e);
        // if(that.annotationType=="curve")
        //   that.StopCurve(that.overlay);

        // save annotation to database
        // if(that.currentAnnotationType!=undefined)
        //   console.log(that.currentAnnotationType);
        that.createNewSerialization(that.currentAnnotationType, pointerOnMouseUp.x, pointerOnMouseUp.y);

        // Set fabric interactivity to false
        that.setFabricCanvasInteractivity(false);


      }
      that.isDown = false;
    });
    // Update the database entry of any modified object
    overlay.fabricCanvas().on('object:modified', function () {
      that.updateSerialization(that.overlay.fabricCanvas().getActiveObject());
    });

    const canvas = overlay.fabricCanvas();

    overlay.fabricCanvas().on('before:path:created', (opt) => {
      console.log('path create')
      var path = opt.path;
      var pathInfo = fabric.util.getPathSegmentsInfo(path.path);
      path.segmentsInfo = pathInfo;
      var pathLength = pathInfo[pathInfo.length - 1].length;
      console.log(path)
      // var text = 'This is a demo of text on a path. This text should be small enough to fit in what you drawn.';
      // var fontSize = 2.5 * pathLength / text.length;
      // var text = new fabric.Text(text, { fontSize: fontSize, path: path, top: path.top, left: path.left });
      // canvas.add(text);
      var pathData = path.path;
      const id=this.generateUniqueId();
      console.log(path)
      const p = pathData.map(item => (
        {
          x: item[1],
          y: item[2],
        }
      ));
      // 2. 使用路径数据创建一个新的 Polyline 对象
      var polyline = new fabric.Polyline(p, {
        id,
        strokeWidth: this.getStrokeWidth(),
        stroke: this.currentAnnotationColor,
        originStrokeWidth: STROKE_WIDTH,
        fill: '',
        type:"polyline",
        noScaleCache: true,
        objectCaching: false,
        hasControls: true,
        strokeUniform: true,
        lockRotation: true,
        hasBorders: true,
        Zoom: this.viewer.viewport.getZoom(),
      });

      // 拖动的控制 预留
      // var lastControl = polyline.points.length - 1;
      // polyline.cornerStyle = 'rect';
      // polyline.cornerColor = '#1890ff';
      // var that=this;
      // polyline.hasBorders = false;
      // polyline.controls = polyline.points.reduce(function(acc, point, index) {
      //   acc['p' + index] = new fabric.Control({
      //     // positionHandler: that.polylinePositionHandler.bind(this),
      //     positionHandler: function(dim, finalMatrix, fabricObject) {
      //       var x = (fabricObject.points[this.pointIndex].x - fabricObject.pathOffset.x),
      //         y = (fabricObject.points[this.pointIndex].y - fabricObject.pathOffset.y);
      //       return fabric.util.transformPoint(
      //         { x: x, y: y },
      //         fabric.util.multiplyTransformMatrices(
      //           fabricObject.canvas.viewportTransform,
      //           fabricObject.calcTransformMatrix()
      //         )
      //       );
      //     },
      //     actionHandler: that.anchorWrapper(index > 0 ? index - 1 : lastControl, that.actionHandler),
      //     actionName: 'modifyPolygon',
      //     pointIndex: index
      //   });
      //   that.Control=acc;
      //   return acc;
      // }, { });

      canvas.add(polyline);
      canvas.requestRenderAll();
      this.currentAnnotationType = polyline

    });
    canvas.on('path:created', function(opt) {
      canvas.remove(opt.path);
    })

    //获取数据回显
    //从url获取病人的id，切片的id
      // GetId:()=>{
      //   return this.$router.params.id
      // }
    const PatientId=this.$route.params.id;
    // console.log(this.$router.app._uid)
    this.PatientId=PatientId
    // console.log(this.$route)
    //获取详细信息
    getPatient(PatientId).then(response=>{
      this.pathologyNumber = response.data.pathologyNumber;
      let state=response.data.annotationState;
      if(state=="1"||state=="3")
        this.SaveisShow=false;
    })
      .catch(error=>{

        console.log("患者信息获取错误"+error);
      })

    //获取切片原图和缩略图url,获取表格信息和标注信息
    const Prew=[]
    const Slide=[]
    var FormList=[]

    getSlice({
      patientId: PatientId,
    })
      .then(response=>{
        this.SlideNum=0
        for(let item in response.data){
          // console.log(response.data[this.SlideNum])
          item=response.data[this.SlideNum]
          //获取切片的id
          this.SectionIds.push(item.id);

          if(SlideUrl=="")
          {
            SlideUrl=item.url;
            console.log(SlideUrl)
            this.viewer.open(SlideUrl);
            this.isload1=false;
          }
          // this.SlideUrl[this.SlideNum]=item.url;
          // this.PrewUrl[this.SlideNum]=item.thumbUrl;
          Slide.push(item.url);
          Prew.push(item.thumbUrl);
          //表格的回显
          let Form={
            isShow:false,
            SliceType:undefined,
            IfCancer:undefined,
            highCell: undefined,
          };
          if(item.anaFormList.length!==0){
            // console.log(item.anaFormList[item.anaFormList.length-1].jsonData);
            Form=JSON.parse(item.anaFormList[item.anaFormList.length-1].jsonData);
            // Form.SliceType=Form1.SliceType;
            // Form.IfCancer=Form1.IfCancer;
            if(this.SlideNum==0)
              Form.isShow=true;
          }
          else{
            if(this.SlideNum==0)
              Form.isShow=true;
          }
          // console.log(Form);
          FormList.push(Form)
          this.oldValue=FormList[0].SliceType;
          this.SlideNum+=1;
        }
        $.each(response.data,function(index,item){
          // 标注的回显，获取AnnotationList,updateCanvas
          // console.log("标注")
          // console.log(getAnnotation(PatientId));

          // 将后台字段修改为前端所需要的字段
          item.anaAnnotations.forEach(i => {
            i.anaPointDtos = i.anaPointList
            delete i.anaPointList
          })
          if(index==0)
            annotationDtoList=item.anaAnnotations;
          AnnotationDtoList[index]=item.anaAnnotations;
        })

        this.UpdateCanvas();
        this.updateSelect();
      })
      .catch(err=>{
        console.log(err)
      })
    this.isload1=false;
    this.PrewUrl=Prew;
    this.SlideUrl=Slide;
    this.forms=FormList;
    this.anaAnnotations=AnnotationDtoList;


  },
  methods: {
    tissueSegmentation(){
      if(this.tissueSwitch==true)
      {
        this.tissueSwitch=false;
        this.opacityShow=false;
        this.overlay.fabricCanvas().clear();
        return;
      }
      const tissueDelay = () =>{
        this.loadTissue=false;
        this.opacityShow=true;
        this.tissueSwitch=true;
        const canvas = this.overlay.fabricCanvas();
        // 初始化图片对象
        // const imageUrl = 'https://pic2.imgdb.cn/item/64643bcb0d2dde57771d9ba9.png'; // 你的图片 URL
        const imageUrl = require("../../assets/pic/segmented_image1.png"); // 你的图片 URL
        let Zoom=this.viewer.viewport.getZoom();
        // let img = new Image();
        let width = this.viewer.source.width;
        let height = this.viewer.source.height;
        console.log(width,height);
        // img.src = imageUrl;
        let that=this;
        fabric.Image.fromURL(imageUrl, function (img) {
          const desiredWidth = width;
          const desiredHeight = height;
          const originalWidth = img.width;
          const originalHeight = img.height;
          const scaleFactor = Math.min(desiredWidth / originalWidth, desiredHeight / originalHeight);

          img.set({
            scaleX: scaleFactor,
            scaleY: scaleFactor,
            opacity:0.6,
          });

          // canvas.add(img);
          canvas.setBackgroundImage(img);
          canvas.renderAll();
        });
        this.overlay.fabricCanvas().requestRenderAll();
      }


      this.loadTissue=true;
      let delayTime = 11000;
      if(this.PatientId!==2)
        delayTime = 110000;
      setTimeout(tissueDelay,1000);
      const addImage=(imgUrl,col,row) =>{
        let that = this;
        fabric.Image.fromURL(imgUrl,(img1) => {
          const desiredWidth = width;
          const desiredHeight = height;
          const originalWidth = img1.width;
          const originalHeight = img1.height;
          const scaleFactor = Math.min(desiredWidth / originalWidth, desiredHeight / originalHeight);
          const tileBounds = TileSource.getTileBounds(level,col,row);
          const imageBounds = viewer.viewport.viewportToImageRectangle(tileBounds);
          // console.log(imageBounds);
          let tileX1 = imageBounds.x;
          let tileY1 = imageBounds.y;
          let acoords ={
            bl :{x:tileX1,y:tileY1+1024},
            tl :{x:tileX1,y:tileY1},
            br :{x:tileX1+1024,y:tileY1+1024},
            tr :{x:tileX1+1024,y:tileY1},
          };

          img1.set({
            left:tileX1,
            top:tileY1,
            width:width ,
            height:height,
            scaleX: 2,
            scaleY: 2,
            lockScalingFlip:true,
            minScaleLimit:0.025,
            overlayVpt:false,   //不受视口变换的影响
            opacity:0.7,
            selectable:false,

          });
          img1.aCoords = acoords;
          img1.aCoord = acoords;
          img1.overlayVpt = false;
          // console.log(img1);
          this.image = img1;
          this.overlay.fabricCanvas().add(this.image);
          // console.log(that.overlay.fabricCanvas().getObjects())
          // img1.sendToBack();
          // canvas.setBackgroundImage(img1,canvas.renderAll.bind(canvas));
          this.overlay.fabricCanvas().requestRenderAll();
          this.overlay.fabricCanvas().renderAll();

        })
        // console.log(this.overlay.fabricCanvas().getObjects());
        // this.overlay.fabricCanvas().requestRenderAll();
      }


      // img.onload = function() {
      //   const desiredWidth = width;
      //   const desiredHeight = height;
      //   const originalWidth = img.width;
      //   const originalHeight = img.height;
      //   const scaleFactor = Math.min(desiredWidth / originalWidth, desiredHeight / originalHeight);
      //
      //   img.set({
      //     scaleX: scaleFactor,
      //     scaleY: scaleFactor,
      //   });
      //   var fabricImage = new fabric.Image(img,{
      //     left: 0,
      //     top: 0,
      //     selectable: false, // 设置为false，避免图片被选中
      //   });
      //
      //   that.fabricImage = fabricImage;
      //   canvas.add(that.fabricImage);
      //   // fabricImage.width=width;
      //   // fabricImage.height=height;
      // };



    },

    cellSegmentation()  {
      if(this.cellSwitch==true)
      {
        this.cellSwitch=false;
        this.opacityShow=false;
        this.overlay.fabricCanvas().clear();
        return;
      }
      this.cellSwitch=true;
      let viewport = this.viewer.viewport;
      let viewer = this.viewer;
      const tile = viewer.world.getItemAt(0);
      let TileSource = tile.source;
      // console.log(tile);
      // console.log(TileSource);
      let level = 16;
      let num = TileSource.getNumTiles(16); //得到level16下的x和y方向的tile数量
      let containWidth = TileSource.width;
      let containHeight = TileSource.height;
      // console.log(num);
      console.log(containWidth,containHeight);
      // let width = TileSource.getTileWidth(16) * 2;
      // let height = TileSource.getTileHeight(16) * 2;
      let width = TileSource.getTileWidth(16) *2;
      let height = TileSource.getTileHeight(16) *2;
      // console.log(width,height);
      const tileBounds = TileSource.getTileBounds(level,44,65);
      const imageBounds = viewer.viewport.viewportToImageRectangle(tileBounds);
      // console.log(imageBounds);
      let tileX1 = imageBounds.x;
      let tileY1 = imageBounds.y;

      let Point = new OpenSeadragon.Rect(tileBounds.x, tileBounds.y);


      let img1Url = require("../../assets/pic/42_64.png")
      let img2Url = require("../../assets/pic/42_65.png")
      let img3Url = require("../../assets/pic/43_64.png")
      let img4Url = require("../../assets/pic/43_65.png")
      let img5Url = require("../../assets/pic/44_64.png")
      let img6Url = require("../../assets/pic/44_65.png")
      let img7Url = require("../../assets/pic/tuli_cell.png")
      // let img1 = new Image();
      // img1.src = img1Url;
      // let that = this;
      let canvas = this.overlay.fabricCanvas();
      //Image方法

      const addImage=(imgUrl,col,row) =>{
        let that = this;
        fabric.Image.fromURL(imgUrl,(img1) => {
          const desiredWidth = width;
          const desiredHeight = height;
          const originalWidth = img1.width;
          const originalHeight = img1.height;
          const scaleFactor = Math.min(desiredWidth / originalWidth, desiredHeight / originalHeight);
          const tileBounds = TileSource.getTileBounds(level,col,row);
          const imageBounds = viewer.viewport.viewportToImageRectangle(tileBounds);
          // console.log(imageBounds);
          let tileX1 = imageBounds.x;
          let tileY1 = imageBounds.y;
          let acoords ={
            bl :{x:tileX1,y:tileY1+1024},
            tl :{x:tileX1,y:tileY1},
            br :{x:tileX1+1024,y:tileY1+1024},
            tr :{x:tileX1+1024,y:tileY1},
          };
          let opacity = 0.4;
          if(imgUrl == img7Url)
            opacity = 0.7

          img1.set({
            left:tileX1,
            top:tileY1,
            width:width ,
            height:height,
            scaleX: 2,
            scaleY: 2,
            lockScalingFlip:true,
            minScaleLimit:0.025,
            overlayVpt:false,   //不受视口变换的影响
            opacity:opacity,
            selectable:false,

          });
          img1.aCoords = acoords;
          img1.aCoord = acoords;
          img1.overlayVpt = false;
          // console.log(img1);
          this.image = img1;
          this.overlay.fabricCanvas().add(this.image);
          // console.log(that.overlay.fabricCanvas().getObjects())
          // img1.sendToBack();
          // canvas.setBackgroundImage(img1,canvas.renderAll.bind(canvas));
          this.overlay.fabricCanvas().requestRenderAll();
          this.overlay.fabricCanvas().renderAll();

        })
        // console.log(this.overlay.fabricCanvas().getObjects());
        // this.overlay.fabricCanvas().requestRenderAll();
      }
      this.loadTissue=true;
      let that = this;
      setTimeout(function (){
        that.loadTissue=false;
        viewer.viewport.panTo(Point);
        viewer.viewport.zoomTo(20);
        setTimeout(addImage(img1Url,42,64),100);
        setTimeout(addImage(img2Url,42,65),100);
        setTimeout(addImage(img3Url,43,64),100);
        setTimeout(addImage(img4Url,43,65),100);
        setTimeout(addImage(img5Url,44,64),100);
        setTimeout(addImage(img6Url,44,65),100);
        setTimeout(addImage(img7Url,45,65),100);
      },4000);







    },
    exportReport(){
      window.open("https://maifile.cn/est/d3166843916251/pdf");
      // let pdf = require('../../assets/pic/患者分类报告.pdf')
      // window.open(pdf)

    },
    createFilter(queryString) {
      return (restaurant) => {
        return (restaurant.value.toLowerCase().indexOf(queryString.toLowerCase()) === 0);
      };
    },
    querySearch(queryString, cb) {
      var results = queryString ? subtypeList.filter(this.createFilter(queryString)) : subtypeList;
      // 调用 callback 返回建议列表的数据
      cb(results);
    },
    setVisibile (index) {
      const i = this.visibleArr.findIndex(item => item == index );
      if (i == -1) {
        this.visibleArr = [...this.visibleArr].concat(index)
      } else {
        this.visibleArr.splice(i, 1)
        this.visibleArr = [...this.visibleArr]
      }
      this.UpdateCanvas();
    },
    confirmDelete() {
      this.dialogVisible = false;
      this._deleteAllAnnotations();
      this.updateSelect();
    },
    handleCancel(){
      // console.log("oldval,",this.oldValue)
      this.dialogVisible=false;
      let key=Object.keys(this.forms[this.SectionId]);
      let t=key[this.CurrentProblem+1];
      this.forms[this.SectionId][t]=this.oldValue;
    },
    updateSelect(){
      let key=Object.keys(this.forms[this.SectionId]);
      let t=key[this.CurrentProblem+1];
      let val=this.forms[this.SectionId][t];
      // console.log("val: ",val);
      if(val=="1")
      {
        this.isDisable1=false;
        this.isDisable2=false;
      }
      else if(val=="2")
      {
        // this.isShow1=false;
        // this.isShow2=false;
        // this.mouseMode = "OSD";
        // this.setFabricCanvasInteractivity(false);
        // this.deselectFabricObjects();
        // this.viewer.setMouseNavEnabled(true);
        this.isDisable1=true;
        this.isDisable2=true;
      }
      else{
        this.isDisable1=false;
        this.isDisable2=false;
      }
    },
    handleChange(event){
      let val=event.target.value
      if(val=="1")
      {
        this.isDisable1=false;
        this.isDisable2=false;

      }
      else if(val=="2")
      {
        if (annotationDtoList.length > 0 && annotationDtoList.findIndex(item => item.questionType == this.CurrentProblem) != -1) {
          this.dialogVisible=true;
        }
      }
      else{
        this.isDisable1=false;
        this.isDisable2=false;
      }
    },
    handleClose(done) {
      this.$confirm('确认关闭？')
        .then(_ => {
          done();
        })
        .catch(_ => {});
    },
    UpdateCanvas() {
      // let k = this.CurrentProblem;

      //删除所有图形，渲染当前问题的图形
      let canvas=this.overlay.fabricCanvas();
      canvas.clear();
      for(let i=0;i<annotationDtoList.length;i++){
        let item = annotationDtoList[i];
        if(this.visibleArr.includes(+item.questionType))
        {
          // canvas.add(Obj);
          this.addAnnotationToCanvas(item)
        }
      }
      canvas.requestRenderAll();
    },
    handleFigureChange(val) {
      this.setAnnotationType(val)
    },
    checkIsFreeDrawing () {
      if(this.annotationType=="freedrawing")
      {
        this.initializePath();
      } else {
        this.overlay.fabricCanvas().isDrawingMode = false;
      }
    },
    selectChange (val) {
      this.setMouseMode(val)
    },
    getStrokeWidth() {
      var canvas = this.overlay.fabricCanvas();
      const strokeWidth = STROKE_WIDTH / canvas.getZoom()
      return strokeWidth
    },
    getRadius () {
      var canvas = this.overlay.fabricCanvas();
      const strokeWidth = STROKE_WIDTH / canvas.getZoom()
      return strokeWidth
    },
    SetProblem(val){
      if (val == this.CurrentProblem) {
        // 同一个问题的重复选中
        return
      }
      // 设置不同问题不同颜色
      this.currentAnnotationColor = COLOR[val].label
      // 删除上一个问题的可见标注
      this.forceDeleteVisible(this.CurrentProblem);
      this.CurrentProblem=val;
      if(val==0)
      {
        this.isActive0=true;
        this.isActive1=false;
      }
      else if(val==1)
      {
        this.isActive0=false;
        this.isActive1=true;
      }
      console.log("当前处于：问题"+val);
      let key=Object.keys(this.forms[this.SectionId]);
      let t=key[this.CurrentProblem+1];
      // console.log(this.forms[this.SectionId]);
      this.oldValue=this.forms[this.SectionId][t];
      this.forceInsertVisible(val);
      this.updateSelect();
      this.UpdateCanvas();
    },
    forceInsertVisible (index) {
      const i = this.visibleArr.findIndex(item => item == index );
      if (i == -1) {
        this.visibleArr = [...this.visibleArr].concat(index)
      }
    },
    forceDeleteVisible (index) {
      const i = this.visibleArr.findIndex(item => item == index );
      if (i != -1) {
        this.visibleArr.splice(i, 1)
        this.visibleArr = [...this.visibleArr]
      }
    },
    formatTooltip(val){
      return 0.5+val*80 / 100
    },
    setMouseMode(mode) {
      this.selectMode = mode
      switch (mode) {
        case "OSD":
          this.isShow1=false;
          this.isShow2=false;
          this.mouseMode = "OSD";
          this.setFabricCanvasInteractivity(false);
          this.deselectFabricObjects();
          this.viewer.setMouseNavEnabled(true);
          this.endDrawPath();
          break;
        case "addAnnotation":
          this.isShow1=true;
          this.isShow2=false;
          this.mouseMode = "addAnnotation";
          this.setFabricCanvasInteractivity(false);
          this.deselectFabricObjects();
          this.viewer.setMouseNavEnabled(false);
          this.checkIsFreeDrawing();
          break;
        case "editAnnotation":
          this.isShow1=false;
          this.isShow2=true;
          this.mouseMode = "editAnnotation";
          this.deselectFabricObjects();
          this.setFabricCanvasInteractivity(true);
          this.viewer.setMouseNavEnabled(false);
          this.endDrawPath();
          break;
        default:
          console.log('mounted '+mode);
          throw "Tried to set invalid mouse mode";
      }
    },
    polygonPositionHandler: function(dim, finalMatrix, fabricObject) {
      var x = (fabricObject.points[this.pointIndex].x - fabricObject.pathOffset.x),
        y = (fabricObject.points[this.pointIndex].y - fabricObject.pathOffset.y);
      return fabric.util.transformPoint(
        { x: x, y: y },
        fabric.util.multiplyTransformMatrices(
          fabricObject.canvas.viewportTransform,
          fabricObject.calcTransformMatrix()
        )
      );
    },
    anchorWrapper (anchorIndex, fn) {
      // var that=this;
      return (eventData, transform, x, y) => {
        var fabricObject = transform.target,
          absolutePoint = fabric.util.transformPoint({
            x: (fabricObject.points[anchorIndex].x - fabricObject.pathOffset.x),
            y: (fabricObject.points[anchorIndex].y - fabricObject.pathOffset.y),
          }, fabricObject.calcTransformMatrix()),
          actionPerformed = fn(eventData, transform, x, y),
          newDim = fabricObject._setPositionDimensions({}),
          polygonBaseSize = this.getObjectSizeWithStroke(fabricObject),
          newX = (fabricObject.points[anchorIndex].x - fabricObject.pathOffset.x) / polygonBaseSize.x,
          newY = (fabricObject.points[anchorIndex].y - fabricObject.pathOffset.y) / polygonBaseSize.y;
        fabricObject.setPositionByOrigin(absolutePoint, newX + 0.5, newY + 0.5);
        return actionPerformed;
      }
    },
    getObjectSizeWithStroke: function (object) {
      var stroke = new fabric.Point(
        object.strokeUniform ? 1 / object.scaleX : 1,
        object.strokeUniform ? 1 / object.scaleY : 1
      ).multiply(object.strokeWidth);
      return new fabric.Point(object.width + stroke.x, object.height + stroke.y);
    },
    actionHandler: function(eventData, transform, x, y) {
      var polygon = transform.target,
        currentControl = polygon.controls[polygon.__corner],
        mouseLocalPosition = polygon.toLocalPoint(new fabric.Point(x, y), 'center', 'center'),
        polygonBaseSize = this.getObjectSizeWithStroke(polygon),
        size = polygon._getTransformedDimensions(0, 0),
        finalPointPosition = {
          x: mouseLocalPosition.x * polygonBaseSize.x / size.x + polygon.pathOffset.x,
          y: mouseLocalPosition.y * polygonBaseSize.y / size.y + polygon.pathOffset.y
        };
      polygon.points[currentControl.pointIndex] = finalPointPosition;
      return true;
    },
    Edit: function() {
      // clone what are you copying since you
      // may want copy and paste on different moment.
      // and you do not want the changes happened
      // later to reflect on the copy.
      // canvas.setActiveObject(poly);

      //这里有bug
      var poly = this.overlay.fabricCanvas().getActiveObject();
      if (!poly) {
        return
      }
      poly.edit = !poly.edit;
      if (poly.edit) {
        var lastControl = poly.points.length - 1;
        poly.cornerStyle = 'rect';
        poly.cornerSize = 10;
        poly.cornerColor = '#1890ff';
        poly.transparentCorners = false;
        var that=this;
        poly.controls = poly.points.reduce(function(acc, point, index) {
          acc['p' + index] = new fabric.Control({
            // positionHandler: that.polygonPositionHandler.bind(this),
            positionHandler: function(dim, finalMatrix, fabricObject) {
              var x = (fabricObject.points[this.pointIndex].x - fabricObject.pathOffset.x),
                y = (fabricObject.points[this.pointIndex].y - fabricObject.pathOffset.y);
              return fabric.util.transformPoint(
                { x: x, y: y },
                fabric.util.multiplyTransformMatrices(
                  fabricObject.canvas.viewportTransform,
                  fabricObject.calcTransformMatrix()
                )
              );
            },
            actionHandler: that.anchorWrapper(index > 0 ? index - 1 : lastControl, that.actionHandler),
            actionName: 'modifyPolygon',
            pointIndex: index
          });
          that.Control=acc;
          return acc;
        }, { });
      } else {
        poly.cornerColor = 'blue';
        poly.cornerStyle = 'rect';
        poly.controls = fabric.Object.prototype.controls;
      }
      poly.hasBorders = !poly.edit;
      this.overlay.fabricCanvas().requestRenderAll();
    },
    updatePolygon: function(options) {
      var canvas = this.overlay.fabricCanvas();
      if(this.activeLine && this.activeLine.class == "line"){
        var pointer = canvas.getPointer(options.e);
        this.activeLine.set({ x2: pointer.x, y2: pointer.y });

        var points = this.activeShape.get("points");
        points[this.pointArray.length] = {
          x:pointer.x,
          y:pointer.y
        }
        this.activeShape.set({
          points: points
        });
        canvas.requestRenderAll();
      }
      canvas.requestRenderAll();
    },
    drawPolygon: function(options) {
      if(options.target && this.pointArray[0] && options.target.id == this.pointArray[0].id){ //最后生成多边形
        this.generatePolygon(this.pointArray);
      }
      if(this.polygonMode){   //增加多边形的点
        this.addPoint(options);
      }
      // else{
        // this.polygonMode=true;
      // }
      this.currentAnnotationType = this.polygon;
    },
    generatePolygon : function(pointArray){
      var canvas = this.overlay.fabricCanvas();
      var points = new Array();
      $.each(pointArray,function(index,point){
        points.push({
          x:point.left,
          y:point.top
        });
        canvas.remove(point);
      });
      $.each(this.lineArray,function(index,line){
        canvas.remove(line);
      });
      canvas.remove(this.activeShape).remove(this.activeLine);
      const id=this.generateUniqueId();
      var polygon = new fabric.Polygon(points,{
        stroke:this.currentAnnotationColor,
        strokeWidth: this.getStrokeWidth(),
        originStrokeWidth: STROKE_WIDTH,
        fill: '',
        opacity: 1,
        type:"polygon",
        id:id,
        noScaleCache: true,
        objectCaching: false,
        hasControls: true,
        transparentCorners: false,
        strokeUniform: true,
        lockRotation: true,
        hasBorders: true,
        Zoom: this.viewer.viewport.getZoom(),
      });
      this.polygon = polygon;
      var lastControl = polygon.points.length - 1;
      polygon.cornerStyle = 'rect';
      polygon.cornerSize = 10;
      polygon.cornerColor = '#1890ff';
      polygon.transparentCorners = true;
      var that=this;
      polygon.hasBorders = false;
      polygon.controls = polygon.points.reduce(function(acc, point, index) {
        acc['p' + index] = new fabric.Control({
          // positionHandler: that.polygonPositionHandler.bind(this),
          positionHandler: function(dim, finalMatrix, fabricObject) {
            var x = (fabricObject.points[this.pointIndex].x - fabricObject.pathOffset.x),
              y = (fabricObject.points[this.pointIndex].y - fabricObject.pathOffset.y);
            return fabric.util.transformPoint(
              { x: x, y: y },
              fabric.util.multiplyTransformMatrices(
                fabricObject.canvas.viewportTransform,
                fabricObject.calcTransformMatrix()
              )
            );
          },
          actionHandler: that.anchorWrapper(index > 0 ? index - 1 : lastControl, that.actionHandler),
          actionName: 'modifyPolygon',
          pointIndex: index
        });
        that.Control=acc;
        return acc;
      }, { });
      canvas.add(polygon);

      this.activeLine = null;
      this.activeShape = null;
      this.polygonMode = false;
      this.pointArray=[];
    },
    generateUniqueId() {
      const timestamp = Date.now();
      const random = Math.random();
      return timestamp + random;
    },
    addPoint : function(options) {

      var canvas = this.overlay.fabricCanvas();
      var min = 99;
      var max = 999999;
      var x = options.absolutePointer.x;
      var y = options.absolutePointer.y;
      var random = Math.floor(Math.random() * (max - min + 1)) + min;
      var id = new Date().getTime() + random;
      var circle = new fabric.Circle({
        radius: this.getRadius(),    //半径
        fill: '',
        stroke: this.currentAnnotationColor,
        strokeWidth: this.getStrokeWidth(),   //线条宽度
        originStrokeWidth: STROKE_WIDTH,
        left: x,
        top: y,
        selectable: false,
        noScaleCache: true,
        objectCaching: false,
        hasBorders: false,
        hasControls: false,
        originX:'center',
        originY:'center',
        id:id,
        strokeUniform: true,
        lockRotation: true,
      });
      if(this.pointArray.length == 0){
        circle.set({
          fill:''
        })
      }
      var points = [
        (x),
        (y),
        (x),
        (y)
      ];
      var line = new fabric.Line(points, {
        strokeWidth: this.getStrokeWidth(),
        originStrokeWidth: STROKE_WIDTH,
        fill: '',
        stroke: this.currentAnnotationColor,
        noScaleCache: true,
        objectCaching: false,
        class:'line',
        originX:'center',
        originY:'center',
        opacity: 1,
        selectable: false,
        hasBorders: false,
        hasControls: false,
        evented: false
      });
      if(this.activeShape){
        var pos = canvas.getPointer(options.e);
        var points = this.activeShape.get("points");

        points.push({
          x: pos.x,
          y: pos.y
        });
        points = points.filter(function(element) {
          return element != null && element != undefined && Object.keys(element).length != 0;
        });
        const id=this.generateUniqueId();
        var polygon = new fabric.Polygon(points,{
          stroke:this.currentAnnotationColor,
          strokeWidth: this.getStrokeWidth(),
          originStrokeWidth: STROKE_WIDTH,
          fill: '',
          opacity: 1,
          selectable: false,
          hasBorders: false,
          hasControls: false,
          evented: false,
          id:id,
          noScaleCache: true,
          objectCaching: false,
          type:"polygon",
          strokeUniform: true,
          lockRotation: true,
        });
        canvas.remove(this.activeShape);
        canvas.add(polygon);
        this.activeShape = polygon;
        canvas.requestRenderAll();
      }
      else{
        var polyPoint = [
          {
            x:(x),
            y:(y)
          }
        ];
        polyPoint = polyPoint.filter(function(element) {
          return element != null && element != undefined && Object.keys(element).length != 0;
        });
        var polygon = new fabric.Polygon(polyPoint,{
          stroke:this.currentAnnotationColor,
          strokeWidth: this.getStrokeWidth(),
          originStrokeWidth: 5,
          fill: '',
          opacity: 1,
          selectable: false,
          hasBorders: false,
          hasControls: false,
          evented: false,
          id:this.generateUniqueId(),
          noScaleCache: true,
          objectCaching: false,
          type:"polygon",
          strokeUniform: true,
          lockRotation: true,
        });
        polygon.originStrokeWidth=STROKE_WIDTH;
        this.activeShape = polygon;
        canvas.add(polygon);
      }
      this.activeLine = line;

      this.pointArray.push(circle);
      this.lineArray.push(line);

      canvas.add(line);
      canvas.add(circle);
    },

    setAnnotationType(type){
      if(type=="freedrawing")
      {
        this.initializePath();
      } else {
        this.overlay.fabricCanvas().isDrawingMode = false;
      }
      this.annotationType=type;
    },
    setAnnotationSize(size){
      console.log("change size:"+size);
      this.currentAnnotationSize=size;
    },

    setFabricCanvasInteractivity(boolean) {
      this.overlay.fabricCanvas().forEachObject(function (object) {
        object.selectable = boolean;
      });
    },
    deselectFabricObjects(){
      // console.log("del error");
      // console.log(this.overlay.fabricCanvas());
      // console.log(this.mouseMode);
      this.overlay.fabricCanvas().discardActiveObject();
      this.overlay.fabricCanvas().requestRenderAll();
      // this.overlay.fabricCanvas().renderAll();
    },
    initializePath () {
      // this.overlay.fabricCanvas().isDrawingMode = false;
      this.overlay.fabricCanvas().freeDrawingBrush.color = this.currentAnnotationColor;
      this.overlay.fabricCanvas().freeDrawingBrush.width=this.getStrokeWidth();
      // const id=this.generateUniqueId();
      // this.viewer.setMouseNavEnabled(false);
      this.viewer.outerTracker.setTracking(false);
      this.overlay.fabricCanvas().isDrawingMode = true;
      // this.path = new fabric.Path([point], {
      //   id,
      //   fill: '',
      //   strokeWidth: this.getStrokeWidth(),
      //   stroke: this.currentAnnotationColor,
      //   originStrokeWidth: STROKE_WIDTH,
      //   strokeUniform: true,
      //   noScaleCache: true,
      //   objectCaching: false,
      //   Zoom: this.viewer.viewport.getZoom(),
      //   lockRotation: true,
      //   type: 'freedraw',
      // });
      // this.currentAnnotationType = this.path;
      // this.overlay.fabricCanvas().add(this.path);
    },
    endDrawPath() {
      // this.viewer.setMouseNavEnabled(true);
      this.viewer.outerTracker.setTracking(true);
      this.overlay.fabricCanvas().isDrawingMode = false;
    },
    initializeEllipse: function(x, y) {
      const id=this.generateUniqueId();
      this.ellipse = new fabric.Ellipse({
        left: x,    //椭圆的中心点
        top: y,
        radius: 1,
        id:id,
        strokeWidth: this.getStrokeWidth(),
        originStrokeWidth: STROKE_WIDTH,
        stroke: this.currentAnnotationColor,
        fill: '',
        originX: 'center',
        originY: 'center',
        scaleX: 1,    //水平缩放因子
        scaleY: 1,
        type: 'ellipse',
        size: this.currentAnnotationSize,
        strokeUniform: true,
        noScaleCache: true,
        objectCaching: false,
        Zoom:this.viewer.viewport.getZoom(),
        lockRotation: true,
      });
      this.currentAnnotationType = this.ellipse
      this.overlay.fabricCanvas().add(this.ellipse);
    },
    initializeCurve(over){
      if(this.curveflag){
        console.log("StartCurve");
        this.viewer.setMouseNavEnabled(false);
        this.viewer.outerTracker.setTracking(false);
        over.fabricCanvas().isDrawingMode = true;
        // 设置线条的颜色
        over.fabricCanvas().freeDrawingBrush.color = this.currentAnnotationColor;
        over.fabricCanvas().freeDrawingBrush.width=this.getStrokeWidth();
      }
      else {
        console.log("StopCurve");
        this.viewer.setMouseNavEnabled(true);
        this.viewer.outerTracker.setTracking(true);
        // Activate fabric freedrawing mode
        over.fabricCanvas().isDrawingMode = false;
      }

    },

    updateEllipse: function(x, y) {
      // this.ellipse.rx=Math.abs(this.origX - x);
      // this.ellipse.ry=Math.abs(this.origY - y);
      this.ellipse.set({rx: Math.abs(this.origX - x), ry: Math.abs(this.origY - y)});
      this.ellipse.setCoords();
      this.currentAnnotationType = this.ellipse
    },

    initializeRectangle: function(x, y) {
      const id=this.generateUniqueId();
      this.rectangle = new fabric.Rect({
        left: x,
        top: y,
        fill: '',
        strokeWidth: this.getStrokeWidth(),
        stroke: this.currentAnnotationColor,
        originStrokeWidth: STROKE_WIDTH,
        noScaleCache: true,
        objectCaching: false,
        width: 1,
        height: 1,
        scaleX: 1,
        scaleY: 1,
        id:this.generateUniqueId(),
        type: 'rect',
        size: this.currentAnnotationSize,
        strokeUniform: true,
        Zoom:this.viewer.viewport.getZoom(),
        lockRotation: true,
      });
      // console.log(this.rectangle);
      this.currentAnnotationType = this.rectangle;
      this.overlay.fabricCanvas().add(this.rectangle);
    },
    updatePath(point) {
      // if (this.currentAnnotationType == this.path) {
      //   const points = this.path.get('points');
      //   points.push(point);
      //   this.path.set('points', points);
      //   this.path.setCoords()
      //   this.currentAnnotationType = this.path;
      // }

    },
    updateRectangleWidth: function(x, y) {
      var width = Math.abs(x - this.origX);
      var height = Math.abs(y - this.origY);
      this.rectangle.set({ width: width, height: height });
      this.currentAnnotationType = this.rectangle;
      this.rectangle.setCoords()
    },
    /* JSON currentAnnotationShape -> Ajax -> Django ORM/MariaDB */
    createNewSerialization: function(fabricObject, x, y) {
      console.log("createNewSerialization");
      // console.log(fabricObject);
      //将对象的点加入到anaPointDtos中，并将其他属性赋值
      // let annotationDto={
      //   anaPointDtos:[],
      //   annotationType: 0,
      //   color: "",
      //   id: 0,
      //   magnification: 0,
      //   pointType: 0,
      //   questionType: "",
      // };

      if(fabricObject.type=="rect"){
        // console.log("rect");
        // console.log(fabricObject);
        let anaPointDto={
          coordX:fabricObject.left,
          coordY:fabricObject.top,
          height:fabricObject.height,
          width:fabricObject.width,
          // id:0,
        };
        Object.defineProperty(fabricObject, "id", {
          enumerable: true,
        });
        let annotationDto= {
          anaPointDtos: [],
          annotationType: 0,
          color: fabricObject.stroke,
          id: fabricObject.id,
          magnification: fabricObject.Zoom,
          pointType: 0,
          questionType: this.CurrentProblem.toString(),
          jsonData: JSON.stringify(fabricObject),
        }
        annotationDto.anaPointDtos.push(anaPointDto);
        annotationDtoList.push(annotationDto);
        AnnotationDtoList[this.SectionId]=annotationDtoList;
      }
      else if(fabricObject.type=="ellipse"){
        // console.log("ellipse");
        // console.log(fabricObject);
        let annotationDto={
          anaPointDtos:[],
          annotationType: 1,
          color: fabricObject.stroke,
          id: fabricObject.id,
          magnification: fabricObject.Zoom,
          pointType: 1,
          questionType:this.CurrentProblem.toString(),
          jsonData: JSON.stringify(fabricObject),
        };
        let anaPointDto={
          coordX:fabricObject.left,
          coordY:fabricObject.top,
          height:fabricObject.rx,
          width:fabricObject.ry,
          // id:0,
        };
        annotationDto.anaPointDtos.push(anaPointDto);
        annotationDtoList.push(annotationDto);
        AnnotationDtoList[this.SectionId]=annotationDtoList;
      }

      else{
        // console.log("polygon");
        console.log(fabricObject);
        let annotationDto={
          anaPointDtos:[],
          annotationType: 2,
          color: fabricObject.stroke,
          id: fabricObject.id,
          magnification: fabricObject.Zoom,   //没有定义
          pointType: 2,
          questionType:this.CurrentProblem.toString(),
          jsonData: JSON.stringify(fabricObject),
        };
        $.each(fabricObject.points,function(index,point){
          let anaPointDto={
            coordX:point.x,
            coordY:point.y,
            height:0,
            width:0,
            id:index,
          };
          annotationDto.anaPointDtos.push(anaPointDto);
        })
        // console.log(annotationDto);
        annotationDtoList.push(annotationDto);
        AnnotationDtoList[this.SectionId]=annotationDtoList;
      }
      console.log(annotationDtoList);

    },

    /* Update annotation's database entry. */
    updateSerialization: function(fabricObject) {
      // console.log(fabricObject.id);
      //只替换需要更新的标注，失败
      let k=this.CurrentProblem;
      // for(let i=0;i<this.ProblemList[k].AnnotationList.length;i++)
      // {
      //   //匹配对应的标注
      //   if(this.ProblemList[k].AnnotationList[i].id==fabricObject.id)
      //   {
      //     // console.log(this.ProblemList[k].AnnotationList[i].id);
      //     this.ProblemList[k].AnnotationList[i]=fabricObject;
      //   }
      // }
      for(let i=0;i<annotationDtoList.length;i++)
      {
        //匹配对应标注
        if(annotationDtoList[i].id==fabricObject.id)
        {
          // console.log(fabricObject);
          // console.log(annotationDtoList[i]);
          let jsonData=JSON.stringify(fabricObject);
          annotationDtoList[i].jsonData=jsonData;
        }
      }


    },


    // Select the currently selected annotation from the canvas and pass on to deleteAnnotation
    deleteActiveAnnotation() {
      // Break out if no annotation is currently selected
      if(this.overlay.fabricCanvas().getActiveObject() == null) {
        this.$message('请选择一个标注删除');
        return;
      }
      var annotation = this.overlay.fabricCanvas().getActiveObject();
      // console.log(annotation);
      this.$confirm('确认删除当前选中标记？')
        .then(_ => {
          this.deleteAnnotation(annotation);
        })
        .catch(_ => {});
    },

    // Get all objects from canvas and pass each one to deleteAnnotation()
    deleteAllAnnotations() {

      var objects = this.overlay.fabricCanvas().getObjects();
      /* if objects is null, catch */
      if(objects.length == 0) {
        this.$message('没有可以删除的标注');
        return;
      }
      this.$confirm('确认删除当前页面全部标记？')
        .then(this._deleteAllAnnotations)
        .catch(_ => {});

    },
    _deleteAllAnnotations() {
      var objects = this.overlay.fabricCanvas().getObjects();
      var objectsLength = objects.length
      for (var i = 0; i < objectsLength; i++) {
        this.deleteAnnotation(objects[objectsLength-i-1]);
      }
    },
    /* Delete annotation from annotationsDict and the database */
    deleteAnnotation(annotation) {

      if(annotation){

        let k=this.CurrentProblem;
        //匹配对应标注
        for(let i=0;i<annotationDtoList.length;i++)
          if(annotationDtoList[i].id==annotation.id)
          {
            // console.log(this.ProblemList[k].AnnotationList[i].id);
            delAnnotationList.push(annotation.id);
            annotationDtoList.splice(i,1);
            // console.log("移除标注"+i);
            // console.log(this.ProblemList[k].AnnotationList);
          }
        // console.log(annotationDtoList)
        this.overlay.fabricCanvas().remove(annotation);
        this.overlay.fabricCanvas().requestRenderAll();
      }
    },
    /*
     Given an annotation model, add it to the canvas if not already drawn
     */
    addAnnotationToCanvas: function(item) {
      // if (annotationJson["pk"] in this.annotationsDict) {
      //   console.log("Annotation is already drawn on canvas, aborting load for this annotation");
      //   return;
      // } else { //otherwise, add annotation to annotationsDict and draw it by calling one of the addShapeToCanvas() functions below
      //   this.annotationsDict[annotationJson["pk"]] = annotationJson;
      // }
      let annotationJson=JSON.parse(item.jsonData)
      if (annotationJson["type"] == "rect") {
        this.addRectToCanvas(item);
      } else if (annotationJson["type"] == "ellipse") {
        this.addEllipseToCanvas(item);
      }
      else if(annotationJson["type"]=="polygon"){
        this.addPolygonToCanvas(item);
      }
      else if (annotationJson["type"]=="polyline") {
        this.addPolylineToCanvas(item);
      }
      else {
        throw new Error("Tried to load an undefined shape to canvas (can only load rectangles, ellipses, arrows, lines");
      }
    },
    addPolylineToCanvas: function(item) {
      let annotationJson=JSON.parse(item.jsonData);
      // console.log(annotationJson)
      // console.log(item.id)
      this.polyline = new fabric.Polyline(annotationJson.points,{
        left: annotationJson["left"],
        top: annotationJson["top"],
        id:item.id,
        stroke: annotationJson["stroke"], // todo: hex?
        strokeWidth: this.getStrokeWidth(),
        originStrokeWidth: STROKE_WIDTH,
        originX: annotationJson["originX"],
        originY: annotationJson["originY"],
        fill: "",  //don't support fill
        angle: annotationJson["angle"],
        width: annotationJson["width"],
        height: annotationJson["height"],
        type: 'polyline',
        scaleX: annotationJson["scaleX"],
        scaleY: annotationJson["scaleY"],
        strokeUniform: true,
        lockRotation: true,
        noScaleCache: true,
        objectCaching: false,
        strokeUniform: true,
        lockRotation: true,
      });
      // console.log(this.rect)
      this.overlay.fabricCanvas().add(this.polyline);
      this.overlay.fabricCanvas().requestRenderAll();
    },
    addPolygonToCanvas(item){
      // console.log(item);
      let annotationJson=JSON.parse(item.jsonData);
      // console.log(annotationJson)
      var canvas = this.overlay.fabricCanvas();
      var points = annotationJson.points;
      // console.log(points);
      var polygon = new fabric.Polygon(points,{
        top:annotationJson.top,
        left:annotationJson.left,
        stroke:item.color,
        strokeWidth: this.getStrokeWidth(),
        originStrokeWidth: STROKE_WIDTH,
        fill: '',
        opacity: 1,
        type:"polygon",
        hasBorders: true,
        id:item.id,
        noScaleCache: true,
        objectCaching: false,
        hasControls: true,
        transparentCorners: false,
        strokeUniform: true,
        lockRotation: true,
      });
      this.polygon = polygon;
      var lastControl = polygon.points.length - 1;
      polygon.cornerStyle = 'rect';
      polygon.cornerSize = 10;
      polygon.cornerColor = '#1890ff';
      polygon.transparentCorners = true;
      var that=this;
      polygon.hasBorders = false;
      polygon.controls = polygon.points.reduce(function(acc, point, index) {
        acc['p' + index] = new fabric.Control({
          // positionHandler: that.polygonPositionHandler.bind(this),
          positionHandler: function(dim, finalMatrix, fabricObject) {
            var x = (fabricObject.points[this.pointIndex].x - fabricObject.pathOffset.x),
              y = (fabricObject.points[this.pointIndex].y - fabricObject.pathOffset.y);
            return fabric.util.transformPoint(
              { x: x, y: y },
              fabric.util.multiplyTransformMatrices(
                fabricObject.canvas.viewportTransform,
                fabricObject.calcTransformMatrix()
              )
            );
          },
          actionHandler: that.anchorWrapper(index > 0 ? index - 1 : lastControl, that.actionHandler),
          actionName: 'modifyPolygon',
          pointIndex: index
        });
        that.Control=acc;
        return acc;
      }, { });
      canvas.add(polygon);

      this.activeLine = null;
      this.activeShape = null;
      this.polygonMode = false;
      this.pointArray=[];
    },
    addRectToCanvas: function(item) {
      let annotationJson=JSON.parse(item.jsonData);
      // console.log(annotationJson)
      // console.log(item.id)
      this.rect = new fabric.Rect({
        left: annotationJson["left"],
        top: annotationJson["top"],
        id:item.id,
        stroke: annotationJson["stroke"], // todo: hex?
        strokeWidth: this.getStrokeWidth(),
        originStrokeWidth: STROKE_WIDTH,
        originX: annotationJson["originX"],
        originY: annotationJson["originY"],
        fill: "",  //don't support fill
        angle: annotationJson["angle"],
        width: annotationJson["width"],
        height: annotationJson["height"],
        type: 'rect',
        scaleX: annotationJson["scaleX"],
        scaleY: annotationJson["scaleY"],
        strokeUniform: true,
        lockRotation: true,
        noScaleCache: true,
        objectCaching: false,
        strokeUniform: true,
        lockRotation: true,
      });
      // console.log(this.rect)
      this.overlay.fabricCanvas().add(this.rect);
      this.overlay.fabricCanvas().requestRenderAll();
    },

    addEllipseToCanvas: function(item) {
      let annotationJson=JSON.parse(item.jsonData);
      // console.log(annotationJson);
      this.ellipse = new fabric.Ellipse({
        left: annotationJson["left"],
        top: annotationJson["top"],
        id:item.id,
        stroke: annotationJson["stroke"], // todo: hex?
        strokeWidth: this.getStrokeWidth(),
        originStrokeWidth: STROKE_WIDTH,
        originX: annotationJson["originX"],
        originY: annotationJson["originY"],
        fill: "",  //don't support fill
        angle: annotationJson["angle"],
        rx: annotationJson["rx"],
        ry: annotationJson["ry"],
        type: 'ellipse',
        scaleX: annotationJson["scaleX"],
        scaleY: annotationJson["scaleY"],
        size: this.currentAnnotationSize,
        strokeUniform: true,
        lockRotation: true,
        noScaleCache: true,
        objectCaching: false,
      });
      // this.ellipse = new fabric.Ellipse({
      //   left: x,    //椭圆的中心点
      //   top: y,
      //   radius: 1,
      //   id:id,
      //   strokeWidth: this.getStrokeWidth(),
      //   originStrokeWidth: STROKE_WIDTH,
      //   stroke: this.currentAnnotationColor,
      //   fill: '',
      //   originX: 'center',
      //   originY: 'center',
      //   scaleX: 1,    //水平缩放因子
      //   scaleY: 1,
      //   type: 'ellipse',
      //   size: this.currentAnnotationSize,
      //   strokeUniform: true,
      //   noScaleCache: true,
      //   objectCaching: false,
      // });
      this.overlay.fabricCanvas().add(this.ellipse);
      this.overlay.fabricCanvas().requestRenderAll();
    },
    FullPage(){
      this.viewer.setFullPage(true);
    },
    goTarget(href) {
      window.open(href, "_blank");
    },
    addBrushShape(points, option) {
      const drawingOptions = {
        color: 'rgb(200, 0, 0)',
        lineWidth: 2,
        fill: 'rgba(220,220,220,0.2)',
      };
      if (!option) {
        option = drawingOptions
      }
      const pointArr = points.map(p => new Point(p.x, p.y));
      const shape = new BrushShape(drawingOptions, this.viewer);
      shape.points = pointArr;
      this.viewer.selectionHandler.addShape(shape)
    },
    addRectShape(x, y, width, height, option) {
      const drawingOptions = {
        color: 'rgb(200, 0, 0)',
        lineWidth: 2,
        fill: 'rgba(220,220,220,0.2)',
      };
      if (!option) {
        option = drawingOptions
      }
      const shape = new RectShape(drawingOptions, this.viewer);
      shape.topLeft = new Point(x, y);
      shape.bottomLeft = new Point(x + width, y + height);
      this.viewer.selectionHandler.addShape(shape)
    },

    //-------------------------------------------------------------------------
    ColorChange1(color){
      //
      // if(color=='red')
      //   color='rgb(200,0,0)';
      // else if(color=='black')
      //   color='rgb(0,0,0)';
      // else if(color=='green')
      //   color='rgb(0,200,0)';
      // else if(color=='blue')
      //   color='rgb(0,0,200)';
      // else if(color=='purple')
      //   color='rgb(200,0,200)';
      console.log("change:"+color);
      // // ColorChange(color);
      // const option={
      //   color: color,
      //   lineWidth: 2,
      //   fill: 'rgba(220,220,220,0.2)',
      // };
      // this.viewer.initSelection();
      // // console.log(this.viewer.selectionHandler.frontCanvas.drawer);
      // this.viewer.selectionHandler.frontCanvas.drawer.drawOptions={
      //   color: color,
      //   lineWidth: 2,
      //   fill: 'rgba(220,220,220,0.2)',
      // };
      this.currentAnnotationColor=color;
    },
    submitForm(index) {
      let ok = true;
      $.each(this.$refs.formData,(index1,item) => {

        console.log(item)
        item.validate(valid=>{
          if (!valid) {
            ok = false
            this.$message({
              showClose: true,
              message: "提交失败,切片"+(index1+1)+"所对应的表单未填写完整",
              type: 'warning'
            });
            return
          }
        })
      })

      if (ok) {
        this.saveForm("1")
      }

    },
    saveForm(state="2") {
      // 保存表单数据到本地或 Vuex 状态
      // 使用 this.form 访问表单数据
      // console.log(this.formData);
      const partialSerialize = (key, value) => {
        if (key === 'isShow') {
          return undefined;
        } else {
          return value;
        }
      };
      const Schema={
        annotationState: state,
        delAnaAnnotationIds: delAnnotationList,
        list: [
          {
            anaFormDto: {
              jsonData: JSON.stringify(this.forms[0],partialSerialize),
              patientId: this.PatientId
            },
            annotationDtoList: AnnotationDtoList[0],
            sectionId: this.SectionIds[0]
          },{
            anaFormDto: {
              jsonData: JSON.stringify(this.forms[1],partialSerialize),
              patientId: this.PatientId
            },
            annotationDtoList: AnnotationDtoList[1],
            sectionId: this.SectionIds[1]
          },
          {
            anaFormDto: {
              jsonData: JSON.stringify(this.forms[2],partialSerialize),
              patientId: this.PatientId
            },
            annotationDtoList: AnnotationDtoList[2],
            sectionId: this.SectionIds[2]
          }
        ],
        patientId: this.PatientId
      }
      // console.info(Schema);
      saveAnnotation(Schema)
        .then(response => {
          this.$message(state == 1 ? '提交成功' : '保存成功');
          // 处理响应数据
        })
        .catch(error => {
          console.log("错误");
          console.error(error);
          // 处理错误
        });
    },
    resetForm(index){

      this.forms[index].IfCancer=undefined;
      this.forms[index].SliceType=undefined;
      this.$refs.formData[index].clearValidate();
      // this.$refs.formData[index].resetFields();
      //
      // console.log(this.$refs.formData[index])

      // console.log(this.$refs.formData[index]);
    },


    Zoom(mul){
      this.viewer.viewport.zoomTo(mul)
    },
    handleClickSlide(index) {
      // 滑动事件和点击事件都用了这一个方法
      if (index == undefined) {
        index = this.$refs.swiperRef.$swiper.activeIndex
      }
      if (this.SectionId == index) {
        // 点击同一个切片
        return
      }
      this.$refs.swiperRef.$swiper.slideTo(index)
      // 默认选中第一个问题
      // this.CurrentProblem = 0;
      this.SetProblem(0)
      this.visibleArr = [0];

      // 设置为查看状态
      this.setMouseMode('OSD')

      switch (index) {
        case 0:
          this.SectionId=0;
          if(AnnotationDtoList[0])
            annotationDtoList=AnnotationDtoList[0];
          else annotationDtoList=[]
          SlideUrl=this.SlideUrl[0];
          for(let i=0;i<this.forms.length;i++)
            this.forms[i].isShow=false;
          this.forms[0].isShow=true;
          this.UpdateCanvas();
          break;
        case 1:
          this.SectionId=1;
          if(AnnotationDtoList[1])
            annotationDtoList=AnnotationDtoList[1];
          else annotationDtoList=[]
          SlideUrl=this.SlideUrl[1];
          for(let i=0;i<this.forms.length;i++)
            this.forms[i].isShow=false;
          this.forms[1].isShow=true;
          this.UpdateCanvas();
          break;
        case 2:
          this.SectionId=2;
          if(AnnotationDtoList[2])
            annotationDtoList=AnnotationDtoList[2];
          else annotationDtoList=[]
          SlideUrl=this.SlideUrl[2];
          for(let i=0;i<this.forms.length;i++)
            this.forms[i].isShow=false;
          this.forms[2].isShow=true;
          this.UpdateCanvas();
          break;
      }
      this.viewer.open(SlideUrl);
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
  }
};
</script>

<style lang="scss">

#table {
  .el-input__inner {
    border-color: #DCDFE6;
  }
}
.mode-button-group .el-radio-button--small .el-radio-button__inner{
  color: #333;
}

.float-preview {
  position: absolute;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 400px;
}
.el-collapse-item:last-child {
  margin-bottom: 0;
}

.float-tool-label {
  position: absolute;
  left: 5px;
  bottom: 5px;
  width: 100px;
  overflow: hidden;
  background-color: #f0f0f0;
  display: flex;
  align-items: center;
  justify-content: center;
  height: 30px;
}

.float-tool-table {
  position: absolute;
  right: 5px;
  top: 5px;
  width: 300px;
  overflow-y: auto;
  overflow-x: hidden;
  max-height: 100%;
  .el-collapse {
    border-bottom: none;
  }
  .el-collapse-item__header {
    font-weight: bold;
    text-align: left;
    background-color: #f0f0f0;
    cursor: pointer;
    padding: 5px;
    height: 30px;
    line-height: 30px;
  }
  .el-radio-button:disabled{
    background-color: #FFF;
  }

  .el-form-item.is-required:not(.is-no-asterisk) > .el-form-item__label:before, .el-form-item.is-required:not(.is-no-asterisk) .el-form-item__label-wrap > .el-form-item__label:before {
    content: '';
    display: none;
  }

  .el-collapse-item__wrap {
    background-color: transparent !important;
    border-bottom: none;
  }
  .el-collapse-item__content {
    padding-bottom: 5px;
  }
}
</style>

<style scoped lang="scss">

.visible.clickable-eye {
  color: #1890ff;
}

.label-slot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 260px;
}
.clickable-eye {
  display: inline-block;
  font-size: 18px;
  z-index: 1;
  color: #333;
  cursor: pointer;
}
#part1 {
  margin-top: 6px;
}
.mode-button-group {
  margin-left: 10px;
}
.slider-demo-block {
  padding-left: 18px;
  margin-top: 6px;
}
.inner-title {
  margin-bottom: 6px;
}

.part-wrap {
  margin-bottom: 14px;
}
.tool-title {
  margin-left: 5px;
}
.openseadragon-container {
  position: relative;
}
.overview-warp {
  width: 100%;
  height: 250px;
  background-color: #fff;
}
.ai-container {
  width: 100%;
  height: calc(100vh - 120px);
}

.clickable-div {
  position: relative;
  cursor: pointer;
  padding: 4px;
  transition: background-color 0.2s, color 0.2s;
  margin-bottom: 4px;
  border: 1px solid transparent;
  &::after {
    content: ' ';
    display: inline-block;
    position: absolute;
    right: 0;
    top: 0;
    width: 4px;
    height: 100%;
    background-color: transparent;
  }
}

.clickable-div:hover {
  // border: 0 solid transparent;
}
.clicked{
  border: 1px solid #1890ff;
  &::after {
    background-color: #1890ff;
  }
}
.mySwiper {
  width: 100%;
}
.link-type{
  position: absolute;
  margin:40px;
  bottom: 0;
  right: 0;
}

.tablehead{
  padding: 8px 16px;
  margin:-10px;
  margin-bottom: 5px;
  background-color: #5a41d2;
  //border-radius: 4px;
  border-left: 5px solid var(--el-color-primary);
}

div#mark_button{
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 0 10px 0 10px;
}

.button_mark{
  margin-left: 10px;
  margin-right: 10px;
}

.el-image{
  margin: 5px 10px;
}

.header{
  position: relative;
  height: 50px;
  display: flex;
  justify-content: center;
}

div#mark_part{
  position: relative;
  width: 100%;
  display: flex;
  flex-direction: column;
  justify-content: stretch;
  overflow: hidden;
}

div#mark_color{
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  height: 100%;
  padding: 0 10px 0 10px;
}

.image-item{
  width: 120px;
  height: 80px;
  cursor: pointer; /* 设置鼠标样式为手型 */
  background-color: black;
}

.image-hover {
  box-shadow: 0 0 5px rgba(0, 0, 0, 0.5); /* 设置阴影样式 */
}

div#window{
  // position: absolute;
  width: 100%;
  height: 100%;
  //background-color: chartreuse;
  display: flex;
  flex-direction: row-reverse;
  flex-wrap: wrap;
}

div#MainWindow{
  // position: absolute;
  width:  100%;
  height: 100%;
  //background-color: #00afff;
}

div#buttontable{
  //display: inline;
  background-color: #fff;
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
  justify-content: space-around;
}

.ZoomTable{
  position: relative;
  width: 100%;
  //background-color: black;
  display: flex;
  flex-direction: column;
  justify-content: stretch;
  overflow: hidden;
}

div#table{
  width: 300px;
  padding: 10px;
  overflow: hidden;
  background-color: #fff;
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
  align-content: center;
  //overflow-y: scroll;
}

.block {
  position: static;
  width: 100%;
  height: 100%;
  background-color: white;
}


</style>

