package com.ruoyi.system.domain;

import lombok.Data;
import lombok.Getter;
import lombok.Setter;
import org.apache.commons.lang3.builder.ToStringBuilder;
import org.apache.commons.lang3.builder.ToStringStyle;
import com.ruoyi.common.annotation.Excel;
import com.ruoyi.common.core.domain.BaseEntity;

import java.util.List;


@Data
public class AnaPoint extends BaseEntity {

    /**
     * $column.columnComment
     */
    private Long id;

    /**
     * 标记code
     */
    @Excel(name = "标记code")
    private String annotationCode;

    /**
     * x坐标
     */
    @Excel(name = "x坐标")
    private String coordX;

    /**
     * y坐标
     */
    @Excel(name = "y坐标")
    private String coordY;

    /**
     * 高度
     */
    @Excel(name = "高度")
    private String height;

    /**
     * 宽度
     */
    @Excel(name = "宽度")
    private String width;

    /**
     * 删除标志（0存在 2删除）
     */
    @Excel(name = "删除标志", readConverterExp = "0=存在,2=删除")
    private String delFlag;



}
