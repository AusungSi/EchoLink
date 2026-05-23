/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2024/5/28
 * @Time        : 下午1:40
 * @Description :
 */
package com.ruoyi.system.service;

import com.baomidou.mybatisplus.extension.service.IService;
import com.ruoyi.system.domain.TaskConfig;

import java.util.List;

public interface TaskConfigService extends IService<TaskConfig> {
    public List<TaskConfig> selectAllTaskConfig(TaskConfig taskConfig);

    TaskConfig getTaskConfigById(Long id);
    List<TaskConfig> getTaskConfigByIds(List<Long> ids);

}
