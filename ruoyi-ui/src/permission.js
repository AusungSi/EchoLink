import router from './router'
import store from './store'
import { Message } from 'element-ui'
import NProgress from 'nprogress'
import 'nprogress/nprogress.css'
import { getToken, setToken } from '@/utils/auth'
import { isRelogin } from '@/utils/request'

NProgress.configure({ showSpinner: false })

const whiteList = ['/login', '/register']

/** Echolink PyQt 内嵌：无浏览器 Cookie 时可选写入 JWT（.env 中 VUE_APP_ECHOLINK_EMBED_TOKEN，勿提交仓库） */
function bootstrapEcholinkEmbedToken() {
  try {
    if (typeof window === 'undefined') return
    const q = new URLSearchParams(window.location.search)
    if (q.get('showSide') !== 'false') return
    const queryToken = q.get('embedToken')
    const configuredToken = process.env.VUE_APP_ECHOLINK_EMBED_TOKEN
    const t = queryToken || configuredToken
    if (t && String(t).trim() && !getToken()) {
      setToken(String(t).trim())
      // Do not leave a JWT in browser history, screenshots or copied URLs.
      if (queryToken && window.history && window.history.replaceState) {
        q.delete('embedToken')
        const cleanQuery = q.toString()
        const cleanUrl = `${window.location.pathname}${cleanQuery ? `?${cleanQuery}` : ''}${window.location.hash || ''}`
        window.history.replaceState({}, document.title, cleanUrl)
      }
    }
  } catch (e) {
    /* ignore */
  }
}
bootstrapEcholinkEmbedToken()

/** 仅当 URL 带 showSide=false（壳程序约定）时，允许内嵌数据/分析页不进登录页 */
function isEcholinkEmbedDataOrAnalysis(to) {
  if (String(to.query.showSide) !== 'false') return false
  const p = to.path || ''
  if (p === '/data/view') return true
  if (p === '/feature/view' || p.startsWith('/feature/view/')) return true
  return false
}

router.beforeEach((to, from, next) => {
  NProgress.start()
  if (getToken()) {
    to.meta.title && store.dispatch('settings/setTitle', to.meta.title)
    /* has token*/
    if (to.path === '/login') {
      next({ path: '/' })
      NProgress.done()
    } else {
      if (store.getters.roles.length === 0) {
        isRelogin.show = true
        // 判断当前用户是否已拉取完user_info信息
        store.dispatch('GetInfo').then(() => {
          isRelogin.show = false
          store.dispatch('GenerateRoutes').then(accessRoutes => {
            // 根据roles权限生成可访问的路由表
            router.addRoutes(accessRoutes) // 动态添加可访问路由表
            next({ ...to, replace: true }) // hack方法 确保addRoutes已完成
          })
        }).catch(err => {
            store.dispatch('LogOut').then(() => {
              Message.error(err)
              next({ path: '/' })
            })
          })
      } else {
        next()
      }
    }
  } else {
    // 没有token
    if (whiteList.indexOf(to.path) !== -1) {
      // 在免登录白名单，直接进入
      next()
    } else if (isEcholinkEmbedDataOrAnalysis(to)) {
      // Echolink 壳内嵌：直接进入数据/分析页（不先跳登录）。接口需 JWT：可通过短期 embedToken、构建时 VUE_APP_ECHOLINK_EMBED_TOKEN，或在同一 WebView 内登录一次后 Cookie 持久化
      next()
    } else {
      next(`/login?redirect=${to.fullPath}`) // 否则全部重定向到登录页
      NProgress.done()
    }
  }
})

router.afterEach(() => {
  NProgress.done()
})
