package com.ruoyi.system.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.ruoyi.system.domain.AnaDataSet;
import org.apache.ibatis.annotations.Mapper;

/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/12/11
 * @Time        : 10:12
 * @Description : ${Description}
 */
@Mapper
public interface AnaDataSetMapper extends BaseMapper<AnaDataSet> {
    int deleteByPrimaryKey(Long id);

    int insert(AnaDataSet record);


    int insertSelective(AnaDataSet record);

    AnaDataSet selectByPrimaryKey(Long id);

    int updateByPrimaryKeySelective(AnaDataSet record);

    int updateByPrimaryKey(AnaDataSet record);
}