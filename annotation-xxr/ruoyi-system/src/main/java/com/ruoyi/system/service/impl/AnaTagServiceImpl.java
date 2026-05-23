/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/11/17
 * @Time        : 17:54
 * @Description :
 */
package com.ruoyi.system.service.impl;

import com.ruoyi.system.domain.AnaTag;
import com.ruoyi.system.mapper.AnaPatientMapper;
import com.ruoyi.system.mapper.AnaTagMapper;
import com.ruoyi.system.service.AnaTagService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
public class AnaTagServiceImpl implements AnaTagService {
    @Autowired
    AnaTagMapper anaTagMapper;


    @Override
    public List<AnaTag> getAllTags() {
        return anaTagMapper.getAllTags();
    }

    @Override
    public int insertAnaTag(AnaTag anaTag) {
        return anaTagMapper.insertAnaTag(anaTag);
    }

    @Override
    public int deleteAnaTagById(Long id) {
        return anaTagMapper.deleteAnaTagById(id);
    }
}
