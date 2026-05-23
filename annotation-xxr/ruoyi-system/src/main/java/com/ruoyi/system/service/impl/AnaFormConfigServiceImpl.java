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
package com.ruoyi.system.service.impl;

import com.alibaba.fastjson2.JSONObject;
import com.baomidou.mybatisplus.extension.service.impl.ServiceImpl;
import com.ruoyi.system.domain.AnaClass;
import com.ruoyi.system.domain.AnaFormConfig;
import com.ruoyi.system.mapper.AnaFormConfigMapper;
import com.ruoyi.system.service.AnaClassService;
import com.ruoyi.system.service.AnaFormConfigService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import javax.annotation.Resource;
import java.util.ArrayList;
import java.util.List;

@Service
public class AnaFormConfigServiceImpl extends ServiceImpl<AnaFormConfigMapper,AnaFormConfig> implements AnaFormConfigService {

    @Autowired
    AnaFormConfigMapper anaFormConfigMapper;

    @Resource
    AnaClassService anaClassService;
    @Override
    public int addAnaFormConfig(AnaFormConfig anaFormConfig) {
        return anaFormConfigMapper.insertAnaFormConfig(anaFormConfig);
    }

    @Override
    public List<AnaFormConfig> getAnaFormConfig(AnaFormConfig anaFormConfig) {
        List<AnaFormConfig> anaFormConfigs = anaFormConfigMapper.selectAnaFormConfig(anaFormConfig);
        for(AnaFormConfig formConfig : anaFormConfigs){
            try {
                parseClassConfig(formConfig);
            }
            catch (Exception ignored) {
                ignored.printStackTrace();
            }
        }
        return anaFormConfigs;
    }

    @Override
    public AnaFormConfig getAnaFormConfigById(Long id) {
        AnaFormConfig anaFormConfig = this.getById(id);
        try {
            parseClassConfig(anaFormConfig);
        }
        catch (Exception ignored) {
            ignored.printStackTrace();
        }
        return anaFormConfig;

    }

    private void parseClassConfig(AnaFormConfig anaFormConfig) throws Exception{
        JSONObject jsonObject = JSONObject.parseObject(anaFormConfig.getFormConfig());
        List<JSONObject> formDataList = jsonObject.getList("data", JSONObject.class);
        List<AnaClass> anaClasses = new ArrayList<>();
        for(JSONObject data : formDataList){
            Long selectClass = data.getLong("selectClass");
            if(selectClass!=null){
                AnaClass byId = anaClassService.getById(selectClass);
                if(byId!=null)
                    anaClasses.add(byId);
            }

        }
        anaFormConfig.setSelectClass(anaClasses);
    }

    @Override
    public int deleteAnaFormConfigId(Long id) {
        return anaFormConfigMapper.deleteAnaFormConfigId(id);
    }

    @Override
    public int updateAnaFormConfig(AnaFormConfig anaFormConfig) {
        return anaFormConfigMapper.updateAnaFormConfig(anaFormConfig);
    }
}
