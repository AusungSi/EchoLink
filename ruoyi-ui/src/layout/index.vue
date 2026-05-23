<template>
  <el-container style="height: 100vh;display: flex;position: relative;padding: 0">
      <!--      <div :class="{'fixed-header':fixedHeader}">-->
      <!--        <navbar/>-->
      <!--        <tags-view />-->
<!--      <el-header>-->
<!--        <el-menu style="display: flex;justify-content: flex-end;" :default-active="activeIndex" class="el-menu-demo"-->
<!--                 mode="horizontal" router  @select="handleSelect">-->
<!--          <el-menu-item style="left:0; position: absolute; height: 100%">-->
<!--            <breadcrumb  id="breadcrumb-container"-->
<!--                        class="breadcrumb-container"/>-->
<!--          </el-menu-item>-->
<!--          <el-menu-item index="/connection">数据管理</el-menu-item>-->
<!--          <el-menu-item v-show="$route.path.startsWith('/annotation')" index="/annotation">数据标注</el-menu-item>-->

<!--            <el-menu-item index="/feature">特征工程</el-menu-item>-->
<!--&lt;!&ndash;          <el-menu-item index="3" disabled>退出登录</el-menu-item>&ndash;&gt;-->
<!--          <el-menu-item index="/logout" @click="logout">退出登录</el-menu-item>-->
<!--        </el-menu>-->
<!--      </el-header>-->
      <el-aside v-if="showSide" :style="{width:sideWidth+10+'px'}"
                style="height: 100%;padding: 0;margin: 0;align-items: center;display: flex">
        <el-aside  :style="{width:sideWidth+'px'}" style="height: 100%;padding: 0;margin: 0;align-items: center;display: flex">
          <el-menu router :style="{width:sideWidth+'px'}" style="height: 100%;padding:0;margin: 0" :default-active="activeIndex"
                   class="el-menu-vertical-demo" :collapse="collapse" @select="handleSelect">
            <el-menu-item index="/home">
                <i class="iconfont icon-shouye" size="14" ></i>
                <span slot="title">首页</span>
            </el-menu-item>

            <el-submenu index="/data">
              <template slot="title">
                <i class="iconfont icon-guanli-fill" size="18" ></i>
                <span slot="title">数据管理</span>
              </template>

              <el-menu-item index="/data/view">
                <i class="el-icon-menu"></i>
                <span slot="title">数据预览</span>
              </el-menu-item>
              <el-menu-item index="/data/import">
                <i class="el-icon-folder-add"></i>
                <span slot="title">数据导入</span>
              </el-menu-item>
              <el-menu-item index="/data/export">
                <i class="el-icon-folder-add"></i>
                <span slot="title">数据导出</span>
              </el-menu-item>
              <el-menu-item index="/data/label">
                <i class="el-icon-edit-outline"></i>
                <span slot="title">数据标注</span>
              </el-menu-item>
              <el-menu-item index="/data/file">
                <i class="el-icon-document"></i>
                <span slot="title">文件管理</span>
              </el-menu-item>
            </el-submenu>
            <el-submenu index="/feature/view">
              <template slot="title">
                <i class="iconfont icon-shujufenxi" size="18" ></i>
                <span slot="title">数据分析</span>
              </template>
              <el-menu-item index="/feature/view">
                <i class="iconfont icon-tiqushuxing" size="18" ></i>
                <span slot="title">特征提取</span>
              </el-menu-item>
              <el-menu-item index="/feature/view">
                <i class="iconfont icon-keshihuatubiao-" size="18" ></i>
                <span slot="title">特征分析</span>
              </el-menu-item>
            </el-submenu>
            <el-submenu index="/config">
              <template slot="title">
                <i class="iconfont icon-peizhi-xitongpeizhi" size="18" ></i>
                <span slot="title">配置管理</span>
              </template>
              <el-menu-item index="/config/form">
                <i class="iconfont icon-ic_form_data24px" size="18" ></i>
                <span slot="title">表单配置</span>
              </el-menu-item>
              <el-menu-item index="/feature/view">
                <i class="iconfont icon-ziliucheng" size="18" ></i>
                <span slot="title">处理配置</span>
              </el-menu-item>
            </el-submenu>



          </el-menu>

        </el-aside>
        <el-button v-if="!collapse" style="width: 20px;height: 50px;top: 50vh; padding: 0 0 0 5px;margin: 0 0 0 -10px;border-width: 0 2px 0 0"
                   size="mini" circle class="el-icon-caret-left" @click="collapseSide(true)"/>
        <el-button v-if="collapse" style="width: 20px;height: 50px;top: 50vh;padding: 0 0 0 5px;margin: 0 0 0 -10px;border-width: 0 2px 0 0"
                   size="mini" circle class="el-icon-caret-right" @click="collapseSide(false)"/>

      </el-aside>

      <!--      </div>-->
      <el-main  style="padding: 10px 5px;height: 100%" >
        <el-alert
          v-if="echolinkEmbedNeedsLogin"
          type="warning"
          :closable="false"
          show-icon
          style="margin-bottom: 8px;"
        >
          <template slot="title">
            未登录，接口会返回「认证失败」。请
            <el-link type="primary" :underline="false" @click.native.prevent="goEcholinkLogin">点此登录</el-link>
            ；在同一嵌入窗口内登录成功后，Cookie 会写入本地，下次打开 Echolink 一般无需再登录（直至 token 过期或清除浏览器数据）。
          </template>
        </el-alert>
        <app-main style="padding: 0"/>
      </el-main>
      <right-panel>
        <settings/>
      </right-panel>
  </el-container>
</template>

<script>
import RightPanel from '@/components/RightPanel'
import {AppMain, Navbar, Settings, Sidebar, TagsView} from './components'
import ResizeMixin from './mixin/ResizeHandler'
import {mapState, mapGetters} from 'vuex'
import variables from '@/assets/styles/variables.scss'
import TopNav from "@/components/TopNav";
import Breadcrumb from "@/components/Breadcrumb";
import router, {constantRoutes} from "@/router";
import DataSetSelector from "@/components/DataSet/DataSetSelector.vue";
import Vue from "vue";

export default {
  name: 'Layout',
  components: {
    DataSetSelector,
    AppMain,
    Navbar,
    RightPanel,
    Settings,
    Sidebar,
    TagsView,
    TopNav, Breadcrumb,
  },
  mixins: [ResizeMixin],
  computed: {
    ...mapGetters(['token']),
    ...mapState({
      theme: state => state.settings.theme,
      sideTheme: state => state.settings.sideTheme,
      sidebar: state => state.app.sidebar,
      device: state => state.app.device,
      needTagsView: state => state.settings.tagsView,
      fixedHeader: state => state.settings.fixedHeader
    }),
    echolinkEmbedNeedsLogin() {
      return this.showSide === false && !this.token
    },
    classObj() {
      return {
        hideSidebar: !this.sidebar.opened,
        openSidebar: this.sidebar.opened,
        withoutAnimation: this.sidebar.withoutAnimation,
        mobile: this.device === 'mobile'
      }
    },
    variables() {
      return variables;
    }
  },
  data() {
    return {
      // activeIndex: "/connection",
      mainHeight:0,
      sideWidth: 150,
      collapse: false,
      activeIndex: '/feature/extraction',
      showSide:true

    }
  },
  watch: {

  },
  mounted() {
    console.log(this.$route.query)
    if(this.$route.query.showSide==='false'){
      this.showSide = false
    }
    Vue.prototype.$showSize = this.showSide
    if(this.$route.path.startsWith("/annotation")){
      this.activeIndex = "/annotation"
    }else if(this.$route.path.startsWith('/feature')){
      this.activeIndex = '/feature'
    }
    this.mainHeight = window.innerHeight-60
    window.onresize=()=>{
      this.mainHeight = window.innerHeight-60
    }

  },
  beforeRouteUpdate(to, from, next){
    if (String(to.query.showSide) === 'false') {
      this.showSide = false
    }
    if(to.path.startsWith("/annotation")){
      this.activeIndex = "/annotation"
    }else if(to.path.startsWith('/feature')) {
      this.activeIndex = '/feature'
    }
    next()
  },
  methods: {
    goEcholinkLogin() {
      this.$router.push({
        path: '/login',
        query: { redirect: this.$route.fullPath, showSide: 'false' }
      })
    },
    handleSelect(index) {
      this.activeIndex = index
    },
    collapseSide(_collapse) {
      this.collapse = _collapse
      if (this.collapse) {
        this.sideWidth = 70
      } else {
        this.sideWidth = 150
      }
    },
    handleClickOutside() {
      this.$store.dispatch('app/closeSideBar', {withoutAnimation: false})
    },

    async logout() {
      this.$confirm('确定注销并退出系统吗？', '提示', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(() => {
        this.$store.dispatch('LogOut').then(() => {
          location.href = '/index';
        })
      }).catch(() => {});
    }
  }
}
</script>

<style lang="scss" scoped>
@import "~@/assets/styles/mixin.scss";
@import "~@/assets/styles/variables.scss";

.app-wrapper {
  @include clearfix;
  position: relative;
  height: 100%;
  width: 100%;

  &.mobile.openSidebar {
    position: fixed;
    top: 0;
  }
}

.drawer-bg {
  opacity: 0.3;
  width: 100%;
  top: 0;
  height: 100%;
  position: absolute;
  z-index: 999;
}

.fixed-header {
  position: fixed;
  top: 0;
  right: 0;
  z-index: 9;
  width: calc(100% - #{$base-sidebar-width});
  transition: width 0.28s;
}

.hideSidebar .fixed-header {
  width: calc(100% - 54px);
}

.sidebarHide .fixed-header {
  width: 100%;
}

.mobile .fixed-header {
  width: 100%;
}
</style>
