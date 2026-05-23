<script>
import {getTaskById} from "@/api/task/task";
import {getFeatureAnalysisResult} from "@/api/feature/analysis";
import 'viewerjs/dist/viewer.css'

import Viewer from 'viewerjs/src/index'

export default {
  name: "FeatureResultView",
  components: {
    Viewer
  },
  data() {
    return {
      taskId: undefined,
      loading: false,
      images: [],
      imagesUrlList: [],
      viewer: undefined,
      classImages: {'总览':[]}
    }
  },
  mounted() {
    this.taskId = this.$route.params.id
    getTaskById({id: this.taskId}).then(response => {
      if (response.code === 200) {
        if (response.data.state !== 100) {
          this.loading = true
          return
        }
        let result = JSON.parse(response.data.result)
        if (result.length <= 0) {
          this.loading = true
          return
        }
        getFeatureAnalysisResult(result[0].data).then(response => {
          if (response.code === 200) {
            this.images = response.data.images
            this.imagesUrlList = []
            if(this.images.length===0){
              this.loading = true
              return
            }
            for (let i = 0; i < this.images.length; i++) {
              this.imagesUrlList.push(this.images[i].url)

              if (this.images[i].name.startsWith('boxplot') || this.images[i].name.startsWith('hist')) {
                let firstUnderscoreIndex = this.images[i].name.indexOf("_");
                let secondUnderscoreIndex = this.images[i].name.lastIndexOf("_");

                if (firstUnderscoreIndex !== -1 && secondUnderscoreIndex !== -1) {
                  let result = "特征" + this.images[i].name.substring(firstUnderscoreIndex + 1, secondUnderscoreIndex);
                  if (this.classImages[result] === undefined) {
                    this.$set(this.classImages, result, [this.images[i]])

                  } else {
                    this.classImages[result].push(this.images[i])
                  }
                } else {
                }
              } else {
                if (this.classImages['总览'] === undefined)
                  this.$set(this.classImages, '总览', [this.images[i]])
                else
                  this.classImages['总览'].push(this.images[i])

              }
              this.images[i].url = this.images[i].url.replace("/images", "/images/min") + "?size=1080"
            }
            console.log(this.classImages)
            this.$nextTick(() => {
              this.viewer = new Viewer(document.getElementById('image-viewer'), {
                inline: false,

                zIndex: 1,
                url(image) {
                  return image.src.replace('/min', '');
                },
                viewed() {
                },
              });
              this.viewer.hide()
            })
          }
        })
      }
    })
  },
  methods: {
    downloadImage(imageUrl,imageName) {
      // 图片 URL
      imageUrl = imageUrl.replace('/min', '')
      // 创建一个新的 XMLHttpRequest 对象
      let xhr = new XMLHttpRequest();
      xhr.open("GET", imageUrl, true);
      xhr.responseType = "blob";

      xhr.onload = function () {
        if (xhr.status === 200) {
          // 创建一个 Blob 对象
          let blob = xhr.response;

          // 使用 URL.createObjectURL() 方法创建临时 URL
          let url = URL.createObjectURL(blob);

          // 创建一个链接元素并设置相关属性
          let link = document.createElement("a");
          link.href = url;
          link.download = imageName;

          // 将链接元素添加到页面并单击它
          document.body.appendChild(link);
          link.click();

          // 清除临时 URL
          URL.revokeObjectURL(url);
        }
      };

      xhr.send();
    }

  }
}
</script>

<template>
  <el-container id="image-viewer" style="width: 100%;height: 100%" v-loading="loading"
                element-loading-text="暂无结果"
                element-loading-spinner="el-icon-loading"
                element-loading-background="rgba(0, 0, 0, 0.01)"


  >
    <el-container
      style="display: flex;flex-wrap: wrap;padding: 10px;justify-content: center;align-items: center;text-align: center;width: 100%">
      <el-container v-for="(key,index) in Object.keys(classImages)" style="width: 100%;display: flex;flex-wrap: wrap"
      >
        <el-card v-if="classImages[key].length>0" style="width: 100%;display: flex;flex-wrap: wrap;margin-bottom: 10px">
          <template slot="header">
            <span><el-tag>{{ key }}</el-tag></span>
          </template>
          <el-card
            shadow="hover"
            style="width: 640px;height: 480px;margin: 10px;justify-content: center;text-align: center;align-items: center;display: inline-block"
            v-for="(item,index) in classImages[key]"
            :key="index">
            <template slot="header">
              <span>
                {{ item.name.split('.')[0] }}
              </span>
              <el-button @click="downloadImage(item.url,item.name)" size="mini" class="el-icon-download"></el-button>
            </template>
            <img :alt="item.name" ref="preview" style="max-width: 100%;max-height: 100%" :src="item.url"></img>

          </el-card>

        </el-card>

      </el-container>
    </el-container>


  </el-container>
</template>

<style scoped lang="scss">

</style>
