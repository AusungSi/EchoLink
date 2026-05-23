<template>
  <div id="app" class="dark">
    <router-view/>
  </div>
</template>

<script>
//import ThemePicker from "@/components/ThemePicker";

import TopNav from "@/components/TopNav";
import Breadcrumb from "@/components/Breadcrumb";

export default {
  name: "App",
  components: { TopNav ,Breadcrumb},

  mounted() {
    const withoutClassName = !document.documentElement.classList.contains('dark')
    withoutClassName && document.documentElement.classList.add('dark')
    try {
      if (this.$slicer && typeof this.$slicer.detectEmbeddedMode === 'function' && this.$slicer.detectEmbeddedMode()) {
        document.documentElement.classList.add('slicer-embed')
      }
    } catch (e) {
      /* 非 Slicer 内嵌时忽略 */
    }
  },

  data(){
    return{
      activeIndex:"/views/connection",
    }
  },
    metaInfo() {
        return {
            title: this.$store.state.settings.dynamicTitle && this.$store.state.settings.title,
            titleTemplate: title => {
                return title ? `${title} - ${process.env.VUE_APP_TITLE}` : process.env.VUE_APP_TITLE
            }
        }
    },

};
</script>
<style lang="scss" scoped>
#app .theme-picker {
  display: none;
}
.navbar {
  height: 50px;
  overflow: hidden;
  position: relative;
//box-shadow: 0 1px 4px rgba(0,21,41,.08);

.hamburger-container {
  line-height: 46px;
  height: 100%;
  float: left;
  cursor: pointer;
  transition: background .3s;
  -webkit-tap-highlight-color:transparent;

&:hover {
   background: rgba(0, 0, 0, .025)
 }
}

.breadcrumb-container {
  float: left;
}

.topmenu-container {
  position: absolute;
  left: 50px;
}

.errLog-container {
  display: inline-block;
  vertical-align: top;
}

.right-menu {
  float: right;
  height: 100%;
  line-height: 50px;

&:focus {
   outline: none;
 }

.right-menu-item {
  display: inline-block;
  padding: 0 8px;
  height: 100%;
  font-size: 18px;
  color: #5a5e66;
  vertical-align: text-bottom;

&.hover-effect {
   cursor: pointer;
   transition: background .3s;

&:hover {
   background: rgba(0, 0, 0, .025)
 }
}
}

.avatar-container {
  margin-right: 30px;

.avatar-wrapper {
  margin-top: 5px;
  position: relative;

.user-avatar {
  cursor: pointer;
  width: 40px;
  height: 40px;
  border-radius: 10px;
}

.el-icon-caret-bottom {
  cursor: pointer;
  position: absolute;
  right: -20px;
  top: 25px;
  font-size: 12px;
}
}
}
}
}

</style>

