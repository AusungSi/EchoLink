package com.ruoyi.system.domain;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import lombok.Data;

import java.util.Date;

/** Stable business identity for one image in a dataset. */
@Data
@TableName("ana_image")
public class AnaImage {
    @TableId(value = "id", type = IdType.ASSIGN_ID)
    private Long id;
    @TableField("data_set")
    private Long dataSet;
    @TableField("patient_id")
    private Long patientId;
    @TableField("case_index")
    private String caseIndex;
    private String modality;
    @TableField("file_name")
    private String fileName;
    @TableField("relative_path")
    private String relativePath;
    @TableField("file_hash")
    private String fileHash;
    @TableField("mask_path")
    private String maskPath;
    @TableField("annotation_state")
    private String annotationState;
    private Integer width;
    private Integer height;
    private Integer depth;
    @TableField("create_time")
    private Date createTime;
    @TableField("update_time")
    private Date updateTime;
}
