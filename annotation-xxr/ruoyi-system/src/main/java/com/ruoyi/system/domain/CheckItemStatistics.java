package com.ruoyi.system.domain;

import com.ruoyi.common.annotation.Excel;
import com.ruoyi.common.core.domain.BaseEntity;
import lombok.Data;
import lombok.Getter;
import lombok.Setter;
import org.apache.commons.lang3.builder.ToStringBuilder;
import org.apache.commons.lang3.builder.ToStringStyle;

import java.io.Serializable;

/**
 * 患者信息对象 ana_patient
 * 
 * @author 于泽星
 * @date 2023-07-08
 */
@Getter
@Setter
public class CheckItemStatistics implements Serializable
{
    private static final long serialVersionUID = 1L;

    /** 数量 */
    private Long count;

    /** 检查项目 */
    @Excel(name = "检查项目")
    private String checkItem;

}
