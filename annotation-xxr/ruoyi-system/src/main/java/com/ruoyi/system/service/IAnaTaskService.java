/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/11/24
 * @Time        : 14:58
 * @Description :
 */
package com.ruoyi.system.service;


import com.baomidou.mybatisplus.extension.service.IService;
import com.ruoyi.system.domain.AnaPatient;
import com.ruoyi.system.domain.AnaTask;

import java.util.List;

public interface IAnaTaskService extends IService<AnaTask> {
    Integer createTask(AnaTask anaTask);

    List<AnaTask> selectAnaTaskList(AnaTask anaTask);

    AnaTask selectAnaPatientById(Long id);

    int updateAnaTask(AnaTask anaTask);
}
