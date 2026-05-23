
/**
 * 3D Slicer WebChannel 集成工具类
 * 用于Vue应用与3D Slicer插件的双向通信
 */

const PYTHON_API_BASE_URL = (process.env.VUE_APP_PYTHON_API_URL || '/python').replace(/\/+$/, '');

function unwrapApiPayload(payload) {
  if (payload && typeof payload === 'object' && Object.prototype.hasOwnProperty.call(payload, 'code')) {
    return payload.data;
  }
  return payload;
}

function isBridgeServiceAvailable(payload) {
  const data = unwrapApiPayload(payload);
  if (data === true) {
    return true;
  }
  if (!data || typeof data !== 'object') {
    return false;
  }
  return data.status === 'ok' ||
    data.status === 'healthy' ||
    data.comm_dir_available === true ||
    data.slicer_listening === true ||
    data.connected === true;
}

class SlicerIntegration {
  constructor() {
    this.controller = null;
    this.connected = false;
    this.useHttpApi = false;
    this.useBridgeService = false;
    this.statusCheckInterval = null;
    this.bridgeBaseUrl = PYTHON_API_BASE_URL;
    this.apiPort = this.getPortFromUrl(this.bridgeBaseUrl);
    this.isEmbedded = null; // 缓存环境检测结果
    this.callbacks = {
      onConnected: [],
      onDisconnected: [],
      onProgress: [],
      onComplete: [],
      onError: []
    };

    // 自动初始化
    this.initialize();
  }

  /**
   * 初始化Slicer连接
   */
  buildBridgeUrl(path) {
    return `${this.bridgeBaseUrl}${path}`;
  }

  getPortFromUrl(url) {
    try {
      return new URL(url, window.location.origin).port || '';
    } catch (error) {
      return '';
    }
  }

  async initialize() {
    return new Promise((resolve, reject) => {
      console.log('[Slicer] 正在初始化Slicer集成...');

      // 首先尝试HTTP API方式
      this.initializeHttpApi().then(success => {
        if (success) {
          console.log('[Slicer] HTTP API连接成功');
          resolve(true);
          return;
        }

        // 如果HTTP API失败，尝试WebChannel
        this.initializeWebChannel().then(resolve).catch(reject);
      }).catch(error => {
        console.warn('[Slicer] HTTP API连接失败，尝试WebChannel:', error);
        this.initializeWebChannel().then(resolve).catch(reject);
      });
    });
  }

  /**
   * 初始化HTTP API连接（Python桥接服务）
   */
  async initializeHttpApi() {
    try {
      console.log('[Slicer] 尝试Python桥接服务连接...');

      // 尝试多个端口的Python桥接服务，优先尝试新的智能路由服务
      const bridgePorts = [9999, 5003, 5002, 5001]; // 优先尝试新的智能路由服务端口9999

      try {
        const configuredHealthUrl = this.buildBridgeUrl('/server/control/info');
        console.log(`[Slicer] Trying configured Python service: ${configuredHealthUrl}`);

        const configuredResponse = await fetch(configuredHealthUrl, {
          method: 'GET',
          mode: 'cors'
        });

        if (configuredResponse.ok) {
          const configuredPayload = await configuredResponse.json();
          if (isBridgeServiceAvailable(configuredPayload)) {
            this.connected = true;
            this.useHttpApi = true;
            this.useBridgeService = true;
            this.apiPort = this.getPortFromUrl(this.bridgeBaseUrl);

            console.log(`[Slicer] Connected to configured Python service: ${this.bridgeBaseUrl}`);

            this.callbacks.onConnected.forEach(callback => {
              try {
                callback();
              } catch (e) {
                console.error('[Slicer] 杩炴帴鍥炶皟鎵ц澶辫触:', e);
              }
            });

            this.startHttpStatusCheck();
            return true;
          }
        }
      } catch (error) {
        console.log('[Slicer] Configured Python service check failed:', error.message);
      }

      for (const bridgePort of bridgePorts) {
        try {
          console.log(`[Slicer] 尝试Python桥接服务端口 ${bridgePort}...`);

          const response = await fetch(`http://localhost:${bridgePort}/api/health`, {
            method: 'GET',
            mode: 'cors',
            timeout: 5000  // 5秒超时
          });

          if (response.ok) {
            const payload = await response.json();
            const data = unwrapApiPayload(payload) || {};
            console.log(`[Slicer] Python桥接服务健康检查成功 (端口${bridgePort}):`, data);

            if (isBridgeServiceAvailable(data)) {
              this.connected = true;
              this.useHttpApi = true;
              this.useBridgeService = true;
              this.apiPort = bridgePort;
              this.bridgeBaseUrl = `http://localhost:${bridgePort}`;

              console.log(`[Slicer] ✅ 成功连接到Python桥接服务端口 ${bridgePort}`);
              console.log(`[Slicer] 桥接服务类型: ${data.service || 'intelligent_routing_service'}`);

              // 触发连接成功回调
              this.callbacks.onConnected.forEach(callback => {
                try {
                  callback();
                } catch (e) {
                  console.error('[Slicer] 连接回调执行失败:', e);
                }
              });

              // 启动定期状态检查
              this.startHttpStatusCheck();

              return true;
            } else {
              console.log(`[Slicer] Python桥接服务响应但Slicer未就绪 (端口${bridgePort}):`, data);
            }
          }
        } catch (error) {
          console.log(`[Slicer] Python桥接服务端口${bridgePort}连接失败:`, error.message);
        }
      }

      // 如果桥接服务失败，回退到直接Slicer API
      console.log('[Slicer] 桥接服务不可用，尝试直接Slicer API...');

      // 尝试多个端口，优先检查8888
      const portsToTry = [8888, 8889, 8890, 8891, 8892, 8893, 8894, 8895, 9000, 9001];

      for (const port of portsToTry) {
        try {
          console.log(`[Slicer] 尝试直接API端口 ${port}...`);

          const response = await fetch(`http://localhost:${port}/slicer/status`, {
            method: 'GET',
            mode: 'cors'
          });

          if (response.ok) {
            const payload = await response.json();
            const data = unwrapApiPayload(payload) || {};
            console.log(`[Slicer] 端口 ${port} HTTP API状态检查成功:`, data);

            // 检查服务器是否运行并且连接可用
            if (data.status === 'running' && data.connected) {
              this.connected = true;
              this.useHttpApi = true;
              this.useBridgeService = false;
              this.apiPort = port; // 保存成功的端口

              console.log(`[Slicer] ✅ 成功连接到直接API端口 ${port} (${data.server})`);

              // 触发连接成功回调
              this.callbacks.onConnected.forEach(callback => {
                try {
                  callback();
                } catch (e) {
                  console.error('[Slicer] 连接回调执行失败:', e);
                }
              });

              // 启动定期状态检查
              this.startHttpStatusCheck();

              return true;
            } else {
              console.log(`[Slicer] 端口 ${port} 服务器响应但未就绪:`, data);
            }
          }
        } catch (error) {
          console.log(`[Slicer] 端口 ${port} 连接失败:`, error.message);
          continue;
        }
      }

      console.warn('[Slicer] 所有端口都连接失败');
      return false;

    } catch (error) {
      console.warn('[Slicer] HTTP API连接失败:', error);
      return false;
    }
  }

  /**
   * 初始化WebChannel连接（备选方案）
   */
  async initializeWebChannel() {
    return new Promise((resolve) => {
      // 检查 QWebChannel 是否可用
      if (typeof QWebChannel === 'undefined') {
        console.warn('[Slicer] QWebChannel 不可用，可能不在Slicer环境中');
        resolve(false);
        return;
      }

      // 检查 qt.webChannelTransport 是否可用
      if (typeof qt === 'undefined' || !qt.webChannelTransport) {
        console.warn('[Slicer] WebChannel transport 不可用');
        resolve(false);
        return;
      }

      try {
        new QWebChannel(qt.webChannelTransport, (channel) => {
          console.log('[Slicer] WebChannel 连接成功');

          // 获取注册的控制器对象
          this.controller = channel.objects.annotationController;

          if (this.controller) {
            console.log('[Slicer] Annotation Controller 已连接');
            this.connected = true;
            this.useHttpApi = false;

            // 触发连接成功回调
            this.callbacks.onConnected.forEach(callback => {
              try {
                callback();
              } catch (e) {
                console.error('[Slicer] 连接回调执行失败:', e);
              }
            });

            resolve(true);
          } else {
            console.error('[Slicer] 无法获取 Annotation Controller 对象');
            this.connected = false;
            resolve(false);
          }
        });
      } catch (error) {
        console.error('[Slicer] WebChannel 初始化失败:', error);
        resolve(false);
      }
    });
  }

  /**
   * 启动HTTP状态检查
   */
  startHttpStatusCheck() {
    if (this.statusCheckInterval) {
      clearInterval(this.statusCheckInterval);
    }

    this.statusCheckInterval = setInterval(async () => {
      try {
        const statusPort = this.apiPort || 8889;
        console.log(`[Slicer] 状态检查使用端口: ${statusPort}`);

        let statusUrl;
        if (this.useBridgeService) {
          statusUrl = this.buildBridgeUrl('/server/control/info');
        } else {
          statusUrl = `http://localhost:${statusPort}/slicer/status`;
        }

        const response = await fetch(statusUrl, {
          method: 'GET',
          mode: 'cors'
        });

        if (response.ok) {
          const data = await response.json();
          const wasConnected = this.connected;

          if (this.useBridgeService) {
            // Python桥接服务的健康检查 - 兼容多种字段名和智能路由服务
            this.connected = isBridgeServiceAvailable(data);
          } else {
            // 直接Slicer API的状态检查
            const statusData = unwrapApiPayload(data) || {};
            this.connected = statusData.connected && statusData.ready;
          }

          // 如果连接状态发生变化，触发回调
          if (wasConnected && !this.connected) {
            this.callbacks.onDisconnected.forEach(callback => {
              try {
                callback();
              } catch (e) {
                console.error('[Slicer] 断开回调执行失败:', e);
              }
            });
          } else if (!wasConnected && this.connected) {
            this.callbacks.onConnected.forEach(callback => {
              try {
                callback();
              } catch (e) {
                console.error('[Slicer] 连接回调执行失败:', e);
              }
            });
          }
        } else {
          this.connected = false;
        }
      } catch (error) {
        console.warn('[Slicer] 状态检查失败:', error);
        this.connected = false;
      }
    }, 3000); // 每3秒检查一次
  }

  /**
   * 检测内嵌环境
   * @returns {boolean} 是否为内嵌模式
   */
  detectEmbeddedMode() {
    // 先检查是否有强制设置
    if (window.FORCE_EMBEDDED_MODE !== undefined) {
      console.log(`[Slicer] 使用强制设置的内嵌模式: ${window.FORCE_EMBEDDED_MODE}`);
      return window.FORCE_EMBEDDED_MODE;
    }

    // 检测内嵌环境的多个指标
    const indicators = [
      navigator.userAgent.includes('QtWebEngine'),
      navigator.userAgent.includes('Qt'),
      typeof window.qt !== 'undefined',
      typeof window.qwebchannel !== 'undefined',
      window.location.protocol === 'file:',
      window.parent !== window,
      document.title.includes('Slicer') || document.title.includes('slicer'),
      // 新增检测：检查window对象中是否有Qt相关属性
      Object.keys(window).some(key => key.toLowerCase().includes('qt')),
      // 新增检测：检查URL是否包含localhost且在开发环境中（可能是内嵌测试）
      (window.location.hostname === 'localhost' && window.location.port === '8080')
    ];

    const score = indicators.filter(Boolean).length;
    let isEmbedded = score >= 2; // 至少2个指标满足就认为是内嵌模式

    // 增强检测：如果在localhost:8080，且没有其他明确的外部指标，则优先考虑内嵌
    if (window.location.hostname === 'localhost' && window.location.port === '8080') {
      // 如果没有明确的浏览器指标，倾向于内嵌模式
      const browserIndicators = [
        navigator.userAgent.includes('Chrome') && !navigator.userAgent.includes('Qt'),
        navigator.userAgent.includes('Firefox'),
        navigator.userAgent.includes('Safari') && !navigator.userAgent.includes('Qt'),
        navigator.userAgent.includes('Edge')
      ];
      const browserScore = browserIndicators.filter(Boolean).length;

      if (browserScore === 0) {
        console.log(`[Slicer] localhost:8080环境且无明确浏览器指标，优先判断为内嵌模式`);
        isEmbedded = true;
      }
    }

    console.log(`[Slicer] 环境检测: ${isEmbedded ? '内嵌模式' : '外部模式'} (指标得分: ${score}/9)`);
    console.log(`[Slicer] 检测指标:`, {
      QtWebEngine: navigator.userAgent.includes('QtWebEngine'),
      QtUA: navigator.userAgent.includes('Qt'),
      QtObject: typeof window.qt !== 'undefined',
      QWebChannel: typeof window.qwebchannel !== 'undefined',
      FileProtocol: window.location.protocol === 'file:',
      FrameEmbedded: window.parent !== window,
      SlicerTitle: document.title.includes('Slicer') || document.title.includes('slicer'),
      QtWindow: Object.keys(window).some(key => key.toLowerCase().includes('qt')),
      LocalhostDev: window.location.hostname === 'localhost' && window.location.port === '8080',
      fullUA: navigator.userAgent
    });

    return isEmbedded;
  }

  /**
   * 开始标注工作流
   * @param {string} datasetId 数据集ID
   * @param {string} caseId 案例ID
   * @param {object} options 可选参数
   * @param {string} options.imagePath 图像文件路径
   * @param {string} options.imageUrl 图像URL
   * @param {string} options.workflowType 工作流类型 ('ultrasound', 'general')
   */
  async startAnnotation(datasetId, caseId, options = {}) {
    if (!this.connected) {
      throw new Error('Slicer未连接');
    }

    try {
      console.log(`[Slicer] 开始标注: 数据集=${datasetId}, 案例=${caseId}`);

      if (this.useHttpApi) {
        if (this.useBridgeService) {
          // 检测环境并设置智能路由头
          const isEmbedded = this.detectEmbeddedMode();
          const headers = {
            'Content-Type': 'application/json'
          };

          if (isEmbedded) {
            // 内嵌模式：添加特殊标识头
            headers['X-Requested-With'] = 'SlicerEmbedded';
            headers['User-Agent'] = navigator.userAgent + ' slicer-embedded';
            console.log('[Slicer] 使用内嵌模式请求头，将在当前Slicer实例中处理');
          } else {
            console.log('[Slicer] 使用外部模式请求头，将启动新的Slicer实例');
          }

          // 使用Python桥接服务
          const response = await fetch(this.buildBridgeUrl('/api/slicer/annotate'), {
            method: 'POST',
            mode: 'cors',
            headers: headers,
            body: JSON.stringify({
              dataset: datasetId,
              case: caseId,
              dataset_id: datasetId,
              case_id: caseId,
              image_path: options.imagePath,
              image_url: options.imageUrl,
              workflow_type: options.workflowType || 'ultrasound',
              timestamp: Date.now()
            })
          });

          if (response.ok) {
            const payload = await response.json();
            const data = unwrapApiPayload(payload) || {};
            console.log('[Slicer] 智能路由标注请求成功:', data);

            const resultMessage = isEmbedded
              ? '标注已在当前Slicer实例中启动'
              : '新的Slicer实例将启动';

            return {
              success: payload.success !== undefined ? payload.success : true,
              message: data.message || resultMessage,
              mode: isEmbedded ? 'embedded' : 'external',
              bridge: 'intelligent_routing_service'
            };
          } else {
            throw new Error(`桥接服务请求失败: ${response.status}`);
          }
        } else {
          // 使用直接HTTP API
          const response = await fetch(`http://localhost:${this.apiPort}/slicer/annotate?dataset=${encodeURIComponent(datasetId)}&case=${encodeURIComponent(caseId)}`, {
            method: 'GET',
            mode: 'cors'
          });

          if (response.ok) {
            const data = await response.json();
            console.log('[Slicer] 直接HTTP API标注请求成功:', data);

            return {
              success: data.success,
              message: data.message || '标注请求已发送到Slicer',
              bridge: 'direct_api'
            };
          } else {
            throw new Error(`HTTP请求失败: ${response.status}`);
          }
        }
      } else {
        // 使用WebChannel
        this.controller.requestAnnotation(datasetId, caseId);

        return {
          success: true,
          message: '标注请求已发送到Slicer',
          bridge: 'webchannel'
        };
      }

    } catch (error) {
      console.error('[Slicer] 启动标注失败:', error);
      throw error;
    }
  }

  /**
   * 获取环境信息（调试用）
   */
  getEnvironmentInfo() {
    const isEmbedded = this.detectEmbeddedMode();
    return {
      isEmbedded: isEmbedded,
      userAgent: navigator.userAgent,
      protocol: window.location.protocol,
      hasQtObject: typeof window.qt !== 'undefined',
      isFramed: window.parent !== window,
      title: document.title,
      connected: this.connected,
      apiPort: this.apiPort,
      bridgeBaseUrl: this.bridgeBaseUrl,
      useBridgeService: this.useBridgeService,
      mode: isEmbedded ? 'embedded' : 'external'
    };
  }

  /**
   * 获取标注状态
   */
  async getAnnotationStatus() {
    if (!this.connected) {
      return {
        connected: false,
        status: 'disconnected',
        message: 'Slicer未连接'
      };
    }

    try {
      if (this.useHttpApi) {
        if (this.useBridgeService) {
          // 使用Python桥接服务
          const response = await fetch(this.buildBridgeUrl('/api/slicer/status'), {
            method: 'GET',
            mode: 'cors'
          });

          if (response.ok) {
            const payload = await response.json();
            const data = unwrapApiPayload(payload) || {};
            return {
              connected: isBridgeServiceAvailable(payload),
              bridge: 'python_service',
              ...data
            };
          } else {
            throw new Error(`桥接服务请求失败: ${response.status}`);
          }
        } else {
          // 使用直接HTTP API
          const response = await fetch(`http://localhost:${this.apiPort || 8889}/slicer/status`, {
            method: 'GET',
            mode: 'cors'
          });

          if (response.ok) {
            const data = await response.json();
            return {
              connected: true,
              bridge: 'direct_api',
              ...data
            };
          } else {
            throw new Error(`HTTP请求失败: ${response.status}`);
          }
        }
      } else {
        // 使用WebChannel
        const statusJson = this.controller.getStatus();
        const status = JSON.parse(statusJson);

        return {
          connected: true,
          bridge: 'webchannel',
          ...status
        };
      }
    } catch (error) {
      console.error('[Slicer] 获取状态失败:', error);
      return {
        connected: false,
        status: 'error',
        message: error.message
      };
    }
  }

  /**
   * 显示消息给Slicer用户
   * @param {string} message 消息内容
   */
  showMessage(message) {
    if (this.connected && this.controller) {
      try {
        this.controller.showMessage(message);
      } catch (error) {
        console.error('[Slicer] 发送消息失败:', error);
      }
    }
  }

  /**
   * 添加事件监听器
   * @param {string} event 事件名称
   * @param {function} callback 回调函数
   */
  on(event, callback) {
    if (this.callbacks[event]) {
      this.callbacks[event].push(callback);
    }
  }

  /**
   * 移除事件监听器
   * @param {string} event 事件名称
   * @param {function} callback 回调函数
   */
  off(event, callback) {
    if (this.callbacks[event]) {
      const index = this.callbacks[event].indexOf(callback);
      if (index > -1) {
        this.callbacks[event].splice(index, 1);
      }
    }
  }

  /**
   * 检查连接状态
   */
  isConnected() {
    return this.connected;
  }

  /**
   * 触发错误回调
   * @param {string} error 错误信息
   */
  triggerError(error) {
    this.callbacks.onError.forEach(callback => {
      try {
        callback(error);
      } catch (e) {
        console.error('[Slicer] 错误回调执行失败:', e);
      }
    });
  }

  /**
   * 触发进度回调
   * @param {number} progress 进度百分比
   * @param {string} message 进度消息
   */
  triggerProgress(progress, message) {
    this.callbacks.onProgress.forEach(callback => {
      try {
        callback(progress, message);
      } catch (e) {
        console.error('[Slicer] 进度回调执行失败:', e);
      }
    });
  }

  /**
   * 触发完成回调
   * @param {object} result 结果对象
   */
  triggerComplete(result) {
    this.callbacks.onComplete.forEach(callback => {
      try {
        callback(result);
      } catch (e) {
        console.error('[Slicer] 完成回调执行失败:', e);
      }
    });
  }
}

// Vue插件安装函数
const SlicerPlugin = {
  install(Vue) {
    // 创建全局实例
    const slicerIntegration = new SlicerIntegration();

    // 添加实例属性
    Vue.prototype.$slicer = slicerIntegration;

    // 添加全局方法
    Vue.prototype.$startAnnotation = async function(datasetId, caseId, options = {}) {
      return await slicerIntegration.startAnnotation(datasetId, caseId, options);
    };

    // 添加超声标注的便捷方法
    Vue.prototype.$startUltrasoundAnnotation = async function(datasetId, caseId, imagePath) {
      return await slicerIntegration.startAnnotation(datasetId, caseId, {
        imagePath: imagePath,
        workflowType: 'ultrasound'
      });
    };

    Vue.prototype.$getAnnotationStatus = async function() {
      return await slicerIntegration.getAnnotationStatus();
    };

    Vue.prototype.$showSlicerMessage = function(message) {
      slicerIntegration.showMessage(message);
    };

    Vue.prototype.$getSlicerEnvironmentInfo = function() {
      return slicerIntegration.getEnvironmentInfo();
    };

    // 添加响应式连接状态
    Vue.prototype.$slicerConnected = Vue.observable({
      value: false
    });

    // 监听连接状态变化
    slicerIntegration.on('onConnected', () => {
      Vue.prototype.$slicerConnected.value = true;
      console.log('[Slicer] 连接状态更新: 已连接');
    });

    slicerIntegration.on('onDisconnected', () => {
      Vue.prototype.$slicerConnected.value = false;
      console.log('[Slicer] 连接状态更新: 已断开');
    });
  }
};

export default SlicerPlugin;
