<script>
import Vue from "vue";

export default {
  name: "ImportDataFormat",
  props: {
    markedFormConfigs: Array
  },
  methods: {
    handleCurrentChange(val) {
      this.customConfig = val
      if (val.custom) {
        this.showCustom = true

      }
      else {
        this.showCustom = false
        }
      if(val.match === undefined){
        Vue.set(val,"match",[])
        for (let i in this.markedFormConfigs) {
          let match = {
            modeName: this.markedFormConfigs[i].modeName,
            patten: {
              image: ".*?/"+this.markedFormConfigs[i].modeName + "/image.*?\..*?",
              mask:  ".*?/"+this.markedFormConfigs[i].modeName + "/mask.*?\..*?",
            },

          }
          val.match.push(match)
        }

      }
      this.customConfig =val

    },
    confirm(){
      this.selectDatasetDialogVisible = false
      this.$emit("confirm",this.customConfig)
    }
  },
  data() {
    return {
      selectDatasetDialogVisible: false,
      viewStructureDialogVisible: false,
      showCustom: false,
      customConfig:{},
      dataImportConfigs: [{
        name: "多模态数据标准格式",
        havaCaseInfo: true,
        havaModes: true,
        info: {
          struct: [
            {
              label: "上传文件夹（类别n文件夹)",
              children: [{
                label: "案例索引1",
                children: [
                  {
                    label: "模态名称1",
                    children: [{
                      label: "image1.*",
                    },
                      {
                        label: "mask1.*",
                      },
                      {
                        label: "image2.*",
                      },
                      {
                        label: "mask2.*",
                      },
                      {
                        label: "imagen.*",
                      },
                      {
                        label: "maskn.*",
                      }
                    ]
                  },
                  {
                    label: "模态名称2",
                    children: [{
                      label: "image1.*",
                    },
                      {
                        label: "mask1.*",
                      },
                      {
                        label: "image2.*",
                      },
                      {
                        label: "mask2.*",
                      },
                      {
                        label: "imagen.*",
                      },
                      {
                        label: "maskn.*",
                      }
                    ]
                  },
                  {
                    label: "模态名称3",
                    children: [{
                      label: "image1.*",
                    },
                      {
                        label: "mask1.*",
                      },
                      {
                        label: "image2.*",
                      },
                      {
                        label: "mask2.*",
                      },
                      {
                        label: "imagen.*",
                      },
                      {
                        label: "maskn.*",
                      }
                    ]
                  }

                ]

              },
                {
                  label: "案例索引2",
                  children: [
                    {
                      label: "模态名称1",
                      children: [{
                        label: "image1.*",
                      },
                        {
                          label: "mask1.*",
                        },
                        {
                          label: "image2.*",
                        },
                        {
                          label: "mask2.*",
                        },
                        {
                          label: "imagen.*",
                        },
                        {
                          label: "maskn.*",
                        }
                      ]
                    },
                    {
                      label: "模态名称2",
                      children: [{
                        label: "image1.*",
                      },
                        {
                          label: "mask1.*",
                        },
                        {
                          label: "image2.*",
                        },
                        {
                          label: "mask2.*",
                        },
                        {
                          label: "imagen.*",
                        },
                        {
                          label: "maskn.*",
                        }
                      ]
                    },
                    {
                      label: "模态名称3",
                      children: [{
                        label: "image1.*",
                      },
                        {
                          label: "mask1.*",
                        },
                        {
                          label: "image2.*",
                        },
                        {
                          label: "mask2.*",
                        },
                        {
                          label: "imagen.*",
                        },
                        {
                          label: "maskn.*",
                        }
                      ]
                    }

                  ]

                },
                {
                  label: "案例索引n",
                  children: [
                    {
                      label: "模态名称1",
                      children: [{
                        label: "image1.*",
                      },
                        {
                          label: "mask1.*",
                        },
                        {
                          label: "image2.*",
                        },
                        {
                          label: "mask2.*",
                        },
                        {
                          label: "imagen.*",
                        },
                        {
                          label: "maskn.*",
                        }
                      ]
                    },
                    {
                      label: "模态名称2",
                      children: [{
                        label: "image1.*",
                      },
                        {
                          label: "mask1.*",
                        },
                        {
                          label: "image2.*",
                        },
                        {
                          label: "mask2.*",
                        },
                        {
                          label: "imagen.*",
                        },
                        {
                          label: "maskn.*",
                        }
                      ]
                    },
                    {
                      label: "模态名称3",
                      children: [{
                        label: "image1.*",
                      },
                        {
                          label: "mask1.*",
                        },
                        {
                          label: "image2.*",
                        },
                        {
                          label: "mask2.*",
                        },
                        {
                          label: "imagen.*",
                        },
                        {
                          label: "maskn.*",
                        }
                      ]
                    }

                  ]

                }
              ]
            }
          ],
          tips: "请分别上传类别文件夹，并选择文件夹所属的类别。模态文件夹的名称需要按照任务设置的名称命名。",
        },
        casePatten:'(^.*?)/.*?/.*?'
        // maskNameMatch:"image*.bmp",
        // imageNameMatch:""
      },
        {
          name: "可自定义匹配格式",
          havaCaseInfo: true,
          havaModes: true,
          custom: true,
          info: {
            struct: [
              {
                label: "上传文件夹（类别n文件夹)",
                children: [{
                  label: "案例索引1",
                },
                  {
                    label: "案例索引2",
                  }
                  ,
                  {
                    label: "案例索引n",
                  }
                ]
              }
            ],
            tips: "使用此配置请自定义每个模态图像和掩膜(如果有)的匹配规则"
          },
          casePatten: '(^.*?)/.*?',
        },
        {
          name: "单模态无案例信息格式",
          havaCaseInfo: false,
          havaModes: false,
          custom: true,
          info: {
            struct: [
              {
                label: "上传文件夹（类别n文件夹)"
              }
            ],
            tips: "此格式将以图像为中心，不对案例进行区分，需要对案例进行标注或多模态任务请勿选择"
          },
          casePatten: '(.*?)'
        }

      ]
    }
  }
}
</script>

<template>
  <div>
    <el-button size="mini" @click="selectDatasetDialogVisible=true" type="primary" plain placeholder="请选择一种数据格式">
     <span v-if="customConfig.name===undefined">
       请选择一种读取格式
     </span>
      <span v-else>当前读取格式：{{ customConfig.name }}</span>
    </el-button>
    <el-dialog :visible.sync="selectDatasetDialogVisible">
      <el-table @current-change="handleCurrentChange" highlight-current-row :data="dataImportConfigs">
        <el-table-column label="格式名称" prop="name"></el-table-column>
        <el-table-column label="区分案例" prop="havaCaseInfo">
          <template slot-scope="scope">
            <el-icon class="el-icon-circle-check" v-if="scope.row.havaCaseInfo" size="mini"/>
            <el-icon class="el-icon-error" v-else/>
          </template>
        </el-table-column>
        <el-table-column label="多模态支持" prop="havaModes">
          <template slot-scope="scope">
            <el-icon class="el-icon-circle-check" v-if="scope.row.havaModes" size="mini"/>
            <el-icon class="el-icon-error" v-else/>
          </template>
        </el-table-column>
        <el-table-column label="自定义" prop="custom">
          <template slot-scope="scope">
            <el-icon class="el-icon-circle-check" v-if="scope.row.custom" size="mini"/>
            <el-icon class="el-icon-error" v-else/>
          </template>
        </el-table-column>

        <el-table-column type="expand">
          <template slot-scope="scope">
            <el-card>
              <el-tree :data="scope.row.info.struct"></el-tree>
              <el-alert title="提醒"
                        type="warning"
                        size="mini"
                        center
                        show-icon>
                {{ scope.row.info.tips }}
              </el-alert>
            </el-card>

          </template>
        </el-table-column>
      </el-table>
      <el-card v-if="showCustom" >
        <el-form size="mini" label-width="80px" >
          <el-form-item v-if="customConfig!==undefined&&customConfig.match!==undefined" v-for="(item,index) in customConfig.match" :key="index">
            <template slot="label">
              {{ item.modeName }}模态
            </template>
            <el-form label-width="80px">
              <el-form-item size="mini" label="图像匹配">
                <el-input v-model="item.patten.image"></el-input>
              </el-form-item>
              <el-form-item size="mini" label="掩膜匹配">
                <el-input  v-model="item.patten.mask"></el-input>
              </el-form-item>

            </el-form>
          </el-form-item>
        </el-form>
      </el-card>
      <div style="display: flex;justify-content: center;margin-top: 10px">
        <el-button @click="confirm" type="primary" size="mini" plain>确定</el-button>
      </div>
    </el-dialog>

  </div>
</template>

<style scoped lang="scss">

</style>
