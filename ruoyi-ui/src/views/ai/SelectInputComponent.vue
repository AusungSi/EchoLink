<template>
  <div>
    <el-form-item :label="isSelectLabel" :prop="isSelectProp">
    <el-radio-group v-model="isSelectModel" size="medium">
      <el-radio v-for="(item, index) in isSelectOptions" :key="index" :label="item.value"
                :disabled="item.disabled">{{item.label}}</el-radio>
    </el-radio-group>
    </el-form-item>
    <el-form-item :label="isInputlabel" :prop="isInputProp" v-if="isShow">
      <el-input v-model="isInputModel" placeholder="请输入文本"
                :style="{width: '100%'}" clearable></el-input>
    </el-form-item>
  </div>
</template>

<script>
export default {
  name: 'SelectInputComponent',
  props:{
    SelectLabel:{require:true,type:String},
    SelectProp:{require:true},
    SelectModel:{require:true},
    SelectOptions:{require:true},
    InputLabel:{require:true},
    InputProp:{required:true,type:String},
    InputModel:{require:true},
    Show:{default:false,type:Boolean},
  },
  data(){
    return{
      isSelectLabel:this.SelectLabel,
      isSelectProp:this.SelectProp,
      isSelectModel:this.SelectModel,
      isSelectOptions:this.SelectOptions,
      isInputlabel:this.InputLabel,
      isInputProp:this.InputProp,
      isInputModel:this.InputModel,
      isShow:this.Show,
    }
  },
  methods:{

  },
  watch:{
    isSelectModel(newflag,oldflag){
      if(newflag==1){
        this.isShow=true;
      }
      else{
        this.isShow=false;
      }
      // console.log(newflag);
      this.$emit('select',newflag);
    },
    isInputModel(newvalue){
      // console.log(newvalue);
      this.$emit('input',newvalue);
    },
  }

}
</script>

<style scoped>

</style>
