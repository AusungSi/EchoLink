package com.ruoyi.system.domain;

import lombok.Data;
import org.apache.commons.lang3.builder.ToStringBuilder;
import org.apache.commons.lang3.builder.ToStringStyle;
import com.ruoyi.common.annotation.Excel;
import com.ruoyi.common.core.domain.BaseEntity;

import java.util.List;


@Data
public class AnaAnnotation extends BaseEntity {

    private Long id;
    private String code;

    @Excel(name = "切片id")
    private Long sectionId;

    @Excel(name = "点类型")
    private Integer pointType;

    @Excel(name = "标记类型")
    private Integer annotationType;

    @Excel(name = "放大倍数")
    private Integer magnification;

    @Excel(name = "标记颜色")
    private String color;

    @Excel(name = "删除标志", readConverterExp = "0=存在,2=删除")
    private String delFlag;

    @Excel(name = "问题类型")
    private String questionType;

    private String jsonData;


    private List<AnaPoint> anaPointList;

}
