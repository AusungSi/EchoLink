/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/11/21
 * @Time        : 14:48
 * @Description :
 */
package com.ruoyi.system.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.fasterxml.jackson.databind.ser.Serializers;
import com.ruoyi.system.domain.AnaPatient;
import com.ruoyi.system.domain.AnaTag;
import com.ruoyi.system.domain.AnaTask;
import org.apache.ibatis.annotations.Mapper;
import org.springframework.stereotype.Component;

import java.util.List;

@Component
@Mapper
public interface AnaTaskMapper extends BaseMapper<AnaTask> {
    int createTask(AnaTask anaTask);

    List<AnaTask> selectAnaTaskList(AnaTask anaTask);

    AnaTask selectAnaPatientById(Long id);

    int updateAnaTask(AnaTask anaTask);
}
