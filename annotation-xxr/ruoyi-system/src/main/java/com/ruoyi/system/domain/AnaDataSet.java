package com.ruoyi.system.domain;

import com.baomidou.mybatisplus.annotation.*;

import java.util.Date;
import java.util.List;

import lombok.Data;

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
@Data
@TableName(value = "ana_data_set")
public class AnaDataSet {
    @TableId(value = "id", type = IdType.ASSIGN_ID)
    private Long id;

    /**
     * 数据集名称
     */
    @TableField(value = "`name`")
    private String name;

    /**
     * 数据集简介
     */
    @TableField(value = "description")
    private String description;

    /**
     * 数据集路径
     */
    @TableField(value = "`path`")
    private String path;

    @TableField(value = "create_time",fill = FieldFill.INSERT)
    private Date createTime;

    @TableField(value = "update_time",fill = FieldFill.INSERT_UPDATE)
    private Date updateTime;

    @TableField(value = "user_id")
    private Long userId;

    private Integer dataSize;

    @TableField(value = "save_type", fill = FieldFill.INSERT)
    private String saveType = "本地存储";
    
    @TableField(value = "task_config_id")
    private Long taskConfigId;
    
    @TableField(value = "share")
    private Boolean share;
    @TableField(exist = false)
    private TaskConfig taskConfig;
}