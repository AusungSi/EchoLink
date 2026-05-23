package com.ruoyi.system.service;

import com.baomidou.mybatisplus.extension.service.IService;
import com.ruoyi.system.domain.AnaDataSet;

import java.util.List;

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
public interface AnaDataSetService extends IService<AnaDataSet> {


    int deleteByPrimaryKey(Long id);

    int insert(AnaDataSet record);

    int insertSelective(AnaDataSet record);

    AnaDataSet selectByPrimaryKey(Long id);

    int updateByPrimaryKeySelective(AnaDataSet record);

    int updateByPrimaryKey(AnaDataSet record);

    List<AnaDataSet> query(AnaDataSet anaDataSet);
    AnaDataSet getById(Long id);

    List<AnaDataSet> getDatasetByUser(Long id);

}
