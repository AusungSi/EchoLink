package com.ruoyi.system.service;

import com.baomidou.mybatisplus.extension.service.IService;
import com.ruoyi.system.domain.AnaImage;

/** Image identity service used by the authenticated workflow import/index path. */
public interface AnaImageService extends IService<AnaImage> {
    AnaImage upsertWorkflowImage(AnaImage image);
}
