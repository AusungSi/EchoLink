/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/11/24
 * @Time        : 15:00
 * @Description :
 */
package com.ruoyi.system.service.impl;

import com.baomidou.mybatisplus.extension.service.impl.ServiceImpl;
import com.ruoyi.system.domain.AnaPatient;
import com.ruoyi.system.domain.AnaTask;
import com.ruoyi.system.mapper.AnaTaskMapper;
import com.ruoyi.system.service.IAnaTaskService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
public class AnaTaskServiceImpl extends ServiceImpl<AnaTaskMapper,AnaTask> implements IAnaTaskService {

    @Autowired
    AnaTaskMapper anaTaskMapper;
    @Override
    public Integer createTask(AnaTask anaTask) {
        return anaTaskMapper.createTask(anaTask);
    }

    @Override
    public List<AnaTask> selectAnaTaskList(AnaTask anaTask) {
        return anaTaskMapper.selectAnaTaskList(anaTask);
    }

    @Override
    public AnaTask selectAnaPatientById(Long id) {
        return anaTaskMapper.selectAnaPatientById( id);
    }

    @Override
    public int updateAnaTask(AnaTask anaTask) {
        return anaTaskMapper.updateAnaTask(anaTask);
    }
}
