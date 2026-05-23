/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/12/8
 * @Time        : 20:00
 * @Description :
 */
package com.ruoyi.system.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.ruoyi.system.domain.AnaFormConfig;
import com.ruoyi.system.domain.AnaPatient;
import org.apache.ibatis.annotations.Mapper;
import org.springframework.stereotype.Component;

import java.util.List;

@Component
@Mapper
public interface AnaFormConfigMapper extends BaseMapper<AnaFormConfig> {
    int insertAnaFormConfig(AnaFormConfig anaFormConfig);
    List<AnaFormConfig> selectAnaFormConfig(AnaFormConfig anaFormConfig);


    int deleteAnaFormConfigId(Long id);

    int updateAnaFormConfig(AnaFormConfig anaFormConfig);
}
