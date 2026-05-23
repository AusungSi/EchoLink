/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/12/8
 * @Time        : 19:59
 * @Description :
 */
package com.ruoyi.system.service;

import com.baomidou.mybatisplus.extension.service.IService;
import com.ruoyi.system.domain.AnaFormConfig;
import com.ruoyi.system.mapper.AnaFormConfigMapper;

import java.util.List;

public interface AnaFormConfigService extends IService<AnaFormConfig> {
    int addAnaFormConfig(AnaFormConfig anaFormConfig);
    List<AnaFormConfig> getAnaFormConfig(AnaFormConfig anaFormConfig);

    AnaFormConfig getAnaFormConfigById(Long id);

    int deleteAnaFormConfigId(Long id);

    int updateAnaFormConfig(AnaFormConfig anaFormConfig);
}
