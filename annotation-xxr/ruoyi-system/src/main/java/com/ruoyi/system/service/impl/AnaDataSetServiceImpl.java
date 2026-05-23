package com.ruoyi.system.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.baomidou.mybatisplus.extension.service.impl.ServiceImpl;
import com.ruoyi.system.domain.TaskConfig;
import com.ruoyi.system.service.AnaDataSetService;
import com.ruoyi.system.service.TaskConfigService;
import org.springframework.stereotype.Service;

import javax.annotation.Resource;

import com.ruoyi.system.mapper.AnaDataSetMapper;
import com.ruoyi.system.domain.AnaDataSet;

import java.nio.file.LinkOption;
import java.util.ArrayList;
import java.util.List;
import java.util.Objects;

/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/12/11
 * @Time        : 9:58
 * @Description : ${Description}
 */
@Service
public class AnaDataSetServiceImpl extends ServiceImpl<AnaDataSetMapper, AnaDataSet> implements AnaDataSetService {

    @Resource
    private AnaDataSetMapper anaDataSetMapper;

    @Resource
    private TaskConfigService taskConfigService;

    @Override
    public int deleteByPrimaryKey(Long id) {
        return anaDataSetMapper.deleteByPrimaryKey(id);
    }

    @Override
    public int insert(AnaDataSet record) {
        return anaDataSetMapper.insert(record);
    }

    @Override
    public int insertSelective(AnaDataSet record) {
        return anaDataSetMapper.insertSelective(record);
    }

    @Override
    public AnaDataSet selectByPrimaryKey(Long id) {
        return anaDataSetMapper.selectByPrimaryKey(id);
    }

    @Override
    public int updateByPrimaryKeySelective(AnaDataSet record) {
        return anaDataSetMapper.updateByPrimaryKeySelective(record);
    }

    @Override
    public int updateByPrimaryKey(AnaDataSet record) {
        return anaDataSetMapper.updateByPrimaryKey(record);
    }
    public AnaDataSet test(){
        LambdaQueryWrapper<AnaDataSet> queryWrapper = new LambdaQueryWrapper<>();
        queryWrapper.eq(AnaDataSet::getName,"HCC");
        List<AnaDataSet> anaDataSets = anaDataSetMapper.selectList(queryWrapper);
        return anaDataSets.get(0);
    }
    @Override
    public List<AnaDataSet> query(AnaDataSet anaDataSet) {
        LambdaQueryWrapper<AnaDataSet> queryWrapper = new LambdaQueryWrapper<>();
        if (anaDataSet.getName() != null)
            queryWrapper.like(AnaDataSet::getName, anaDataSet.getName());
        if (anaDataSet.getDescription() != null)
            queryWrapper.like(AnaDataSet::getDescription, anaDataSet.getDescription());
        if (anaDataSet.getUserId() != null)
            queryWrapper.eq(AnaDataSet::getUserId, anaDataSet.getUserId());
        List<AnaDataSet> anaDataSets = list(queryWrapper);
        List<Long> taskConfigIds = new ArrayList<>();
        for (AnaDataSet anaDataSet1 : anaDataSets) {
            if (anaDataSet1.getTaskConfigId() != null) {
                taskConfigIds.add(anaDataSet1.getTaskConfigId());
            }
        }
        List<TaskConfig> taskConfigs = new ArrayList<>();
        if (!taskConfigIds.isEmpty()) {
            taskConfigs = taskConfigService.getTaskConfigByIds(taskConfigIds);
        }
        for (AnaDataSet anaDataSet1 : anaDataSets) {
            for (TaskConfig taskConfig : taskConfigs) {
                if (Objects.equals(taskConfig.getId(), anaDataSet1.getTaskConfigId())) {
                    anaDataSet1.setTaskConfig(taskConfig);
                    break;
                }
            }
        }
        return anaDataSets;

    }

    @Override
    public AnaDataSet getById(Long id) {
        AnaDataSet anaDataSet =super.getById(id);
        TaskConfig taskConfig = taskConfigService.getTaskConfigById(anaDataSet.getTaskConfigId());
        anaDataSet.setTaskConfig(taskConfig);
        return anaDataSet;
    }


    @Override
    public List<AnaDataSet> getDatasetByUser(Long id) {
        /**
         **通过用户id查数据集
         */
        LambdaQueryWrapper<AnaDataSet> queryWrapper = new LambdaQueryWrapper<>();
        queryWrapper.eq(AnaDataSet::getUserId, id);
        return anaDataSetMapper.selectList(queryWrapper);
    }



}
