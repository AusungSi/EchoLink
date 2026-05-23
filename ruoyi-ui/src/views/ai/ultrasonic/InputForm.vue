<template>
  <div>
    <div @click="SetProblem(0)" :class="{'clickable-div': true, 'clicked': CurrentProblem === 0}"
         @change="handleChange">
      <el-form-item prop="IfCancer">
        <template slot="label">
          <div class="label-slot">
            <span>有无病变</span>
            <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(0) }"
               @click="setVisibile(0)" @click.stop></i>
          </div>
        </template>
        <el-radio-group v-model="formData.iflesion" size="medium">
          <el-radio v-for="(item, index) in Options.Option3" :key="index"
                    :label="item.value" :disabled="item.disabled">{{ item.label }}
          </el-radio>
        </el-radio-group>
      </el-form-item>
    </div>

    <div @click="SetProblem(1)" :class="{'clickable-div': true, 'clicked': CurrentProblem === 1}"
         @change="handleChange">
      <el-form-item prop="bootnailShape">
        <template slot="label">
          <div class="label-slot">
            <span>bethesda分类</span>
            <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(1) }"
               @click="setVisibile(1)" @click.stop></i>
          </div>
        </template>
        <el-select v-model="formData.bethesdaClass" placeholder="请选择">
          <el-option
            v-for="item in Options.bethesdaOptions"
            :key="item.value"
            :label="item.label"
            :value="item.value">
          </el-option>
        </el-select>
      </el-form-item>
    </div>
    <div @click="SetProblem(2)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 2}" @change="handleChange">
      <el-form-item prop="highCell">
        <template slot="label">
          <div class="label-slot">
            <span>中央区淋巴结</span>
            <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(2) }"
               @click="setVisibile(2)" @click.stop></i>
          </div>
        </template>
        <el-radio-group v-model="formData.centralLymph" size="medium">
          <el-radio v-for="(item, index) in Options.TypeOptions" :key="index" :label="item.value"
                    :disabled="item.disabled">{{ item.label }}
          </el-radio>
        </el-radio-group>
      </el-form-item>
    </div>

    <div @click="SetProblem(3)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 3}" @change="handleChange">
      <el-form-item prop="columnarCell">
        <template slot="label">
          <div class="label-slot">
            <span>颈侧区淋巴结</span>
            <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(3) }"
               @click="setVisibile(3)" @click.stop></i>
          </div>
        </template>
        <el-radio-group v-model="formData.lateralCervicalLymph" size="medium">
          <el-radio v-for="(item, index) in Options.TypeOptions" :key="index" :label="item.value"
                    :disabled="item.disabled">{{ item.label }}
          </el-radio>
        </el-radio-group>
      </el-form-item>

    </div>

    <div @click="SetProblem(4)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 4}" @change="handleChange">
      <el-form-item prop="solidCell">
        <template slot="label">
          <div class="label-slot">
            <span>成分</span>
            <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(4) }"
               @click="setVisibile(4)" @click.stop></i>
          </div>
        </template>
        <el-select v-model="formData.composition" placeholder="请选择">
          <el-option
            v-for="item in Options.compositionOptions"
            :key="item.value"
            :label="item.label"
            :value="item.value">
          </el-option>
        </el-select>
      </el-form-item>

    </div>

    <div @click="SetProblem(5)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 5}" @change="handleChange">

      <el-form-item prop="risk">
        <template slot="label">
          <div class="label-slot">
            <span>结节最大径</span>
            <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(5) }"
               @click="setVisibile(5)" @click.stop></i>
          </div>
        </template>
        <el-input-number v-model="formData.noduleDiameter" placeholder="请输入具体内容" :style="{width: '70%'}"
                         :precision="2" :step="0.1" :min="0" :max="10"></el-input-number>
      </el-form-item>
    </div>

    <div @click="SetProblem(6)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 6}" @change="handleChange">
      <el-form-item prop="diameter">
        <template slot="label">
          <div class="label-slot">
            <span>纵横比</span>
            <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(6) }"
               @click="setVisibile(6)" @click.stop></i>
          </div>
        </template>
        <el-radio-group v-model="formData.aspectRatio" size="medium">
          <el-radio v-for="(item, index) in Options.aspectRatioOptions" :key="index" :label="item.value"
                    :disabled="item.disabled">{{ item.label }}
          </el-radio>
        </el-radio-group>
      </el-form-item>
    </div>

    <div @click="SetProblem(7)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 7}" @change="handleChange">
      <el-form-item prop="subtype">
        <template slot="label">
          <div class="label-slot">
            <span>回声</span>
            <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(7) }"
               @click="setVisibile(7)" @click.stop></i>
          </div>
        </template>
        <el-select v-model="formData.echo" placeholder="请选择">
          <el-option
            v-for="item in Options.echoOptions"
            :key="item.value"
            :label="item.label"
            :value="item.value">
          </el-option>
        </el-select>
      </el-form-item>
    </div>

    <div @click="SetProblem(8)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 8}" @change="handleChange">
      <el-form-item prop="cancerFoci">
        <template slot="label">
          <div class="label-slot">
            <span>边缘</span>
            <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(8) }"
               @click="setVisibile(8)" @click.stop></i>
          </div>
        </template>
        <el-select v-model="formData.edge" placeholder="请选择">
          <el-option
            v-for="item in Options.edgeOptions"
            :key="item.value"
            :label="item.label"
            :value="item.value">
          </el-option>
        </el-select>
      </el-form-item>

    </div>

    <div @click="SetProblem(9)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 9}" @change="handleChange">
      <el-form-item prop="position">
        <template slot="label">
          <div class="label-slot">
            <span>钙化</span>
            <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(9) }"
               @click="setVisibile(9)" @click.stop></i>
          </div>
        </template>
        <el-checkbox-group v-model="calcifications" placeholder="请选择" @change="change">
          <el-checkbox
            v-for="item in Options.calcificationOptions"
            :key="item.value"
            :label="item.label"
            :value="item.value"
          >
          </el-checkbox>
        </el-checkbox-group>
      </el-form-item>
    </div>

    <div @click="SetProblem(10)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 10}"
         @change="handleChange">
      <el-form-item prop="size">
        <template slot="label">
          <div class="label-slot">
            <span>ACRTI-RADS评分</span>
            <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(10) }"
               @click="setVisibile(10)" @click.stop></i>
          </div>
        </template>
        <el-input-number v-model="formData.acrtiScore" placeholder="请输入具体内容" :style="{width: '70%'}" :min="1"
                         :max="20" :step="1"></el-input-number>
      </el-form-item>
    </div>

    <div @click="SetProblem(11)" :class="{'clickable-div': true, 'clicked': CurrentProblem == 11}"
         @change="handleChange">
      <el-form-item prop="maxDiameter">
        <template slot="label">
          <div class="label-slot">
            <span>分级</span>
            <i :class="{'el-icon-view': true, 'clickable-eye': true, visible: visibleArr.includes(11) }"
               @click="setVisibile(11)" @click.stop></i>
          </div>
        </template>
        <el-input-number v-model="formData.grade" placeholder="请输入具体内容" :style="{width: '70%'}" :min="1"
                         :max="10" :step="1"></el-input-number>
      </el-form-item>
    </div>
  </div>


</template>

<script>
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

export default {
  name: "InputForm",
  props: {
    visibleArr: Array,
    CurrentProblem: Number,
    formData: Object
  },
  mounted() {
    if (this.formData.calcification !== undefined)
      this.calcifications = this.formData.calcification
  },
  data() {
    return {
      calcifications: [],
      Options: {
        bethesdaOptions: [{
          "label": "I级",
          "value": 1
        },
          {
            "label": "1I级",
            "value": 2
          },
          {
            "label": "111级",
            "value": 3
          },
          {
            "label": "1V级",
            "value": 4
          },
          {
            "label": "V级",
            "value": 5
          },
        ],
        compositionOptions: [
          {
            "label": "实性或几乎完全实性",
            "value": 1
          },

          {
            "label": "囊性或几乎完全囊性、海绵样",
            "value": 2
          },
          {
            "label": "囊实混合性",
            "value": 3
          }
        ],
        aspectRatioOptions: [
          {
            "label": "＞1",
            "value": 1
          },
          {
            "label": "＜1",
            "value": 2
          },
        ],
        echoOptions: [
          {
            "label": "无回声",
            "value": 1
          },
          {
            "label": "高回声",
            "value": 2
          },
          {
            "label": "等回声",
            "value": 3
          },
          {
            "label": "低回声",
            "value": 4
          },
          {
            "label": "极低回声",
            "value": 5
          }
        ],
        edgeOptions: [
          {
            "label": "光滑",
            "value": 1
          },
          {
            "label": "模糊",
            "value": 2
          },
          {
            "label": "分叶或不规则",
            "value": 3
          },
          {
            "label": "向甲状腺外延伸",
            "value": 4
          }
        ],
        calcificationOptions:
          [{
            "label": "无强回声或大慧尾",
            "value": 1
          },
            {
              "label": "粗钙化",
              "value": 2
            },
            {
              "label": "周围型钙化",
              "value": 3
            },
            {
              "label": "点状强回声",
              "value": 4
            }
          ],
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
        }, {
          "label": "不确定",
          "value": 3
        },
        ],
        focusOptions: [{
          "label": "单灶",
          "value": 2,
        }, {
          "label": "多灶",
          "value": 1,
        },
        ],
      },
    }
  },
  methods: {
    SetProblem: function (index) {
      console.log(this.CurrentProblem)
      this.$emit("SetProblem", index)
    },
    handleChange: function (event) {
      this.$emit("handleChange", event)
    },
    setVisibile: function (index) {
      this.$emit("setVisibile", index)

    },
    querySearch: function (queryString, cb) {
      var results = queryString ? subtypeList.filter(this.createFilter(queryString)) : subtypeList;
      // 调用 callback 返回建议列表的数据
      cb(results);
    },

    change: function () {
      this.formData.calcification = this.calcifications
    }

  }
}
</script>

<style scoped lang="scss">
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

.visible.clickable-eye {
  color: #1890ff;
}

.clickable-eye {
  display: inline-block;
  font-size: 18px;
  z-index: 1;
  color: #333;
  cursor: pointer;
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

.label-slot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 260px;
}

.clicked {
  border: 1px solid #1890ff;

  &::after {
    background-color: #1890ff;
  }
}
</style>
