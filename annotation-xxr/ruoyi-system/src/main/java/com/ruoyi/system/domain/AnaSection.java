package com.ruoyi.system.domain;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import lombok.Data;
import lombok.Getter;
import lombok.Setter;
import org.apache.commons.lang3.builder.ToStringBuilder;
import org.apache.commons.lang3.builder.ToStringStyle;
import com.ruoyi.common.annotation.Excel;
import com.ruoyi.common.core.domain.BaseEntity;

import java.util.List;

@Data
public class AnaSection extends BaseEntity {

    @TableId(value = "id", type = IdType.ASSIGN_ID)
    private Long id;
    @Excel(name = "患者id")
    private Long patientId;
    @Excel(name = "标记图像唯一标识ID")
    private String quickHash;
    @Excel(name = "删除标志", readConverterExp = "0=存在,2=删除")
    private String delFlag;
    @Excel(name = "原图URL")
    private String url;
    @Excel(name = "缩略图URL")
    private String thumbUrl;
    private String mode;

    @TableField(exist = false)
    private Long dataset;
    @TableField(exist = false)
    private Long pathologyNumber;

    /**
     * 标记
     */
    private List<AnaAnnotation> anaAnnotations;

    /**
     * 诊断单
     */
    private List<AnaForm> anaFormList;

}
