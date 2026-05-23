/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2024/5/28
 * @Time        : 下午1:41
 * @Description :
 */
package com.ruoyi.system.service.impl;

import com.alibaba.fastjson2.JSONObject;
import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.baomidou.mybatisplus.extension.service.impl.ServiceImpl;
import com.ruoyi.system.domain.AnaClass;
import com.ruoyi.system.domain.AnaFormConfig;
import com.ruoyi.system.domain.TaskConfig;
import com.ruoyi.system.mapper.TaskConfigMapper;
import com.ruoyi.system.service.AnaFormConfigService;
import com.ruoyi.system.service.TaskConfigService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import javax.annotation.Resource;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

@Service
@Slf4j
public class TaskConfigServiceImpl extends ServiceImpl<TaskConfigMapper, TaskConfig> implements TaskConfigService {
    @Resource
    AnaFormConfigService anaFormConfigService;
    @Override
    public List<TaskConfig> selectAllTaskConfig(TaskConfig taskConfig) {
        Long userId = taskConfig.getUserId();
        LambdaQueryWrapper<TaskConfig> queryWrapper = new LambdaQueryWrapper<>();
        queryWrapper.eq(TaskConfig::getUserId, userId);
        List<TaskConfig> taskConfigList = this.list(queryWrapper);
        for (TaskConfig oneTaskConfig : taskConfigList) {
            parseTaskConfig(oneTaskConfig);
        }
        return taskConfigList;
    }

    private void parseTaskConfig(TaskConfig oneTaskConfig) {
        Long infoFormConfigId = oneTaskConfig.getInfoFormConfigId();
        LambdaQueryWrapper<AnaFormConfig> anaFormConfigQueryWrapper = new LambdaQueryWrapper<>();
        anaFormConfigQueryWrapper.eq(AnaFormConfig::getId, infoFormConfigId);
        oneTaskConfig.setInfoFormConfig(anaFormConfigService.getOne(anaFormConfigQueryWrapper));
        String markedFormConfigsJSON = oneTaskConfig.getMarkedFormConfigsJSON();
        JSONObject jsonObject = JSONObject.parseObject(markedFormConfigsJSON);
        List<TaskConfig.AnaFormConfigMarked> anaFormConfigMarkedData = jsonObject.getList("data", TaskConfig.AnaFormConfigMarked.class);
        List<TaskConfig.AnaFormConfigMarked> anaFormConfigMarkedList = new ArrayList<>();
        List<AnaClass> classList = new ArrayList<>();
        for (TaskConfig.AnaFormConfigMarked anaFormConfigMarkedDatum : anaFormConfigMarkedData) {
            TaskConfig.AnaFormConfigMarked anaFormConfigMarked = new TaskConfig.AnaFormConfigMarked();

            anaFormConfigMarked.setFeatureMethod(anaFormConfigMarkedDatum.getFeatureMethod());
            AnaFormConfig anaFormConfig = anaFormConfigService.getAnaFormConfigById(anaFormConfigMarkedDatum.getMarkedFormConfigId());
            if(anaFormConfig!=null){
                classList.addAll(anaFormConfig.getSelectClass());
                anaFormConfigMarked.setMarkedFormConfig(anaFormConfig);
                anaFormConfigMarked.setModeName(anaFormConfigMarkedDatum.getModeName());
                anaFormConfigMarkedList.add(anaFormConfigMarked);
            }else{
                anaFormConfig = new AnaFormConfig();
                anaFormConfig.setConfigName("Unknown");
                anaFormConfigMarked.setMarkedFormConfig(anaFormConfig);
                anaFormConfigMarked.setModeName(anaFormConfigMarkedDatum.getModeName());
                anaFormConfigMarkedList.add(anaFormConfigMarked);
            }

        }
        classList = new ArrayList<>(classList.stream()
                .collect(Collectors.toMap(AnaClass::getId, item -> item, (first, second) -> first))
                .values());
        oneTaskConfig.setClasses(classList);
        oneTaskConfig.setMarkedFormConfigs(anaFormConfigMarkedList);
    }

    @Override
    public TaskConfig getTaskConfigById(Long id) {
        TaskConfig oneTaskConfig = this.getById(id);
        parseTaskConfig(oneTaskConfig);
        return oneTaskConfig;
    }

    @Override
    public List<TaskConfig> getTaskConfigByIds(List<Long> ids) {
        List<TaskConfig> taskConfigList = this.listByIds(ids);
        for (TaskConfig oneTaskConfig : taskConfigList) {
            parseTaskConfig(oneTaskConfig);
        }
        return taskConfigList;
    }
}
